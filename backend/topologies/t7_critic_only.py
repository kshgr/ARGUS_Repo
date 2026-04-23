from backend.state import State
from backend.agents.registry import AgentRegistry
from backend.topologies.base import call


def run(state: State, agents: AgentRegistry) -> State:
    """Generator -> Critic -> Aggregator -> END"""
    call(agents.generator, state, "gen")
    call(agents.critic, state, "critic")
    call(agents.aggregator, state, "agg")
    return state
