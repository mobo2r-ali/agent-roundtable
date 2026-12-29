
import json

import pytest

from agents.base import BrowserProvider
from core.finalization import finalize_roundtable
from core.models import (
    Agent,
    AgentReply,
    AgentStatus,
    RoundRecord,
    RoundtableResult,
)
from core.summary import SummaryGenerator
from core.voting import VoteChoice, VotingService


class FakeProvider(BrowserProvider):
    provider_name = "fake"

    def __init__(self, response):
        self.response = response
        self.prompts = []

    async def ensure_logged_in(self):
        return None

    async def send_message(self, prompt):
        self.prompts.append(prompt)
        if isinstance(self.response, Exception):
            raise self.response
        return self.response


def make_agent(name, response):
    return Agent(
        name=name,
        role="ایجنت آزمایشی",
        provider=FakeProvider(response),
        timeout_seconds=1,
    )


def make_result():
    return RoundtableResult(
        topic="آیا هوش مصنوعی جای برنامه‌نویسان را می‌گیرد؟",
        rounds=[
            RoundRecord(
                round_number=1,
                replies=[
                    AgentReply(
                        agent_name="ایده‌پرداز",
                        round_number=1,
                        content="هوش مصنوعی ابزار کمکی برنامه‌نویسان است.",
                        status=AgentStatus.SUCCEEDED,
                    ),
                    AgentReply(
                        agent_name="منتقد",
                        round_number=1,
                        content="برخی وظایف برنامه‌نویسی خودکار می‌شوند.",
                        status=AgentStatus.SUCCEEDED,
                    ),
                ],
            )
        ],
    )


@pytest.mark.asyncio
async def test_summary_generator_parses_json():
    response = json.dumps({
        "agreements": ["هوش مصنوعی ابزار کمکی است."],
        "disagreements": ["درباره میزان جایگزینی اختلاف نظر وجود دارد."],
        "risks": ["کاهش فرصت برخی وظایف ابتدایی."],
        "recommendation": "یادگیری و سازگاری با ابزارهای هوش مصنوعی ضروری است.",
    }, ensure_ascii=False)

    summarizer = make_agent("جمع‌بندی‌کننده", response)
    summary = await SummaryGenerator(summarizer).generate(make_result())

    assert summary.used_fallback is False
    assert len(summary.agreements) == 1
    assert summary.recommendation.startswith("یادگیری")


@pytest.mark.asyncio
async def test_summary_uses_fallback_when_summarizer_fails():
    summarizer = make_agent(
        "جمع‌بندی‌کننده",
        RuntimeError("provider unavailable"),
    )

    summary = await SummaryGenerator(summarizer).generate(make_result())

    assert summary.used_fallback is True
    assert summary.recommendation
    assert summary.risks


@pytest.mark.asyncio
async def test_voting_counts_yes_no_and_abstain():
    agents = [
        make_agent("A", "YES\nدلیل موافقت"),
        make_agent("B", "NO\nدلیل مخالفت"),
        make_agent("C", "پاسخ نامعتبر"),
    ]

    result = await VotingService().vote(agents, "پیشنهاد آزمایشی")

    assert result.yes_count == 1
    assert result.no_count == 1
    assert result.abstain_count == 1
    assert result.approved is False
    assert result.votes[2].choice is VoteChoice.ABSTAIN


@pytest.mark.asyncio
async def test_finalize_creates_markdown_file(tmp_path):
    agents = [
        make_agent("A", "YES\nموافقم"),
        make_agent("B", "YES\nموافقم"),
    ]
    summarizer = make_agent(
        "جمع‌بندی‌کننده",
        json.dumps({
            "agreements": ["نکته مشترک"],
            "disagreements": [],
            "risks": ["ریسک آزمایشی"],
            "recommendation": "پیشنهاد نهایی آزمایشی",
        }, ensure_ascii=False),
    )

    output = tmp_path / "output" / "minutes.md"

    report = await finalize_roundtable(
        result=make_result(),
        agents=agents,
        summarizer=summarizer,
        output_path=output,
    )

    assert report.output_path == output
    assert output.exists()

    content = output.read_text(encoding="utf-8")
    assert "# صورت‌جلسه میزگرد" in content
    assert "پیشنهاد نهایی آزمایشی" in content
    assert "نتیجه رأی‌گیری" in content
    assert report.voting.approved is True
