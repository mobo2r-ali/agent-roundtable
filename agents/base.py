"""Browser-based provider contracts.

No credentials are accepted by this interface. Authentication is performed
manually by the user in a visible browser session.
"""
from __future__ import annotations

from abc import ABC, abstractmethod


class BrowserProvider(ABC):
    """Base contract for providers that interact with AI websites via browser."""

    provider_name: str

    @abstractmethod
    async def ensure_logged_in(self) -> None:
        """Open/check the visible browser session and wait for manual sign-in.

        Implementations must never request or accept email/password/OTP values.
        """

    @abstractmethod
    async def send_message(self, prompt: str) -> str:
        """Send a prompt through the website UI and return its response."""
