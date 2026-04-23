from __future__ import annotations

from typing import Dict

from backend.agents.base import BaseLLMAgent, AgentResult, render_prompt
from backend.payloads import build_judge_payload_from_run
from backend.schemas import RunResult


class JudgeAgent(BaseLLMAgent):
    """
    Not used during generation runs.
    Used to build deterministic offline judge requests and, if needed later,
    to call the judge model directly.
    """

    def __init__(self, *, llm, prompt):
        super().__init__(name="judge", role="judge", llm=llm, prompt=prompt)

    def build_payload_from_run(self, run: RunResult) -> Dict:
        # keep this minimal and evaluation-clean
        return build_judge_payload_from_run(run, include_nfrs=False)

    def build_request_from_run(self, run: RunResult) -> Dict:
        payload = self.build_payload_from_run(run)
        system_prompt = self.prompt.system
        user_prompt = render_prompt(self.prompt.user, payload)

        judge_cfg = self.llm.cfg["roles"]["judge"]

        req = {
            "custom_id": (
                f"{run.run_id.experiment_id}::"
                f"{run.run_id.scenario_id}::"
                f"{run.run_id.topology_id}::"
                f"{run.run_id.replicate_id}"
            ),
            "role": self.role,
            "provider": judge_cfg["provider"],
            "model": judge_cfg["model"],
            "structured_output": judge_cfg.get("structured_output", True),
            "system_prompt": system_prompt,
            "user_prompt": user_prompt,
            "payload": payload,
        }

        if "temperature" in judge_cfg and judge_cfg["temperature"] is not None:
            req["temperature"] = judge_cfg["temperature"]

        if "max_output_tokens" in judge_cfg and judge_cfg["max_output_tokens"] is not None:
            req["max_output_tokens"] = judge_cfg["max_output_tokens"]

        return req

    def run(self, state) -> AgentResult:
        raise NotImplementedError(
            "JudgeAgent is intended for offline batch request building in this experiment setup."
        )