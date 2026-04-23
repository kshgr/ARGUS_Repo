from typing import Callable, Any
from backend.state import State
from backend.agents.registry import AgentRegistry
from backend.topologies.base import call

TopologyFn = Callable[..., State]


def _best_candidate(state: State) -> Any:
    return (
        state.artifact_current
        or state.last_aggregate
        or state.last_refiner
        or state.last_generator
    )


def run_with_moderator(
    inner: TopologyFn,
    state: State,
    agents: AgentRegistry,
    max_reruns: int = 2,
    **inner_kwargs,
) -> State:
    logger = getattr(state, "logger", None)

    last_candidate = None
    last_aggregate = None
    last_generator = None
    last_moderator_output = None

    for attempt in range(1 + max_reruns):
        state.attempt = attempt

        if logger:
            logger.info(
                f"[MOD-ATTEMPT] run={state.run_label} topo={state.topology_id} "
                f"attempt={attempt+1}/{1+max_reruns}"
            )

        inner(state, agents, **inner_kwargs)

        candidate = _best_candidate(state)
        if candidate is not None:
            last_candidate = candidate
        if state.last_aggregate is not None:
            last_aggregate = state.last_aggregate
        if state.last_generator is not None:
            last_generator = state.last_generator

        m = call(agents.moderator, state, "moderator")
        last_moderator_output = m.output
        decision = m.output.get("decision") if isinstance(m.output, dict) else "FAIL"

        if logger:
            logger.info(
                f"[MOD-RESULT] run={state.run_label} topo={state.topology_id} "
                f"attempt={attempt+1} decision={decision}"
            )

        if decision == "PASS":
            if candidate is not None:
                state.artifact_current = candidate
            return state

        state.context_patches.append({"attempt": attempt, "moderator": m.output})

        # Only reset if another attempt remains
        if attempt < max_reruns:
            state.reset_attempt_locals()

            if logger:
                logger.warning(
                    f"[MOD-RETRY] run={state.run_label} topo={state.topology_id} "
                    f"attempt={attempt+1} restarting_from=generator"
                )

    if logger:
        logger.warning(
            f"[MOD-EXIT-FAIL] run={state.run_label} topo={state.topology_id} "
            f"all_attempts_exhausted"
        )

    # Preserve the latest/best candidate so runner can still parse or save it
    state.artifact_current = last_candidate
    if state.last_aggregate is None and last_aggregate is not None:
        state.last_aggregate = last_aggregate
    if state.last_generator is None and last_generator is not None:
        state.last_generator = last_generator
    if state.last_moderator is None and last_moderator_output is not None:
        state.last_moderator = last_moderator_output

    return state