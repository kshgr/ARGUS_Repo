# Final Experiment Run Archive

This folder stores the raw archived output of the final thesis experiment.

It is intentionally kept in repository form so readers can inspect, audit, and re-analyse the exact run artifacts rather than relying only on processed summaries.

## What Is Stored Here

- Per-run generation artifacts and traces
- Judge input/output pipeline files
- Run-level report summaries generated from judged runs
- Experiment-level logs and queue files

## Naming And Folder Conventions

The archive uses a structured hierarchy:

- Scenario folders: `S##_scenario_slug/` (for example `S01_hospital_discharge_coordination/`)
- Topology folders inside each scenario: `T0/` to `T8/`
- Replicate files inside each topology folder:
  - `R01.json` (run artifact)
  - `R01.trace.json` (trace/conversation log)

At experiment root, you will also see files such as `experiment.log` and `judge_batch_inputs.jsonl`.

## Artifact Types

- Run artifacts (`R##.json`)
  - Structured run output, including run metadata, scenario payload, generated stories, usage data, and merged judgement data (after judging).

- Trace files (`R##.trace.json`)
  - Step-level trace/log of interactions used to preserve process transparency.

- Judge pipeline files (`judge_pipeline/`)
  - Batch conversion/submission/output files (for example `gemini_openai_batch.jsonl`, `batch_submit_metadata.json`, `batch_output.jsonl`).

- Judge reports (`reports/`)
  - Aggregated per-story/per-topology judge summaries and plots derived from run artifacts.

## Why This Folder Is Preserved In Full

This directory is the primary raw evidence base for the thesis experiment. Keeping it intact supports:

- independent inspection of run-level behavior
- alternative downstream analyses by other researchers
- future re-analysis without re-running expensive API-backed generation

## If You Only Need Final Tables And Figures

If you are not inspecting raw run artifacts, start with processed outputs instead:

- `report_output/` for report-oriented CSVs and plots
- `statistical_outputs/` for statistical exports
- `cohens_kappa_outputs/` for agreement outputs
- `appendix_plots/` for supplementary figures
