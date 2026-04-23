from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class State:
    scenario_id: str
    base_context: Dict[str, Any]

    context_patches: List[Dict[str, Any]] = field(default_factory=list)

    artifact_current: Optional[Any] = None

    last_generator: Optional[Any] = None
    last_critic: Optional[Any] = None
    last_refiner: Optional[Any] = None
    last_aggregate: Optional[Any] = None
    last_moderator: Optional[Any] = None

    branch_a: Optional[Dict[str, Any]] = None
    branch_b: Optional[Dict[str, Any]] = None

    attempt: int = 0
    step_idx: int = 0
    trace: List[Dict[str, Any]] = field(default_factory=list)

    topology_id: str = ""
    run_label: str = ""
    logger: Any = None

    def merged_context(self) -> Dict[str, Any]:
        ctx = dict(self.base_context)
        if self.context_patches:
            ctx["context_patches"] = list(self.context_patches)
        return ctx

    def reset_attempt_locals(self) -> None:
        self.artifact_current = None
        self.last_generator = None
        self.last_critic = None
        self.last_refiner = None
        self.last_aggregate = None
        self.branch_a = None
        self.branch_b = None