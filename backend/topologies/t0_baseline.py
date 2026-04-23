from backend.state import State
from backend.agents.registry import AgentRegistry
from backend.topologies.base import call

def run(state: State, agents: AgentRegistry) -> State:
    call(agents.generator, state, "gen")
    state.artifact_current = state.last_generator
    return state