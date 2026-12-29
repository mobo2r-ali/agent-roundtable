"""Agent registry and validation."""
from __future__ import annotations

from core.models import Agent


class AgentRegistry:
    def __init__(self) -> None:
        self._agents: dict[str, Agent] = {}

    def add(self, agent: Agent) -> None:
        key = agent.name.casefold()
        if key in self._agents:
            raise ValueError(f"ایجنتی با نام «{agent.name}» از قبل وجود دارد.")
        self._agents[key] = agent

    def get(self, name: str) -> Agent:
        try:
            return self._agents[name.strip().casefold()]
        except KeyError as exc:
            raise KeyError(f"ایجنت «{name}» پیدا نشد.") from exc

    def all(self) -> list[Agent]:
        return list(self._agents.values())

    def __len__(self) -> int:
        return len(self._agents)
