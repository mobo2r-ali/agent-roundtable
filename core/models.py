
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agents.base import BrowserProvider


class AgentStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    TIMED_OUT = "timed_out"


@dataclass(slots=True)
class Agent:
    name: str
    role: str
    provider: "BrowserProvider"
    timeout_seconds: float = 120.0

    def __post_init__(self):
        self.name = self.name.strip()
        self.role = self.role.strip()

        if not self.name:
            raise ValueError("نام ایجنت نمی‌تواند خالی باشد.")

        if not self.role:
            raise ValueError("نقش ایجنت نمی‌تواند خالی باشد.")

        if self.timeout_seconds <= 0:
            raise ValueError("مهلت زمانی باید بیشتر از صفر باشد.")


@dataclass(slots=True)
class AgentReply:
    agent_name: str
    round_number: int
    content: str
    status: AgentStatus = AgentStatus.SUCCEEDED
    error: str | None = None


@dataclass(slots=True)
class RoundRecord:
    round_number: int
    replies: list[AgentReply] = field(default_factory=list)


@dataclass(slots=True)
class RoundtableResult:
    topic: str
    rounds: list[RoundRecord] = field(default_factory=list)
    stopped_reason: str | None = None

    @property
    def successful_replies(self):
        return [
            reply
            for round_record in self.rounds
            for reply in round_record.replies
            if reply.status is AgentStatus.SUCCEEDED
        ]
