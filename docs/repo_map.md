# Repository Map

This map is written for external readers and examiners who want a fast orientation before detailed inspection.

## `backend/`

`backend/` contains the framework implementation: configuration loading, topology execution, LLM client wiring, run orchestration, judging pipeline integration, and lightweight analysis helper scripts. The main run entrypoint is `backend/cli/run.py`, and topology variants (`T0` to `T8`) are implemented under `backend/topologies/`.

## `data/`

`data/` stores scenario inputs used for generation experiments, including the enriched 30-scenario JSONL file used in the final thesis run and a smoke subset for quick checks.

## `runs/`

`runs/` stores experiment artifacts. `runs/final_experiment_run/` is the archived raw output for the main thesis run, while `runs/smoke_all_topos/` is a smaller smoke-style run. Each experiment folder contains per-scenario/per-topology run files, trace files, and judge pipeline/report artifacts.

## `report_output/`

`report_output/` contains report-oriented processed outputs, split into `csv/` summaries and `plots/` visualizations. These are derived outputs, not raw run files, and are primarily used for thesis reporting and appendix preparation.

## `statistical_outputs/`

`statistical_outputs/` stores exported statistical summaries and figures from `statistical_analysis.ipynb`, including significance-oriented tables and cost-quality visualizations.

## `cohens_kappa_outputs/`

`cohens_kappa_outputs/` contains inter-rater agreement exports (for example pairwise and human-vs-LLM QWK tables) generated from `cohens_kappa.ipynb` using data in `rater_pack/`.

## `rater_pack/`

`rater_pack/` includes rating templates, anonymised completed evaluator sheets (`HE1` to `HE6`), sampling metadata, and helper scripts used to prepare and score rating samples.

## `appendix_plots/`

`appendix_plots/` stores additional figure exports intended mainly for appendix or supplementary material alongside thesis-main figures.

## Root Notebooks And Scripts

Root notebooks (`report_experiment_story_first.ipynb`, `statistical_analysis.ipynb`, `cohens_kappa.ipynb`, and `analysis.ipynb`) drive most report/statistical exports. Root scripts such as `retry_failed_runs.py` and supporting files such as `requirements.txt` are kept to preserve reproducibility context.

## Thesis-Facing Metadata

Top-level documentation files (`README.md`, this map, the reproducibility guide, and citation/notice files) are intended to help readers navigate the repository as an academic artifact rather than as a packaged software product.
