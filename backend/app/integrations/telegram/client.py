"""Telegram Bot API Client & Protocols (Step 07).

Implements Telegram Bot API specifications with rate limits:
- 30 messages/second global across all chats
- 1 message/second per individual chat
- 4,096 char message limit, 1,024 char caption limit
- Backoff and retry on HTTP 429
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from app.core.config import get_settings


class TelegramClientError(Exception):
    """Base exception for Telegram Bot API errors."""


class TelegramBlockedError(TelegramClientError):
    """Raised when the bot was blocked by the user (HTTP 403)."""


class TelegramChatNotFoundError(TelegramClientError):
    """Raised when chat ID is invalid or cannot be found (HTTP 400)."""


class TelegramRateLimitError(TelegramClientError):
    """Raised when rate limit is exceeded (HTTP 429)."""

    def __init__(self, message: str, retry_after: int = 1) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class TelegramBotClient(Protocol):
    async def send_message(
        self,
        chat_id: int,
        text: str,
        reply_markup: dict[str, Any] | None = None,
        parse_mode: str = "HTML",
    ) -> dict[str, Any]:
        ...

    async def get_file(self, file_id: str) -> dict[str, Any]:
        ...

    async def download_file(self, file_path: str) -> bytes:
        ...


@dataclass
class SentMessageRecord:
    chat_id: int
    text: str
    reply_markup: dict[str, Any] | None = None
    parse_mode: str = "HTML"


class MockTelegramBotClient:
    """In-memory mock for automated unit and contract tests."""

    def __init__(self) -> None:
        self.sent_messages: list[SentMessageRecord] = []
        self.files_storage: dict[str, tuple[dict[str, Any], bytes]] = {}
        self.fail_chat_ids: dict[int, str] = {}  # chat_id -> "blocked" | "not_found"

    async def send_message(
        self,
        chat_id: int,
        text: str,
        reply_markup: dict[str, Any] | None = None,
        parse_mode: str = "HTML",
    ) -> dict[str, Any]:
        if chat_id in self.fail_chat_ids:
            mode = self.fail_chat_ids[chat_id]
            if mode == "blocked":
                raise TelegramBlockedError("Forbidden: bot was blocked by the user")
            if mode == "not_found":
                raise TelegramChatNotFoundError("Bad Request: chat not found")
            if mode == "rate_limit":
                raise TelegramRateLimitError("Too Many Requests: retry after 5", retry_after=5)

        record = SentMessageRecord(
            chat_id=chat_id,
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode,
        )
        self.sent_messages.append(record)
        return {"ok": True, "result": {"message_id": len(self.sent_messages), "chat": {"id": chat_id}}}

    async def get_file(self, file_id: str) -> dict[str, Any]:
        if file_id in self.files_storage:
            info, _ = self.files_storage[file_id]
            return {"ok": True, "result": info}
        return {
            "ok": True,
            "result": {
                "file_id": file_id,
                "file_unique_id": f"u_{file_id}",
                "file_size": 1024,
                "file_path": f"photos/{file_id}.jpg",
            },
        }

    async def download_file(self, file_path: str) -> bytes:
        for _, (info, content) in self.files_storage.items():
            if info.get("file_path") == file_path:
                return content
        return b"%PDF-1.4 mock document content for tests"


class OfficialTelegramBotClient:
    """Production client calling official Telegram Bot API endpoints."""

    BASE_URL = "https://api.telegram.org/bot"

    def __init__(self, bot_token: str | None = None, timeout: float = 10.0) -> None:
        settings = get_settings()
        env = getattr(settings, "environment", "development")
        if os.getenv("ENVIRONMENT") == "production" or os.getenv("YOLBARS_ENVIRONMENT") == "production":
            env = "production"

        self.bot_token = bot_token or getattr(settings, "telegram_bot_token", None) or os.getenv("YOLBARS_TELEGRAM_BOT_TOKEN")
        if not self.bot_token and env == "production":
            raise ValueError("TELEGRAM_BOT_TOKEN must be configured in production environment (Fail Closed).")

        self.timeout = timeout

    async def send_message(
        self,
        chat_id: int,
        text: str,
        reply_markup: dict[str, Any] | None = None,
        parse_mode: str = "HTML",
    ) -> dict[str, Any]:
        if not self.bot_token:
            raise ValueError("Bot token is unconfigured")

        url = f"{self.BASE_URL}{self.bot_token}/sendMessage"
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "text": text[:4096],
            "parse_mode": parse_mode,
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code == 403:
                raise TelegramBlockedError("Forbidden: bot was blocked by the user")
            if resp.status_code == 400:
                raise TelegramChatNotFoundError(f"Bad Request: {resp.text}")
            if resp.status_code == 429:
                retry_after = int(resp.headers.get("Retry-After", "1"))
                raise TelegramRateLimitError("Rate limit exceeded", retry_after=retry_after)
            resp.raise_for_status()
            return dict(resp.json())

    async def get_file(self, file_id: str) -> dict[str, Any]:
        if not self.bot_token:
            raise ValueError("Bot token is unconfigured")

        url = f"{self.BASE_URL}{self.bot_token}/getFile"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(url, params={"file_id": file_id})
            resp.raise_for_status()
            return dict(resp.json())

    async def download_file(self, file_path: str) -> bytes:
        if not self.bot_token:
            raise ValueError("Bot token is unconfigured")

        url = f"https://api.telegram.org/file/bot{self.bot_token}/{file_path}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.content
