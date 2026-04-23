from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict

from openai import OpenAI
from google import genai
from google.genai import types

Json = Dict[str, Any]


def submit_gemini_batch_request(
    *,
    batch_input_jsonl: Path,
    completion_window: str = "24h",
    display_name: str = "argus-judge-batch",
) -> Json:
    api_key = os.environ["GEMINI_API_KEY"]

    genai_client = genai.Client(api_key=api_key)
    oa_client = OpenAI(
        api_key=api_key,
        base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    )

    uploaded = genai_client.files.upload(
        file=str(batch_input_jsonl),
        config=types.UploadFileConfig(
            display_name=display_name,
            mime_type="jsonl",
        ),
    )

    batch = oa_client.batches.create(
        input_file_id=uploaded.name,
        endpoint="/v1/chat/completions",
        completion_window=completion_window,
    )

    return {
        "uploaded_file_name": uploaded.name,
        "batch_id": batch.id,
        "status": batch.status,
        "completion_window": completion_window,
        "display_name": display_name,
        "input_jsonl": str(batch_input_jsonl),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input-jsonl", required=True)
    ap.add_argument("--metadata-out", required=True)
    ap.add_argument("--completion-window", default="24h")
    ap.add_argument("--display-name", default="argus-judge-batch")
    args = ap.parse_args()

    meta = submit_gemini_batch_request(
        batch_input_jsonl=Path(args.input_jsonl),
        completion_window=args.completion_window,
        display_name=args.display_name,
    )

    out = Path(args.metadata_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()