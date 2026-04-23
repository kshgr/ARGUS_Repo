# backend/agents/registry.py
from __future__ import annotations
from dataclasses import dataclass
from backend.agents.base import Agent

@dataclass
class AgentRegistry:
    generator: Agent
    critic: Agent
    refiner: Agent
    aggregator: Agent
    moderator: Agent