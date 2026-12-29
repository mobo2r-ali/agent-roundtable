
import pytest

from agents.gemini_browser import (
    GeminiBrowserConfig,
    GeminiBrowserProvider,
)


class FakeResponse:
    def __init__(self, texts, always_change=False):
        self.texts = list(texts)
        self.index = 0
        self.always_change = always_change

    async def wait_for(self, state="visible", timeout=None):
        return None

    async def inner_text(self):
        if self.always_change:
            self.index += 1
            return f"Changing response {self.index}"

        if self.index < len(self.texts):
            text = self.texts[self.index]
            self.index += 1
            return text

        return self.texts[-1] if self.texts else ""


class FakeResponses:
    def __init__(self, initial=None):
        self.items = list(initial or [])

    async def count(self):
        return len(self.items)

    def nth(self, index):
        return self.items[index]


class FakeInput:
    def __init__(self, responses, new_response=None):
        self.responses = responses
        self.new_response = new_response
        self.filled_text = None
        self.pressed_key = None

    async def wait_for(self, state="visible", timeout=None):
        return None

    async def fill(self, text):
        self.filled_text = text

    async def press(self, key):
        self.pressed_key = key
        if self.new_response is not None:
            self.responses.items.append(self.new_response)


class FakePage:
    def __init__(self, input_locator, responses):
        self.input_locator = input_locator
        self.responses = responses

    def locator(self, selector):
        if selector == "fake-input":
            return self.input_locator
        if selector == "fake-response":
            return self.responses
        raise AssertionError(f"Unexpected selector: {selector}")


class FakeSession:
    def __init__(self, config):
        self.config = config
        self.login_checked = False

    async def ensure_logged_in(self, page, selectors):
        self.login_checked = True


def make_provider(
    response_texts=None,
    add_response=True,
    response_timeout=0.05,
):
    config = GeminiBrowserConfig(
        response_timeout_seconds=response_timeout,
        stable_checks=3,
        stable_interval_seconds=0.001,
    )

    session = FakeSession(config)

    previous_response = FakeResponse(["Previous answer"])
    new_response = (
        FakeResponse(response_texts)
        if add_response and response_texts is not None
        else None
    )

    responses = FakeResponses([previous_response])
    input_locator = FakeInput(responses, new_response)

    page = FakePage(input_locator, responses)

    provider = GeminiBrowserProvider(session=session)
    provider._page = page

    # Override selectors for the fake page.
    from agents.gemini_browser import GeminiSelectors

    provider.selectors = GeminiSelectors(
        chat_input="fake-input",
        model_response="fake-response",
    )

    return provider, session, input_locator


@pytest.mark.asyncio
async def test_send_message_returns_new_response():
    provider, session, input_locator = make_provider(
        response_texts=["اتصال برقرار است"]
    )

    answer = await provider.send_message("سلام Gemini")

    assert answer == "اتصال برقرار است"
    assert input_locator.filled_text == "سلام Gemini"
    assert input_locator.pressed_key == "Enter"
    assert session.login_checked is True


@pytest.mark.asyncio
async def test_identical_response_is_detected_as_new_response():
    provider, _, _ = make_provider(
        response_texts=["Previous answer"]
    )

    answer = await provider.send_message("Repeat the same answer")

    assert answer == "Previous answer"


@pytest.mark.asyncio
async def test_empty_prompt_raises_value_error():
    provider, _, _ = make_provider()

    with pytest.raises(ValueError, match="خالی است"):
        await provider.send_message("   ")


@pytest.mark.asyncio
async def test_missing_new_response_raises_timeout():
    provider, _, _ = make_provider(
        add_response=False,
        response_timeout=0.01,
    )

    with pytest.raises(RuntimeError, match="پاسخ جدید Gemini"):
        await provider.send_message("Hello")


@pytest.mark.asyncio
async def test_unstable_response_raises_timeout():
    config = GeminiBrowserConfig(
        response_timeout_seconds=0.02,
        stable_checks=3,
        stable_interval_seconds=0.001,
    )

    session = FakeSession(config)

    previous_response = FakeResponse(["Previous answer"])
    new_response = FakeResponse([], always_change=True)

    responses = FakeResponses([previous_response])
    input_locator = FakeInput(responses, new_response)
    page = FakePage(input_locator, responses)

    provider = GeminiBrowserProvider(session=session)
    provider._page = page

    from agents.gemini_browser import GeminiSelectors

    provider.selectors = GeminiSelectors(
        chat_input="fake-input",
        model_response="fake-response",
    )

    with pytest.raises(RuntimeError, match="پایدار نشد"):
        await provider.send_message("Give me an answer")
