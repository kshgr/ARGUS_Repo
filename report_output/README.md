# Report Output

This folder contains report-oriented processed outputs derived from raw experimental artifacts.

The files here are primarily exported from `report_experiment_story_first.ipynb` and are intended for reporting, interpretation, and thesis writing.

## Folder Structure

- `csv/`
  - Tabular summaries used for comparisons and reporting.

- `plots/`
  - Figure exports generated from processed tables.

## What The CSVs Represent

The CSV files include, for example:

- topology-level quality summaries
- baseline-vs-topology deltas
- scenario-level score breakdowns
- bucket distributions and consistency checks
- efficiency/cost-oriented summaries

These are processed analytical views, not raw run files.

## Thesis-Main Vs Supplementary Outputs

In this archive, files with names centered on `core5`, baseline deltas, and topology summaries are commonly used in thesis-main reporting.

Files focused on broader family groupings, legacy compatibility summaries, validation helpers, or alternate metric slices are primarily supplementary/appendix-oriented.

Because thesis chapter structure may vary by final write-up, treat this as guidance rather than a strict inclusion list.

## Relationship To Other Output Folders

- For raw run evidence, see `runs/final_experiment_run/`.
- For statistical test exports, see `statistical_outputs/`.
- For inter-rater agreement exports, see `cohens_kappa_outputs/`.
- For appendix-specific figure set, see `appendix_plots/`.

Some visualizations in `plots/` may appear directly in the thesis body, while others are kept for appendix or supplementary discussion.
