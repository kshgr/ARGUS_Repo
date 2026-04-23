# ARGUS (Thesis Repository)

ARGUS is the experimental framework used in a final-year thesis on configuration-driven evaluation of LLM interaction topologies for early-stage user story generation.

This repository is published as a research archive. It is intended to make the thesis work inspectable and reproducible, not to present a polished commercial starter package.

## What This Repository Contains

The repository includes code, run artifacts, analysis notebooks, and processed outputs used to produce thesis results.

Raw and intermediate artifacts are intentionally retained, including:

- raw run JSON and trace files
- completed anonymised human rating sheets
- notebook-driven statistical and agreement outputs
- report-oriented CSV and plot exports

This is done for transparency, auditability, and re-analysis.

## Repository Overview

```text
backend/                     core framework code (generation, topologies, judging, analysis helpers)
data/                        scenario inputs
runs/final_experiment_run/   archived raw output of the main thesis experiment
rater_pack/                  human evaluation templates, completed sheets, and sampling assets
report_output/               processed report CSVs and plots
statistical_outputs/         statistical tests and cost-quality outputs
cohens_kappa_outputs/        inter-rater agreement outputs
appendix_plots/              additional plot exports used for appendix/supplementary material

report_experiment_story_first.ipynb
statistical_analysis.ipynb
cohens_kappa.ipynb           primary analysis notebooks
```

For a folder-by-folder walkthrough, see `docs/repo_map.md`.

## Getting Started

### A) Inspect the archive

1. Clone the repository and open it in your editor.
2. Read `docs/repo_map.md` for orientation.
3. Inspect raw and processed artifacts directly under `runs/final_experiment_run/`, `report_output/`, `statistical_outputs/`, and `cohens_kappa_outputs/`.

### B) Re-run analysis on archived outputs

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install jupyter pandas numpy matplotlib seaborn scipy scikit-learn
```

Then run the notebooks from the repository root:

- `report_experiment_story_first.ipynb`
- `statistical_analysis.ipynb`
- `cohens_kappa.ipynb`

These notebook analyses can be executed against archived outputs without regenerating API-backed runs.

## What Is In Scope Of The Thesis

- evaluation of topology variants (`T0` to `T8`) over the thesis scenario set
- run-level and story-level quality analysis
- cost/efficiency and comparative summaries
- human agreement checks using anonymised evaluator sheets (`HE1` to `HE6`)

## Follow-Up Or Supplementary Material

- smoke run artifacts under `runs/smoke_all_topos/`
- helper/retry utilities (for example `retry_failed_runs.py`)
- additional exploratory or appendix-oriented exports

## Reproducibility And Appendix Links

- Reproducibility guide: `docs/reproducibility_guide.md`
- Repository map for examiners/readers: `docs/repo_map.md`
- Human rating package notes: `rater_pack/README.md`
- Final experiment archive notes: `runs/final_experiment_run/README.md`
- Report export notes: `report_output/README.md`
- Citation guidance: `docs/how_to_cite.md`
- Annotation guide used in rating process: `User Story Evaluation Guide.pdf`
- Appendix-focused plots: `appendix_plots/`

## Limitations And Notes For External Users

- This repository prioritizes transparency over packaging convenience.
- Some scripts and notebooks are analysis-oriented and assume familiarity with the thesis context.
- Re-running generation/judging may produce different outputs due to model/API variability.
- API-backed generation and judging require valid credentials and provider access.
- Archived outputs are provided so that core analysis can be inspected without repeating paid API runs.

## Licensing And Usage Restrictions

This repository is shared primarily for academic inspection and citation.

No permissive open-source license is provided in this snapshot. See `NOTICE.md` for usage and reuse restrictions.
