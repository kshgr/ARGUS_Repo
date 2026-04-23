from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, pstdev
from typing import Any, Dict, List

import matplotlib.pyplot as plt

Json = Dict[str, Any]


def load_json(path: Path) -> Json:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def find_run_files(runs_dir: Path, experiment_id: str) -> List[Path]:
    root = runs_dir / experiment_id
    return sorted(
        p for p in root.rglob("*.json")
        if p.is_file()
        and p.suffix == ".json"
        and "pretty" not in p.parts
        and not p.name.endswith(".trace.json")
    )


def generate_judge_report(
    *,
    runs_dir: Path,
    experiment_id: str,
    out_dir: Path,
) -> Json:
    out_dir.mkdir(parents=True, exist_ok=True)
    run_files = find_run_files(runs_dir, experiment_id)

    story_rows: List[Json] = []
    topo_story_scores = defaultdict(list)
    topo_dim_scores = defaultdict(lambda: defaultdict(list))

    for path in run_files:
        raw = load_json(path)
        rid = raw.get("run_id", {})
        judgement = raw.get("judgement")
        if not judgement:
            continue

        topology_id = rid.get("topology_id", "")
        scenario_id = rid.get("scenario_id", "")
        replicate_id = rid.get("replicate_id", "")

        for idx, score in enumerate(judgement.get("story_scores", []), start=1):
            overall = float(score.get("overall", 0.0))
            dims = score.get("dimensions", {}) or {}

            row = {
                "scenario_id": scenario_id,
                "topology_id": topology_id,
                "replicate_id": replicate_id,
                "story_index": idx,
                "overall": overall,
                "rationale": score.get("rationale", ""),
            }
            for k, v in dims.items():
                row[k] = v
                topo_dim_scores[topology_id][k].append(float(v))

            story_rows.append(row)
            topo_story_scores[topology_id].append(overall)

    story_csv = out_dir / "judge_scores_per_story.csv"
    if story_rows:
        fieldnames = sorted({k for r in story_rows for k in r.keys()})
        with story_csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(story_rows)

    topo_rows: List[Json] = []
    for topo, vals in sorted(topo_story_scores.items()):
        if not vals:
            topo_rows.append({
                "topology_id": topo,
                "num_story_scores": 0,
                "mean_overall": None,
                "median_overall": None,
                "std_overall": None,
                "status": "no_scores",
            })
            continue

        row = {
            "topology_id": topo,
            "num_story_scores": len(vals),
            "mean_overall": round(mean(vals), 4),
            "median_overall": round(median(vals), 4),
            "std_overall": round(pstdev(vals), 4) if len(vals) > 1 else 0.0,
            "status": "ok",
        }
        for dim, dvals in sorted(topo_dim_scores[topo].items()):
            row[f"mean_{dim}"] = round(mean(dvals), 4) if dvals else 0.0
        topo_rows.append(row)

    topo_csv = out_dir / "judge_scores_by_topology.csv"
    chart_path = out_dir / "judge_mean_overall_by_topology.png"

    if topo_rows:
        fieldnames = sorted({k for r in topo_rows for k in r.keys()})
        with topo_csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(topo_rows)

        valid_rows = [r for r in topo_rows if r.get("mean_overall") is not None]
        if valid_rows:
            xs = [r["topology_id"] for r in valid_rows]
            ys = [r["mean_overall"] for r in valid_rows]

            plt.figure(figsize=(10, 5))
            plt.bar(xs, ys)
            plt.title(f"Mean Judge Score by Topology ({experiment_id})")
            plt.xlabel("Topology")
            plt.ylabel("Mean Overall Judge Score")
            plt.tight_layout()
            plt.savefig(chart_path, dpi=200)
            plt.close()

    summary = {
        "experiment_id": experiment_id,
        "run_files_seen": len(run_files),
        "scored_story_rows": len(story_rows),
        "reports_dir": str(out_dir),
        "files": [str(story_csv), str(topo_csv), str(chart_path)],
    }

    with (out_dir / "judge_report_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--experiment-id", required=True)
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    runs_dir = Path(args.runs_dir)
    out_dir = Path(args.out_dir) if args.out_dir else (runs_dir / args.experiment_id / "reports")

    summary = generate_judge_report(
        runs_dir=runs_dir,
        experiment_id=args.experiment_id,
        out_dir=out_dir,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()