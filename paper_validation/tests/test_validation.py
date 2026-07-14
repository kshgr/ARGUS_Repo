from pathlib import Path
import sys
import unittest

import nbformat
import pandas as pd


VALIDATION_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = VALIDATION_DIR.parent
sys.path.insert(0, str(VALIDATION_DIR))

from common import MAPPINGS, OUTPUT_DIR, binary_map, load_human_llm_frame


class TestMappings(unittest.TestCase):
    def test_predeclared_mappings(self):
        source = pd.Series([1, 2, 3, 4, 5])
        self.assertEqual(binary_map(source, "primary").tolist(), [0, 0, 0, 1, 1])
        self.assertEqual(binary_map(source, "strict").tolist(), [0, 0, 0, 0, 1])
        self.assertEqual(binary_map(source, "lenient").tolist(), [0, 0, 1, 1, 1])

    def test_invalid_score_rejected(self):
        with self.assertRaises(ValueError):
            binary_map(pd.Series([0, 1, 2]), "primary")


class TestHumanData(unittest.TestCase):
    def test_clean_join_is_complete_and_unique(self):
        frame = load_human_llm_frame()
        self.assertEqual(len(frame), 93)
        self.assertEqual(frame.story_uid.nunique(), 93)
        self.assertFalse(frame.isna().any().any())
        for col in ["LLM_judge_overall", "LLM_sampling_bucket", "LLM", "HE1", "HE2", "HE3", "HE4", "HE5", "HE6"]:
            self.assertTrue(frame[col].between(1, 5).all())

    def test_llm_overall_sources_are_separate(self):
        frame = load_human_llm_frame()
        self.assertIn("LLM_judge_overall", frame)
        self.assertIn("LLM_sampling_bucket", frame)
        self.assertFalse(frame["LLM_judge_overall"].equals(frame["LLM_sampling_bucket"]))
        self.assertTrue(frame["LLM"].equals(frame["LLM_sampling_bucket"]))

    def test_raw_duplicate_and_padding_are_audited(self):
        audit = pd.read_csv(OUTPUT_DIR / "human_data_audit.csv").set_index("evaluator")
        self.assertEqual(int(audit.loc["HE1", "number_of_rows"]), 94)
        self.assertEqual(int(audit.loc["HE1", "unique_story_ids"]), 93)
        self.assertEqual(audit.loc["HE1", "duplicate_story_ids"], "[]")
        self.assertEqual(int(audit.loc["HE1", "blank_or_out_of_sample_rows"]), 1)
        self.assertEqual(int(audit.loc["HE5", "blank_or_out_of_sample_rows"]), 906)
        self.assertEqual(int(audit.loc["HE6", "blank_or_out_of_sample_rows"]), 906)


class TestThreeMetricExtraction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frame = pd.read_csv(OUTPUT_DIR / "three_metric_all_stories.csv")

    def test_row_counts_and_duplicates(self):
        self.assertEqual(len(self.frame), 2700)
        self.assertEqual(self.frame.story_uid.nunique(), 2700)
        self.assertFalse(self.frame.story_uid.duplicated().any())
        self.assertEqual(self.frame.topology_id.nunique(), 9)
        self.assertTrue((self.frame.groupby("topology_id").size() == 300).all())

    def test_score_ranges_and_binary_columns(self):
        for metric in ["ambiguity", "testability", "estimability"]:
            ordinal = self.frame[f"{metric}_ordinal"]
            self.assertTrue(ordinal.between(1, 5).all())
            self.assertTrue((ordinal % 1 == 0).all())
            for mapping in MAPPINGS:
                binary = self.frame[f"{metric}_{mapping}_pass"]
                self.assertTrue(binary.isin([0, 1]).all())

    def test_unambiguity_aliases_and_inverse_semantics(self):
        frame = self.frame
        self.assertTrue(frame["unambiguity_ordinal"].equals(frame["ambiguity_ordinal"]))
        self.assertTrue((frame["ambiguity_severity_ordinal"] == 6 - frame["unambiguity_ordinal"]).all())
        for mapping in MAPPINGS:
            self.assertTrue(frame[f"unambiguous_{mapping}_pass"].equals(frame[f"ambiguity_{mapping}_pass"]))
            self.assertTrue((frame[f"material_ambiguity_{mapping}"] == 1 - frame[f"unambiguous_{mapping}_pass"]).all())

    def test_higher_unambiguity_never_worsens_pass(self):
        ordered = pd.Series([1, 2, 3, 4, 5])
        for mapping in MAPPINGS:
            outcomes = binary_map(ordered, mapping).astype(int)
            self.assertTrue((outcomes.diff().dropna() >= 0).all())

    def test_both_ambiguity_measures_retained(self):
        self.assertIn("unambiguity_ordinal", self.frame)
        self.assertIn("dedicated_ambiguity_assessment_ordinal", self.frame)
        self.assertIn("judge_ambiguity_score", self.frame)

    def test_sample_join_matches_full_extraction(self):
        sample = pd.read_csv(REPO_ROOT / "rater_pack" / "sample_master_internal.csv")
        joined = sample[["story_uid"]].merge(
            self.frame[["story_uid", "ambiguity_ordinal", "testability_ordinal", "estimability_ordinal"]],
            on="story_uid",
            how="left",
            validate="one_to_one",
        )
        self.assertEqual(len(joined), 93)
        self.assertFalse(joined.isna().any().any())


class TestExploratoryOutputs(unittest.TestCase):
    def test_construct_human_output_is_marked_exploratory(self):
        frame = pd.read_csv(OUTPUT_DIR / "construct_metric_vs_human_exploratory.csv")
        self.assertTrue((frame["analysis_label"] == "Exploratory cross-construct comparison").all())
        self.assertTrue(frame["methodological_warning"].str.contains("not construct validation").all())

    def test_agreement_outputs_name_llm_source(self):
        frame = pd.read_csv(OUTPUT_DIR / "binary_threshold_comparison.csv")
        self.assertEqual(set(frame["llm_source"]), {"judge_overall", "sampling_bucket"})
        self.assertEqual(len(frame), 6)

    def test_custom_notebook_mapping_cannot_overwrite_canonical_outputs(self):
        path = VALIDATION_DIR / "notebooks" / "03_binary_compression_explorer.ipynb"
        notebook = nbformat.read(path, 4)
        source = "\n".join("".join(cell.source) for cell in notebook.cells if cell.cell_type == "code")
        self.assertIn("CUSTOM_PASS_SCORES", source)
        self.assertIn("EXPORT_EXPLORATORY_RESULTS = False", source)
        self.assertIn("exploratory_not_preregistered", source)
        self.assertNotIn("to_csv(OUTPUT_DIR", source)

    def test_all_notebooks_retain_successful_outputs(self):
        for path in sorted((VALIDATION_DIR / "notebooks").glob("[0-9][0-9]_*.ipynb")):
            notebook = nbformat.read(path, 4)
            code_cells = [cell for cell in notebook.cells if cell.cell_type == "code"]
            self.assertTrue(code_cells, path.name)
            self.assertTrue(all(cell.execution_count is not None for cell in code_cells), path.name)
            errors = [out for cell in code_cells for out in cell.outputs if out.output_type == "error"]
            self.assertFalse(errors, path.name)


if __name__ == "__main__":
    unittest.main()
