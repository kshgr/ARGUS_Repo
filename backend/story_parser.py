# backend/experiments/story_parser.py
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple, Union

from .schemas import Story

Json = Dict[str, Any]


@dataclass
class ParseResult:
    stories: List[Story]
    warnings: List[str]
    raw_extracted_json: Optional[str] = None


_JSON_BLOCK_RE = re.compile(
    r"(\{(?:.|\n)*\}|\[(?:.|\n)*\])", re.MULTILINE
)

_BULLET_RE = re.compile(r"^\s*[-*•]\s+", re.MULTILINE)


def _try_json_loads(s: str) -> Tuple[Optional[Any], Optional[str]]:
    """
    Attempt to parse JSON. Returns (obj, error_message).
    """
    try:
        return json.loads(s), None
    except json.JSONDecodeError as e:
        return None, str(e)


def _extract_first_json_block(text: str) -> Optional[str]:
    """
    Best-effort extraction of the first JSON-like block from a blob of text.
    Useful when the model wraps JSON in markdown fences or commentary.
    """
    # Prefer fenced ```json ... ```
    fence = re.search(r"```(?:json)?\s*(\{(?:.|\n)*?\}|\[(?:.|\n)*?\])\s*```", text, re.IGNORECASE)
    if fence:
        return fence.group(1).strip()

    m = _JSON_BLOCK_RE.search(text)
    if not m:
        return None
    return m.group(1).strip()


def _normalize_list_field(v: Any) -> List[str]:
    """
    Normalize a field that may be:
    - list[str]
    - a single str with newlines / bullets
    - None
    """
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    if isinstance(v, str):
        s = v.strip()
        if not s:
            return []
        # split on newlines; remove bullets if present
        lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
        cleaned: List[str] = []
        for ln in lines:
            ln = _BULLET_RE.sub("", ln).strip()
            if ln:
                cleaned.append(ln)
        return cleaned
    # fallback
    return [str(v).strip()] if str(v).strip() else []


def _coerce_story_dict(d: Any) -> Tuple[Optional[Story], List[str]]:
    """
    Convert a dict-like object into a Story, allowing flexible key names.
    Returns (Story|None, warnings).
    """
    warnings: List[str] = []

    if not isinstance(d, dict):
        return None, [f"Story item was not an object/dict: {type(d)}"]

    # Accept common variants
    user_story = (
        d.get("user_story")
        or d.get("story")
        or d.get("userStory")
        or d.get("userstory")
        or ""
    )
    user_story = str(user_story).strip()

    if not user_story:
        warnings.append("Story missing user_story/story field; skipping.")
        return None, warnings

    ac = (
        d.get("acceptance_criteria")
        or d.get("acceptanceCriteria")
        or d.get("criteria")
        or d.get("given_when_then")
        or d.get("gwt")
    )
    nfrs = d.get("nfrs") or d.get("non_functional_requirements") or d.get("nonFunctionalRequirements")
    amb = d.get("ambiguity_flags") or d.get("ambiguityFlags") or d.get("flags") or d.get("ambiguities")

    story = Story(
        user_story=user_story,
        acceptance_criteria=_normalize_list_field(ac),
        nfrs=_normalize_list_field(nfrs),
        ambiguity_flags=_normalize_list_field(amb),
    )
    return story, warnings


def parse_stories(
    raw: Union[str, Json, List[Any]],
    *,
    expected_n: int = 10,
    strict_count: bool = True,
) -> ParseResult:
    """
    Parse raw generator output into exactly `expected_n` Story objects.

    Supported inputs:
    - str: JSON string OR markdown-wrapped JSON OR messy text with embedded JSON
    - dict: {"stories": [...]} OR {"user_stories": [...]} OR direct list-like containers
    - list: list of dicts (each a story)

    If strict_count=True:
      - If fewer than expected_n are parsed: raises ValueError
      - If more: truncates to expected_n and records a warning
    """
    warnings: List[str] = []
    extracted_json: Optional[str] = None
    obj: Any = raw

    # Step 1: If raw is a string, try JSON parsing, else extract JSON block then parse.
    if isinstance(raw, str):
        s = raw.strip()
        parsed, err = _try_json_loads(s)
        if parsed is None:
            extracted_json = _extract_first_json_block(s)
            if extracted_json is None:
                raise ValueError(
                    "Could not find JSON in model output. "
                    "Ensure generator uses response_format={'type':'json_object'}."
                )
            parsed2, err2 = _try_json_loads(extracted_json)
            if parsed2 is None:
                raise ValueError(f"Extracted JSON block was invalid JSON: {err2}\nBlock:\n{extracted_json}")
            obj = parsed2
        else:
            obj = parsed

    # Step 2: Normalize container to a list of story items.
    items: Any
    if isinstance(obj, dict):
        # accept multiple key names
        items = (
            obj.get("stories")
            or obj.get("user_stories")
            or obj.get("userStories")
            or obj.get("results")
            or obj.get("output")
        )
        if items is None and all(k in obj for k in ("user_story", "acceptance_criteria", "nfrs", "ambiguity_flags")):
            # single story object
            items = [obj]
        if items is None:
            # last resort: if dict looks like {"0": {...}, "1": {...}} etc
            if all(isinstance(v, dict) for v in obj.values()):
                items = list(obj.values())
                warnings.append("Stories were provided as a dict-of-dicts; coerced to list.")
            else:
                raise ValueError(f"JSON object did not contain a 'stories' list. Keys: {list(obj.keys())}")
    elif isinstance(obj, list):
        items = obj
    else:
        raise ValueError(f"Unsupported parsed object type: {type(obj)}")

    if not isinstance(items, list):
        raise ValueError(f"'stories' container was not a list: {type(items)}")

    # Step 3: Convert each item to Story
    stories: List[Story] = []
    for it in items:
        st, warns = _coerce_story_dict(it)
        warnings.extend(warns)
        if st is not None:
            stories.append(st)

    # Step 4: Enforce expected count
    if strict_count:
        if len(stories) < expected_n:
            raise ValueError(f"Parsed only {len(stories)} stories; expected {expected_n}.")
        if len(stories) > expected_n:
            warnings.append(f"Parsed {len(stories)} stories; truncating to {expected_n}.")
            stories = stories[:expected_n]
    else:
        # non-strict: just cap upper bound
        if len(stories) > expected_n:
            warnings.append(f"Parsed {len(stories)} stories; truncating to {expected_n}.")
            stories = stories[:expected_n]

    return ParseResult(stories=stories, warnings=warnings, raw_extracted_json=extracted_json)


def require_exact_story_count(stories: List[Story], expected_n: int = 10) -> None:
    """
    Helper to assert count explicitly where you want.
    """
    if len(stories) != expected_n:
        raise ValueError(f"Expected exactly {expected_n} stories, got {len(stories)}.")
