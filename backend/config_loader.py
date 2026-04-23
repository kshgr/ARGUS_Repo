from __future__ import annotations

import copy
from typing import Any, Dict, Optional

import yaml

from backend.agents.aggregator import AggregatorAgent
from backend.agents.base import PromptSpec
from backend.agents.critic import CriticAgent
from backend.agents.generator import GeneratorAgent
from backend.agents.judge import JudgeAgent
from backend.agents.moderator import ModeratorAgent
from backend.agents.refiner import RefinerAgent
from backend.agents.registry import AgentRegistry
from backend.llm_client import UnifiedLLMClient

Json = Dict[str, Any]


def _deep_merge(a: Json, b: Json) -> Json:
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        if k in out and isinstance(out[k], dict) and isinstance(v, dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_experiment_config(path: str, overrides: Optional[Json] = None) -> Json:
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    if overrides:
        cfg = _deep_merge(cfg, overrides)
    return cfg


def validate_experiment_config(cfg: Json) -> None:
    if "llm" not in cfg or "roles" not in cfg.get("llm", {}):
        raise ValueError("Config missing llm.roles")

    if "prompts" not in cfg:
        raise ValueError("Config missing prompts")

    required_agents = ["generator", "critic", "refiner", "aggregator", "moderator", "judge"]
    for a in required_agents:
        if a not in cfg["prompts"]:
            raise ValueError(f"Config missing prompts.{a}")
        if "system" not in cfg["prompts"][a]:
            raise ValueError(f"Config prompts.{a} missing system")
        if "user" not in cfg["prompts"][a]:
            raise ValueError(f"Config prompts.{a} missing user")

    roles = cfg["llm"]["roles"]
    for role_name in ["generator", "critic", "refiner", "aggregator", "moderator", "judge"]:
        if role_name not in roles:
            raise ValueError(f"Config missing llm.roles.{role_name}")


def build_llm(cfg: Json) -> UnifiedLLMClient:
    return UnifiedLLMClient(cfg)


def _prompt_spec(prompt_cfg: Json, role_cfg: Optional[Json] = None) -> PromptSpec:
    role_cfg = role_cfg or {}
    force_json = bool(prompt_cfg.get("force_json", role_cfg.get("structured_output", False)))
    return PromptSpec(
        system=str(prompt_cfg.get("system", "")),
        user=str(prompt_cfg.get("user", "")),
        force_json=force_json,
        json_schema=prompt_cfg.get("json_schema"),
        schema_name=str(prompt_cfg.get("schema_name", "output")),
    )


def build_agents(cfg: Json) -> AgentRegistry:
    llm = build_llm(cfg)

    prompts = cfg.get("prompts", {})
    roles = cfg.get("llm", {}).get("roles", {})

    gen = GeneratorAgent(llm=llm, prompt=_prompt_spec(prompts["generator"], roles.get("generator")))
    critic = CriticAgent(llm=llm, prompt=_prompt_spec(prompts["critic"], roles.get("critic")))
    refiner = RefinerAgent(llm=llm, prompt=_prompt_spec(prompts["refiner"], roles.get("refiner")))
    agg = AggregatorAgent(llm=llm, prompt=_prompt_spec(prompts["aggregator"], roles.get("aggregator")))
    mod = ModeratorAgent(llm=llm, prompt=_prompt_spec(prompts["moderator"], roles.get("moderator")))

    return AgentRegistry(generator=gen, critic=critic, refiner=refiner, aggregator=agg, moderator=mod)


def build_judge_agent(cfg: Json) -> JudgeAgent:
    llm = build_llm(cfg)
    prompts = cfg.get("prompts", {})
    roles = cfg.get("llm", {}).get("roles", {})
    return JudgeAgent(llm=llm, prompt=_prompt_spec(prompts["judge"], roles.get("judge")))