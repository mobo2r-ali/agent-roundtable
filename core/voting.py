
"""Parallel voting for roundtable agents."""
import asyncio
import re
from dataclasses import dataclass
from enum import Enum

from core.models import Agent


class VoteChoice(str, Enum):
    YES = "yes"
    NO = "no"
    ABSTAIN = "abstain"


@dataclass(slots=True)
class Vote:
    agent_name: str
    choice: VoteChoice
    reason: str = ""
    error: str | None = None


@dataclass(slots=True)
class VotingResult:
    votes: list[Vote]

    @property
    def yes_count(self) -> int:
        return sum(v.choice is VoteChoice.YES for v in self.votes)

    @property
    def no_count(self) -> int:
        return sum(v.choice is VoteChoice.NO for v in self.votes)

    @property
    def abstain_count(self) -> int:
        return sum(v.choice is VoteChoice.ABSTAIN for v in self.votes)

    @property
    def total_votes(self) -> int:
        return len(self.votes)

    @property
    def approved(self) -> bool:
        if self.total_votes == 0:
            return False
        return self.yes_count > self.total_votes / 2


class VotingService:
    def __init__(self, timeout_seconds: float = 120.0):
        if timeout_seconds <= 0:
            raise ValueError("مهلت رأی‌گیری باید بیشتر از صفر باشد.")

        self.timeout_seconds = timeout_seconds

    async def vote(
        self,
        agents: list[Agent],
        proposal: str,
    ) -> VotingResult:
        if not proposal.strip():
            raise ValueError("پیشنهاد برای رأی‌گیری خالی است.")

        votes = await asyncio.gather(
            *(self._collect_one(agent, proposal) for agent in agents)
        )

        return VotingResult(votes=votes)

    async def _collect_one(self, agent: Agent, proposal: str) -> Vote:
        prompt = f"""
شما عضو یک میزگرد هستید و باید درباره پیشنهاد نهایی رأی بدهید.

پیشنهاد:
{proposal}

در خط اول فقط یکی از این دو کلمه را بنویس:
YES
NO

در خط بعد دلیل کوتاه رأی خود را بنویس.
اگر اطلاعات کافی برای تصمیم ندارید، به جای آن بنویس:
ABSTAIN
""".strip()

        try:
            response = await asyncio.wait_for(
                self._ask(agent, prompt),
                timeout=min(self.timeout_seconds, agent.timeout_seconds),
            )

            if not isinstance(response, str) or not response.strip():
                raise ValueError("پاسخ رأی خالی است.")

            return self._parse_vote(agent.name, response)

        except asyncio.TimeoutError:
            return Vote(
                agent_name=agent.name,
                choice=VoteChoice.ABSTAIN,
                error="مهلت رأی‌گیری به پایان رسید.",
            )

        except Exception as exc:
            return Vote(
                agent_name=agent.name,
                choice=VoteChoice.ABSTAIN,
                error=f"{type(exc).__name__}: {exc}",
            )

    @staticmethod
    async def _ask(agent: Agent, prompt: str) -> str:
        await agent.provider.ensure_logged_in()
        return await agent.provider.send_message(prompt)

    @staticmethod
    def _parse_vote(agent_name: str, response: str) -> Vote:
        lines = [
            line.strip()
            for line in response.strip().splitlines()
            if line.strip()
        ]

        # Ignore known UI labels and locate the first valid vote line.
        vote_index = None
        choice = None

        for index, line in enumerate(lines):
            if line.casefold() == "gemini said":
                continue

            match = re.match(
                r"^(YES|NO|ABSTAIN)\b",
                line.upper(),
            )

            if match:
                vote_index = index
                choice = VoteChoice(match.group(1).lower())
                break

        if vote_index is None or choice is None:
            return Vote(
                agent_name=agent_name,
                choice=VoteChoice.ABSTAIN,
                reason=response.strip(),
                error="فرمت رأی معتبر نبود.",
            )

        reason = "\n".join(lines[vote_index + 1:]).strip()

        return Vote(
            agent_name=agent_name,
            choice=choice,
            reason=reason,
        )
