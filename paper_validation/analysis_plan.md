# Analysis plan

This is a reanalysis of existing ratings and artifacts. It does not collect, infer, repair, or replace human annotations.

## Predeclared thresholds

The primary binary definition is a score of at least 4. Strict (`=5`) and lenient (`>=3`) definitions are sensitivity checks. Thresholds are fixed before inspecting agreement results and are not selected by maximising kappa.

## A. Human-data audit

Read the six evaluator CSVs as stored, report raw row counts, valid unique sample IDs, missing and duplicate IDs, score distributions, and non-null counts for every rating field. Padded blank rows and exact duplicate ratings are reported. Agreement uses one existing rating per sampled story; exact duplicates may be collapsed, but conflicting duplicates cause failure. No missing value is imputed.

## B. Overall-score agreement

The primary semantically matched comparison is human `overall_score` versus holistic LLM `judge_overall`. Separately preserve the earlier notebook's `score_bucket` logic as a legacy exploratory sampling-composite comparison. Every output names `llm_source`; `score_bucket` is never called an LLM overall score. Preserve pairwise quadratic-weighted ordinal kappa. For each fixed binary mapping and both LLM sources, calculate human-human and LLM-human unweighted Cohen kappa, raw and marginal expected agreement, LLM-human confusion matrices, evaluator prevalence, and six-human Fleiss kappa.

Construct an exploratory six-human consensus by binary majority. Resolve a 3–3 tie by taking the median of the six original scores and applying the same fixed threshold. Treat consensus only as an exploratory reference, never ground truth. Compare the LLM against it using Cohen kappa, raw agreement, balanced accuracy, precision, recall, F1, and a confusion matrix.

## C. Existing three-metric LLM analysis

Extract all 2,700 stories directly from the immutable final-run JSON artifacts. Use the higher-is-better `dimensions.unambiguous`, `acceptance_criteria.ac_testability`, and `dimensions.estimable`; retain compatibility aliases, the dedicated `ambiguity_score`, ambiguity types, and rationale. Canonical presentation labels are **Absence of material ambiguity**, **Acceptance-criteria testability**, and **Estimate readiness**. Assert the expected design (9 topologies × 300 stories), uniqueness, and integer score ranges.

The declared composite ambiguity input is the AQUSA unambiguity criterion. Compare it reproducibly with the distinct dedicated ambiguity assessment using ordinal agreement, correlations, binary agreement, boundary crossings, and topology ranks; do not select between them based on preferred results.

Summarise ordinal and all three fixed binary definitions by topology. Rank topologies using the **Equal-weight three-metric quality composite** and the mean of its binary pass indicators, while retaining `pass_all_three_rate` separately. Use Spearman correlation to measure sensitivity among the ordinal and three binary composite rankings. These dimensions are existing LLM judgements and are not human validated by the overall human score.

## Analysis status

- **Primary/confirmatory within this reanalysis:** `>=4`; human overall versus `judge_overall`; AQUSA unambiguity as the composite ambiguity input.
- **Sensitivity:** strict `=5`, lenient `>=3`, and topology ranking under those fixed mappings.
- **Legacy exploratory reproducibility:** human overall versus `score_bucket`.
- **Exploratory:** human consensus; construct-specific LLM scores versus human overall ratings; custom Notebook 3 mappings; dedicated ambiguity assessment as a parallel construct representation.

## D. Optional direct binary judge

Only when explicitly invoked with available credentials, pass the existing 93 stories to the same configured Gemini judge. Inputs omit prior ratings, topology, and score bucket. Compare direct decisions against the predeclared primary compression, including disagreement rates conditional on each original score. The optional run is not required for Parts A–C.
