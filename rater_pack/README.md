# Rater Pack

This folder contains the human-evaluation materials used for agreement analysis and transparency in the thesis archive.

Evaluator identities are anonymised as `HE1`, `HE2`, etc.

## What Each File Is For

- `rater_template.csv`
  - Blank rating template used for manual scoring.

- `rater_HE1.csv` to `rater_HE6.csv`
  - Completed anonymised evaluator sheets.
  - Preserved as submitted artifacts for transparency and agreement analysis.

- `sample_master_internal.csv`
  - Internal master table for sampled stories and metadata used in evaluation preparation.
  - This file is analysis-oriented and denser than the rater-facing template.
  - The term “internal” here refers to analysis function and density of content, not to confidentiality; the file is retained publicly to preserve the exact sampling and evaluation context used in the thesis.

- `sample_allocation_summary.csv`
  - Summary of bucket-level sample allocation used when constructing the rating sample.

- `extract_all_stories.py`
  - Extracts story/judge fields from `runs/final_experiment_run/` artifacts.
  - Writes a consolidated extraction file (`all_stories_extracted.csv`) in repository root.

- `score_and_bucket.py`
  - Computes sampling score and score buckets from extracted story-level metrics.
  - Writes `all_stories_scored_bucketed.csv` and `bucket_summary.csv` in repository root.

- `make_rater_sample.py`
  - Draws the rater sample from the scored pool and writes template/master/allocation files.

## File Types And Their Roles

- Template files are for data collection (`rater_template.csv`).
- Completed rating sheets are preserved empirical artifacts (`rater_HE*.csv`).
- Allocation and master files are preparation/analysis artifacts (`sample_allocation_summary.csv`, `sample_master_internal.csv`).

Some files in this folder are intentionally analysis-oriented rather than reader-friendly because they preserve the exact sampling and scoring context used in the thesis workflow.

## Where This Folder Is Used

- `cohens_kappa.ipynb` reads files from this folder to compute inter-rater agreement outputs in `cohens_kappa_outputs/`.
- The rating rubric used during annotation is provided at repository root as `User Story Evaluation Guide.pdf`.
