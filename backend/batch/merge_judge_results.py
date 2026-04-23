from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean
from typing import Any, Dict, List

Json = Dict[str, Any]


def load_json(path: Path) -> Json:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: Json) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```json"):
        text = text[len("```json"):].strip()
    elif text.startswith("```"):
        text = text[len("```"):].strip()
    if text.endswith("```"):
        text = text[:-3].strip()
    return text


def extract_text_from_batch_response(obj: Json) -> str:
    response = obj.get("response", {})
    body = response.get("body", {})
    choices = body.get("choices", [])
    if not choices:
        raise ValueError("No choices in batch response body")

    msg = choices[0].get("message", {})
    content = msg.get("content", "")

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        texts = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                texts.append(part.get("text", ""))
        return "\n".join(texts).strip()

    raise ValueError("Unsupported content format in batch output")


def parse_judgement_text(text: str, default_model: str) -> Json:
    cleaned = strip_code_fences(text)
    parsed = json.loads(cleaned)

    story_scores = parsed.get("story_scores")

    def _extract_dims(item: Json) -> Dict[str, Any]:
        aq = (
            item.get("aqusa_individual_scores")
            or item.get("aqsua_individual_scores")
            or {}
        )
        dims = {}
        for k, v in aq.items():
            dims[k] = v.get("score") if isinstance(v, dict) else v
        return dims

    def _extract_ac(item: Json) -> Dict[str, Any]:
        ac_eval = item.get("acceptance_criteria_evaluation", {}) or {}
        return {
            "ac_independence": (ac_eval.get("ac_independence") or {}).get("score"),
            "ac_testability": (ac_eval.get("ac_testability") or {}).get("score"),
            "ac_observability": (ac_eval.get("ac_observability") or {}).get("score"),
            "ac_completeness": (ac_eval.get("ac_completeness") or {}).get("score"),
            "ac_non_fragmentation": (ac_eval.get("ac_non_fragmentation") or {}).get("score"),
        }

    if story_scores is None and "individual_story_evaluations" in parsed:
        story_scores = []
        for item in parsed.get("individual_story_evaluations", []):
            dims = _extract_dims(item)
            ac_scores = _extract_ac(item)
            ambiguity_info = item.get("ambiguity_analysis", {}) or {}

            story_scores.append({
                "story_id": item.get("story_id"),
                "dimensions": dims,
                "acceptance_criteria": ac_scores,
                "ambiguity_score": ambiguity_info.get("ambiguity_score"),
                "ambiguity_types": ambiguity_info.get("ambiguity_types_detected", []),
                "rationale": ambiguity_info.get("ambiguity_explanation", ""),
                "overall": item.get("overall_story_score", 0),
            })

    if story_scores is None and "story_level_evaluation" in parsed:
        story_scores = []
        for item in parsed.get("story_level_evaluation", []):
            dims = _extract_dims(item)
            ac_scores = _extract_ac(item)
            ambiguity_info = item.get("ambiguity_analysis", {}) or {}

            story_scores.append({
                "story_id": item.get("story_id"),
                "dimensions": dims,
                "acceptance_criteria": ac_scores,
                "ambiguity_score": ambiguity_info.get("ambiguity_score"),
                "ambiguity_types": ambiguity_info.get("ambiguity_types_detected", []),
                "rationale": ambiguity_info.get("ambiguity_explanation", ""),
                "overall": item.get("overall_story_score", 0),
            })

    aggregate = parsed.get("aggregate")
    if aggregate is None and "set_level_evaluation" in parsed:
        set_eval = parsed.get("set_level_evaluation", {}) or {}
        aggregate = {
            "mean_overall": float(set_eval.get("set_overall_score", 0) or 0),
            "mean_conflict_free": float((set_eval.get("conflict_free") or {}).get("score", 0) or 0),
            "mean_unique": float((set_eval.get("unique") or {}).get("score", 0) or 0),
            "mean_uniform": float((set_eval.get("uniform") or {}).get("score", 0) or 0),
            "mean_independent": float((set_eval.get("independent") or {}).get("score", 0) or 0),
            "mean_complete": float((set_eval.get("complete") or {}).get("score", 0) or 0),
        }

    if aggregate is None:
        overall_vals = [float(x.get("overall", 0.0)) for x in (story_scores or [])]
        dim_sums: Dict[str, List[float]] = {}
        ac_sums: Dict[str, List[float]] = {}

        for s in story_scores or []:
            for k, v in (s.get("dimensions") or {}).items():
                if v is not None:
                    dim_sums.setdefault(k, []).append(float(v))
            for k, v in (s.get("acceptance_criteria") or {}).items():
                if v is not None:
                    ac_sums.setdefault(k, []).append(float(v))

        aggregate = {"mean_overall": mean(overall_vals) if overall_vals else 0.0}
        for k, vals in dim_sums.items():
            aggregate[f"mean_{k}"] = mean(vals) if vals else 0.0
        for k, vals in ac_sums.items():
            aggregate[f"mean_{k}"] = mean(vals) if vals else 0.0

    return {
        "judge_model": default_model,
        "story_scores": story_scores or [],
        "aggregate": aggregate,
        "raw_judge_payload": parsed,
    }

def run_path_from_custom_id(runs_dir: Path, custom_id: str) -> Path:
    experiment_id, scenario_id, topology_id, replicate_id = custom_id.split("::", 3)
    return runs_dir / experiment_id / scenario_id / topology_id / f"{replicate_id}.json"


def merge_batch_output_into_runs(
    *,
    runs_dir: Path,
    batch_output_jsonl: Path,
    default_judge_model: str = "gemini-batch",
) -> Json:
    merged = 0
    failed = 0
    errors: List[Json] = []

    with batch_output_jsonl.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)

            try:
                custom_id = obj["custom_id"]
                run_path = run_path_from_custom_id(runs_dir, custom_id)
                raw = load_json(run_path)

                text = extract_text_from_batch_response(obj)
                body = obj.get("response", {}).get("body", {})
                judge_model = body.get("model", default_judge_model)

                raw["judgement"] = parse_judgement_text(text, judge_model)
                save_json(run_path, raw)
                merged += 1

            except Exception as e:
                failed += 1
                errors.append({
                    "custom_id": obj.get("custom_id"),
                    "error": str(e),
                })

    return {
        "batch_output_jsonl": str(batch_output_jsonl),
        "merged": merged,
        "failed": failed,
        "errors_preview": errors[:20],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--batch-output-jsonl", required=True)
    ap.add_argument("--default-judge-model", default="gemini-batch")
    args = ap.parse_args()

    summary = merge_batch_output_into_runs(
        runs_dir=Path(args.runs_dir),
        batch_output_jsonl=Path(args.batch_output_jsonl),
        default_judge_model=args.default_judge_model,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()