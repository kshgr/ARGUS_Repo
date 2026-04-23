from __future__ import annotations

import json
import re
import csv
from pathlib import Path
from typing import Any, Dict, List

# =========================================================
# CONFIG
# =========================================================
RUNS_DIR = Path("runs/final_experiment_run")   # change if needed
OUTPUT_CSV = Path("all_stories_extracted.csv")

# Pick the 5 human-facing metrics you want later
PRIMARY_METRICS = [
    "well_formed",
    "atomic",
    "conceptually_sound",
    "unambiguous",
    "estimable",
]

# =========================================================
# HELPERS
# =========================================================
def load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)

def flatten_list(value):
    if value is None:
        return ""
    if isinstance(value, list):
        return " || ".join(str(x).strip() for x in value if str(x).strip())
    return str(value).strip()

def persona_to_text(persona: Any) -> str:
    if not isinstance(persona, dict):
        return str(persona)

    parts = []
    if persona.get("name"):
        parts.append(f"Name: {persona['name']}")
    if persona.get("description"):
        parts.append(f"Description: {persona['description']}")
    if persona.get("goals"):
        parts.append(f"Goals: {flatten_list(persona['goals'])}")
    if persona.get("constraints"):
        parts.append(f"Constraints: {flatten_list(persona['constraints'])}")

    dc = persona.get("domain_context", {})
    if isinstance(dc, dict):
        role = dc.get("role")
        if role:
            parts.append(f"Role: {role}")
        pain_points = dc.get("pain_points")
        if pain_points:
            parts.append(f"Pain points: {flatten_list(pain_points)}")

    return " | ".join(parts)

def problem_to_fields(problem: Dict[str, Any]) -> Dict[str, str]:
    extra = problem.get("extra", {}) if isinstance(problem, dict) else {}
    return {
        "problem_title": problem.get("title", ""),
        "problem_statement": problem.get("problem_statement", ""),
        "problem_constraints": flatten_list(problem.get("constraints", [])),
        "stakeholder_notes": flatten_list(problem.get("stakeholder_notes", [])),
        "industry": extra.get("industry", ""),
        "difficulty": extra.get("difficulty", ""),
        "problem_type": flatten_list(extra.get("problem_type", [])),
        "system_context": extra.get("system_context", ""),
        "success_metrics": flatten_list(extra.get("success_metrics", [])),
        "ambiguity_triggers": flatten_list(extra.get("ambiguity_triggers", [])),
    }

def mean_ignore_missing(values: List[Any]) -> float | None:
    nums = []
    for v in values:
        try:
            if v is not None and str(v).strip() != "":
                nums.append(float(v))
        except Exception:
            pass
    if not nums:
        return None
    return sum(nums) / len(nums)

# =========================================================
# MAIN EXTRACTION
# =========================================================
rows = []

run_file_pattern = re.compile(r"^R\d+\.json$")

json_files = sorted(
    p for p in RUNS_DIR.glob("S*/T*/*.json")
    if run_file_pattern.match(p.name)
)

for json_file in json_files:
    data = load_json(json_file)
    
    if not isinstance(data, dict):
        print(f"Skipping non-dict JSON file: {json_file}")
        continue
    
    run_id = data.get("run_id", {})
    scenario = data.get("scenario", {})
    stories = data.get("stories", [])
    judgement = data.get("judgement", {})

    scenario_id = scenario.get("scenario_id", "")
    topology_id = run_id.get("topology_id", "")
    replicate_id = run_id.get("replicate_id", "")
    experiment_id = run_id.get("experiment_id", "")
    created_at_utc = run_id.get("created_at_utc", "")

    problem = scenario.get("problem", {})
    persona = scenario.get("persona", {})

    problem_fields = problem_to_fields(problem)
    persona_text = persona_to_text(persona)

    story_scores = judgement.get("story_scores", [])
    score_map = {}
    for s in story_scores:
        # judge story_id appears to be "1", "2", etc.
        score_map[str(s.get("story_id"))] = s

    for idx, story in enumerate(stories, start=1):
        judge = score_map.get(str(idx), {})

        dimensions = judge.get("dimensions", {}) or {}
        ac_scores = judge.get("acceptance_criteria", {}) or {}

        # Human-friendly + unique IDs
        display_story_id = f"{scenario_id}/US{idx}"
        story_uid = f"{scenario_id}/{topology_id}/{replicate_id}/US{idx}"

        row = {
            "story_uid": story_uid,
            "display_story_id": display_story_id,
            "scenario_id": scenario_id,
            "topology_id": topology_id,
            "replicate_id": replicate_id,
            "experiment_id": experiment_id,
            "created_at_utc": created_at_utc,

            "problem_title": problem_fields["problem_title"],
            "problem_statement": problem_fields["problem_statement"],
            "problem_constraints": problem_fields["problem_constraints"],
            "stakeholder_notes": problem_fields["stakeholder_notes"],
            "industry": problem_fields["industry"],
            "difficulty": problem_fields["difficulty"],
            "problem_type": problem_fields["problem_type"],
            "system_context": problem_fields["system_context"],
            "success_metrics": problem_fields["success_metrics"],
            "ambiguity_triggers": problem_fields["ambiguity_triggers"],

            "persona_name": persona.get("name", ""),
            "persona_id": persona.get("persona_id", ""),
            "persona_description": persona.get("description", ""),
            "persona_text": persona_text,

            "story_index": idx,
            "user_story": story.get("user_story", ""),
            "acceptance_criteria_text": flatten_list(story.get("acceptance_criteria", [])),
            "nfrs_text": flatten_list(story.get("nfrs", [])),
            "story_ambiguity_flags": flatten_list(story.get("ambiguity_flags", [])),

            "judge_overall": judge.get("overall"),
            "judge_ambiguity_score": judge.get("ambiguity_score"),
            "judge_ambiguity_types": flatten_list(judge.get("ambiguity_types", [])),
            "judge_rationale": judge.get("rationale", ""),
        }

        # story-level dimension scores
        for k, v in dimensions.items():
            row[f"metric_{k}"] = v

        # AC-level scores
        for k, v in ac_scores.items():
            row[f"ac_{k}"] = v

        # Optional manual-computed score from 5 chosen metrics
        row["manual_metric_mean_5"] = mean_ignore_missing(
            [dimensions.get(m) for m in PRIMARY_METRICS]
        )

        rows.append(row)

if not rows:
    raise RuntimeError(f"No run files found under {RUNS_DIR}")

# dynamic field order
preferred = [
    "story_uid",
    "display_story_id",
    "scenario_id",
    "topology_id",
    "replicate_id",
    "experiment_id",
    "created_at_utc",

    "problem_title",
    "problem_statement",
    "problem_constraints",
    "stakeholder_notes",
    "industry",
    "difficulty",
    "problem_type",
    "system_context",
    "success_metrics",
    "ambiguity_triggers",

    "persona_id",
    "persona_name",
    "persona_description",
    "persona_text",

    "story_index",
    "user_story",
    "acceptance_criteria_text",
    "nfrs_text",
    "story_ambiguity_flags",

    "judge_overall",
    "judge_ambiguity_score",
    "judge_ambiguity_types",
    "judge_rationale",
    "manual_metric_mean_5",
]

all_keys = set()
for r in rows:
    all_keys.update(r.keys())

other_keys = sorted(k for k in all_keys if k not in preferred)
fieldnames = preferred + other_keys

with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print(f"Wrote {len(rows)} rows to {OUTPUT_CSV}")