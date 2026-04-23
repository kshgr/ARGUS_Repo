from backend.state import State
from backend.agents.registry import AgentRegistry
from backend.topologies.base import call

def run(state: State, agents: AgentRegistry) -> State:
    call(agents.generator, state, "gen")
    call(agents.critic, state, "critic")
    call(agents.refiner, state, "refiner")
    call(agents.aggregator, state, "agg")
    return state