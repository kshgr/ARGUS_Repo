"""Audit existing human sheets and compare ordinal and predeclared binary agreement."""
from __future__ import annotations

import json
from itertools import combinations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

try:
    from .common import (
        MAPPINGS, MASTER_PATH, OUTPUT_DIR, REPO_ROOT, binary_map, ensure_output_dir,
        expected_binary_agreement, fleiss_kappa_binary, json_cell,
        load_human_llm_frame, raw_agreement, safe_kappa,
    )
except ImportError:  # Direct execution: python paper_validation/<script>.py
    from common import (
        MAPPINGS, MASTER_PATH, OUTPUT_DIR, REPO_ROOT, binary_map, ensure_output_dir,
        expected_binary_agreement, fleiss_kappa_binary, json_cell,
        load_human_llm_frame, raw_agreement, safe_kappa,
    )


RATING_FIELDS = [
    "overall_score",
    "rate_clarity",
    "rate_ambiguity",
    "rate_completeness",
    "rate_testability",
    "rate_scope",
]
HUMANS = [f"HE{i}" for i in range(1, 7)]


def audit_human_data() -> pd.DataFrame:
    master = pd.read_csv(MASTER_PATH)
    master_ids = set(master["story_uid"].dropna().astype(str))
    rows = []
    for evaluator in HUMANS:
        path = REPO_ROOT / "rater_pack" / f"rater_{evaluator}.csv"
        df = pd.read_csv(path)
        ids = df["story_uid"].dropna().astype(str)
        valid_ids = ids[ids.isin(master_ids)]
        duplicate_ids = sorted(valid_ids[valid_ids.duplicated(keep=False)].unique())
        observed_ids = set(valid_ids)
        overall = pd.to_numeric(df["overall_score"], errors="coerce")
        distribution = {str(int(k)): int(v) for k, v in overall.value_counts().sort_index().items()}
        row = {
            "evaluator": evaluator,
            "number_of_rows": len(df),
            "unique_story_ids": valid_ids.nunique(),
            "overall_score_minimum": overall.min(),
            "overall_score_maximum": overall.max(),
            "overall_score_distribution": json_cell(distribution),
            "duplicate_story_ids": json_cell(duplicate_ids),
            "missing_story_ids": json_cell(sorted(master_ids - observed_ids)),
            "blank_or_out_of_sample_rows": int((~df["story_uid"].isin(master_ids)).sum()),
        }
        for field in RATING_FIELDS:
            numeric = pd.to_numeric(df[field], errors="coerce")
            row[f"non_null_{field}"] = int(numeric.notna().sum())
            row[f"usable_{field}"] = bool(numeric.notna().any() and numeric.dropna().between(1, 5).all())
        rows.append(row)
    audit = pd.DataFrame(rows)
    audit.to_csv(OUTPUT_DIR / "human_data_audit.csv", index=False)
    return audit


def consensus_label(ordinal_humans: pd.DataFrame, mapping_name: str) -> pd.Series:
    binary = ordinal_humans.apply(lambda s: binary_map(s, mapping_name))
    votes = binary.sum(axis=1)
    consensus = (votes > 3).astype(int)
    ties = votes == 3
    if ties.any():
        medians = ordinal_humans.loc[ties].median(axis=1)
        threshold = {"primary": 4, "strict": 5, "lenient": 3}[mapping_name]
        consensus.loc[ties] = (medians >= threshold).astype(int)
    return consensus.astype(int)


def confusion_values(reference: pd.Series, prediction: pd.Series) -> dict[str, int]:
    tn, fp, fn, tp = confusion_matrix(reference, prediction, labels=[0, 1]).ravel()
    return {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}


LLM_SOURCES = {
    "judge_overall": "LLM_judge_overall",
    "sampling_bucket": "LLM_sampling_bucket",
}


def analyze_agreement() -> None:
    data = load_human_llm_frame()
    ordinal_rows, prevalence_rows, confusion_rows = [], [], []
    consensus_rows, comparison_rows = [], []
    pairwise_by_mapping = {name: [] for name in MAPPINGS}

    for llm_source, llm_col in LLM_SOURCES.items():
        semantics = "semantically_matched_holistic_overall" if llm_source == "judge_overall" else "legacy_exploratory_sampling_composite"
        for first, second in combinations(HUMANS, 2):
            ordinal_rows.append({
                "llm_source": llm_source, "comparison_semantics": semantics,
                "pair_type": "human-human", "evaluator_1": first, "evaluator_2": second,
                "n_overlap": len(data),
                "quadratic_weighted_kappa": safe_kappa(data[first], data[second], weights="quadratic"),
                "raw_ordinal_agreement": raw_agreement(data[first], data[second]),
                "llm_score_field": "judge_overall" if llm_source == "judge_overall" else "score_bucket",
            })
        for human in HUMANS:
            ordinal_rows.append({
                "llm_source": llm_source, "comparison_semantics": semantics,
                "pair_type": "llm-human", "evaluator_1": llm_col, "evaluator_2": human,
                "n_overlap": len(data),
                "quadratic_weighted_kappa": safe_kappa(data[llm_col], data[human], weights="quadratic"),
                "raw_ordinal_agreement": raw_agreement(data[llm_col], data[human]),
                "llm_score_field": "judge_overall" if llm_source == "judge_overall" else "score_bucket",
            })

        for mapping_name in MAPPINGS:
            binary = pd.DataFrame({name: binary_map(data[name], mapping_name).astype(int) for name in [llm_col] + HUMANS})
            consensus = consensus_label(data[HUMANS], mapping_name)
            pairwise_rows = []
            for first, second in combinations(HUMANS, 2):
                pairwise_rows.append({
                    "llm_source": llm_source, "comparison_semantics": semantics,
                    "mapping": mapping_name, "pair_type": "human-human",
                    "evaluator_1": first, "evaluator_2": second, "n_overlap": len(binary),
                    "cohens_kappa": safe_kappa(binary[first], binary[second]),
                    "raw_agreement": raw_agreement(binary[first], binary[second]),
                    "expected_agreement": expected_binary_agreement(binary[first], binary[second]),
                })
            for human in HUMANS:
                pairwise_rows.append({
                    "llm_source": llm_source, "comparison_semantics": semantics,
                    "mapping": mapping_name, "pair_type": "llm-human",
                    "evaluator_1": llm_col, "evaluator_2": human, "n_overlap": len(binary),
                    "cohens_kappa": safe_kappa(binary[llm_col], binary[human]),
                    "raw_agreement": raw_agreement(binary[llm_col], binary[human]),
                    "expected_agreement": expected_binary_agreement(binary[llm_col], binary[human]),
                })
                confusion_rows.append({
                    "llm_source": llm_source, "mapping": mapping_name,
                    "comparison_type": "llm-human", "reference": human, "prediction": llm_col,
                    "raw_agreement": raw_agreement(binary[human], binary[llm_col]),
                    "expected_agreement": expected_binary_agreement(binary[human], binary[llm_col]),
                    **confusion_values(binary[human], binary[llm_col]),
                })
            pairwise_by_mapping[mapping_name].extend(pairwise_rows)

            for evaluator in HUMANS:
                prevalence_rows.append({
                    "llm_source": llm_source, "mapping": mapping_name, "evaluator": evaluator,
                    "n": len(binary), "pass_count": int(binary[evaluator].sum()),
                    "pass_prevalence": float(binary[evaluator].mean()),
                })
            prevalence_rows.extend([
                {
                    "llm_source": llm_source, "mapping": mapping_name, "evaluator": llm_col,
                    "n": len(binary), "pass_count": int(binary[llm_col].sum()),
                    "pass_prevalence": float(binary[llm_col].mean()),
                },
                {
                    "llm_source": llm_source, "mapping": mapping_name,
                    "evaluator": "human_consensus_exploratory", "n": len(consensus),
                    "pass_count": int(consensus.sum()), "pass_prevalence": float(consensus.mean()),
                },
            ])

            llm = binary[llm_col]
            cv = confusion_values(consensus, llm)
            result = {
                "llm_source": llm_source, "comparison_semantics": semantics,
                "mapping": mapping_name,
                "reference_label": "exploratory_human_consensus_not_ground_truth",
                "n": len(llm), "cohens_kappa": safe_kappa(consensus, llm),
                "raw_agreement": raw_agreement(consensus, llm),
                "expected_agreement": expected_binary_agreement(consensus, llm),
                "balanced_accuracy": balanced_accuracy_score(consensus, llm),
                "precision": precision_score(consensus, llm, zero_division=0),
                "recall": recall_score(consensus, llm, zero_division=0),
                "f1": f1_score(consensus, llm, zero_division=0), **cv,
            }
            consensus_rows.append(result)
            confusion_rows.append({
                "llm_source": llm_source, "mapping": mapping_name,
                "comparison_type": "llm-human-consensus-exploratory",
                "reference": "human_consensus_exploratory", "prediction": llm_col,
                "raw_agreement": result["raw_agreement"],
                "expected_agreement": result["expected_agreement"], **cv,
            })

            pair_df = pd.DataFrame(pairwise_rows)
            comparison_rows.append({
                "llm_source": llm_source, "comparison_semantics": semantics,
                "mapping": mapping_name,
                "threshold_definition": {"primary": "scores >=4", "strict": "score =5", "lenient": "scores >=3"}[mapping_name],
                "mean_human_human_kappa": pair_df.loc[pair_df.pair_type == "human-human", "cohens_kappa"].mean(),
                "mean_llm_human_kappa": pair_df.loc[pair_df.pair_type == "llm-human", "cohens_kappa"].mean(),
                "mean_llm_human_raw_agreement": pair_df.loc[pair_df.pair_type == "llm-human", "raw_agreement"].mean(),
                "mean_llm_human_expected_agreement": pair_df.loc[pair_df.pair_type == "llm-human", "expected_agreement"].mean(),
                "fleiss_kappa_six_humans": fleiss_kappa_binary(binary[HUMANS]),
                "llm_consensus_kappa": result["cohens_kappa"],
                "llm_consensus_raw_agreement": result["raw_agreement"],
                "llm_consensus_expected_agreement": result["expected_agreement"],
                "llm_pass_prevalence": float(llm.mean()),
                "consensus_pass_prevalence": float(consensus.mean()),
                **cv,
            })

    pd.DataFrame(ordinal_rows).to_csv(OUTPUT_DIR / "ordinal_pairwise_agreement.csv", index=False)
    for mapping_name, rows in pairwise_by_mapping.items():
        pd.DataFrame(rows).to_csv(OUTPUT_DIR / f"pairwise_binary_agreement_{mapping_name}.csv", index=False)
    pd.DataFrame(consensus_rows).to_csv(OUTPUT_DIR / "human_consensus_vs_llm.csv", index=False)
    pd.DataFrame(comparison_rows).to_csv(OUTPUT_DIR / "binary_threshold_comparison.csv", index=False)
    pd.DataFrame(prevalence_rows).to_csv(OUTPUT_DIR / "binary_prevalence.csv", index=False)
    pd.DataFrame(confusion_rows).to_csv(OUTPUT_DIR / "binary_confusion_matrices.csv", index=False)


def analyze_construct_vs_human_exploratory() -> None:
    """Cross-construct alignment only; never construct validation."""
    data = load_human_llm_frame()
    master = pd.read_csv(MASTER_PATH)
    construct_sources = {
        "aqusa_unambiguity": "metric_unambiguous",
        "dedicated_ambiguity_assessment": "judge_ambiguity_score",
        "acceptance_criteria_testability": "ac_ac_testability",
        "estimate_readiness": "metric_estimable",
    }
    joined = data.merge(master[["story_uid", *construct_sources.values()]], on="story_uid", validate="one_to_one")
    rows = []
    for mapping_name in MAPPINGS:
        human_binary = joined[HUMANS].apply(lambda s: binary_map(s, mapping_name)).astype(int)
        references = {human: human_binary[human] for human in HUMANS}
        references["binary_majority_consensus"] = consensus_label(joined[HUMANS], mapping_name)
        median_ordinal = joined[HUMANS].median(axis=1)
        threshold = {"primary": 4, "strict": 5, "lenient": 3}[mapping_name]
        references["median_ordinal_human_score_then_compress"] = (median_ordinal >= threshold).astype(int)
        for metric, source_col in construct_sources.items():
            metric_binary = binary_map(joined[source_col], mapping_name).astype(int)
            for reference_name, reference in references.items():
                cv = confusion_values(reference, metric_binary)
                rows.append({
                    "analysis_label": "Exploratory cross-construct comparison",
                    "methodological_warning": "Humans rated overall quality, not this construct; alignment is not construct validation.",
                    "metric": metric,
                    "metric_source": source_col,
                    "human_reference": reference_name,
                    "human_source": "overall_score",
                    "mapping": mapping_name,
                    "n": len(joined),
                    "cohens_kappa": safe_kappa(reference, metric_binary),
                    "raw_agreement": raw_agreement(reference, metric_binary),
                    "expected_agreement": expected_binary_agreement(reference, metric_binary),
                    "human_pass_prevalence": float(reference.mean()),
                    "llm_metric_pass_prevalence": float(metric_binary.mean()),
                    "balanced_accuracy": balanced_accuracy_score(reference, metric_binary),
                    "precision": precision_score(reference, metric_binary, zero_division=0),
                    "recall": recall_score(reference, metric_binary, zero_division=0),
                    "f1": f1_score(reference, metric_binary, zero_division=0),
                    **cv,
                })
    pd.DataFrame(rows).to_csv(OUTPUT_DIR / "construct_metric_vs_human_exploratory.csv", index=False)


def main() -> None:
    ensure_output_dir()
    audit = audit_human_data()
    analyze_agreement()
    analyze_construct_vs_human_exploratory()
    unusable = [f for f in RATING_FIELDS if not audit[f"usable_{f}"].all()]
    print(f"Wrote human audit and agreement outputs to {OUTPUT_DIR}")
    print(f"Fields not usable across all six evaluators: {', '.join(unusable) or 'none'}")


if __name__ == "__main__":
    main()
