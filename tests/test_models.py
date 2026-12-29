import pytest

from core.models import Agent, AgentReply, AgentStatus, RoundRecord
from core.registry import AgentRegistry


class DummyBrowserProvider:
    provider_name = "dummy"


def make_agent(name="Gemini-1", role="ایده‌پرداز"):
    return Agent(name=name, role=role, provider=DummyBrowserProvider())


def test_agent_strips_name_and_role():
    agent = make_agent("  Gemini  ", "  منتقد  ")
    assert agent.name == "Gemini"
    assert agent.role == "منتقد"
    assert agent.timeout_seconds == 120.0


@pytest.mark.parametrize("name,role", [("", "منتقد"), ("Gemini", "")])
def test_agent_rejects_empty_name_or_role(name, role):
    with pytest.raises(ValueError):
        make_agent(name, role)


def test_agent_rejects_non_positive_timeout():
    with pytest.raises(ValueError):
        Agent("A", "نقش", DummyBrowserProvider(), timeout_seconds=0)


def test_registry_rejects_duplicate_names_case_insensitively():
    registry = AgentRegistry()
    registry.add(make_agent("Gemini"))
    with pytest.raises(ValueError, match="از قبل وجود دارد"):
        registry.add(make_agent("gemini"))


def test_registry_get_and_all():
    registry = AgentRegistry()
    agent = make_agent()
    registry.add(agent)
    assert registry.get(" GEMINI-1 ") is agent
    assert registry.all() == [agent]
    assert len(registry) == 1


def test_round_models():
    reply = AgentReply("Gemini", 1, "پاسخ")
    record = RoundRecord(1, [reply])
    assert reply.status is AgentStatus.SUCCEEDED
    assert record.replies[0].content == "پاسخ"
