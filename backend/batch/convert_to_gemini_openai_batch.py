from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict

Json = Dict[str, Any]


def convert_generic_queue_to_openai_batch(input_path: Path, output_path: Path) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0

    with input_path.open("r", encoding="utf-8") as fin, output_path.open("w", encoding="utf-8") as fout:
        for line in fin:
            line = line.strip()
            if not line:
                continue

            rec = json.loads(line)

            body = {
                "model": rec["model"],
                "temperature": rec.get("temperature", 0.0),
                "messages": [
                    {"role": "system", "content": rec["system_prompt"]},
                    {"role": "user", "content": rec["user_prompt"]},
                ],
            }

            out = {
                "custom_id": rec["custom_id"],
                "method": "POST",
                "url": "/v1/chat/completions",
                "body": body,
            }
            fout.write(json.dumps(out, ensure_ascii=False) + "\n")
            count += 1

    return count


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    count = convert_generic_queue_to_openai_batch(
        input_path=Path(args.input),
        output_path=Path(args.output),
    )

    print(json.dumps({
        "input": args.input,
        "output": args.output,
        "records": count,
    }, indent=2))


if __name__ == "__main__":
    main()