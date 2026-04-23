# Reproducibility Guide

## Purpose

This guide explains how the ARGUS experiment artifacts are organized and how to reproduce thesis-level analysis outputs from archived data.

The repository is designed as a research archive. It keeps both raw and processed artifacts so readers can inspect and re-analyse results without re-running every API-backed step.

## Experiment Organization

The final thesis run is organized as:

- Scenarios: primarily from `data/scenarios_30_enriched.jsonl`
- Topologies: `T0` through `T8` (implemented under `backend/topologies/`)
- Replicates: file-level replicate IDs such as `R01`
- Archive root: `runs/final_experiment_run/`

Within `runs/final_experiment_run/`, each run is grouped as:

- `S##_scenario_slug/T#/R##.json` (run artifact)
- `S##_scenario_slug/T#/R##.trace.json` (step/trace log)

## Practical Data Flow

The workflow in this repository is:

1. Scenario input
   - Source scenarios are read from `data/` JSONL files.

2. Generation runs
   - Entry point: `python -m backend.cli.run ...`
   - Core runner: `backend/runner.py`
   - Outputs: run artifacts and trace files under `runs/<experiment_id>/...`
   - A judging queue is also written to `runs/<experiment_id>/judge_batch_inputs.jsonl`.

3. Batch judging pipeline
   - Entry point: `python -m backend.pipeline.run_gemini_batch_judge_pipeline ...`
   - Pipeline logic: `backend/batch/pipeline_lib.py`
   - Intermediate files: `runs/<experiment_id>/judge_pipeline/`
   - Merged judged runs: judgement payloads are written back into each run JSON
   - Summary reports: `runs/<experiment_id>/reports/`

4. Report-oriented processed outputs
   - Primary notebook: `report_experiment_story_first.ipynb`
   - Export target: `report_output/csv/` and `report_output/plots/`

5. Statistical summaries and tests
   - Notebook: `statistical_analysis.ipynb`
   - Export target: `statistical_outputs/`

6. Inter-rater agreement (QWK)
   - Notebook: `cohens_kappa.ipynb`
   - Inputs: `rater_pack/sample_master_internal.csv` and `rater_pack/rater_HE*.csv`
   - Export target: `cohens_kappa_outputs/`

7. Appendix/supplementary figures
   - Stored under `appendix_plots/`

## Where To Find What

- Raw final run archive: `runs/final_experiment_run/`
- Run-level judge reports: `runs/final_experiment_run/reports/`
- Judge batch intermediates: `runs/final_experiment_run/judge_pipeline/`
- Report CSVs and plots: `report_output/`
- Statistical outputs: `statistical_outputs/`
- Inter-rater agreement outputs: `cohens_kappa_outputs/`
- Human rating package and completed sheets: `rater_pack/`
- Appendix plot set: `appendix_plots/`

## Minimum Path To Reproduce Thesis Outputs

This path avoids regenerating API-backed runs and focuses on analysis from archived artifacts.

1. Create an environment and install dependencies.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install jupyter pandas numpy matplotlib seaborn scipy scikit-learn
```

1. Run the analysis notebooks from repository root:

- `report_experiment_story_first.ipynb` (recreates `report_output/`)
- `statistical_analysis.ipynb` (recreates `statistical_outputs/`)
- `cohens_kappa.ipynb` (recreates `cohens_kappa_outputs/`)

1. Compare regenerated outputs against archived files.

## Full Re-Analysis Path (Including New Generation/Judging)

1. Configure API credentials in your environment (for provider-backed generation and judging).
2. Run generation:

```powershell
python -m backend.cli.run --config backend/configs.yaml --scenarios data/scenarios_30_enriched.jsonl --runs-dir runs --experiment-id <new_experiment_id> --pretty
```

1. Run batch judging:

```powershell
python -m backend.pipeline.run_gemini_batch_judge_pipeline --runs-dir runs --experiment-id <new_experiment_id>
```

1. Re-run notebook analyses against the new experiment outputs.

2. If rerunning the human-rating preparation workflow, use:

- `rater_pack/extract_all_stories.py`
- `rater_pack/score_and_bucket.py`
- `rater_pack/make_rater_sample.py`

## Credentials Note

API-backed generation and judging steps require valid credentials and model access.

Analysis of archived outputs in this repository does not require re-running those API-backed steps.
