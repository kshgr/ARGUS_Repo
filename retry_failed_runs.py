import json
import shutil
import subprocess
import sys
from pathlib import Path

import yaml

EXP = "final_experiment_run"
BASE_CONFIG = Path("backend/configs.yaml")
SCENARIOS_FILE = Path("data/scenarios_30_enriched.jsonl")
FAILED_MANIFEST = Path(f"runs/{EXP}/failed_runs.jsonl")
RUNS_DIR = Path("runs")


def load_scenarios_map(path: Path):
    out = {}
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            out[obj["scenario_id"]] = obj
    return out


def delete_failed_artifact(exp: str, scenario_id: str, topology_id: str, replicate_id: str):
    run_dir = RUNS_DIR / exp / scenario_id / topology_id
    json_path = run_dir / f"{replicate_id}.json"
    trace_path = run_dir / f"{replicate_id}.trace.json"

    if json_path.exists():
        print(f"Deleting failed run file: {json_path}")
        json_path.unlink()

    if trace_path.exists():
        print(f"Deleting failed trace file: {trace_path}")
        trace_path.unlink()


def main():
    scenarios = load_scenarios_map(SCENARIOS_FILE)

    failed = []
    with FAILED_MANIFEST.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            failed.append(json.loads(line))

    tmp_dir = Path("data/_tmp_retry")
    tmp_dir.mkdir(parents=True, exist_ok=True)

    try:
        for r in failed:
            scenario_id = r["scenario_id"]
            topology_id = r["topology_id"]
            replicate_id = r["replicate_id"]

            if scenario_id not in scenarios:
                print(f"Skipping {scenario_id}/{topology_id}: scenario not found in source file")
                continue

            delete_failed_artifact(EXP, scenario_id, topology_id, replicate_id)

            scenario_path = tmp_dir / f"{scenario_id}_{topology_id}.jsonl"
            config_path = tmp_dir / f"{scenario_id}_{topology_id}.yaml"

            # Write one-scenario JSONL
            with scenario_path.open("w", encoding="utf-8") as f:
                f.write(json.dumps(scenarios[scenario_id], ensure_ascii=False) + "\n")

            # Load config and patch runner section
            with BASE_CONFIG.open("r", encoding="utf-8") as f:
                cfg = yaml.safe_load(f)

            cfg.setdefault("runner", {})
            cfg["runner"]["topologies"] = [topology_id]
            cfg["runner"]["replicates"] = 1
            cfg["runner"]["max_workers"] = 1

            with config_path.open("w", encoding="utf-8") as f:
                yaml.safe_dump(cfg, f, sort_keys=False, allow_unicode=True)

            print(f"\nRetrying {scenario_id} / {topology_id} ...\n")

            cmd = [
                sys.executable,
                "-m",
                "backend.cli.run",
                "--config",
                str(config_path),
                "--scenarios",
                str(scenario_path),
                "--experiment-id",
                EXP,
                "--pretty",
            ]

            result = subprocess.run(cmd)
            if result.returncode != 0:
                print(f"Retry failed again for {scenario_id} / {topology_id} (exit code {result.returncode})")

    finally:
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()