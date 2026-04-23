from backend.state import State
from backend.agents.registry import AgentRegistry
from backend.topologies.t2_circle import run as circle_run
from backend.topologies._moderation import run_with_moderator

def run(state: State, agents: AgentRegistry, passes: int = 2, max_reruns: int = 2) -> State:
    inner = lambda s, a: circle_run(s, a, passes=passes)
    return run_with_moderator(inner, state, agents, max_reruns=max_reruns)