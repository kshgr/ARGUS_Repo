from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Protocol

from backend.schemas import UsageStats
from backend.llm_client import UnifiedLLMClient, LLMResponse


class Agent(Protocol):
    name: str
    role: str
    def run(self, state: Any) -> Any: ...


@dataclass
class PromptSpec:
    system: str
    user: str
    force_json: bool = False
    json_schema: Optional[Dict[str, Any]] = None
    schema_name: str = "output"


@dataclass
class AgentResult:
    role: str
    output: Any
    llm: LLMResponse
    meta: Dict[str, Any] = field(default_factory=dict)

    # new trace/debug fields
    input_payload: Optional[Dict[str, Any]] = None
    system_prompt: Optional[str] = None
    user_prompt: Optional[str] = None
    raw_output_text: Optional[str] = None
    parsed_output: Optional[Any] = None


def _safe_json(obj: Any) -> str:
    import json
    try:
        return json.dumps(obj, ensure_ascii=False, indent=2, default=str)
    except Exception:
        return str(obj)


class _SafeDict(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def render_prompt(template: str, payload: Dict[str, Any]) -> str:
    ctx: Dict[str, Any] = {**payload}
    ctx["payload"] = _safe_json(payload)
    return template.format_map(_SafeDict(ctx))


def usage_from_llm(resp: LLMResponse) -> UsageStats:
    u = resp.usage
    return UsageStats(
        prompt_tokens=u.prompt_tokens,
        completion_tokens=u.completion_tokens,
        total_tokens=u.total_tokens,
        latency_ms=resp.latency_ms,
    )


class BaseLLMAgent:
    def __init__(self, *, name: str, role: str, llm: UnifiedLLMClient, prompt: PromptSpec):
        self.name = name
        self.role = role
        self.llm = llm
        self.prompt = prompt

    def _call(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
        return self.llm.call_text(
            role=self.role,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            force_json=self.prompt.force_json,
            json_schema=self.prompt.json_schema,
            schema_name=self.prompt.schema_name,
        )