from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List

from backend.batch.convert_to_gemini_openai_batch import convert_generic_queue_to_openai_batch
from backend.batch.submit_gemini_batch import submit_gemini_batch_request
from backend.batch.fetch_gemini_batch_results import (
    poll_batch_until_done,
    download_gemini_batch_output,
)
from backend.batch.merge_judge_results import merge_batch_output_into_runs
from backend.analysis.judge_report import generate_judge_report

Json = Dict[str, Any]


def save_json(path: Path, data: Json) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def run_full_judge_pipeline(
    *,
    runs_dir: Path,
    experiment_id: str,
    generic_queue_jsonl: Path,
    batch_input_jsonl: Path,
    metadata_out: Path,
    batch_output_jsonl: Path,
    out_dir: Path,
    completion_window: str = "24h",
    display_name: str = "argus-judge-batch",
    poll_seconds: int = 60,
    max_hours: int = 30,
    default_judge_model: str = "gemini-batch",
) -> Json:
    started = time.time()

    converted = convert_generic_queue_to_openai_batch(
        input_path=generic_queue_jsonl,
        output_path=batch_input_jsonl,
    )

    submit_meta = submit_gemini_batch_request(
        batch_input_jsonl=batch_input_jsonl,
        completion_window=completion_window,
        display_name=display_name,
    )
    save_json(metadata_out, submit_meta)

    poll_meta = poll_batch_until_done(
        batch_id=submit_meta["batch_id"],
        poll_seconds=poll_seconds,
        max_hours=max_hours,
    )

    if poll_meta["status"] != "completed":
        result = {
            "status": poll_meta["status"],
            "converted_records": converted,
            "submit_meta": submit_meta,
            "poll_meta": poll_meta,
            "elapsed_seconds": round(time.time() - started, 2),
        }
        save_json(out_dir / "pipeline_summary.json", result)
        return result

    output_file_id = poll_meta.get("output_file_id")
    if not output_file_id:
        raise RuntimeError("Batch completed but no output_file_id was returned.")

    download_gemini_batch_output(
        output_file_id=output_file_id,
        output_jsonl=batch_output_jsonl,
    )

    merge_summary = merge_batch_output_into_runs(
        runs_dir=runs_dir,
        batch_output_jsonl=batch_output_jsonl,
        default_judge_model=default_judge_model,
    )

    report_summary = generate_judge_report(
        runs_dir=runs_dir,
        experiment_id=experiment_id,
        out_dir=out_dir,
    )

    result = {
        "status": "completed",
        "converted_records": converted,
        "submit_meta": submit_meta,
        "poll_meta": poll_meta,
        "merge_summary": merge_summary,
        "report_summary": report_summary,
        "elapsed_seconds": round(time.time() - started, 2),
    }
    save_json(out_dir / "pipeline_summary.json", result)
    return result