"""Build the exploratory presentation notebooks; canonical calculations live in scripts."""
from __future__ import annotations

from pathlib import Path

import nbformat as nbf


HERE = Path(__file__).resolve().parent


def md(text: str):
    return nbf.v4.new_markdown_cell(text.strip())


def code(text: str):
    return nbf.v4.new_code_cell(text.strip())


def write(name: str, cells: list) -> None:
    nb = nbf.v4.new_notebook(
        cells=cells,
        metadata={
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.13"},
        },
    )
    nbf.write(nb, HERE / name)


SETUP = r'''
from pathlib import Path
import sys
import importlib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import (ConfusionMatrixDisplay, balanced_accuracy_score,
                             confusion_matrix, f1_score, precision_score, recall_score)

cwd = Path.cwd().resolve()
REPO_ROOT = next((p for p in [cwd, cwd.parent, *cwd.parents]
                  if (p / "paper_validation").is_dir() and (p / "rater_pack").is_dir()), None)
if REPO_ROOT is None:
    raise RuntimeError("Could not locate repository root")
VALIDATION_DIR = REPO_ROOT / "paper_validation"
OUTPUT_DIR = VALIDATION_DIR / "output"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
# Remove legacy unqualified/cached modules from earlier notebook revisions.
for module_name in [
    "common", "analyze_existing_human_agreement", "extract_three_metric_scores",
    "compare_ambiguity_measures", "analyze_three_metric_topologies",
    "paper_validation.common", "paper_validation.analyze_existing_human_agreement",
    "paper_validation.extract_three_metric_scores", "paper_validation.compare_ambiguity_measures",
    "paper_validation.analyze_three_metric_topologies",
]:
    sys.modules.pop(module_name, None)
importlib.invalidate_caches()
from paper_validation.common import MAPPINGS, binary_map, load_human_llm_frame, raw_agreement, safe_kappa
from paper_validation.analyze_existing_human_agreement import HUMANS, consensus_label
pd.set_option("display.max_colwidth", 120)
'''


def notebook_1() -> None:
    cells = [
        md('''
# Human overall agreement with two LLM representations

This notebook is an exploratory presentation layer over the tested scripts and CSV outputs. Humans provided **overall-quality** scores only. The semantically matched comparison is human `overall_score` versus holistic `judge_overall`. The earlier `score_bucket` is retained as a **legacy sampling composite**, not an LLM overall judgement.

Human consensus is always exploratory, never ground truth. Existing humans did not provide construct-level ratings.
'''),
        md("## Setup and selected threshold\nThe declared primary mapping is `>=4`; strict `=5` and lenient `>=3` are sensitivity checks."),
        code(SETUP + r'''
SELECTED_THRESHOLD = "primary"
assert SELECTED_THRESHOLD in MAPPINGS
data = load_human_llm_frame()
audit = pd.read_csv(OUTPUT_DIR / "human_data_audit.csv")
pairwise = pd.read_csv(OUTPUT_DIR / f"pairwise_binary_agreement_{SELECTED_THRESHOLD}.csv")
comparison = pd.read_csv(OUTPUT_DIR / "binary_threshold_comparison.csv")
consensus_results = pd.read_csv(OUTPUT_DIR / "human_consensus_vs_llm.csv")
print(REPO_ROOT, SELECTED_THRESHOLD, len(data))
'''),
        md("## Human-data limitation and audit"),
        code(r'''
display(audit[["evaluator", "number_of_rows", "unique_story_ids", "blank_or_out_of_sample_rows",
               "duplicate_story_ids", "missing_story_ids", "overall_score_distribution",
               "non_null_overall_score", "non_null_rate_clarity", "non_null_rate_ambiguity",
               "non_null_rate_completeness", "non_null_rate_testability", "non_null_rate_scope"]])
'''),
        md("## Overall-score distributions\n`LLM_judge_overall` is holistic; `LLM_sampling_bucket` is the rounded sampling composite."),
        code(r'''
sources = ["LLM_judge_overall", "LLM_sampling_bucket"] + HUMANS
distribution = pd.DataFrame({c: data[c].value_counts().reindex(range(1, 6), fill_value=0) for c in sources})
distribution.index.name = "score"
display(distribution)
ax = distribution.plot.bar(figsize=(12, 5), width=.85)
ax.set(title="Overall human scores and two distinct LLM representations", xlabel="Score", ylabel="Count")
ax.grid(axis="y", alpha=.25); plt.tight_layout(); plt.show()
'''),
        md("## Binary prevalence under all thresholds"),
        code(r'''
prevalence = pd.read_csv(OUTPUT_DIR / "binary_prevalence.csv")
display(prevalence.pivot_table(index=["llm_source", "evaluator"], columns="mapping",
                               values="pass_prevalence").reindex(columns=["primary", "strict", "lenient"]))
'''),
        md("## Human–human kappa matrix, LLM–human table, and Fleiss' kappa"),
        code(r'''
human_pairs = pairwise.query("llm_source == 'judge_overall' and pair_type == 'human-human'")
matrix = pd.DataFrame(np.eye(6), index=HUMANS, columns=HUMANS)
for row in human_pairs.itertuples():
    matrix.loc[row.evaluator_1, row.evaluator_2] = row.cohens_kappa
    matrix.loc[row.evaluator_2, row.evaluator_1] = row.cohens_kappa
display(matrix.style.format("{:.3f}").background_gradient(cmap="RdYlBu", vmin=-1, vmax=1))
display(pairwise.query("pair_type == 'llm-human'")[["llm_source", "evaluator_2", "cohens_kappa",
                                                       "raw_agreement", "expected_agreement"]])
display(comparison[["llm_source", "mapping", "fleiss_kappa_six_humans"]])
'''),
        md('''
## Exploratory human consensus and source-sensitive comparison

Binary consensus is majority vote across six humans; a 3–3 tie uses the median original score and the already fixed threshold. This is an aggregate reference, not truth.
'''),
        code(r'''
display(consensus_results[["llm_source", "mapping", "cohens_kappa", "raw_agreement",
                           "expected_agreement", "balanced_accuracy", "precision", "recall", "f1",
                           "tn", "fp", "fn", "tp"]])
selected = consensus_results.query("mapping == @SELECTED_THRESHOLD")
fig, axes = plt.subplots(1, 2, figsize=(9, 4), constrained_layout=True)
for ax, source in zip(axes, ["judge_overall", "sampling_bucket"]):
    row = selected.query("llm_source == @source").iloc[0]
    ConfusionMatrixDisplay(np.array([[row.tn, row.fp], [row.fn, row.tp]]),
                           display_labels=["Fail", "Pass"]).plot(ax=ax, cmap="Blues", colorbar=False)
    ax.set_title(source.replace("_", " ").title())
plt.show()
display(comparison)
'''),
        md("## Story-level disagreement"),
        code(r'''
master = pd.read_csv(REPO_ROOT / "rater_pack" / "sample_master_internal.csv")
story_view = master[["story_uid", "topology_id", "user_story", "acceptance_criteria_text"]].merge(data, on="story_uid", validate="one_to_one")
story_view["human_range"] = story_view[HUMANS].max(axis=1) - story_view[HUMANS].min(axis=1)
story_view["human_sd"] = story_view[HUMANS].std(axis=1)
display(story_view.sort_values(["human_range", "human_sd"], ascending=False).head(15)[
    ["story_uid", "user_story", "LLM_judge_overall", "LLM_sampling_bucket"] + HUMANS + ["human_range", "human_sd"]])
consensus = consensus_label(data[HUMANS], SELECTED_THRESHOLD)
for source in ["LLM_judge_overall", "LLM_sampling_bucket"]:
    predicted = binary_map(data[source], SELECTED_THRESHOLD).astype(int)
    mismatch = story_view.assign(human_consensus_exploratory=consensus.to_numpy(), llm_binary=predicted.to_numpy())
    mismatch = mismatch.query("human_consensus_exploratory != llm_binary")
    print(source, len(mismatch), "disagreements")
    display(mismatch[["story_uid", "user_story", source] + HUMANS + ["human_consensus_exploratory", "llm_binary"]].head(20))
'''),
        md('''
## Interpretation warnings

- `judge_overall` is the semantically matched holistic comparison; `score_bucket` is a legacy sampling composite.
- Consensus is exploratory and is not ground truth.
- Raw agreement can rise under prevalence collapse; interpret it with prevalence, expected agreement, and kappa.
- Humans did not provide construct-level ratings, so these overall scores cannot validate ambiguity, testability, or estimate readiness.
'''),
    ]
    write("01_binary_human_agreement.ipynb", cells)


def notebook_2() -> None:
    cells = [
        md('''
# Three existing LLM metrics by topology

The three higher-is-better components are **Absence of material ambiguity**, **Acceptance-criteria testability**, and **Estimate readiness**. Estimate readiness assesses whether the written requirement appears sufficiently bounded and understood for a delivery team to attempt meaningful relative estimation; it does not measure actual effort or estimation accuracy.

The **Equal-weight three-metric quality composite** contains only these three LLM judgements and is not human validated.
'''),
        md("## Setup and editable filters"),
        code(SETUP + r'''
SELECTED_THRESHOLD = "primary"
SELECTED_METRIC = "unambiguity"
SELECTED_TOPOLOGY = "T5"
METRICS = ["unambiguity", "acceptance_criteria_testability", "estimate_readiness"]
TOPOLOGY_NAMES = {
 "T0":"Baseline (generator only)", "T1":"Sparse critic–refiner", "T2":"Circle iterative critic–refiner",
 "T3":"Fully connected dual-path", "T4":"Sparse + moderator", "T5":"Circle + moderator",
 "T6":"Fully connected + moderator", "T7":"Critic only", "T8":"Refiner only"}
stories = pd.read_csv(OUTPUT_DIR / "three_metric_all_stories.csv")
assert len(stories) == stories.story_uid.nunique() == 2700
assert stories.topology_id.nunique() == 9 and (stories.groupby("topology_id").size() == 300).all()
print(SELECTED_THRESHOLD, SELECTED_METRIC, SELECTED_TOPOLOGY)
'''),
        md("## Score distributions and exact counts"),
        code(r'''
ordinal_cols = {"Absence of material ambiguity":"unambiguity_ordinal",
                "Acceptance-criteria testability":"acceptance_criteria_testability_ordinal",
                "Estimate readiness":"estimate_readiness_ordinal"}
counts = pd.DataFrame({label: stories[col].value_counts().reindex(range(1, 6), fill_value=0)
                       for label, col in ordinal_cols.items()})
display(counts)
counts.plot.bar(figsize=(11, 4), color=["#376795", "#e07a5f", "#5b8e7d"])
plt.xlabel("Higher-is-better ordinal score"); plt.ylabel("Count"); plt.grid(axis="y", alpha=.25); plt.show()
rows=[]
for mapping in MAPPINGS:
    for label, prefix in [("Absence of material ambiguity","unambiguous"),
                          ("Acceptance-criteria testability","acceptance_criteria_testability"),
                          ("Estimate readiness","estimate_readiness"), ("All three","pass_all_three")]:
        col = f"{prefix}_{mapping}_pass" if prefix != "pass_all_three" else f"pass_all_three_{mapping}"
        rows.append({"mapping":mapping,"metric":label,"pass_count":int(stories[col].sum()),
                     "fail_count":int((1-stories[col]).sum()),"pass_rate":stories[col].mean()})
display(pd.DataFrame(rows))
'''),
        md("## Topology summaries and human-readable names"),
        code(r'''
summaries={}
for mapping in MAPPINGS:
    s=pd.read_csv(OUTPUT_DIR / f"three_metric_topology_{mapping}.csv")
    s["topology_name"]=s.topology_id.map(TOPOLOGY_NAMES)
    summaries[mapping]=s
    print(mapping.upper())
    display(s[["topology_id","topology_name","unambiguity_ordinal_mean",
               "acceptance_criteria_testability_ordinal_mean","estimate_readiness_ordinal_mean",
               "unambiguity_binary_pass_rate","acceptance_criteria_testability_binary_pass_rate",
               "estimate_readiness_binary_pass_rate","binary_composite_pass_rate","pass_all_three_rate",
               "ordinal_topology_rank","binary_topology_rank"]])
'''),
        md('''
`binary_composite_pass_rate` is the average of the three binary indicators. `pass_all_three_rate` requires all three indicators to equal one for the same story; they are not interchangeable.
'''),
        code(r'''
s=summaries[SELECTED_THRESHOLD].sort_values("topology_id").set_index("topology_id")
plot=s[["unambiguity_binary_pass_rate","acceptance_criteria_testability_binary_pass_rate",
        "estimate_readiness_binary_pass_rate","pass_all_three_rate"]].rename(columns={
 "unambiguity_binary_pass_rate":"No-material-ambiguity pass rate",
 "acceptance_criteria_testability_binary_pass_rate":"Acceptance-criteria testability",
 "estimate_readiness_binary_pass_rate":"Estimate readiness", "pass_all_three_rate":"All three"})
plot.plot.bar(figsize=(12,5), color=["#376795","#e07a5f","#5b8e7d","#6f4e7c"])
plt.ylabel("Pass rate"); plt.ylim(0,1); plt.title("Higher-is-better component pass rates"); plt.grid(axis="y",alpha=.25); plt.show()
'''),
        md("## AQUSA unambiguity versus dedicated ambiguity assessment"),
        code(r'''
amb=pd.read_csv(OUTPUT_DIR / "ambiguity_measure_comparison.csv")
amb_bin=pd.read_csv(OUTPUT_DIR / "ambiguity_measure_binary_comparison.csv")
amb_top=pd.read_csv(OUTPUT_DIR / "ambiguity_measure_topology_comparison.csv")
display(amb); display(amb_bin); display(amb_top)
ct=pd.read_csv(OUTPUT_DIR / "ambiguity_measure_score_crosstab.csv").pivot(
    index="aqusa_unambiguity_score",columns="dedicated_ambiguity_assessment_score",values="count")
display(ct)
examples=pd.read_csv(OUTPUT_DIR / "ambiguity_measure_disagreement_examples.csv")
display(examples.head(20))
'''),
        md("## Ranking sensitivity"),
        code(r'''
rank_corr=pd.read_csv(OUTPUT_DIR / "topology_rank_sensitivity.csv")
display(rank_corr)
ranking=summaries["primary"][["topology_id","topology_name","ordinal_topology_rank"]].copy()
for mapping in MAPPINGS:
    ranking=ranking.merge(summaries[mapping][["topology_id","binary_topology_rank"]].rename(
        columns={"binary_topology_rank":f"{mapping}_binary_rank"}),on="topology_id")
display(ranking.sort_values("ordinal_topology_rank"))
print("Ordinal and primary ranks identical:", ranking.ordinal_topology_rank.equals(ranking.primary_binary_rank))
'''),
        md('''
## Descriptive moderator grouping

T4–T6 are moderator-enabled. The other topologies are heterogeneous. The following comparison is descriptive only and does not identify a causal moderator effect.
'''),
        code(r'''
s=summaries[SELECTED_THRESHOLD].copy()
s["moderator_group"]=np.where(s.topology_id.isin(["T4","T5","T6"]),"moderator-enabled","non-moderator")
display(s.groupby("moderator_group")[["equal_weight_three_metric_ordinal_composite_mean",
    "binary_composite_pass_rate","pass_all_three_rate"]].agg(["mean","min","max"]))
'''),
        md("## Filtered story examples and meeting-ready summary"),
        code(r'''
metric_cols={"unambiguity":"unambiguity_ordinal","acceptance_criteria_testability":"acceptance_criteria_testability_ordinal",
             "estimate_readiness":"estimate_readiness_ordinal"}
examples=stories.query("topology_id == @SELECTED_TOPOLOGY").sort_values(metric_cols[SELECTED_METRIC]).head(10)
display(examples[["story_uid","user_story","acceptance_criteria_text","unambiguity_ordinal",
                  "dedicated_ambiguity_assessment_ordinal","acceptance_criteria_testability_ordinal",
                  "estimate_readiness_ordinal","ambiguity_types","judge_rationale"]])
meeting=summaries[SELECTED_THRESHOLD][["topology_id","topology_name",
 "equal_weight_three_metric_ordinal_composite_mean","binary_composite_pass_rate","pass_all_three_rate",
 "ordinal_topology_rank","binary_topology_rank"]].sort_values("binary_topology_rank")
display(meeting)
'''),
        md('''
### Methodological limits
- AQUSA unambiguity is the declared composite input; the dedicated ambiguity assessment is reported separately.
- Higher scores on both ambiguity-related fields mean **less** ambiguity.
- The three construct scores are existing LLM judgements, not human-validated measures.
- Estimate readiness is an artifact-level proxy, not observed effort or estimation accuracy.
'''),
    ]
    write("02_three_metric_topology_analysis.ipynb", cells)


def notebook_3() -> None:
    cells = [
        md('''
# Editable binary-compression explorer

This notebook is an exploratory interface over canonical scripts and generated outputs. Editing its configuration does **not** change the preregistered primary (`>=4`), strict (`=5`), or lenient (`>=3`) analyses. Custom mappings remain in memory unless scratch export is explicitly enabled.
'''),
        md("## Configuration — edit this cell"),
        code(r'''
PRIMARY_THRESHOLD = 4
STRICT_THRESHOLD = 5
LENIENT_THRESHOLD = 3

SELECTED_MAPPING = "primary"  # primary, strict, lenient, custom
SELECTED_LLM_OVERALL_SOURCE = "judge_overall"  # judge_overall, sampling_bucket
SELECTED_LLM_REPRESENTATION = "judge_overall"  # see AVAILABLE_LLM_REPRESENTATIONS in Section A
SELECTED_REQUIREMENT_METRIC = "unambiguity"
SELECTED_AMBIGUITY_SOURCE = "dimensions_unambiguous"  # dimensions_unambiguous, dedicated_ambiguity_score
SELECTED_HUMAN_REFERENCE = "consensus"  # consensus/binary_majority_consensus, median_ordinal/median_ordinal_human_score_then_compress, HE1 ... HE6
SELECTED_HUMAN_EVALUATOR = "HE1"
SELECTED_TOPOLOGY = "ALL"  # ALL, T0 ... T8
MAX_EXAMPLES = 20
RANDOM_SEED = 42

CUSTOM_PASS_SCORES = {4, 5}
SELECTED_AGREEMENT_STATUS = "ALL"  # ALL, agreement, disagreement
FILTER_LLM_SCORE = None
FILTER_HUMAN_SCORE = None

EXPORT_EXPLORATORY_RESULTS = False
EXPLORATORY_OUTPUT_DIR = "../output/exploratory_not_preregistered"
'''),
        md("## Shared setup and canonical-output regeneration"),
        code(SETUP + r'''
from paper_validation.analyze_existing_human_agreement import main as run_human_analysis
from paper_validation.extract_three_metric_scores import main as run_metric_extraction
from paper_validation.compare_ambiguity_measures import main as run_ambiguity_comparison
from paper_validation.analyze_three_metric_topologies import main as run_topology_analysis

required = [OUTPUT_DIR / "binary_threshold_comparison.csv", OUTPUT_DIR / "three_metric_all_stories.csv",
            OUTPUT_DIR / "ambiguity_measure_comparison.csv", OUTPUT_DIR / "construct_metric_vs_human_exploratory.csv"]
if not required[0].exists(): run_human_analysis()
if not required[1].exists(): run_metric_extraction()
if not required[2].exists(): run_ambiguity_comparison()
if not (OUTPUT_DIR / "three_metric_topology_primary.csv").exists(): run_topology_analysis()
if not required[3].exists(): run_human_analysis()

assert SELECTED_MAPPING in {"primary", "strict", "lenient", "custom"}
np.random.seed(RANDOM_SEED)
stories = pd.read_csv(OUTPUT_DIR / "three_metric_all_stories.csv")
if not {"unambiguity_ordinal","dedicated_ambiguity_assessment_ordinal","unambiguous_primary_pass"}.issubset(stories.columns):
    run_metric_extraction(); run_ambiguity_comparison(); run_topology_analysis()
    stories = pd.read_csv(OUTPUT_DIR / "three_metric_all_stories.csv")
agreement_check = pd.read_csv(OUTPUT_DIR / "binary_threshold_comparison.csv")
if "llm_source" not in agreement_check.columns:
    run_human_analysis()
sample_master = pd.read_csv(REPO_ROOT / "rater_pack" / "sample_master_internal.csv")
human = load_human_llm_frame()
sample = human.merge(stories, on="story_uid", validate="one_to_one", suffixes=("", "_full"))

def compress(values, mapping=SELECTED_MAPPING):
    values = pd.to_numeric(values, errors="coerce")
    if mapping == "custom":
        return values.isin(CUSTOM_PASS_SCORES).astype("Int64")
    return binary_map(values, mapping)

def human_reference(mapping, reference=SELECTED_HUMAN_REFERENCE):
    if reference in HUMANS: return compress(sample[reference], mapping).astype(int)
    if reference in ["consensus","binary_majority_consensus"]:
        if mapping != "custom": return consensus_label(sample[HUMANS], mapping)
        hb=sample[HUMANS].apply(lambda s: compress(s,"custom")).astype(int); votes=hb.sum(axis=1)
        result=(votes>3).astype(int); ties=votes==3
        result.loc[ties]=compress(sample.loc[ties,HUMANS].median(axis=1),"custom").astype(int)
        return result
    if reference in ["median_ordinal","median_ordinal_human_score_then_compress"]: return compress(sample[HUMANS].median(axis=1), mapping).astype(int)
    return compress(sample[SELECTED_HUMAN_EVALUATOR], mapping).astype(int)

ORDINAL_SAMPLE_SOURCES = {
 "judge_overall":"LLM_judge_overall", "sampling_bucket":"LLM_sampling_bucket",
 "unambiguity":"unambiguity_ordinal", "dedicated_ambiguity_score":"dedicated_ambiguity_assessment_ordinal",
 "acceptance_criteria_testability":"acceptance_criteria_testability_ordinal",
 "estimate_readiness":"estimate_readiness_ordinal"}

def ordinal_source(name, frame=sample):
    if name in ORDINAL_SAMPLE_SOURCES: return frame[ORDINAL_SAMPLE_SOURCES[name]]
    if name == "equal_weight_three_metric_ordinal_composite":
        return frame[["unambiguity_ordinal","acceptance_criteria_testability_ordinal","estimate_readiness_ordinal"]].mean(axis=1)
    raise KeyError(name)

def source_binary(name, mapping=SELECTED_MAPPING, frame=sample):
    if name in ORDINAL_SAMPLE_SOURCES: return compress(ordinal_source(name, frame), mapping).astype(int)
    components = pd.DataFrame({m: compress(frame[c], mapping).astype(int) for m,c in {
        "u":"unambiguity_ordinal","t":"acceptance_criteria_testability_ordinal","e":"estimate_readiness_ordinal"}.items()})
    if name == "equal_weight_three_metric_binary_composite":
        return (components.mean(axis=1) >= (2/3)).astype(int)  # notebook-local majority-of-three comparison
    if name == "pass_all_three": return components.all(axis=1).astype(int)
    raise KeyError(name)

def representation_values(name, mapping=SELECTED_MAPPING, frame=sample):
    if name in ORDINAL_SAMPLE_SOURCES or name == "equal_weight_three_metric_ordinal_composite":
        return ordinal_source(name, frame)
    components = pd.DataFrame({m: compress(frame[c], mapping).astype(int) for m,c in {
        "u":"unambiguity_ordinal","t":"acceptance_criteria_testability_ordinal","e":"estimate_readiness_ordinal"}.items()})
    if name == "equal_weight_three_metric_binary_composite": return components.mean(axis=1)
    if name == "pass_all_three": return components.all(axis=1).astype(int)
    raise KeyError(name)

def metrics_row(reference, prediction):
    tn,fp,fn,tp=confusion_matrix(reference,prediction,labels=[0,1]).ravel()
    return {"n":len(reference),"cohens_kappa":safe_kappa(reference,prediction),
            "raw_agreement":raw_agreement(reference,prediction),
            "balanced_accuracy":balanced_accuracy_score(reference,prediction),
            "precision":precision_score(reference,prediction,zero_division=0),
            "recall":recall_score(reference,prediction,zero_division=0),"f1":f1_score(reference,prediction,zero_division=0),
            "human_pass_prevalence":reference.mean(),"llm_pass_prevalence":prediction.mean(),
            "tn":tn,"fp":fp,"fn":fn,"tp":tp}

print(REPO_ROOT, len(stories), len(sample), SELECTED_MAPPING)
'''),
        md("## Section A — Data and semantic audit"),
        code(r'''
semantic_audit = pd.DataFrame([
 ["Judge overall","judge_overall","sample_master_internal.csv: judge_overall","High overall quality","Higher better","Ordinal holistic","Human overall"],
 ["Sampling bucket","score_bucket","sample_master_internal.csv: score_bucket","High five-metric sampling composite","Higher better","Ordinal composite","No exact counterpart"],
 ["AQUSA unambiguity","metric_unambiguous","judgement.story_scores[].dimensions.unambiguous","No ambiguity","Higher better","Ordinal construct","None"],
 ["Dedicated ambiguity assessment","judge_ambiguity_score","judgement.story_scores[].ambiguity_score","No ambiguity","Higher better","Ordinal construct","None"],
 ["Acceptance-criteria testability","ac_ac_testability","judgement.story_scores[].acceptance_criteria.ac_testability","Objectively testable","Higher better","Ordinal construct","None"],
 ["Estimate readiness","metric_estimable","judgement.story_scores[].dimensions.estimable","Appears bounded enough to estimate","Higher better","Ordinal construct proxy","None"],
 ["Equal-weight three-metric ordinal composite","equal_weight_three_metric_ordinal_composite","Derived from the three canonical ordinal fields","High equal-weight three-metric quality","Higher better","Continuous ordinal composite","None"],
 ["Equal-weight three-metric binary composite","equal_weight_three_metric_binary_composite","Derived from three selected-mapping indicators","All/most component indicators pass","Higher better","Binary-indicator proportion","None"],
 ["Pass all three","pass_all_three","Derived from three selected-mapping indicators","All three components pass","Higher better","Binary","None"],
], columns=["Display label","Internal field","Source path / CSV column","Meaning of 5","Direction","Type","Human counterpart"])
component_binary = pd.DataFrame({c:compress(stories[c],SELECTED_MAPPING).astype(int) for c in
 ["unambiguity_ordinal","acceptance_criteria_testability_ordinal","estimate_readiness_ordinal"]})
audit_values={"judge_overall":sample.LLM_judge_overall,"score_bucket":sample.LLM_sampling_bucket,
 "metric_unambiguous":stories.unambiguity_ordinal,"judge_ambiguity_score":stories.dedicated_ambiguity_assessment_ordinal,
 "ac_ac_testability":stories.acceptance_criteria_testability_ordinal,"metric_estimable":stories.estimate_readiness_ordinal,
 "equal_weight_three_metric_ordinal_composite":stories[["unambiguity_ordinal","acceptance_criteria_testability_ordinal","estimate_readiness_ordinal"]].mean(axis=1),
 "equal_weight_three_metric_binary_composite":component_binary.mean(axis=1),"pass_all_three":component_binary.all(axis=1).astype(int)}
semantic_audit["n"]=[audit_values[x].count() for x in semantic_audit["Internal field"]]
semantic_audit["missing"]=[audit_values[x].isna().sum() for x in semantic_audit["Internal field"]]
semantic_audit["range"]=[f"{audit_values[x].min()}–{audit_values[x].max()}" for x in semantic_audit["Internal field"]]
AVAILABLE_LLM_REPRESENTATIONS = ["judge_overall","sampling_bucket","unambiguity","dedicated_ambiguity_score",
 "acceptance_criteria_testability","estimate_readiness","equal_weight_three_metric_ordinal_composite",
 "equal_weight_three_metric_binary_composite","pass_all_three"]
display(pd.DataFrame({"Selectable representation":AVAILABLE_LLM_REPRESENTATIONS}))
AVAILABLE_HUMAN_REFERENCES = HUMANS + ["binary_majority_consensus","median_ordinal_human_score_then_compress"]
display(pd.DataFrame({"Selectable human reference":AVAILABLE_HUMAN_REFERENCES,
                      "semantic scope":"Overall quality only"}))
display(semantic_audit)
'''),
        md('''
Estimate readiness assesses whether the written requirement appears sufficiently bounded and understood for a delivery team to attempt meaningful relative estimation. It does not measure actual effort or estimation accuracy.
'''),
        md("## Section B — Compression mapping visualizer"),
        code(r'''
mapping_table=pd.DataFrame({"ordinal_score":range(1,6)})
for mapping in ["primary","strict","lenient","custom"]:
    mapping_table[mapping]=compress(mapping_table.ordinal_score,mapping).astype(int)
display(mapping_table)

prevalence_sources={**{h:sample[h] for h in HUMANS},
 "Human consensus":sample[HUMANS].median(axis=1), "LLM judge overall":sample.LLM_judge_overall,
 "LLM sampling bucket":sample.LLM_sampling_bucket,"Absence of material ambiguity":sample.unambiguity_ordinal,
 "Dedicated ambiguity assessment":sample.dedicated_ambiguity_assessment_ordinal,
 "Acceptance-criteria testability":sample.acceptance_criteria_testability_ordinal,
 "Estimate readiness":sample.estimate_readiness_ordinal}
prev=[]
for label,values in prevalence_sources.items():
 for mapping in ["primary","strict","lenient","custom"]:
  b = human_reference(mapping,"consensus") if label=="Human consensus" else compress(values,mapping).astype(int)
  prev.append({"source":label,"mapping":mapping,"pass_count":int(b.sum()),"fail_count":int((1-b).sum()),"pass_prevalence":b.mean(),
               "semantic_group":"overall quality" if label in HUMANS+["Human consensus","LLM judge overall"] else "construct/composite"})
prevalence_table=pd.DataFrame(prev); display(prevalence_table)
prevalence_table.pivot(index="source",columns="mapping",values="pass_prevalence").plot.bar(figsize=(14,6))
plt.ylabel("Pass prevalence"); plt.ylim(0,1); plt.title("Compression prevalence (overall and construct sources shown separately in table)"); plt.grid(axis="y",alpha=.25); plt.show()
'''),
        md("## Section C — Human overall versus both LLM overall representations"),
        code(r'''
overall_rows=[]; overall_pairwise=[]
for mapping in ["primary","strict","lenient","custom"]:
 ref=human_reference(mapping,"consensus")
 for source in ["judge_overall","sampling_bucket"]:
  pred=source_binary(source,mapping)
  individual=[]
  for h in HUMANS:
   hbin=compress(sample[h],mapping).astype(int); hk=safe_kappa(hbin,pred); individual.append(hk)
   overall_pairwise.append({"mapping":mapping,"llm_source":source,"human_evaluator":h,
                            "cohens_kappa":hk,"raw_agreement":raw_agreement(hbin,pred),
                            "human_pass_prevalence":hbin.mean(),"llm_pass_prevalence":pred.mean()})
  overall_rows.append({"mapping":mapping,"llm_source":source,"mean_llm_human_kappa":np.nanmean(individual),**metrics_row(ref,pred)})
overall_comparison=pd.DataFrame(overall_rows); display(overall_comparison)
overall_pairwise=pd.DataFrame(overall_pairwise); display(overall_pairwise)
selected_overall=overall_comparison.query("mapping == @SELECTED_MAPPING")
selected_overall.set_index("llm_source")[["cohens_kappa","raw_agreement","f1","llm_pass_prevalence"]].plot.bar(figsize=(8,4))
plt.title("Conclusion sensitivity to LLM overall representation"); plt.ylim(-.1,1); plt.grid(axis="y",alpha=.25); plt.show()
fig,axes=plt.subplots(1,2,figsize=(8,3.5),constrained_layout=True)
ref=human_reference(SELECTED_MAPPING,"consensus")
for ax,source in zip(axes,["judge_overall","sampling_bucket"]):
 ConfusionMatrixDisplay.from_predictions(ref,source_binary(source,SELECTED_MAPPING),labels=[0,1],display_labels=["Fail","Pass"],ax=ax,cmap="Blues",colorbar=False)
 ax.set_title(source.replace("_"," ").title())
plt.show()
'''),
        md('''
## Section D — Exploratory cross-construct comparisons

> **Existing humans rated overall quality rather than the individual constructs. These comparisons reveal alignment patterns only and do not validate the construct-specific LLM scores.**
'''),
        code(r'''
construct=pd.read_csv(OUTPUT_DIR / "construct_metric_vs_human_exploratory.csv")
display(construct)
if SELECTED_MAPPING == "custom":
 custom_rows=[]
 for metric in ["unambiguity","dedicated_ambiguity_score","acceptance_criteria_testability","estimate_readiness"]:
  pred_custom=source_binary(metric,"custom")
  for h in HUMANS:
   custom_rows.append({"metric":{"unambiguity":"aqusa_unambiguity","dedicated_ambiguity_score":"dedicated_ambiguity_assessment"}.get(metric,metric),
                       "human_reference":h,"cohens_kappa":safe_kappa(compress(sample[h],"custom"),pred_custom),
                       "raw_agreement":raw_agreement(compress(sample[h],"custom"),pred_custom)})
 chosen=pd.DataFrame(custom_rows)
else:
 chosen=construct.query("mapping == @SELECTED_MAPPING and human_reference in @HUMANS")
for value,title in [("cohens_kappa","Metric-by-human kappa"),("raw_agreement","Metric-by-human raw agreement")]:
 heat=chosen.pivot(index="metric",columns="human_reference",values=value)
 fig,ax=plt.subplots(figsize=(8,3.5)); im=ax.imshow(heat,vmin=-1 if value=="cohens_kappa" else 0,vmax=1,cmap="RdYlBu")
 ax.set_xticks(range(len(heat.columns)),heat.columns); ax.set_yticks(range(len(heat.index)),heat.index)
 for i in range(heat.shape[0]):
  for j in range(heat.shape[1]): ax.text(j,i,f"{heat.iloc[i,j]:.2f}",ha="center",va="center",fontsize=8)
 ax.set_title(title+" — Exploratory cross-construct comparison"); fig.colorbar(im,ax=ax); plt.tight_layout(); plt.show()
display(construct.groupby(["metric","mapping"])[["cohens_kappa","raw_agreement","balanced_accuracy","f1"]].mean().reset_index())

metric_name={"unambiguity":"aqusa_unambiguity","dedicated_ambiguity_score":"dedicated_ambiguity_assessment",
             "acceptance_criteria_testability":"acceptance_criteria_testability","estimate_readiness":"estimate_readiness"}[SELECTED_REQUIREMENT_METRIC]
pred=source_binary(SELECTED_REQUIREMENT_METRIC,SELECTED_MAPPING)
fig,axes=plt.subplots(1,2,figsize=(8,3.5),constrained_layout=True)
for ax,label,ref in [(axes[0],SELECTED_HUMAN_EVALUATOR,compress(sample[SELECTED_HUMAN_EVALUATOR],SELECTED_MAPPING).astype(int)),
                     (axes[1],"Exploratory consensus",human_reference(SELECTED_MAPPING,"consensus"))]:
 ConfusionMatrixDisplay.from_predictions(ref,pred,labels=[0,1],display_labels=["Fail","Pass"],ax=ax,cmap="Purples",colorbar=False); ax.set_title(label)
plt.show()
'''),
        md("## Section E — AQUSA unambiguity and dedicated ambiguity assessment"),
        code(r'''
amb_summary=pd.read_csv(OUTPUT_DIR / "ambiguity_measure_comparison.csv")
amb_binary=pd.read_csv(OUTPUT_DIR / "ambiguity_measure_binary_comparison.csv")
amb_topology=pd.read_csv(OUTPUT_DIR / "ambiguity_measure_topology_comparison.csv")
amb_cross=pd.read_csv(OUTPUT_DIR / "ambiguity_measure_score_crosstab.csv").pivot(
 index="aqusa_unambiguity_score",columns="dedicated_ambiguity_assessment_score",values="count")
display(amb_summary); display(amb_cross); display(amb_binary); display(amb_topology)
fig,ax=plt.subplots(figsize=(5,5)); ax.scatter(stories.unambiguity_ordinal,
 stories.dedicated_ambiguity_assessment_ordinal,alpha=.08); ax.plot([1,5],[1,5],"k--");
ax.set(xlabel="AQUSA unambiguity",ylabel="Dedicated ambiguity assessment",title="Both scales: 5 = no ambiguity"); plt.show()
primary=amb_binary.query("mapping == 'primary'").iloc[0]
ConfusionMatrixDisplay.from_predictions(stories.unambiguous_primary_pass,stories.dedicated_ambiguity_primary_pass,
 labels=[0,1],display_labels=["Material ambiguity","No material ambiguity"],cmap="Greens",colorbar=False)
plt.title("Primary binary comparison"); plt.show()
crossing=pd.read_csv(OUTPUT_DIR / "ambiguity_measure_disagreement_examples.csv").query("crosses_primary_3_4_boundary")
display(crossing.head(MAX_EXAMPLES))
selected_cross = stories.loc[
 compress(stories.unambiguity_ordinal,SELECTED_MAPPING).astype(int) != compress(stories.dedicated_ambiguity_assessment_ordinal,SELECTED_MAPPING).astype(int),
 ["story_uid","topology_id","user_story","acceptance_criteria_text","unambiguity_ordinal",
  "dedicated_ambiguity_assessment_ordinal","ambiguity_types","judge_rationale"]]
print(f"Stories crossing the {SELECTED_MAPPING} boundary: {len(selected_cross)}")
display(selected_cross.head(MAX_EXAMPLES))
'''),
        md("## Section F — Threshold sensitivity for the selected LLM source and human reference"),
        code(r'''
selected_source = SELECTED_LLM_REPRESENTATION
sensitivity=[]
for mapping in ["primary","strict","lenient","custom"]:
 ref=human_reference(mapping,SELECTED_HUMAN_REFERENCE)
 pred=source_binary(selected_source,mapping)
 sensitivity.append({"mapping":mapping,"llm_source":selected_source,"human_reference":SELECTED_HUMAN_REFERENCE,**metrics_row(ref,pred),
  "score_3_count":int((representation_values(selected_source,mapping)==3).sum()),
  "score_4_count":int((representation_values(selected_source,mapping)==4).sum())})
sensitivity=pd.DataFrame(sensitivity); display(sensitivity)
sensitivity.set_index("mapping")[["llm_pass_prevalence","raw_agreement","cohens_kappa","balanced_accuracy","f1"]].plot(marker="o",figsize=(9,4))
plt.axhline(0,color="black",lw=.5); plt.title("Threshold sensitivity"); plt.grid(alpha=.25); plt.show()
for row in sensitivity.itertuples():
 if pd.isna(row.cohens_kappa): print("Undefined kappa under",row.mapping,"because class variation collapsed.")
'''),
        md("## Section G — Story-level disagreement explorer"),
        code(r'''
selected_source = SELECTED_LLM_REPRESENTATION
llm_score=representation_values(selected_source,SELECTED_MAPPING)
human_score=sample[SELECTED_HUMAN_EVALUATOR] if SELECTED_HUMAN_REFERENCE not in ["consensus","binary_majority_consensus","median_ordinal","median_ordinal_human_score_then_compress"] else sample[HUMANS].median(axis=1)
llm_label=source_binary(selected_source,SELECTED_MAPPING); human_label=human_reference(SELECTED_MAPPING,SELECTED_HUMAN_REFERENCE)
explorer=sample[["story_uid","topology_id","user_story","acceptance_criteria_text","nfrs_text","ambiguity_types","judge_rationale"]+HUMANS].copy()
explorer["llm_score"]=llm_score.to_numpy(); explorer["human_score_or_median"]=human_score.to_numpy()
explorer["llm_binary"]=llm_label.to_numpy(); explorer["human_binary"]=human_label.to_numpy(); explorer["agrees"]=explorer.llm_binary==explorer.human_binary
if SELECTED_TOPOLOGY != "ALL": explorer=explorer.query("topology_id == @SELECTED_TOPOLOGY")
if SELECTED_AGREEMENT_STATUS == "agreement": explorer=explorer.query("agrees")
if SELECTED_AGREEMENT_STATUS == "disagreement": explorer=explorer.query("not agrees")
if FILTER_LLM_SCORE is not None: explorer=explorer.query("llm_score == @FILTER_LLM_SCORE")
if FILTER_HUMAN_SCORE is not None: explorer=explorer.query("human_score_or_median == @FILTER_HUMAN_SCORE")
display(explorer.sample(min(MAX_EXAMPLES,len(explorer)),random_state=RANDOM_SEED) if len(explorer) else explorer)
'''),
        md("## Section H — Topology ordering under alternative construct representations"),
        code(r'''
metric_source={"unambiguity":"unambiguity_ordinal","dedicated_ambiguity_score":"dedicated_ambiguity_assessment_ordinal",
 "acceptance_criteria_testability":"acceptance_criteria_testability_ordinal","estimate_readiness":"estimate_readiness_ordinal"}[SELECTED_REQUIREMENT_METRIC]
if SELECTED_REQUIREMENT_METRIC == "unambiguity" and SELECTED_AMBIGUITY_SOURCE == "dedicated_ambiguity_score":
 metric_source="dedicated_ambiguity_assessment_ordinal"
tmp=stories.copy(); tmp["selected_binary"]=compress(tmp[metric_source],SELECTED_MAPPING).astype(int)
tmp["selected_ordinal"]=tmp[metric_source]
if SELECTED_MAPPING == "custom":
 tmp["selected_pass_all_three"] = pd.DataFrame({c:compress(tmp[c],"custom").astype(int) for c in
  ["unambiguity_ordinal","acceptance_criteria_testability_ordinal","estimate_readiness_ordinal"]}).all(axis=1).astype(int)
else:
 tmp["selected_pass_all_three"] = tmp[f"pass_all_three_{SELECTED_MAPPING}"]
top=tmp.groupby("topology_id").agg(ordinal_mean=("selected_ordinal","mean"),binary_pass_rate=("selected_binary","mean"),
 pass_all_three_rate=("selected_pass_all_three","mean")).reset_index()
top["selected_rank"]=top.ordinal_mean.rank(method="min",ascending=False).astype(int)
primary_rank=pd.read_csv(OUTPUT_DIR / "three_metric_topology_primary.csv")[["topology_id","ordinal_topology_rank"]]
top=top.merge(primary_rank,on="topology_id"); top["rank_change_vs_primary_composite"]=top.selected_rank-top.ordinal_topology_rank
display(top.sort_values("selected_rank"))

orderings=pd.read_csv(OUTPUT_DIR / "ambiguity_measure_topology_comparison.csv")[["topology_id","aqusa_ordinal_rank","dedicated_ordinal_rank"]]
for mapping in ["primary","strict","lenient"]:
 orderings=orderings.merge(pd.read_csv(OUTPUT_DIR/f"three_metric_topology_{mapping}.csv")[["topology_id","binary_topology_rank"]].rename(
  columns={"binary_topology_rank":f"{mapping}_composite_rank"}),on="topology_id")
display(orderings.sort_values("aqusa_ordinal_rank"))
'''),
        md("## Section I — Meeting-ready claims for the current configuration"),
        code(r'''
from IPython.display import Markdown, display as ipy_display
selected_sensitivity=sensitivity.query("mapping == @SELECTED_MAPPING").iloc[0]
claims_supported=[
 f"The selected existing LLM field has pass prevalence {selected_sensitivity.llm_pass_prevalence:.1%} under {SELECTED_MAPPING} compression.",
 f"AQUSA and dedicated ambiguity topology ranks have Spearman rho {amb_topology.topology_rank_spearman_rho.iloc[0]:.3f}.",
 "Topology ordering stability/instability can be described for the selected representation and compression."]
claims_exploratory=[
 f"The selected LLM–human alignment (kappa {selected_sensitivity.cohens_kappa:.3f}) is exploratory when the LLM field is construct-specific.",
 "Human majority consensus is an aggregate exploratory reference, not ground truth."]
claims_not_supported=["Human validation of ambiguity, testability, or estimate readiness.",
 "Accuracy claims using human consensus as ground truth.","Causal claims about topology mechanisms or moderator effects."]
text="## Claims supported\n"+"\n".join("- "+x for x in claims_supported)+"\n\n## Claims exploratory\n"+"\n".join("- "+x for x in claims_exploratory)+"\n\n## Claims not supported\n"+"\n".join("- "+x for x in claims_not_supported)
ipy_display(Markdown(text))

if EXPORT_EXPLORATORY_RESULTS:
 out=(VALIDATION_DIR/"notebooks"/EXPLORATORY_OUTPUT_DIR).resolve(); out.mkdir(parents=True,exist_ok=True)
 explorer.to_csv(out/"story_explorer.csv",index=False)
 print("Exported scratch results only to",out)
else:
 print("Scratch export disabled; preregistered outputs were not modified.")
'''),
    ]
    write("03_binary_compression_explorer.ipynb", cells)


if __name__ == "__main__":
    notebook_1()
    notebook_2()
    notebook_3()
