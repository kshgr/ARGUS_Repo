from backend.state import State
from backend.agents.registry import AgentRegistry
from backend.topologies.t3_fully_connected import run as fc_run
from backend.topologies._moderation import run_with_moderator

def run(state: State, agents: AgentRegistry, max_reruns: int = 2) -> State:
    return run_with_moderator(fc_run, state, agents, max_reruns=max_reruns)