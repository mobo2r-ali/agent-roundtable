
import asyncio
import pytest

from core.models import Agent, AgentStatus
from core.roundtable import Roundtable


class FakeProvider:
    provider_name = "fake"

    def __init__(self, responder):
        self.responder = responder
        self.prompts = []

    async def ensure_logged_in(self):
        return None

    async def send_message(self, prompt):
        self.prompts.append(prompt)
        return await self.responder(prompt)


def make_agent(name, role, provider, timeout=0.2):
    return Agent(name, role, provider, timeout)


@pytest.mark.asyncio
async def test_agents_run_in_parallel():
    started = 0
    all_started = asyncio.Event()

    async def responder(prompt):
        nonlocal started
        started += 1
        if started == 2:
            all_started.set()
        await asyncio.wait_for(all_started.wait(), timeout=0.1)
        return "پاسخ"

    agents = [
        make_agent("A", "ایده‌پرداز", FakeProvider(responder)),
        make_agent("B", "منتقد", FakeProvider(responder)),
    ]

    result = await Roundtable(agents, 1).run("موضوع")

    assert all(
        r.status is AgentStatus.SUCCEEDED
        for r in result.rounds[0].replies
    )


@pytest.mark.asyncio
async def test_previous_round_history_is_visible():
    calls = {"a": 0, "b": 0}

    async def responder_a(prompt):
        calls["a"] += 1
        return f"پاسخ A دور {calls['a']}"

    async def responder_b(prompt):
        calls["b"] += 1
        return f"پاسخ B دور {calls['b']}"

    pa, pb = FakeProvider(responder_a), FakeProvider(responder_b)

    agents = [
        make_agent("A", "ایده‌پرداز", pa),
        make_agent("B", "منتقد", pb),
    ]

    await Roundtable(agents, 2).run("موضوع")

    assert "پاسخ B دور 1" not in pa.prompts[0]
    assert "پاسخ A دور 1" not in pb.prompts[0]
    assert "پاسخ A دور 1" in pa.prompts[1]
    assert "پاسخ B دور 1" in pa.prompts[1]


@pytest.mark.asyncio
async def test_timeout_does_not_stop_other_agents():
    async def slow(prompt):
        await asyncio.sleep(0.2)
        return "دیر"

    async def quick(prompt):
        return "به‌موقع"

    agents = [
        make_agent("کند", "نقش", FakeProvider(slow), 0.02),
        make_agent("سریع", "نقش", FakeProvider(quick)),
    ]

    result = await Roundtable(agents, 2).run("موضوع")

    assert result.rounds[0].replies[0].status is AgentStatus.TIMED_OUT
    assert result.rounds[0].replies[1].status is AgentStatus.SUCCEEDED
    assert len(result.rounds) == 2


@pytest.mark.asyncio
async def test_all_fail_stops_roundtable():
    async def fail(prompt):
        raise RuntimeError("خطای آزمایشی")

    agents = [
        make_agent("A", "نقش", FakeProvider(fail))
    ]

    result = await Roundtable(agents, 4).run("موضوع")

    assert len(result.rounds) == 1
    assert result.rounds[0].replies[0].status is AgentStatus.FAILED
    assert result.stopped_reason is not None
