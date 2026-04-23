from backend.state import State
from backend.agents.registry import AgentRegistry
from backend.topologies.base import call


def run(state: State, agents: AgentRegistry) -> State:
    """Generator -> Refiner -> Aggregator -> END"""
    call(agents.generator, state, "gen")
    # Refiner expects state.last_critic; it should tolerate None via prompt design.
    call(agents.refiner, state, "refiner")
    call(agents.aggregator, state, "agg")
    return state
