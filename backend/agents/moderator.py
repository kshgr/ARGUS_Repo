from __future__ import annotations

import json
from typing import Any, Dict

from backend.agents.base import BaseLLMAgent, AgentResult, render_prompt
from backend.payloads import build_moderator_payload
from backend.state import State


class ModeratorAgent(BaseLLMAgent):
    def __init__(self, *, llm, prompt):
        super().__init__(name="moderator", role="moderator", llm=llm, prompt=prompt)

    def run(self, state: State) -> AgentResult:
        payload = build_moderator_payload(state)
        system_prompt = self.prompt.system
        user_prompt = render_prompt(self.prompt.user, payload)

        resp = self._call(system_prompt=system_prompt, user_prompt=user_prompt)
        text = resp.text.strip()

        decision = "FAIL"
        parsed: Dict[str, Any] = {"raw": text, "decision": "FAIL", "feedback": text}

        try:
            maybe = json.loads(text)
            if isinstance(maybe, dict):
                parsed = maybe
                value = str(maybe.get("status") or maybe.get("decision") or "").upper()
                if value in {"PASS", "FAIL", "ERROR"}:
                    decision = value
                else:
                    decision = "FAIL"
                parsed["decision"] = decision
        except Exception:
            if '"PASS"' in text or '"status": "PASS"' in text or '"decision": "PASS"' in text:
                decision = "PASS"
            parsed = {"raw": text, "decision": decision, "feedback": text}

        state.last_moderator = parsed

        return AgentResult(
            role=self.role,
            output=parsed,
            llm=resp,
            meta={"decision": decision},
            input_payload=payload,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            raw_output_text=resp.text,
            parsed_output=parsed,
        )