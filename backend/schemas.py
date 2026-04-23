# backend/experiments/schemas.py
from __future__ import annotations

from dataclasses import dataclass, field, asdict, is_dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union


Json = Dict[str, Any]


def _now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _dataclass_to_dict(obj: Any) -> Any:
    """
    Robust conversion for dataclasses -> dict, including nested dataclasses.
    """
    if is_dataclass(obj):
        d = asdict(obj)
        return {k: _dataclass_to_dict(v) for k, v in d.items()}
    if isinstance(obj, list):
        return [_dataclass_to_dict(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _dataclass_to_dict(v) for k, v in obj.items()}
    return obj

@dataclass(frozen=True)
class PersonaVariant:
    persona_id: str
    name: str
    description: str
    goals: List[str] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)
    domain_context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Json:
        return _dataclass_to_dict(self)

    @staticmethod
    def from_dict(d: Json) -> "PersonaVariant":
        return PersonaVariant(
            persona_id=d.get("persona_id", d.get("id", "")),
            name=d.get("name", ""),
            description=d.get("description", ""),
            goals=list(d.get("goals", [])),
            constraints=list(d.get("constraints", [])),
            domain_context=dict(d.get("domain_context", d.get("extra", {}))),
        )

@dataclass(frozen=True)
class ProblemPacket:
    """
    The input bundle for one scenario. Keep this stable across topologies.
    Use 'extra' for any additional fields without breaking schema.
    """
    title: str
    problem_statement: str
    constraints: List[str] = field(default_factory=list)
    stakeholder_notes: List[str] = field(default_factory=list)
    extra: Json = field(default_factory=dict)

    def to_dict(self) -> Json:
        return _dataclass_to_dict(self)

    @staticmethod
    def from_dict(d: Json) -> "ProblemPacket":
        return ProblemPacket(
            title=d.get("title", ""),
            problem_statement=d.get("problem_statement", d.get("problem", "")),
            constraints=list(d.get("constraints", [])),
            stakeholder_notes=list(d.get("stakeholder_notes", d.get("stakeholders", []))),
            extra=dict(d.get("extra", {})),
        )


@dataclass(frozen=True)
class Scenario:
    """
    One experimental scenario = ProblemPacket + Persona.
    """
    scenario_id: str
    problem: ProblemPacket
    persona: PersonaVariant

    def to_dict(self) -> Json:
        return {
            "scenario_id": self.scenario_id,
            "problem": self.problem.to_dict(),
            "persona": _dataclass_to_dict(self.persona),
        }

    @staticmethod
    def from_dict(d: Json) -> "Scenario":
        persona_d = d["persona"]
        persona = PersonaVariant.from_dict(persona_d)
        return Scenario(
            scenario_id=d["scenario_id"],
            problem=ProblemPacket.from_dict(d["problem"]),
            persona=persona,
        )


@dataclass(frozen=True)
class Story:
    """
    Parsed, structured output. This is what you judge.
    """
    user_story: str
    acceptance_criteria: List[str] = field(default_factory=list)
    nfrs: List[str] = field(default_factory=list)
    ambiguity_flags: List[str] = field(default_factory=list)

    def to_dict(self) -> Json:
        return _dataclass_to_dict(self)

    @staticmethod
    def from_dict(d: Json) -> "Story":
        return Story(
            user_story=d.get("user_story", ""),
            acceptance_criteria=list(d.get("acceptance_criteria", [])),
            nfrs=list(d.get("nfrs", [])),
            ambiguity_flags=list(d.get("ambiguity_flags", [])),
        )


@dataclass(frozen=True)
class UsageStats:
    """
    Track cost and runtime. Populate from OpenAI response usage if available.
    """
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    latency_ms: Optional[int] = None

    def to_dict(self) -> Json:
        return _dataclass_to_dict(self)

    @staticmethod
    def from_dict(d: Json) -> "UsageStats":
        return UsageStats(
            prompt_tokens=d.get("prompt_tokens"),
            completion_tokens=d.get("completion_tokens"),
            total_tokens=d.get("total_tokens"),
            latency_ms=d.get("latency_ms"),
        )


@dataclass(frozen=True)
class JudgeScore:
    """
    Per-dimension scoring for a single story.
    Keep 'rationale' optional (store it, but don’t use it in generation).
    """
    dimensions: Dict[str, float]  # e.g. {"clarity": 4, "testability": 3, ...}
    overall: float
    rationale: Optional[str] = None

    def to_dict(self) -> Json:
        return _dataclass_to_dict(self)

    @staticmethod
    def from_dict(d: Json) -> "JudgeScore":
        return JudgeScore(
            dimensions=dict(d.get("dimensions", {})),
            overall=float(d.get("overall", 0.0)),
            rationale=d.get("rationale"),
        )


@dataclass(frozen=True)
class Judgement:
    """
    Judgement for a whole run (10 stories), plus optional aggregate metrics.
    """
    judge_model: str
    story_scores: List[JudgeScore]
    aggregate: Dict[str, float] = field(default_factory=dict)  # e.g. mean clarity, mean overall
    created_at_utc: str = field(default_factory=_now_utc_iso)

    def to_dict(self) -> Json:
        return _dataclass_to_dict(self)

    @staticmethod
    def from_dict(d: Json) -> "Judgement":
        return Judgement(
            judge_model=d.get("judge_model", ""),
            story_scores=[JudgeScore.from_dict(x) for x in d.get("story_scores", [])],
            aggregate=dict(d.get("aggregate", {})),
            created_at_utc=d.get("created_at_utc", _now_utc_iso()),
        )


@dataclass(frozen=True)
class RunId:
    """
    A run is uniquely identified by scenario + topology + replicate.
    """
    experiment_id: str
    scenario_id: str
    topology_id: str  # "T1", "T2", "T3"
    replicate_id: str  # "R01", "R02", ...
    created_at_utc: str = field(default_factory=_now_utc_iso)

    def to_dict(self) -> Json:
        return _dataclass_to_dict(self)

    @staticmethod
    def from_dict(d: Json) -> "RunId":
        return RunId(
            experiment_id=d["experiment_id"],
            scenario_id=d["scenario_id"],
            topology_id=d["topology_id"],
            replicate_id=d["replicate_id"],
            created_at_utc=d.get("created_at_utc", _now_utc_iso()),
        )


@dataclass(frozen=True)
class RunResult:
    """
    The full artifact you persist to disk per run.
    """
    run_id: RunId
    scenario: Scenario
    stories: List[Story]                      # exactly 10 (enforce in runner)
    conversation_log: List[Dict[str, Any]]    # raw messages (role/name/content/etc)
    generator_model: str
    usage: UsageStats = field(default_factory=UsageStats)
    judgement: Optional[Judgement] = None
    notes: Json = field(default_factory=dict)  # e.g. config snapshot, params, debug info

    def to_dict(self) -> Json:
        return _dataclass_to_dict(self)

    @staticmethod
    def from_dict(d: Json) -> "RunResult":
        return RunResult(
            run_id=RunId.from_dict(d["run_id"]),
            scenario=Scenario.from_dict(d["scenario"]),
            stories=[Story.from_dict(x) for x in d.get("stories", [])],
            conversation_log=list(d.get("conversation_log", [])),
            generator_model=str(d.get("generator_model", "")),
            usage=UsageStats.from_dict(d.get("usage", {})),
            judgement=Judgement.from_dict(d["judgement"]) if d.get("judgement") else None,
            notes=dict(d.get("notes", {})),
        )
