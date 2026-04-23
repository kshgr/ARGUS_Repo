# backend/experiments/io.py
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterable, Iterator, List, Optional, Union

from backend.schemas import Scenario, RunResult, RunId

Json = Dict[str, Any]

def save_run_trace(runs_dir: str, rid, trace, *, also_write_pretty: bool = True) -> str:
    out_dir = Path(runs_dir) / rid.experiment_id / rid.scenario_id / rid.topology_id
    out_dir.mkdir(parents=True, exist_ok=True)

    trace_path = out_dir / f"{rid.replicate_id}.trace.json"
    with trace_path.open("w", encoding="utf-8") as f:
        json.dump(trace, f, ensure_ascii=False, indent=2 if also_write_pretty else None, default=str)

    return str(trace_path)

def ensure_dir(path: Union[str, Path]) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def load_json(path: Union[str, Path]) -> Json:
    p = Path(path)
    with p.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json_atomic(path: Union[str, Path], data: Json, *, indent: int = 2) -> None:
    """
    Atomic JSON write to prevent corrupted/partial files if the process dies mid-write.
    """
    p = Path(path)
    ensure_dir(p.parent)

    # Write to a temp file in the same directory then replace.
    fd, tmp_path = tempfile.mkstemp(prefix=p.name + ".", suffix=".tmp", dir=str(p.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=indent, ensure_ascii=False)
        os.replace(tmp_path, p)  # atomic on most OS/filesystems
    finally:
        # In case something goes wrong before replace
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


def iter_jsonl(path: Union[str, Path]) -> Iterator[Json]:
    """
    Stream JSONL objects from disk (one JSON object per line).
    Ignores blank lines.
    """
    p = Path(path)
    with p.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSONL at {p}:{line_no} -> {e}") from e


def write_jsonl(path: Union[str, Path], rows: Iterable[Json]) -> None:
    """
    Writes JSONL (overwrites).
    """
    p = Path(path)
    ensure_dir(p.parent)
    with p.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_scenarios_jsonl(path: Union[str, Path]) -> List[Scenario]:
    """
    Expected schema per line:
    {
      "scenario_id": "...",
      "problem": { "title": "...", "problem_statement": "...", ... },
      "persona": { ...PersonaVariant fields... }
    }
    """
    scenarios: List[Scenario] = []
    for obj in iter_jsonl(path):
        scenarios.append(Scenario.from_dict(obj))
    return scenarios


def get_run_path(runs_dir: Union[str, Path], run_id: RunId) -> Path:
    """
    Default layout:
      runs/<experiment_id>/<scenario_id>/<topology_id>/<replicate_id>.json
    """
    base = Path(runs_dir)
    return (
        base
        / run_id.experiment_id
        / run_id.scenario_id
        / run_id.topology_id
        / f"{run_id.replicate_id}.json"
    )


def save_run_result(
    runs_dir: Union[str, Path],
    result: RunResult,
    *,
    also_write_pretty: bool = False,
) -> Path:
    """
    Saves the entire run artifact as one JSON file.
    Returns the saved path.
    """
    out_path = get_run_path(runs_dir, result.run_id)
    save_json_atomic(out_path, result.to_dict(), indent=2)

    if also_write_pretty:
        # Optional: a 'pretty' folder for human reading, similar to your old transcript.md habit.
        pretty_dir = out_path.parent / "pretty"
        ensure_dir(pretty_dir)
        (pretty_dir / "meta.txt").write_text(
            "\n".join(
                [
                    f"experiment_id: {result.run_id.experiment_id}",
                    f"scenario_id: {result.run_id.scenario_id}",
                    f"topology_id: {result.run_id.topology_id}",
                    f"replicate_id: {result.run_id.replicate_id}",
                    f"generator_model: {result.generator_model}",
                ]
            ),
            encoding="utf-8",
        )
        # Lightweight human-readable story dump
        story_lines: List[str] = []
        for i, s in enumerate(result.stories, start=1):
            story_lines.append(f"## Story {i}\n{s.user_story}\n")
            if s.acceptance_criteria:
                story_lines.append("Acceptance Criteria:\n" + "\n".join(f"- {x}" for x in s.acceptance_criteria) + "\n")
            if s.nfrs:
                story_lines.append("NFRs:\n" + "\n".join(f"- {x}" for x in s.nfrs) + "\n")
            if s.ambiguity_flags:
                story_lines.append("Ambiguity Flags:\n" + "\n".join(f"- {x}" for x in s.ambiguity_flags) + "\n")
            story_lines.append("\n")
        (pretty_dir / "stories.md").write_text("".join(story_lines), encoding="utf-8")

    return out_path


def load_run_result(runs_dir: Union[str, Path], run_id: RunId) -> RunResult:
    p = get_run_path(runs_dir, run_id)
    return RunResult.from_dict(load_json(p))


def run_exists(runs_dir: Union[str, Path], run_id: RunId) -> bool:
    return get_run_path(runs_dir, run_id).exists()


def list_run_files(runs_dir: Union[str, Path], experiment_id: str) -> List[Path]:
    """
    Returns all *.json run artifacts under runs/<experiment_id>/...
    """
    base = Path(runs_dir) / experiment_id
    if not base.exists():
        return []
    return sorted(base.rglob("*.json"))


def safe_slug(s: str) -> str:
    """
    For scenario ids / experiment ids if you want to sanitize names.
    """
    out = []
    for ch in s.strip():
        if ch.isalnum() or ch in ("-", "_"):
            out.append(ch)
        elif ch.isspace():
            out.append("_")
    return "".join(out) or "untitled"


def append_jsonl(path: Union[str, Path], record: Json) -> None:
    """
    Append one JSON object as a JSONL line.
    Fine for sequential experiment runs.
    """
    p = Path(path)
    ensure_dir(p.parent)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def experiment_dir(runs_dir: Union[str, Path], experiment_id: str) -> Path:
    return ensure_dir(Path(runs_dir) / experiment_id)


def judge_batch_inputs_path(runs_dir: Union[str, Path], experiment_id: str) -> Path:
    return experiment_dir(runs_dir, experiment_id) / "judge_batch_inputs.jsonl"