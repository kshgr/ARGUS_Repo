"""CLI entrypoint.

Example:
  python -m backend.cli.run \
    --config backend/configs.yaml \
    --scenarios data/scenarios.jsonl \
    --runs-dir runs \
    --experiment-id greenfield_v1
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, Optional
from dotenv import load_dotenv

from backend.config_loader import load_experiment_config, validate_experiment_config
from backend.runner import run_experiment


Json = Dict[str, Any]
load_dotenv()  # loads .env from current working directory


def _parse_json_overrides(s: Optional[str]) -> Optional[Json]:
    if not s:
        return None
    try:
        obj = json.loads(s)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON passed to --overrides: {e}") from e
    if not isinstance(obj, dict):
        raise ValueError("--overrides must be a JSON object/dict at top-level.")
    return obj


def build_argparser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Run requirements topologies experiments (generate + judge).")
    p.add_argument("--config", required=True, help="Path to YAML experiment config (e.g., configs/experiment.yaml)")
    p.add_argument("--scenarios", required=True, help="Path to scenarios JSONL (e.g., data/scenarios.jsonl)")
    p.add_argument("--runs-dir", default="runs", help="Root directory to save run artifacts (default: runs)")
    p.add_argument("--experiment-id", required=True, help="Experiment id used in runs/<experiment_id>/...")
    p.add_argument("--skip-existing", action="store_true", help="Skip runs if artifact already exists")
    p.add_argument("--fail-fast", action="store_true", help="Stop at first failure")
    p.add_argument("--pretty", action="store_true", help="Also write pretty human-readable artifacts per run")
    p.add_argument(
        "--overrides",
        default=None,
        help="JSON string to deep-merge into config (advanced). Example: '{\"runner\":{\"replicates\":2}}'",
    )
    p.add_argument("--print-config", action="store_true", help="Print final merged config and exit")
    return p


def main() -> None:
    args = build_argparser().parse_args()

    overrides = _parse_json_overrides(args.overrides)
    cfg = load_experiment_config(args.config, overrides=overrides)
    validate_experiment_config(cfg)

    if args.print_config:
        print(json.dumps(cfg, indent=2))
        return

    summary = run_experiment(
        scenarios_path=args.scenarios,
        runs_dir=args.runs_dir,
        experiment_id=args.experiment_id,
        experiment_cfg=cfg,
        skip_existing=args.skip_existing,
        fail_fast=args.fail_fast,
        also_write_pretty=args.pretty,
    )

    # Print summary at end (useful for logs)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
