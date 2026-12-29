
"""Gemini Web adapter using a visible Playwright browser.

No API calls, credentials, CAPTCHA automation, or automated login.
Multiple providers can share one GeminiBrowserSession and use separate tabs.
"""

import asyncio
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from playwright.async_api import (
    TimeoutError as PlaywrightTimeoutError,
    async_playwright,
)

from agents.base import BrowserProvider

load_dotenv()


class GeminiBrowserError(RuntimeError):
    """A readable error raised by the Gemini browser adapter."""


@dataclass(frozen=True, slots=True)
class GeminiSelectors:
    """Configurable selectors for the Gemini web interface."""

    chat_input: str = "rich-textarea [contenteditable='true']"
    model_response: str = "model-response"

    @classmethod
    def from_environment(cls):
        defaults = cls()
        return cls(
            chat_input=os.getenv(
                "GEMINI_CHAT_INPUT_SELECTOR",
                defaults.chat_input,
            ),
            model_response=os.getenv(
                "GEMINI_RESPONSE_SELECTOR",
                defaults.model_response,
            ),
        )


@dataclass(frozen=True, slots=True)
class GeminiBrowserConfig:
    user_data_dir: Path = Path("sessions/gemini")
    url: str = "https://gemini.google.com/app"
    navigation_timeout_ms: int = 60_000
    response_timeout_seconds: float = 120.0
    stable_checks: int = 3
    stable_interval_seconds: float = 0.8


class GeminiBrowserSession:
    """One persistent Chromium context shared by multiple agent tabs."""

    def __init__(
        self,
        config: GeminiBrowserConfig | None = None,
    ):
        self.config = config or GeminiBrowserConfig()

        self._playwright = None
        self._context = None

        self._start_lock = asyncio.Lock()
        self._login_lock = asyncio.Lock()

    async def start(self):
        """Start visible Chromium using a persistent local profile."""

        async with self._start_lock:
            if self._context is not None:
                return

            self.config.user_data_dir.mkdir(
                parents=True,
                exist_ok=True,
            )

            try:
                self._playwright = await async_playwright().start()

                self._context = (
                    await self._playwright.chromium.launch_persistent_context(
                        user_data_dir=str(self.config.user_data_dir),
                        headless=False,
                    )
                )

            except Exception as exc:
                if self._playwright is not None:
                    try:
                        await self._playwright.stop()
                    except Exception:
                        pass
                    finally:
                        self._playwright = None

                message = str(exc).lower()

                if (
                    "libnspr4.so" in message
                    or "targetclosederror" in message
                    or "shared libraries" in message
                ):
                    raise GeminiBrowserError(
                        "Chromium اجرا نشد. احتمالاً وابستگی‌های "
                        "سیستمی Playwright نصب نیستند.\n"
                        "این دستورات را اجرا کن:\n"
                        "python -m playwright install chromium\n"
                        "python -m playwright install-deps chromium"
                    ) from exc

                raise GeminiBrowserError(
                    f"اجرای مرورگر ناموفق بود: {exc}"
                ) from exc

    async def new_page(self):
        await self.start()

        page = await self._context.new_page()
        page.set_default_navigation_timeout(
            self.config.navigation_timeout_ms
        )

        await page.goto(
            self.config.url,
            wait_until="domcontentloaded",
        )

        return page

    async def ensure_logged_in(
        self,
        page,
        selectors: GeminiSelectors,
    ):
        """Wait for the user to complete login manually."""

        async with self._login_lock:
            input_locator = page.locator(selectors.chat_input)

            try:
                await input_locator.wait_for(
                    state="visible",
                    timeout=5_000,
                )
                return

            except PlaywrightTimeoutError:
                pass

            print("\n" + "=" * 60)
            print("ورود دستی به Gemini لازم است.")
            print("۱. در مرورگر بازشده وارد حساب مخصوص پروژه شو.")
            print("۲. اگر بررسی امنیتی یا CAPTCHA نمایش داده شد،")
            print("   خودت آن را در مرورگر تکمیل کن.")
            print("۳. وقتی صفحه چت Gemini آماده شد، به ترمینال برگرد.")
            print("=" * 60)

            try:
                await asyncio.to_thread(
                    input,
                    "پس از آماده‌شدن صفحه چت، Enter را بزن: ",
                )
            except EOFError as exc:
                raise GeminiBrowserError(
                    "ورود دستی نیاز به ترمینال تعاملی دارد."
                ) from exc

            try:
                await input_locator.wait_for(
                    state="visible",
                    timeout=self.config.navigation_timeout_ms,
                )
            except PlaywrightTimeoutError as exc:
                raise GeminiBrowserError(
                    "کادر پیام Gemini پیدا نشد. "
                    "ورود را بررسی کن و در صورت تغییر رابط سایت، "
                    "سلکتورها را تنظیم کن."
                ) from exc

    async def close(self):
        """Close the browser and release the persistent profile lock."""

        if self._context is not None:
            await self._context.close()
            self._context = None

        if self._playwright is not None:
            await self._playwright.stop()
            self._playwright = None


class GeminiBrowserProvider(BrowserProvider):
    """Send and receive messages through Gemini's visible web UI."""

    provider_name = "gemini-browser"

    def __init__(
        self,
        session: GeminiBrowserSession | None = None,
        selectors: GeminiSelectors | None = None,
    ):
        self.session = session or GeminiBrowserSession()
        self.selectors = selectors or GeminiSelectors.from_environment()

        self._page = None
        self._page_lock = asyncio.Lock()

    async def ensure_logged_in(self):
        if self._page is None:
            self._page = await self.session.new_page()

        await self.session.ensure_logged_in(
            self._page,
            self.selectors,
        )

    async def send_message(self, prompt: str) -> str:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("پیام ارسالی به Gemini خالی است.")

        # A provider owns one tab. Do not send overlapping messages to it.
        async with self._page_lock:
            await self.ensure_logged_in()

            page = self._page
            input_locator = page.locator(self.selectors.chat_input)
            responses = page.locator(self.selectors.model_response)

            # Count existing model responses before sending.
            # Text equality is deliberately NOT used to identify new replies.
            previous_count = await responses.count()

            await input_locator.fill(prompt)
            await input_locator.press("Enter")

            new_response_index = await self._wait_for_new_response(
                responses,
                previous_count,
            )

            response_locator = responses.nth(new_response_index)

            await response_locator.wait_for(state="visible")

            return await self._wait_for_complete_text(response_locator)

    async def _wait_for_new_response(
        self,
        responses,
        previous_count: int,
    ) -> int:
        """Wait until Gemini adds a new response element."""

        deadline = (
            time.monotonic()
            + self.session.config.response_timeout_seconds
        )

        while time.monotonic() < deadline:
            current_count = await responses.count()

            if current_count > previous_count:
                return previous_count

            await asyncio.sleep(0.25)

        raise GeminiBrowserError(
            "پاسخ جدید Gemini در زمان مجاز ظاهر نشد. "
            "سلکتور پاسخ یا وضعیت صفحه را بررسی کن."
        )

    async def _wait_for_complete_text(self, response_locator) -> str:
        """Wait for response text to stop changing after a new node appears.

        The response-count increment identifies the new answer.
        Text stability is used only to avoid returning a truncated answer.
        """

        deadline = (
            time.monotonic()
            + self.session.config.response_timeout_seconds
        )

        previous_text = None
        stable_count = 0

        while time.monotonic() < deadline:
            if hasattr(response_locator, "locator"):
                content_locator = response_locator.locator(
                    "model-response-content"
                )
                if await content_locator.count():
                    text = await content_locator.inner_text()
                else:
                    text = await response_locator.inner_text()
            else:
                text = await response_locator.inner_text()

            if text and text == previous_text:
                stable_count += 1
            elif text:
                stable_count = 0

            if text and stable_count >= (
                self.session.config.stable_checks - 1
            ):
                cleaned = self._clean_response_text(text)

                if cleaned:
                    return cleaned

            previous_text = text
            await asyncio.sleep(
                self.session.config.stable_interval_seconds
            )

        raise GeminiBrowserError(
            "متن پاسخ Gemini کامل یا پایدار نشد. "
            "ممکن است پاسخ ناقص مانده باشد."
        )

    async def close(self):
        """Close this provider's tab."""

        if self._page is not None:
            await self._page.close()
            self._page = None

    @staticmethod
    def _clean_response_text(text: str) -> str:
        """Remove visible Gemini UI labels from extracted response text."""
        lines = text.strip().splitlines()

        while lines and lines[0].strip().casefold() in {
            "gemini said",
        }:
            lines.pop(0)

        return "\n".join(lines).strip()
