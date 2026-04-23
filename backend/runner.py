from __future__ import annotations

import traceback
from typing import Any, Dict, List, Sequence
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path

from backend.config_loader import build_agents, build_judge_agent
from backend.io import (
    append_jsonl,
    judge_batch_inputs_path,
    load_scenarios_jsonl,
    run_exists,
    save_run_result,
    save_run_trace,
    safe_slug,
)

from backend.logging_utils import setup_logger
from backend.schemas import RunId, RunResult, Scenario, UsageStats
from backend.state import State
from backend.story_parser import parse_stories

from backend.topologies.t0_baseline import run as topo_baseline
from backend.topologies.t1_sparse import run as topo_sparse
from backend.topologies.t2_circle import run as topo_circle
from backend.topologies.t3_fully_connected import run as topo_fully_connected
from backend.topologies.t4_sparse_moderated import run as topo_sparse_m
from backend.topologies.t5_circle_moderated import run as topo_circle_m
from backend.topologies.t6_fc_moderated import run as topo_fc_m
from backend.topologies.t7_critic_only import run as topo_critic_only
from backend.topologies.t8_refiner_only import run as topo_refiner_only

Json = Dict[str, Any]


TOPOLOGY_RUNNERS = {
    "T0": topo_baseline,
    "baseline": topo_baseline,
    "T1": topo_sparse,
    "sparse": topo_sparse,
    "T2": topo_circle,
    "circle": topo_circle,
    "T3": topo_fully_connected,
    "fully_connected": topo_fully_connected,
    "fc": topo_fully_connected,
    "T4": topo_sparse_m,
    "sparse_moderated": topo_sparse_m,
    "T5": topo_circle_m,
    "circle_moderated": topo_circle_m,
    "T6": topo_fc_m,
    "fc_moderated": topo_fc_m,
    "T7": topo_critic_only,
    "critic_only": topo_critic_only,
    "T8": topo_refiner_only,
    "refiner_only": topo_refiner_only,
}
BATCH_APPEND_LOCK = threading.Lock()

def append_failed_run_manifest(runs_dir: str, experiment_id: str, record: dict) -> None:
    out_path = Path(runs_dir) / experiment_id / "failed_runs.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

def append_retryable_failed_run_manifest(runs_dir: str, experiment_id: str, record: dict) -> None:
    out_path = Path(runs_dir) / experiment_id / "retryable_failed_runs.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")
        
def _replicate_id(i: int) -> str:
    return f"R{i:02d}"


def _usage_from_trace(trace: List[Json]) -> UsageStats:
    prompt = 0
    completion = 0
    total = 0
    latency = 0
    have_any = False

    for t in trace:
        u = t.get("usage")
        if not isinstance(u, dict):
            continue
        pt = u.get("prompt_tokens")
        ct = u.get("completion_tokens")
        tt = u.get("total_tokens")
        lm = t.get("latency_ms")

        if isinstance(pt, int):
            prompt += pt
            have_any = True
        if isinstance(ct, int):
            completion += ct
            have_any = True
        if isinstance(tt, int):
            total += tt
            have_any = True
        if isinstance(lm, int):
            latency += lm

    if not have_any:
        return UsageStats()

    return UsageStats(
        prompt_tokens=prompt or None,
        completion_tokens=completion or None,
        total_tokens=total or None,
        latency_ms=latency or None,
    )

def _run_one_job(
    *,
    scenario: Scenario,
    topology_id: str,
    topo_runner,
    replicate_id: str,
    experiment_id: str,
    runs_dir: str,
    experiment_cfg: Json,
    circle_passes: int,
    moderator_max_reruns: int,
    stories_per_run: int,
    also_write_pretty: bool,
    batch_path,
    logger,
) -> Json:
    scenario_id = safe_slug(scenario.scenario_id)

    rid = RunId(
        experiment_id=experiment_id,
        scenario_id=scenario_id,
        topology_id=topology_id,
        replicate_id=replicate_id,
    )

    run_label = f"{experiment_id}::{scenario_id}::{topology_id}::{rid.replicate_id}"

    if run_exists(runs_dir, rid):
        logger.info(f"[RUN-SKIP] run={run_label} reason=existing_artifact")
        return {
            "status": "skipped",
            "scenario_id": scenario_id,
            "topology_id": topology_id,
            "replicate_id": replicate_id,
            "run_label": run_label,
        }

    base_context: Json = {
        "scenario_id": scenario.scenario_id,
        "problem": scenario.problem.to_dict(),
        "persona": scenario.persona.to_dict(),
        "stories_n": stories_per_run,
    }

    try:
        logger.info(f"[RUN-START] run={run_label}")

        # build fresh agents per job to avoid any shared-client weirdness across threads
        agents = build_agents(experiment_cfg)
        judge_agent = build_judge_agent(experiment_cfg)

        state = State(
            scenario_id=scenario_id,
            base_context=base_context,
            topology_id=topology_id,
            run_label=run_label,
            logger=logger,
        )

        def execute_once(state_obj: State) -> State:
            if topology_id in ("T5", "circle_moderated"):
                topo_runner(state_obj, agents, passes=circle_passes, max_reruns=moderator_max_reruns)
            elif topology_id in ("T2", "circle"):
                topo_runner(state_obj, agents, passes=circle_passes)
            elif topology_id in ("T4", "sparse_moderated", "T6", "fc_moderated"):
                topo_runner(state_obj, agents, max_reruns=moderator_max_reruns)
            else:
                topo_runner(state_obj, agents)
            return state_obj
        
        logger.info(f"[TOPO-START] run={run_label}")
        state = execute_once(state)
        logger.info(f"[TOPO-OK] run={run_label}")

        final_artifact = (
            state.artifact_current
            or state.last_aggregate
            or state.last_refiner
            or state.last_generator
        )

        logger.info(f"[PARSE-START] run={run_label}")
        try:
            if final_artifact is None:
                raise ValueError("Topology produced no final artifact to parse.")
            
            parsed = parse_stories(final_artifact, expected_n=stories_per_run, strict_count=True)
        
        except ValueError as e:
            logger.warning(f"[PARSE-RETRY] run={run_label} reason={e}")

            retry_state = State(
                scenario_id=scenario_id,
                base_context=base_context,
                topology_id=topology_id,
                run_label=run_label,
                logger=logger,
            )

            logger.info(f"[TOPO-RETRY-START] run={run_label}")
            retry_state = execute_once(retry_state)
            logger.info(f"[TOPO-RETRY-OK] run={run_label}")

            retry_artifact = (
                retry_state.artifact_current
                or retry_state.last_aggregate
                or retry_state.last_refiner
                or retry_state.last_generator
            )
            if retry_artifact is None:
                raise ValueError("Retry produced no final artifact to parse.")

            parsed = parse_stories(retry_artifact, expected_n=stories_per_run, strict_count=True)

            state = retry_state
            final_artifact = retry_artifact

        logger.info(f"[PARSE-OK] run={run_label} stories={len(parsed.stories)} warnings={len(parsed.warnings)}")

        usage = _usage_from_trace(state.trace)

        result = RunResult(
            run_id=rid,
            scenario=scenario,
            stories=parsed.stories,
            conversation_log=state.trace,
            generator_model=str(
                experiment_cfg.get("llm", {}).get("roles", {}).get("generator", {}).get("model", "")
            ),
            usage=usage,
            judgement=None,
            notes={
                "topology_settings": {
                    "circle_passes": circle_passes,
                    "moderator_max_reruns": moderator_max_reruns,
                },
                "warnings": parsed.warnings,
            },
        )

        logger.info(f"[SAVE-START] run={run_label}")
        save_run_result(runs_dir, result, also_write_pretty=also_write_pretty)
        logger.info(f"[SAVE-OK] run={run_label}")
        
        logger.info(f"[TRACE-SAVE-START] run={run_label}")
        save_run_trace(runs_dir, rid, state.trace, also_write_pretty=also_write_pretty)
        logger.info(f"[TRACE-SAVE-OK] run={run_label}")

        logger.info(f"[BATCH-QUEUE-START] run={run_label}")
        batch_record = judge_agent.build_request_from_run(result)
        with BATCH_APPEND_LOCK:
            append_jsonl(batch_path, batch_record)
        logger.info(f"[BATCH-QUEUE-OK] run={run_label}")

        logger.info(f"[RUN-OK] run={run_label}")
        return {
            "status": "completed",
            "scenario_id": scenario_id,
            "topology_id": topology_id,
            "replicate_id": replicate_id,
            "run_label": run_label,
        }

    except Exception as e:
        tb = traceback.format_exc()
        logger.error(f"[RUN-FAIL] run={run_label} error={e}")
        logger.error(tb)

        err_text = str(e)
        err_text_lower = err_text.lower()

        retryable = any(x in err_text_lower for x in [
            "rate limit",
            "429",
            "timeout",
            "temporarily unavailable",
            "connection",
            "server error",
            "internal error",
            "bad gateway",
            "gateway timeout",
        ])

        failure_record = {
            "experiment_id": experiment_id,
            "scenario_id": scenario_id,
            "topology_id": topology_id,
            "replicate_id": replicate_id,
            "run_label": run_label,
            "error": err_text,
            "retryable": retryable,
        }

        try:
            append_failed_run_manifest(runs_dir, experiment_id, failure_record)
            if retryable:
                append_retryable_failed_run_manifest(runs_dir, experiment_id, failure_record)
        except Exception as manifest_err:
            logger.error(f"[RUN-FAIL-MANIFEST-ERROR] run={run_label} error={manifest_err}")

        try:
            partial_artifact = (
                state.artifact_current
                or state.last_aggregate
                or state.last_refiner
                or state.last_generator
            ) if "state" in locals() else None

            failed_result = RunResult(
                run_id=rid,
                scenario=scenario,
                stories=[],
                conversation_log=state.trace if "state" in locals() else [],
                generator_model=str(
                    experiment_cfg.get("llm", {}).get("roles", {}).get("generator", {}).get("model", "")
                ),
                usage=_usage_from_trace(state.trace if "state" in locals() else []),
                judgement=None,
                notes={
                    "topology_settings": {
                        "circle_passes": circle_passes,
                        "moderator_max_reruns": moderator_max_reruns,
                    },
                    "warnings": [f"Run failed: {err_text}"],
                    "status": "FAILED",
                    "partial_artifact": partial_artifact,
                    "retryable": retryable,
                },
            )

            save_run_result(runs_dir, failed_result, also_write_pretty=also_write_pretty)
            save_run_trace(
                runs_dir,
                rid,
                state.trace if "state" in locals() else [],
                also_write_pretty=also_write_pretty,
            )
        except Exception as save_err:
            logger.error(f"[RUN-FAIL-SAVE-ERROR] run={run_label} error={save_err}")

        return {
            "status": "failed",
            "scenario_id": scenario_id,
            "topology_id": topology_id,
            "replicate_id": replicate_id,
            "run_label": run_label,
            "error": err_text,
            "retryable": retryable,
            "traceback": tb,
        }
    

def run_experiment(
    *,
    scenarios_path: str,
    runs_dir: str,
    experiment_id: str,
    experiment_cfg: Json,
    skip_existing: bool = True,
    fail_fast: bool = False,
    also_write_pretty: bool = False,
) -> Json:
    experiment_id = safe_slug(experiment_id)

    log_file = f"{runs_dir}/{experiment_id}/experiment.log"
    logger = setup_logger(name=f"argus.{experiment_id}", log_file=log_file)

    runner_cfg = experiment_cfg.get("runner", {})
    topo_settings = experiment_cfg.get("topology", {})

    topologies: Sequence[str] = runner_cfg.get("topologies", ["T1"])
    replicates: int = int(runner_cfg.get("replicates", 1))
    stories_per_run: int = int(runner_cfg.get("stories_per_run", 10))
    max_workers: int = int(runner_cfg.get("max_workers", 1))

    circle_passes: int = int(topo_settings.get("circle_passes", 2))
    moderator_max_reruns: int = int(topo_settings.get("moderator_max_reruns", 2))

    unknown = [t for t in topologies if t not in TOPOLOGY_RUNNERS]
    if unknown:
        raise ValueError(f"Unknown topologies: {unknown}. Available: {sorted(TOPOLOGY_RUNNERS.keys())}")

    logger.info(f"[BOOT] experiment_id={experiment_id}")
    logger.info(f"[BOOT] scenarios_path={scenarios_path}")
    logger.info(f"[BOOT] runs_dir={runs_dir}")
    logger.info(f"[BOOT] topologies={list(topologies)}")
    logger.info(f"[BOOT] replicates={replicates} stories_per_run={stories_per_run}")
    logger.info(f"[BOOT] circle_passes={circle_passes} moderator_max_reruns={moderator_max_reruns}")
    logger.info(f"[BOOT] max_workers={max_workers}")

    scenarios: List[Scenario] = load_scenarios_jsonl(scenarios_path)

    total_planned = len(scenarios) * len(topologies) * replicates
    completed = 0
    skipped = 0
    failed = 0
    batch_records_written = 0
    errors: List[Json] = []

    batch_path = judge_batch_inputs_path(runs_dir, experiment_id)
    logger.info(f"[BOOT] loaded_scenarios={len(scenarios)}")
    logger.info(f"[BOOT] judge_batch_inputs={batch_path}")

    jobs: List[Json] = []
    for scenario in scenarios:
        scenario_id = safe_slug(scenario.scenario_id)
        logger.info(f"[SCENARIO-QUEUE] scenario={scenario_id}")

        for topology_id in topologies:
            topo_runner = TOPOLOGY_RUNNERS[topology_id]
            for r in range(1, replicates + 1):
                replicate_id = _replicate_id(r)
                rid = RunId(
                    experiment_id=experiment_id,
                    scenario_id=scenario_id,
                    topology_id=topology_id,
                    replicate_id=replicate_id,
                )

                if skip_existing and run_exists(runs_dir, rid):
                    skipped += 1
                    logger.info(
                        f"[RUN-SKIP] run={experiment_id}::{scenario_id}::{topology_id}::{replicate_id} "
                        f"reason=existing_artifact"
                    )
                    continue

                jobs.append({
                    "scenario": scenario,
                    "topology_id": topology_id,
                    "topo_runner": topo_runner,
                    "replicate_id": replicate_id,
                })

    logger.info(f"[BOOT] queued_jobs={len(jobs)}")

    if max_workers <= 1:
        for job in jobs:
            result = _run_one_job(
                scenario=job["scenario"],
                topology_id=job["topology_id"],
                topo_runner=job["topo_runner"],
                replicate_id=job["replicate_id"],
                experiment_id=experiment_id,
                runs_dir=runs_dir,
                experiment_cfg=experiment_cfg,
                circle_passes=circle_passes,
                moderator_max_reruns=moderator_max_reruns,
                stories_per_run=stories_per_run,
                also_write_pretty=also_write_pretty,
                batch_path=batch_path,
                logger=logger,
            )

            if result["status"] == "completed":
                completed += 1
                batch_records_written += 1
            elif result["status"] == "failed":
                failed += 1
                errors.append(result)
                if fail_fast:
                    raise RuntimeError(
                        f"Run failed: {result['run_label']} :: {result.get('error', 'unknown error')}"
                    )
    else:
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [
                executor.submit(
                    _run_one_job,
                    scenario=job["scenario"],
                    topology_id=job["topology_id"],
                    topo_runner=job["topo_runner"],
                    replicate_id=job["replicate_id"],
                    experiment_id=experiment_id,
                    runs_dir=runs_dir,
                    experiment_cfg=experiment_cfg,
                    circle_passes=circle_passes,
                    moderator_max_reruns=moderator_max_reruns,
                    stories_per_run=stories_per_run,
                    also_write_pretty=also_write_pretty,
                    batch_path=batch_path,
                    logger=logger,
                )
                for job in jobs
            ]

            for fut in as_completed(futures):
                result = fut.result()

                if result["status"] == "completed":
                    completed += 1
                    batch_records_written += 1
                elif result["status"] == "failed":
                    failed += 1
                    errors.append(result)
                    if fail_fast:
                        raise RuntimeError(
                            f"Run failed: {result['run_label']} :: {result.get('error', 'unknown error')}"
                        )

    summary: Json = {
        "experiment_id": experiment_id,
        "scenarios_path": scenarios_path,
        "runs_dir": runs_dir,
        "topologies": list(topologies),
        "replicates": replicates,
        "max_workers": max_workers,
        "total_planned": total_planned,
        "completed": completed,
        "skipped": skipped,
        "failed": failed,
        "batch_records_written": batch_records_written,
        "judge_batch_inputs_path": str(batch_path),
        "failed_runs_manifest": str(Path(runs_dir) / experiment_id / "failed_runs.jsonl"),
        "retryable_failed_runs_manifest": str(Path(runs_dir) / experiment_id / "retryable_failed_runs.jsonl"),
        "log_file": log_file,
        "errors": errors[:50],
    }

    logger.info(f"[DONE] completed={completed} skipped={skipped} failed={failed} planned={total_planned}")
    logger.info(f"[DONE] batch_records_written={batch_records_written}")
    logger.info(f"[DONE] log_file={log_file}")
    return summary

