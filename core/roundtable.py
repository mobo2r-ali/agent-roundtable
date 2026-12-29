
"""Asynchronous, browser-provider-agnostic roundtable engine."""
import asyncio
from collections.abc import Sequence

from core.models import (
    Agent,
    AgentReply,
    AgentStatus,
    RoundRecord,
    RoundtableResult,
)


class Roundtable:
    """Runs agents in parallel while isolating responses within each round."""

    def __init__(self, agents: Sequence[Agent], max_rounds: int = 3):
        if not agents:
            raise ValueError("میزگرد باید حداقل یک ایجنت داشته باشد.")
        if max_rounds < 1:
            raise ValueError("تعداد دورها باید حداقل یک باشد.")

        names = [agent.name.casefold() for agent in agents]
        if len(names) != len(set(names)):
            raise ValueError("نام ایجنت‌ها در میزگرد باید یکتا باشد.")

        self.agents = list(agents)
        self.max_rounds = max_rounds

    async def run(self, topic: str) -> RoundtableResult:
        topic = topic.strip()
        if not topic:
            raise ValueError("موضوع میزگرد نمی‌تواند خالی باشد.")

        result = RoundtableResult(topic=topic)
        history = []

        for round_number in range(1, self.max_rounds + 1):
            # هر ایجنت فقط تاریخچه دورهای قبلی را می‌بیند.
            prior_history = tuple(history)

            tasks = [
                self._run_one(agent, topic, round_number, prior_history)
                for agent in self.agents
            ]

            replies = await asyncio.gather(*tasks)

            round_record = RoundRecord(
                round_number=round_number,
                replies=replies,
            )
            result.rounds.append(round_record)

            successes = [
                reply for reply in replies
                if reply.status is AgentStatus.SUCCEEDED
            ]

            if not successes:
                result.stopped_reason = (
                    f"تمام ایجنت‌ها در دور {round_number} ناموفق بودند."
                )
                break

            # پاسخ‌های این دور فقط بعد از پایان همه ایجنت‌ها
            # به تاریخچه اضافه می‌شوند.
            history.append(round_record)

        return result

    async def _run_one(
        self,
        agent,
        topic,
        round_number,
        prior_history,
    ):
        prompt = self._build_prompt(
            agent, topic, round_number, prior_history
        )

        try:
            response = await asyncio.wait_for(
                agent.provider.send_message(prompt),
                timeout=agent.timeout_seconds,
            )

            if not isinstance(response, str) or not response.strip():
                raise ValueError("پاسخ ایجنت خالی یا نامعتبر بود.")

            return AgentReply(
                agent_name=agent.name,
                round_number=round_number,
                content=response.strip(),
                status=AgentStatus.SUCCEEDED,
            )

        except asyncio.TimeoutError:
            return AgentReply(
                agent_name=agent.name,
                round_number=round_number,
                content="",
                status=AgentStatus.TIMED_OUT,
                error="مهلت زمانی ایجنت تمام شد.",
            )

        except Exception as exc:
            return AgentReply(
                agent_name=agent.name,
                round_number=round_number,
                content="",
                status=AgentStatus.FAILED,
                error=f"{type(exc).__name__}: {exc}",
            )

    @staticmethod
    def _build_prompt(
        agent,
        topic,
        round_number,
        prior_history,
    ):
        lines = [
            "شما یکی از اعضای یک میزگرد چندایجنتی هستید.",
            f"موضوع میزگرد: {topic}",
            f"نام شما: {agent.name}",
            f"نقش شما: {agent.role}",
            f"شماره دور: {round_number}",
            "",
        ]

        if prior_history:
            lines.append("پاسخ‌های دورهای قبلی:")

            for record in prior_history:
                lines.append(f"--- دور {record.round_number} ---")

                for reply in record.replies:
                    if reply.status is AgentStatus.SUCCEEDED:
                        lines.append(
                            f"{reply.agent_name}: {reply.content}"
                        )
        else:
            lines.append(
                "این دور اول است؛ هنوز پاسخی از ایجنت‌های دیگر وجود ندارد."
            )

        lines.extend([
            "",
            "با توجه به نقش خود پاسخ دهید.",
            "پاسخ‌های ایجنت‌های دور جاری در اختیار شما نیستند.",
        ])

        return "\n".join(lines)
