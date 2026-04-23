from __future__ import annotations

from backend.agents.base import BaseLLMAgent, AgentResult, render_prompt
from backend.payloads import build_aggregator_payload
from backend.state import State


class AggregatorAgent(BaseLLMAgent):
    def __init__(self, *, llm, prompt):
        super().__init__(name="aggregator", role="aggregator", llm=llm, prompt=prompt)

    def run(self, state: State) -> AgentResult:
        payload = build_aggregator_payload(state)
        system_prompt = self.prompt.system
        user_prompt = render_prompt(self.prompt.user, payload)

        resp = self._call(system_prompt=system_prompt, user_prompt=user_prompt)
        out = resp.text

        state.last_aggregate = out
        state.artifact_current = out

        return AgentResult(
            role=self.role,
            output=out,
            llm=resp,
            meta={"model": resp.model, "provider": resp.provider},
            input_payload=payload,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            raw_output_text=resp.text,
            parsed_output=out,
        )