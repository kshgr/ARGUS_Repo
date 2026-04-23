# backend/experiments/judge/judge.py
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from backend.llm_client import UnifiedLLMClient
from backend.schemas import JudgeScore, Judgement, RunResult
from backend.judge.prompts import (
    DEFAULT_DIMENSIONS,
    build_judge_user_prompt,
    judge_system_prompt,
)

Json = Dict[str, Any]

def _json_safe(obj):
    if obj is None:
        return None
    # Already JSON-safe?
    try:
        json.dumps(obj)
        return obj
    except Exception:
        pass

    # Common SDK patterns
    for attr in ("to_dict", "model_dump", "dict"):
        if hasattr(obj, attr):
            try:
                v = getattr(obj, attr)()
                json.dumps(v)  # ensure serializable
                return v
            except Exception:
                pass

    # Last resort: string repr
    return str(obj)


def _clip_score(x: Any) -> float:
    try:
        v = float(x)
    except Exception:
        v = 1.0
    return max(1.0, min(5.0, v))


def _aggregate(scores: List[JudgeScore], dimensions: List[str]) -> Json:
    if not scores:
        return {"mean_overall": 0.0}
    out: Json = {}
    out["mean_overall"] = sum(s.overall for s in scores) / len(scores)
    for d in dimensions:
        out[f"mean_{d}"] = sum(s.dimensions.get(d, 0.0) for s in scores) / len(scores)
    return out


def judge_run_result(
    *,
    run: RunResult,
    llm: UnifiedLLMClient,
    config: Optional[Json] = None,
) -> RunResult:
    """
    Judges a run using llm role='judge'. Provider/model decided by UnifiedLLMClient config.

    config keys (optional):
      - dimensions: list[str]
      - temperature: float
      - max_output_tokens: int
    """
    config = config or {}
    dimensions = config.get("dimensions") or DEFAULT_DIMENSIONS

    problem = run.scenario.problem
    stories_payload: List[Json] = [
        {
            "user_story": s.user_story,
            "acceptance_criteria": s.acceptance_criteria,
            "nfrs": s.nfrs,
            "ambiguity_flags": s.ambiguity_flags,
        }
        for s in run.stories
    ]

    user_prompt = build_judge_user_prompt(
        problem_title=problem.title,
        problem_statement=problem.problem_statement,
        constraints=problem.constraints,
        stories_payload=stories_payload,
        dimensions=dimensions,
    )

    resp = llm.call_json(
        role="judge",
        system_prompt=judge_system_prompt(),
        user_prompt=user_prompt,
        temperature=config.get("temperature"),
        max_output_tokens=config.get("max_output_tokens"),
    )

    # Parse strict JSON
    try:
        parsed = resp.json if resp.json is not None else json.loads(resp.text)
    except json.JSONDecodeError as e:
        raise ValueError(f"Judge returned non-JSON: {e}\nRaw:\n{resp.text}") from e

    raw_scores = parsed.get("story_scores", [])
    if not isinstance(raw_scores, list):
        raise ValueError("Judge JSON missing 'story_scores' list.")
    if len(raw_scores) != len(run.stories):
        raise ValueError(f"Judge score count mismatch: got {len(raw_scores)} expected {len(run.stories)}")

    story_scores: List[JudgeScore] = []
    for idx, item in enumerate(raw_scores):
        if not isinstance(item, dict):
            raise ValueError(f"Judge score item at index {idx} is not an object.")
        dims = item.get("dimensions", {})
        if not isinstance(dims, dict):
            dims = {}
        norm_dims = {d: _clip_score(dims.get(d, 1.0)) for d in dimensions}
        overall = _clip_score(item.get("overall", 1.0))
        rationale = item.get("rationale")
        story_scores.append(JudgeScore(dimensions=norm_dims, overall=overall, rationale=rationale))

    judgement = Judgement(
        judge_model=str(llm.cfg["roles"]["judge"]["model"]),
        story_scores=story_scores,
        aggregate=_aggregate(story_scores, dimensions),
    )

    new_notes = dict(run.notes)
    new_notes["judge"] = {
        "provider": resp.provider,
        "model": resp.model,
        "raw_response": _json_safe(resp.raw),
        "dimensions": dimensions,
        "usage": {
            "prompt_tokens": resp.usage.prompt_tokens if resp.usage else None,
            "completion_tokens": resp.usage.completion_tokens if resp.usage else None,
            "total_tokens": resp.usage.total_tokens if resp.usage else None,
            "latency_ms": resp.latency_ms,
        },
        "config_snapshot": dict(config),
    }


    return run.__class__(
        run_id=run.run_id,
        scenario=run.scenario,
        stories=run.stories,
        conversation_log=run.conversation_log,
        generator_model=run.generator_model,
        usage=run.usage,
        judgement=judgement,
        notes=new_notes,
    )
