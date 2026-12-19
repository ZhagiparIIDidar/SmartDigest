import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Awaitable, Callable

from backend.app.sources.base import SourceChat, SourceMessage


@dataclass(frozen=True)
class TelegramConfig:
    api_id: int
    api_hash: str
    session_path: str
    message_limit: int = 100


class TelegramSource:
    """Telethon adapter mapped to the common Day News source contract."""

    def __init__(
        self,
        config: TelegramConfig,
        client: Any | None = None,
        runner: Callable[[Awaitable[Any]], Any] | None = None,
    ) -> None:
        self.config = config
        self._client = client
        self._runner = runner or asyncio.run

    def _get_client(self):
        if self._client is None:
            from telethon import TelegramClient

            self._client = TelegramClient(
                self.config.session_path,
                self.config.api_id,
                self.config.api_hash,
            )
        return self._client

    def _ensure_connected(self) -> Any:
        client = self._get_client()
        is_connected = getattr(client, "is_connected", None)
        if callable(is_connected) and not is_connected():
            self._runner(client.start())
        return client

    def list_chats(self) -> list[SourceChat]:
        dialogs = self._runner(self._ensure_connected().get_dialogs())
        return [
            self._map_dialog(dialog)
            for dialog in dialogs
            if getattr(dialog, "is_group", False)
        ]

    def _map_dialog(self, dialog: Any) -> SourceChat:
        entity = getattr(dialog, "entity", dialog)
        avatar = self._runner(
            self._ensure_connected().download_profile_photo(entity, file=bytes)
        )
        return SourceChat(
            id=str(dialog.id),
            name=dialog.name or str(dialog.id),
            source="telegram",
            is_group=True,
            avatar=avatar,
        )

    def get_messages(self, chat_id: str) -> list[SourceMessage]:
        messages = self._runner(
            self._ensure_connected().get_messages(
                int(chat_id), limit=self.config.message_limit
            )
        )
        result = []
        for message in messages:
            text = getattr(message, "message", None) or getattr(message, "text", None)
            if not text or getattr(message, "media", None) is not None:
                continue
            created_at = getattr(message, "date", None)
            if not isinstance(created_at, datetime):
                continue
            result.append(
                SourceMessage(
                    id=f"telegram:{chat_id}:{message.id}",
                    chat_id=chat_id,
                    author=self._author_name(message),
                    text=text,
                    created_at=created_at,
                )
            )
        return result

    @staticmethod
    def _author_name(message: Any) -> str:
        sender = getattr(message, "sender", None)
        if sender is None:
            return str(getattr(message, "sender_id", "unknown"))
        username = getattr(sender, "username", None)
        if username:
            return username
        full_name = " ".join(
            part
            for part in (getattr(sender, "first_name", None), getattr(sender, "last_name", None))
            if part
        )
        return full_name or str(getattr(message, "sender_id", "unknown"))
