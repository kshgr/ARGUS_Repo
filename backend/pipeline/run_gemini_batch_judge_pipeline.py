from __future__ import annotations

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from backend.batch.pipeline_lib import run_full_judge_pipeline
from backend.io import judge_batch_inputs_path

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--experiment-id", required=True)
    ap.add_argument("--completion-window", default="24h")
    ap.add_argument("--display-name", default="argus-judge-batch")
    ap.add_argument("--poll-seconds", type=int, default=60)
    ap.add_argument("--max-hours", type=int, default=30)
    ap.add_argument("--default-judge-model", default="gemini-batch")
    args = ap.parse_args()

    runs_dir = Path(args.runs_dir)
    experiment_dir = runs_dir / args.experiment_id
    pipeline_dir = experiment_dir / "judge_pipeline"
    reports_dir = experiment_dir / "reports"

    generic_queue_jsonl = Path(judge_batch_inputs_path(str(runs_dir), args.experiment_id))
    batch_input_jsonl = pipeline_dir / "gemini_openai_batch.jsonl"
    metadata_out = pipeline_dir / "batch_submit_metadata.json"
    batch_output_jsonl = pipeline_dir / "batch_output.jsonl"

    summary = run_full_judge_pipeline(
        runs_dir=runs_dir,
        experiment_id=args.experiment_id,
        generic_queue_jsonl=generic_queue_jsonl,
        batch_input_jsonl=batch_input_jsonl,
        metadata_out=metadata_out,
        batch_output_jsonl=batch_output_jsonl,
        out_dir=reports_dir,
        completion_window=args.completion_window,
        display_name=args.display_name,
        poll_seconds=args.poll_seconds,
        max_hours=args.max_hours,
        default_judge_model=args.default_judge_model,
    )

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()