# backend/experiments/budget.py
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class TokenBudget:
    """
    Budget knobs (you’ll tune later once you see typical usage).

    run_total_limit:
      Hard cap on TOTAL tokens consumed by the GENERATOR call for this run.
      (You can extend this later to include multi-step topologies T2/T3.)

    gen_max_output_tokens:
      Per-call cap for generator output tokens.

    judge_max_output_tokens:
      Per-call cap for judge output tokens.
    """
    run_total_limit: Optional[int] = None
    gen_max_output_tokens: Optional[int] = None
    judge_max_output_tokens: Optional[int] = None


class TokenBudgetExceeded(RuntimeError):
    pass
