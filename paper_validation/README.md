# Paper validation reanalysis

This directory contains a reproducible, isolated reanalysis of existing human and LLM ratings. It does not create human annotations or modify source evaluator sheets, archived experiment artifacts, prior notebooks, or output directories outside `paper_validation`.

The primary pass threshold (`>=4`) was declared before analysis. `=5` and `>=3` are sensitivity checks. Human consensus is exploratory and not ground truth. Construct-level LLM metrics are not described as human validated.

## Canonical run

From the repository root:

```powershell
python -m pip install -r paper_validation/requirements.txt
python paper_validation/analyze_existing_human_agreement.py
python paper_validation/extract_three_metric_scores.py
python paper_validation/compare_ambiguity_measures.py
python paper_validation/analyze_three_metric_topologies.py
python paper_validation/optional_direct_binary_judge.py
python -m unittest discover -s paper_validation/tests -v
```

The optional direct-binary command performs no model calls unless `--run` is supplied and Gemini credentials exist.

## Score semantics

- `judge_overall` is the holistic LLM judge score and the semantically matched primary comparator for human `overall_score`.
- `score_bucket` is a rounded sampling composite. It is retained only as a legacy exploratory reproducibility comparator and is never labelled an LLM overall score.
- AQUSA `dimensions.unambiguous` is higher-is-better: 5 means no ambiguity. Its canonical name is `unambiguity_ordinal`; `ambiguity_severity_ordinal = 6 - unambiguity_ordinal`.
- The dedicated `ambiguity_score` is a second, distinct higher-is-less-ambiguous assessment. AQUSA unambiguity remains the declared ambiguity input to the three-metric composite; both are reported.
- Presentation labels are **Absence of material ambiguity**, **Acceptance-criteria testability**, and **Estimate readiness**.
- Estimate readiness assesses whether the written requirement appears sufficiently bounded and understood for a delivery team to attempt meaningful relative estimation. It does not measure actual effort or estimation accuracy.
- The **Equal-weight three-metric quality composite** contains only those three components. `binary_composite_pass_rate` averages the three binary indicators; `pass_all_three_rate` requires all three to pass for the same story.

See `analysis_plan.md` and `operational_definitions.md` for confirmatory, sensitivity, legacy, and exploratory status.

## Exploratory notebooks

The executed notebooks are presentation layers over the canonical scripts and outputs:

- `notebooks/01_binary_human_agreement.ipynb`
- `notebooks/02_three_metric_topology_analysis.ipynb`
- `notebooks/03_binary_compression_explorer.ipynb`

Launch Jupyter from either the repository root or notebook directory:

```powershell
python -m jupyterlab paper_validation/notebooks

Set-Location paper_validation/notebooks
python -m jupyterlab
```

Rebuild and execute all three from the repository root:

```powershell
python paper_validation/notebooks/build_notebooks.py
python paper_validation/notebooks/execute_notebooks.py
```

Notebook 3 has one configuration cell near the top. Edit `SELECTED_MAPPING`, selected LLM/human/metric/ambiguity sources, topology and story filters, or `CUSTOM_PASS_SCORES`, then run all cells. Custom mappings are notebook-local and do not alter preregistered outputs. Scratch export remains disabled unless `EXPORT_EXPLORATORY_RESULTS = True`; when enabled, it writes only below `output/exploratory_not_preregistered`.

## Corrected results

Verified on 2026-07-14:

- All six humans provide one usable overall rating for each sampled story. Their construct-level fields remain empty.
- Under primary `>=4`, holistic `judge_overall` has mean LLM–human kappa 0.0023, LLM–consensus kappa -0.0040, raw consensus agreement 0.2366 (22/93), and LLM pass prevalence 0.2151. Exploratory consensus pass prevalence is 0.9570.
- The legacy sampling composite gives the earlier, very different result: mean LLM–human kappa 0.0919, LLM–consensus kappa 0.4166, raw consensus agreement 0.9462 (88/93), and pass prevalence 0.9462. This change follows from correcting the LLM representation and its prevalence, not threshold selection.
- The 2,700-story design assertions pass. Global higher-is-better means are 2.8970 AQUSA unambiguity, 3.1793 acceptance-criteria testability, and 2.8263 estimate readiness. Primary pass rates are 0.3059, 0.4200, and 0.2778; all-three primary pass rate is 0.2615.
- AQUSA unambiguity and the dedicated ambiguity assessment match exactly on 2,692/2,700 stories (99.70%). Quadratic-weighted kappa is 0.9982, Spearman correlation is 0.9988, eight ordinal scores differ, and two stories cross the primary 3/4 boundary. Their topology ordinal ranks are identical (Spearman rho 1.0).
- The primary Equal-weight three-metric quality composite ordering remains T5, T6, T4, T2, T0, T1, T8, T3, T7. Its ordinal and primary binary rankings remain identical; ordinal correlations with strict and lenient rankings remain 0.7667 and 0.9833.
- Comparisons of construct-specific LLM scores with human overall scores are explicitly labelled **Exploratory cross-construct comparison**. They reveal alignment patterns only and do not validate the constructs.
- The optional direct Gemini study remains unrun because credentials are unavailable; no optional results were fabricated.
