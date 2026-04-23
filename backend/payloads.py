from __future__ import annotations

from typing import Any, Dict, List, Optional

from backend.schemas import RunResult, Scenario, Story
from backend.state import State

Json = Dict[str, Any]


def _compact_problem(problem_obj: Any) -> Json:
    d = problem_obj.to_dict() if hasattr(problem_obj, "to_dict") else dict(problem_obj or {})
    extra = d.get("extra") or {}

    return {
        "title": d.get("title"),
        "problem_statement": d.get("problem_statement"),
        "constraints": d.get("constraints", []),
        "stakeholder_notes": d.get("stakeholder_notes", []),
        "success_metrics": d.get("success_metrics", []) or extra.get("success_metrics", []),
        "ambiguity_triggers": d.get("ambiguity_triggers", []) or extra.get("ambiguity_triggers", []),
        "industry": d.get("industry") or extra.get("industry"),
        "difficulty": d.get("difficulty") or extra.get("difficulty"),
        "problem_type": d.get("problem_type") or extra.get("problem_type"),
        "system_context": d.get("system_context") or extra.get("system_context"),
    }


def _compact_persona(persona_obj: Any) -> Json:
    d = persona_obj.to_dict() if hasattr(persona_obj, "to_dict") else dict(persona_obj or {})
    domain_context = d.get("domain_context") or {}

    return {
        "name": d.get("name"),
        "description": d.get("description") or d.get("background"),
        "role": d.get("role") or domain_context.get("role"),
        "goals": d.get("goals", []) or d.get("priorities", []),
        "constraints": d.get("constraints", []),
        "pain_points": d.get("pain_points", []) or domain_context.get("pain_points", []),
        "decision_style": d.get("decision_style") or domain_context.get("decision_style"),
        "biases": d.get("biases", []) or domain_context.get("biases", []),
        "technical_level": d.get("technical_level") or domain_context.get("technical_level"),
        "background": d.get("background"),
    }


def compact_context_from_state(state: State) -> Json:
    problem = state.base_context.get("problem", {})
    persona = state.base_context.get("persona", {})
    return {
        "scenario_id": state.base_context.get("scenario_id"),
        "problem": _compact_problem(problem),
        "persona": _compact_persona(persona),
        "stories_n": state.base_context.get("stories_n"),
    }


def compact_context_from_scenario(scenario: Scenario, stories_n: Optional[int] = None) -> Json:
    return {
        "scenario_id": scenario.scenario_id,
        "problem": _compact_problem(scenario.problem),
        "persona": _compact_persona(scenario.persona),
        "stories_n": stories_n,
    }


def story_to_working_dict(story: Story) -> Json:
    return {
        "user_story": story.user_story,
        "acceptance_criteria": list(story.acceptance_criteria),
        "nfrs": list(story.nfrs),
        "ambiguity_flags": list(story.ambiguity_flags),
    }


def story_to_evaluation_dict(story: Story, *, include_nfrs: bool = False) -> Json:
    payload = {
        "user_story": story.user_story,
        "acceptance_criteria": list(story.acceptance_criteria),
    }
    if include_nfrs:
        payload["nfrs"] = list(story.nfrs)
    return payload


def build_generator_payload(state: State) -> Json:
    return compact_context_from_state(state)


def build_critic_payload(state: State) -> Json:
    return {
        **compact_context_from_state(state),
        "artifact": state.artifact_current or state.last_generator,
    }


def build_refiner_payload(state: State) -> Json:
    return {
        **compact_context_from_state(state),
        "artifact": state.artifact_current or state.last_generator,
        "critique": state.last_critic,
    }


def build_aggregator_payload(state: State) -> Json:
    payload = {
        **compact_context_from_state(state),
        "generator": state.last_generator,
        "critic": state.last_critic,
        "refiner": state.last_refiner,
        "artifact": state.artifact_current,
    }
    if state.last_aggregate is not None:
        payload["previous_best"] = state.last_aggregate
    if state.branch_a is not None:
        payload["branch_a"] = state.branch_a
    if state.branch_b is not None:
        payload["branch_b"] = state.branch_b
    return payload


def build_moderator_payload(state: State) -> Json:
    return {
        **compact_context_from_state(state),
        "final_candidate": state.last_aggregate,
    }


def build_judge_payload_from_run(run: RunResult, *, include_nfrs: bool = False) -> Json:
    return {
        "scenario_id": run.scenario.scenario_id,
        "problem": _compact_problem(run.scenario.problem),
        "persona": _compact_persona(run.scenario.persona),
        "stories": [
            story_to_evaluation_dict(s, include_nfrs=include_nfrs)
            for s in run.stories
        ],
    }