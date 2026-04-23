from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path
from typing import Any, Dict

from openai import OpenAI
from google import genai

Json = Dict[str, Any]


def poll_batch_until_done(
    *,
    batch_id: str,
    poll_seconds: int = 60,
    max_hours: int = 30,
) -> Json:
    api_key = os.environ["GEMINI_API_KEY"]
    oa_client = OpenAI(
        api_key=api_key,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )

    deadline = time.time() + max_hours * 3600

    while True:
        batch = oa_client.batches.retrieve(batch_id)
        status = batch.status

        print(json.dumps({"batch_id": batch.id, "status": status}, indent=2))

        if status in {"completed", "failed", "expired", "cancelled"}:
            return {
                "batch_id": batch.id,
                "status": status,
                "output_file_id": getattr(batch, "output_file_id", None),
                "error_file_id": getattr(batch, "error_file_id", None),
            }

        if time.time() >= deadline:
            raise TimeoutError(f"Timed out waiting for batch {batch_id}")

        time.sleep(poll_seconds)


def download_gemini_batch_output(*, output_file_id: str, output_jsonl: Path) -> None:
    api_key = os.environ["GEMINI_API_KEY"]
    genai_client = genai.Client(api_key=api_key)

    content = genai_client.files.download(file=output_file_id).decode("utf-8")
    output_jsonl.parent.mkdir(parents=True, exist_ok=True)
    output_jsonl.write_text(content, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-id", required=True)
    ap.add_argument("--output-jsonl", required=True)
    ap.add_argument("--poll-seconds", type=int, default=60)
    ap.add_argument("--max-hours", type=int, default=30)
    args = ap.parse_args()

    poll_meta = poll_batch_until_done(
        batch_id=args.batch_id,
        poll_seconds=args.poll_seconds,
        max_hours=args.max_hours,
    )

    if poll_meta["status"] != "completed":
        print(json.dumps(poll_meta, indent=2))
        return

    output_file_id = poll_meta.get("output_file_id")
    if not output_file_id:
        raise RuntimeError("Batch completed but no output_file_id present.")

    download_gemini_batch_output(
        output_file_id=output_file_id,
        output_jsonl=Path(args.output_jsonl),
    )

    print(json.dumps({
        **poll_meta,
        "output_jsonl": args.output_jsonl,
    }, indent=2))


if __name__ == "__main__":
    main()