from __future__ import annotations

import traceback

from backend.state import State
from backend.agents.base import Agent, AgentResult


def call(agent: Agent, state: State, label: str) -> AgentResult:
    state.step_idx += 1

    logger = getattr(state, "logger", None)
    topology_id = getattr(state, "topology_id", "unknown_topology")
    run_label = getattr(state, "run_label", "unknown_run")

    if logger:
        logger.info(
            f"[STEP-START] run={run_label} topo={topology_id} "
            f"attempt={state.attempt} step={state.step_idx} "
            f"label={label} agent={agent.name}"
        )

    try:
        res = agent.run(state)

        usage_dict = None
        if getattr(res, "llm", None) and getattr(res.llm, "usage", None):
            usage_dict = {
                "prompt_tokens": getattr(res.llm.usage, "prompt_tokens", None),
                "completion_tokens": getattr(res.llm.usage, "completion_tokens", None),
                "total_tokens": getattr(res.llm.usage, "total_tokens", None),
            }

        state.trace.append(
            {
                "attempt": state.attempt,
                "step_idx": state.step_idx,
                "label": label,
                "agent": agent.name,
                "role": agent.role,
                "input_payload": getattr(res, "input_payload", None),
                "system_prompt": getattr(res, "system_prompt", None),
                "user_prompt": getattr(res, "user_prompt", None),
                "raw_output": getattr(res, "raw_output_text", None),
                "parsed_output": getattr(res, "parsed_output", None),
                "output_preview": str(res.output)[:1000],
                "usage": usage_dict,
                "model": getattr(res.llm, "model", None) if getattr(res, "llm", None) else None,
                "provider": getattr(res.llm, "provider", None) if getattr(res, "llm", None) else None,
                "latency_ms": getattr(res.llm, "latency_ms", None) if getattr(res, "llm", None) else None,
                "meta": getattr(res, "meta", {}) or {},
            }
        )

        if logger:
            logger.info(
                f"[STEP-OK] run={run_label} topo={topology_id} "
                f"attempt={state.attempt} step={state.step_idx} "
                f"label={label} agent={agent.name} "
                f"provider={getattr(res.llm, 'provider', None) if getattr(res, 'llm', None) else None} "
                f"model={getattr(res.llm, 'model', None) if getattr(res, 'llm', None) else None}"
            )

        return res

    except Exception as e:
        tb = traceback.format_exc()

        state.trace.append(
            {
                "attempt": state.attempt,
                "step_idx": state.step_idx,
                "label": label,
                "agent": agent.name,
                "role": agent.role,
                "error": str(e),
                "traceback": tb,
            }
        )

        if logger:
            logger.error(
                f"[STEP-FAIL] run={run_label} topo={topology_id} "
                f"attempt={state.attempt} step={state.step_idx} "
                f"label={label} agent={agent.name} error={e}"
            )
            logger.error(tb)

        raise