"""Extract the three existing LLM dimensions from immutable final-run artifacts."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

try:
    from .common import MAPPINGS, OUTPUT_DIR, RUN_DIR, binary_map, ensure_output_dir, json_cell
except ImportError:  # Direct script execution
    from common import MAPPINGS, OUTPUT_DIR, RUN_DIR, binary_map, ensure_output_dir, json_cell


def extract_run(path: Path) -> list[dict[str, object]]:
    with path.open(encoding="utf-8") as handle:
        run = json.load(handle)
    run_id = run["run_id"]
    scores = (run.get("judgement") or {}).get("story_scores", [])
    stories = run.get("stories", [])
    if len(stories) != 10 or len(scores) != len(stories):
        raise ValueError(f"Story/judgement count mismatch in {path}")
    rows = []
    for index, (story, score) in enumerate(zip(stories, scores), start=1):
        dims = score.get("dimensions", {})
        ac = score.get("acceptance_criteria", {})
        rows.append({
            "story_uid": f"{run_id['scenario_id']}/{run_id['topology_id']}/{run_id['replicate_id']}/US{index}",
            "scenario_id": run_id["scenario_id"],
            "topology_id": run_id["topology_id"],
            "replicate_id": run_id["replicate_id"],
            "user_story": story.get("user_story", ""),
            "acceptance_criteria_text": " || ".join(story.get("acceptance_criteria", [])),
            "nfrs_text": " || ".join(story.get("nfrs", [])),
            "ambiguity_ordinal": dims.get("unambiguous"),
            "unambiguity_ordinal": dims.get("unambiguous"),
            "testability_ordinal": ac.get("ac_testability"),
            "acceptance_criteria_testability_ordinal": ac.get("ac_testability"),
            "estimability_ordinal": dims.get("estimable"),
            "estimate_readiness_ordinal": dims.get("estimable"),
            "judge_ambiguity_score": score.get("ambiguity_score"),
            "dedicated_ambiguity_assessment_ordinal": score.get("ambiguity_score"),
            "ambiguity_types": json_cell(score.get("ambiguity_types", [])),
            "judge_rationale": score.get("rationale", ""),
        })
    return rows


def validate(frame: pd.DataFrame) -> None:
    metrics = [
        "ambiguity_ordinal", "unambiguity_ordinal", "testability_ordinal",
        "acceptance_criteria_testability_ordinal", "estimability_ordinal",
        "estimate_readiness_ordinal", "judge_ambiguity_score",
        "dedicated_ambiguity_assessment_ordinal",
    ]
    if len(frame) != 2700 or frame["story_uid"].nunique() != 2700:
        raise AssertionError("Expected 2700 rows and 2700 unique story_uid values")
    if frame["topology_id"].nunique() != 9:
        raise AssertionError("Expected 9 topologies")
    counts = frame.groupby("topology_id").size()
    if not (counts == 300).all():
        raise AssertionError(f"Expected 300 stories per topology, got {counts.to_dict()}")
    for metric in metrics:
        numeric = pd.to_numeric(frame[metric], errors="coerce")
        if numeric.isna().any() or not (numeric % 1 == 0).all() or not numeric.between(1, 5).all():
            raise AssertionError(f"{metric} must contain integer scores from 1 to 5")


def main() -> None:
    ensure_output_dir()
    paths = sorted(path for path in RUN_DIR.glob("S*/T*/R*.json") if not path.name.endswith(".trace.json"))
    if len(paths) != 270:
        raise AssertionError(f"Expected 270 final-run JSON files, found {len(paths)}")
    rows = [row for path in paths for row in extract_run(path)]
    frame = pd.DataFrame(rows).sort_values(
        ["scenario_id", "topology_id", "replicate_id", "story_uid"]
    ).reset_index(drop=True)
    validate(frame)
    frame["ambiguity_severity_ordinal"] = 6 - frame["unambiguity_ordinal"]
    for mapping_name in MAPPINGS:
        frame[f"unambiguous_{mapping_name}_pass"] = binary_map(
            frame["unambiguity_ordinal"], mapping_name
        ).astype(int)
        frame[f"ambiguity_{mapping_name}_pass"] = frame[f"unambiguous_{mapping_name}_pass"]
        frame[f"material_ambiguity_{mapping_name}"] = 1 - frame[f"unambiguous_{mapping_name}_pass"]
        frame[f"dedicated_ambiguity_{mapping_name}_pass"] = binary_map(
            frame["dedicated_ambiguity_assessment_ordinal"], mapping_name
        ).astype(int)
        frame[f"dedicated_material_ambiguity_{mapping_name}"] = 1 - frame[f"dedicated_ambiguity_{mapping_name}_pass"]
        frame[f"acceptance_criteria_testability_{mapping_name}_pass"] = binary_map(
            frame["acceptance_criteria_testability_ordinal"], mapping_name
        ).astype(int)
        frame[f"testability_{mapping_name}_pass"] = frame[f"acceptance_criteria_testability_{mapping_name}_pass"]
        frame[f"estimate_readiness_{mapping_name}_pass"] = binary_map(
            frame["estimate_readiness_ordinal"], mapping_name
        ).astype(int)
        frame[f"estimability_{mapping_name}_pass"] = frame[f"estimate_readiness_{mapping_name}_pass"]
        frame[f"pass_all_three_{mapping_name}"] = frame[
            [
                f"unambiguous_{mapping_name}_pass",
                f"acceptance_criteria_testability_{mapping_name}_pass",
                f"estimate_readiness_{mapping_name}_pass",
            ]
        ].all(axis=1).astype(int)
    frame.to_csv(OUTPUT_DIR / "three_metric_all_stories.csv", index=False)
    print(f"Extracted {len(frame)} unique stories across {frame.topology_id.nunique()} topologies")


if __name__ == "__main__":
    main()
