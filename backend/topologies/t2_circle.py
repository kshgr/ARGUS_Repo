from backend.state import State
from backend.agents.registry import AgentRegistry
from backend.topologies.base import call

def run(state: State, agents: AgentRegistry, passes: int = 2) -> State:
    # first pass
    call(agents.generator, state, "gen")
    call(agents.critic, state, "critic_p1")
    call(agents.refiner, state, "refiner_p1")
    call(agents.aggregator, state, "agg_p1")

    # subsequent passes start from critic, using artifact_current (aggregate)
    for p in range(2, passes + 1):
        call(agents.critic, state, f"critic_p{p}")
        call(agents.refiner, state, f"refiner_p{p}")
        call(agents.aggregator, state, f"agg_p{p}")

    return state