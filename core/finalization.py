
"""Coordinates summary, voting, and Markdown export."""
from dataclasses import dataclass
from pathlib import Path

from core.models import Agent, RoundtableResult
from core.summary import Summary, SummaryGenerator
from core.voting import (
    Vote,
    VoteChoice,
    VotingResult,
    VotingService,
)
from core.minutes import render_minutes, save_minutes


@dataclass(slots=True)
class FinalReport:
    summary: Summary
    voting: VotingResult
    markdown: str
    output_path: Path | None = None


async def finalize_roundtable(
    result: RoundtableResult,
    agents: list[Agent],
    summarizer: Agent | None = None,
    output_path: str | Path = "minutes.md",
    summary_timeout: float = 120.0,
    voting_timeout: float = 120.0,
) -> FinalReport:
    summary = await SummaryGenerator(
        summarizer=summarizer,
        timeout_seconds=summary_timeout,
    ).generate(result)

    if summary.used_fallback:
        # Never ask agents to vote on a generic fallback message.
        voting = VotingResult(
            votes=[
                Vote(
                    agent_name=agent.name,
                    choice=VoteChoice.ABSTAIN,
                    reason=(
                        "رأی‌گیری انجام نشد؛ "
                        "پیشنهاد معتبر از جمع‌بندی‌کننده دریافت نشد."
                    ),
                )
                for agent in agents
            ]
        )
    else:
        voting = await VotingService(
            timeout_seconds=voting_timeout,
        ).vote(
            agents=agents,
            proposal=summary.recommendation,
        )

    markdown = render_minutes(result, summary, voting)
    saved_path = save_minutes(markdown, output_path)

    return FinalReport(
        summary=summary,
        voting=voting,
        markdown=markdown,
        output_path=saved_path,
    )
