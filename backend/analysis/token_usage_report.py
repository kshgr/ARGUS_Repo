from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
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
        if p.is_file() and p.name.endswith(".json") and "pretty" not in p.parts
    )


def safe_int(x: Any) -> int:
    return int(x) if isinstance(x, int) else 0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", default="runs")
    ap.add_argument("--experiment-id", required=True)
    ap.add_argument("--out-dir", default=None)
    args = ap.parse_args()

    runs_dir = Path(args.runs_dir)
    experiment_id = args.experiment_id
    out_dir = Path(args.out_dir) if args.out_dir else (runs_dir / experiment_id / "reports")
    out_dir.mkdir(parents=True, exist_ok=True)

    run_files = find_run_files(runs_dir, experiment_id)

    per_run_rows: List[Json] = []
    per_agent_rows: List[Json] = []

    topo_totals = defaultdict(lambda: {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "latency_ms": 0, "runs": 0})
    topo_agent_totals = defaultdict(lambda: {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "latency_ms": 0, "calls": 0})

    for path in run_files:
        raw = load_json(path)
        run_id = raw.get("run_id", {})
        usage = raw.get("usage", {}) or {}
        convo = raw.get("conversation_log", []) or []

        topology_id = run_id.get("topology_id", "")
        scenario_id = run_id.get("scenario_id", "")
        replicate_id = run_id.get("replicate_id", "")

        run_prompt = safe_int(usage.get("prompt_tokens"))
        run_completion = safe_int(usage.get("completion_tokens"))
        run_total = safe_int(usage.get("total_tokens"))
        run_latency = safe_int(usage.get("latency_ms"))

        per_run_rows.append({
            "experiment_id": run_id.get("experiment_id", experiment_id),
            "scenario_id": scenario_id,
            "topology_id": topology_id,
            "replicate_id": replicate_id,
            "prompt_tokens": run_prompt,
            "completion_tokens": run_completion,
            "total_tokens": run_total,
            "latency_ms": run_latency,
            "run_file": str(path),
        })

        topo_totals[topology_id]["prompt_tokens"] += run_prompt
        topo_totals[topology_id]["completion_tokens"] += run_completion
        topo_totals[topology_id]["total_tokens"] += run_total
        topo_totals[topology_id]["latency_ms"] += run_latency
        topo_totals[topology_id]["runs"] += 1

        for step in convo:
            agent = step.get("agent") or step.get("role") or "unknown"
            u = step.get("usage") or {}
            pt = safe_int(u.get("prompt_tokens"))
            ct = safe_int(u.get("completion_tokens"))
            tt = safe_int(u.get("total_tokens"))
            lm = safe_int(step.get("latency_ms") or u.get("latency_ms"))

            per_agent_rows.append({
                "experiment_id": run_id.get("experiment_id", experiment_id),
                "scenario_id": scenario_id,
                "topology_id": topology_id,
                "replicate_id": replicate_id,
                "agent": agent,
                "label": step.get("label", ""),
                "provider": step.get("provider", ""),
                "model": step.get("model", ""),
                "prompt_tokens": pt,
                "completion_tokens": ct,
                "total_tokens": tt,
                "latency_ms": lm,
            })

            key = (topology_id, agent)
            topo_agent_totals[key]["prompt_tokens"] += pt
            topo_agent_totals[key]["completion_tokens"] += ct
            topo_agent_totals[key]["total_tokens"] += tt
            topo_agent_totals[key]["latency_ms"] += lm
            topo_agent_totals[key]["calls"] += 1

    # per_run.csv
    per_run_csv = out_dir / "token_usage_per_run.csv"
    with per_run_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(per_run_rows[0].keys()) if per_run_rows else [
            "experiment_id","scenario_id","topology_id","replicate_id","prompt_tokens","completion_tokens","total_tokens","latency_ms","run_file"
        ])
        writer.writeheader()
        writer.writerows(per_run_rows)

    # per_agent.csv
    per_agent_csv = out_dir / "token_usage_per_agent_call.csv"
    with per_agent_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(per_agent_rows[0].keys()) if per_agent_rows else [
            "experiment_id","scenario_id","topology_id","replicate_id","agent","label","provider","model","prompt_tokens","completion_tokens","total_tokens","latency_ms"
        ])
        writer.writeheader()
        writer.writerows(per_agent_rows)

    # topology summary
    topo_summary_rows = []
    for topology_id, agg in sorted(topo_totals.items()):
        runs = max(agg["runs"], 1)
        topo_summary_rows.append({
            "topology_id": topology_id,
            "runs": agg["runs"],
            "prompt_tokens_total": agg["prompt_tokens"],
            "completion_tokens_total": agg["completion_tokens"],
            "total_tokens_total": agg["total_tokens"],
            "latency_ms_total": agg["latency_ms"],
            "prompt_tokens_avg_per_run": round(agg["prompt_tokens"] / runs, 2),
            "completion_tokens_avg_per_run": round(agg["completion_tokens"] / runs, 2),
            "total_tokens_avg_per_run": round(agg["total_tokens"] / runs, 2),
            "latency_ms_avg_per_run": round(agg["latency_ms"] / runs, 2),
        })

    topo_summary_csv = out_dir / "token_usage_by_topology.csv"
    with topo_summary_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(topo_summary_rows[0].keys()) if topo_summary_rows else [
            "topology_id","runs","prompt_tokens_total","completion_tokens_total","total_tokens_total","latency_ms_total",
            "prompt_tokens_avg_per_run","completion_tokens_avg_per_run","total_tokens_avg_per_run","latency_ms_avg_per_run"
        ])
        writer.writeheader()
        writer.writerows(topo_summary_rows)

    # topology x agent summary
    topo_agent_rows = []
    for (topology_id, agent), agg in sorted(topo_agent_totals.items()):
        calls = max(agg["calls"], 1)
        topo_agent_rows.append({
            "topology_id": topology_id,
            "agent": agent,
            "calls": agg["calls"],
            "prompt_tokens_total": agg["prompt_tokens"],
            "completion_tokens_total": agg["completion_tokens"],
            "total_tokens_total": agg["total_tokens"],
            "latency_ms_total": agg["latency_ms"],
            "total_tokens_avg_per_call": round(agg["total_tokens"] / calls, 2),
            "latency_ms_avg_per_call": round(agg["latency_ms"] / calls, 2),
        })

    topo_agent_csv = out_dir / "token_usage_by_topology_and_agent.csv"
    with topo_agent_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(topo_agent_rows[0].keys()) if topo_agent_rows else [
            "topology_id","agent","calls","prompt_tokens_total","completion_tokens_total","total_tokens_total",
            "latency_ms_total","total_tokens_avg_per_call","latency_ms_avg_per_call"
        ])
        writer.writeheader()
        writer.writerows(topo_agent_rows)

    # Chart 1: total tokens by topology
    if topo_summary_rows:
        xs = [r["topology_id"] for r in topo_summary_rows]
        ys = [r["total_tokens_total"] for r in topo_summary_rows]

        plt.figure(figsize=(10, 5))
        plt.bar(xs, ys)
        plt.title(f"Total Tokens by Topology ({experiment_id})")
        plt.xlabel("Topology")
        plt.ylabel("Total Tokens")
        plt.tight_layout()
        plt.savefig(out_dir / "tokens_by_topology.png", dpi=200)
        plt.close()

    # Chart 2: stacked-ish per-agent totals by topology as grouped bars
    if topo_agent_rows:
        topologies = sorted({r["topology_id"] for r in topo_agent_rows})
        agents = sorted({r["agent"] for r in topo_agent_rows})

        width = 0.15
        x = list(range(len(topologies)))

        plt.figure(figsize=(12, 6))
        for idx, agent in enumerate(agents):
            vals = []
            for topo in topologies:
                match = next((r for r in topo_agent_rows if r["topology_id"] == topo and r["agent"] == agent), None)
                vals.append(match["total_tokens_total"] if match else 0)
            positions = [xi + idx * width for xi in x]
            plt.bar(positions, vals, width=width, label=agent)

        plt.xticks([xi + width * (len(agents) - 1) / 2 for xi in x], topologies)
        plt.title(f"Total Tokens by Topology and Agent ({experiment_id})")
        plt.xlabel("Topology")
        plt.ylabel("Total Tokens")
        plt.legend()
        plt.tight_layout()
        plt.savefig(out_dir / "tokens_by_topology_and_agent.png", dpi=200)
        plt.close()

    summary = {
        "experiment_id": experiment_id,
        "run_files": len(run_files),
        "reports_dir": str(out_dir),
        "files": [
            str(per_run_csv),
            str(per_agent_csv),
            str(topo_summary_csv),
            str(topo_agent_csv),
            str(out_dir / "tokens_by_topology.png"),
            str(out_dir / "tokens_by_topology_and_agent.png"),
        ],
    }
    with (out_dir / "token_usage_summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()