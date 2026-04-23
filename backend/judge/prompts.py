# backend/experiments/judge/prompts.py
from __future__ import annotations

from typing import Any, Dict, List

Json = Dict[str, Any]


# These are the dimensions you can evolve later (align with Alessio’s quality framework)
DEFAULT_DIMENSIONS: List[str] = [
    "clarity",
    "specificity",
    "testability",
    "completeness",
    "feasibility",
    "ambiguity",
]


def judge_system_prompt() -> str:
    return (
        "You are an impartial evaluator of user story quality in requirements engineering.\n"
        "You will score user stories and acceptance criteria.\n"
        "You MUST be consistent, strict, and only use the provided rubric.\n"
        "Do NOT use any external knowledge or assumptions beyond the provided context and stories.\n"
        #"Return JSON only.\n"
        #"Do not mention topologies, agents, or how the stories were generated.\n"
    )


def judge_rubric_text(dimensions: List[str]) -> str:
    # Keep rubric explicit for the judge. (Moderator must *not* get this exact rubric.)
    # Scale: 1 (poor) to 5 (excellent)
    rubric = {
        "clarity": "Is the story easy to understand, with minimal interpretation needed?",
        "specificity": "Are terms quantified/specified (avoids vague words unless measurable)?",
        "testability": "Do acceptance criteria enable verification (Given/When/Then, measurable outcomes)?",
        "completeness": "Is it sufficiently complete for engineering (actors, actions, scope boundaries)?",
        "feasibility": "Is it realistic given context/constraints (no magical capabilities)?",
        "ambiguity": "How free is it from ambiguous terms/phrases? (5=none, 1=very ambiguous)",
    }

    lines = ["RUBRIC (score each dimension 1–5):"]
    for d in dimensions:
        desc = rubric.get(d, "Score this dimension from 1–5.")
        lines.append(f"- {d}: {desc}")
    lines.append("")
    lines.append("SCORING GUIDANCE:")
    lines.append("- 5: excellent, implementation-ready, no ambiguity, clear test criteria, and realistic scope")
    lines.append("- 3: mixed / some issues but usable with clarification, moderate ambiguity, or somewhat unrealistic scope")
    lines.append("- 1: poor, unclear, not testable, or highly ambiguous, and unrealistic scope")
    return "\n".join(lines)


def fewshot_examples() -> str:
    """
    Few-short examples show GOOD vs BAD with scoring. Keep short but clear.
    These are *examples for the judge*, not for the generator.
    """
    return (
        "FEW-SHORT EXAMPLES:\n\n"
        "Example (LOW quality):\n"
        "User story: As a technician, I want the app to load fast so that I can work quickly.\n"
        "Acceptance criteria:\n"
        "- Given I open the app, when I navigate, then it should be fast.\n"
        "Notes: 'fast' and 'quickly' are vague; AC is not measurable.\n"
        "Expected scoring (1–5):\n"
        "{"
        "\"clarity\":2, \"specificity\":1, \"testability\":1, \"completeness\":2, \"feasibility\":4, \"ambiguity\":1"
        "}\n\n"
        "Example (HIGH quality):\n"
        "User story: As a field technician working in low-connectivity areas, I want the inspection screen to load within 3 seconds in offline mode so that I can complete inspections without delay.\n"
        "Acceptance criteria:\n"
        "- Given the device has no network connectivity, when I open the inspection screen, then it loads within 3 seconds.\n"
        "- Given I create an inspection record offline, when connectivity is restored, then the record syncs within 60 seconds without data loss.\n"
        "Notes: quantified, testable, realistic constraints.\n"
        "Expected scoring (1–5):\n"
        "{"
        "\"clarity\":5, \"specificity\":5, \"testability\":5, \"completeness\":4, \"feasibility\":5, \"ambiguity\":5"
        "}\n"
    )


def build_judge_user_prompt(
    *,
    problem_title: str,
    problem_statement: str,
    constraints: List[str],
    stories_payload: List[Json],
    dimensions: List[str],
) -> str:
    """
    IMPORTANT: This prompt is topology-blind.
    We only pass problem context + stories.
    """
    constraints_block = "\n".join(f"- {c}" for c in constraints) if constraints else "- (none provided)"

    return (
        f"{judge_rubric_text(dimensions)}\n\n"
        f"{fewshot_examples()}\n\n"
        f"CONTEXT (for feasibility / scope):\n"
        f"Problem title: {problem_title}\n"
        f"Problem statement:\n{problem_statement}\n\n"
        f"Constraints:\n{constraints_block}\n\n"
        f"TASK:\n"
        f"Score EACH story independently on the rubric dimensions.\n"
        f"Return JSON ONLY with this exact schema:\n\n"
        "{\n"
        '  "story_scores": [\n'
        "    {\n"
        '      "dimensions": {" + ", ".join([f\'"{d}": <1-5>\' for d in dimensions]) + "},\n'
        '      "overall": <1-5>,\n'
        '      "rationale": "<brief, 1-3 sentences max>"\n'
        "    }\n"
        "  ]\n"
        "}\n\n"
        f"STORIES_TO_SCORE (in order; output must match this order exactly):\n"
        f"{stories_payload}\n"
    )
