from backend.state import State
from backend.agents.registry import AgentRegistry
from backend.topologies.base import call

def run(state: State, agents: AgentRegistry) -> State:
    call(agents.generator, state, "gen")
    gen_out = state.last_generator

    # Branch A: critic -> refiner
    state.artifact_current = gen_out
    state.last_critic = None
    state.last_refiner = None

    call(agents.critic, state, "critic_A")
    critic_a = state.last_critic

    state.artifact_current = gen_out
    state.last_critic = critic_a
    call(agents.refiner, state, "refiner_A")
    refiner_a = state.last_refiner

    # Branch B: refiner -> critic
    state.artifact_current = gen_out
    state.last_critic = None
    state.last_refiner = None

    call(agents.refiner, state, "refiner_B")
    refiner_b = state.last_refiner

    state.artifact_current = refiner_b
    call(agents.critic, state, "critic_B")
    critic_b = state.last_critic

    # Preserve both branches for aggregator
    state.branch_a = {
        "artifact": refiner_a,
        "critique": critic_a,
    }
    state.branch_b = {
        "artifact": refiner_b,
        "critique": critic_b,
    }

    # Also expose the latest values for generic aggregator inputs
    state.artifact_current = refiner_a
    state.last_refiner = refiner_a
    state.last_critic = critic_b

    call(agents.aggregator, state, "agg")
    return state