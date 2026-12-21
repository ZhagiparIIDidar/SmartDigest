import asyncio
import threading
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

    source_name = "telegram"

    def __init__(
        self,
        config: TelegramConfig,
        client: Any | None = None,
        runner: Callable[[Awaitable[Any]], Any] | None = None,
    ) -> None:
        self.config = config
        self._client = client
        self._runner = runner or _PersistentLoopRunner()
        self._pending_phone: str | None = None
        self._pending_phone_code_hash: str | None = None
        self._user_sources: dict[int, "TelegramSource"] = {}

    def for_user(self, user_id: int) -> "TelegramSource":
        if user_id not in self._user_sources:
            base = self.config.session_path
            session_path = f"{base}-user-{user_id}"
            self._user_sources[user_id] = TelegramSource(
                TelegramConfig(
                    api_id=self.config.api_id,
                    api_hash=self.config.api_hash,
                    session_path=session_path,
                    message_limit=self.config.message_limit,
                )
            )
        return self._user_sources[user_id]

    def _get_client(self):
        if self._client is None:
            from telethon import TelegramClient

            self._client = TelegramClient(
                self.config.session_path,
                self.config.api_id,
                self.config.api_hash,
            )
        return self._client

    async def _ensure_connected(self) -> Any:
        client = self._get_client()
        is_connected = getattr(client, "is_connected", None)
        if callable(is_connected) and not is_connected():
            connect = getattr(client, "connect", None)
            if connect is not None:
                await connect()
            else:
                await client.start()
        is_authorized = getattr(client, "is_user_authorized", None)
        if callable(is_authorized) and not await is_authorized():
            raise RuntimeError("Telegram не подключён. Сначала пройдите авторизацию.")
        return client

    def auth_status(self) -> bool:
        return self._runner(self._auth_status())

    async def _auth_status(self) -> bool:
        client = self._get_client()
        connect = getattr(client, "connect", None)
        if connect is not None:
            await connect()
        is_authorized = getattr(client, "is_user_authorized", None)
        return bool(await is_authorized()) if callable(is_authorized) else True

    def request_code(self, phone: str) -> None:
        self._runner(self._request_code(phone))

    async def _request_code(self, phone: str) -> None:
        client = self._get_client()
        await client.connect()
        result = await client.send_code_request(phone)
        self._pending_phone = phone
        self._pending_phone_code_hash = getattr(result, "phone_code_hash", None)

    def confirm_code(self, code: str) -> bool:
        return self._runner(self._confirm_code(code))

    async def _confirm_code(self, code: str) -> bool:
        if not self._pending_phone:
            raise ValueError("Сначала запросите код Telegram")
        client = self._get_client()
        try:
            await client.sign_in(
                self._pending_phone,
                code,
                phone_code_hash=self._pending_phone_code_hash,
            )
        except Exception as error:
            from telethon.errors import SessionPasswordNeededError

            if isinstance(error, SessionPasswordNeededError):
                return False
            raise
        self._clear_pending_auth()
        return True

    def confirm_password(self, password: str) -> None:
        self._runner(self._confirm_password(password))

    async def _confirm_password(self, password: str) -> None:
        client = self._get_client()
        await client.sign_in(password=password)
        self._clear_pending_auth()

    def _clear_pending_auth(self) -> None:
        self._pending_phone = None
        self._pending_phone_code_hash = None

    def list_chats(self) -> list[SourceChat]:
        return self._runner(self._list_chats())

    async def _list_chats(self) -> list[SourceChat]:
        client = await self._ensure_connected()
        dialogs = await client.get_dialogs()
        return [
            await self._map_dialog(client, dialog)
            for dialog in dialogs
            if getattr(dialog, "is_group", False)
        ]

    async def _map_dialog(self, client: Any, dialog: Any) -> SourceChat:
        entity = getattr(dialog, "entity", dialog)
        avatar = await client.download_profile_photo(entity, file=bytes)
        return SourceChat(
            id=str(dialog.id),
            name=dialog.name or str(dialog.id),
            source="telegram",
            is_group=True,
            avatar=avatar,
        )

    def get_messages(self, chat_id: str) -> list[SourceMessage]:
        return self._runner(self._get_messages(chat_id))

    async def _get_messages(self, chat_id: str) -> list[SourceMessage]:
        client = await self._ensure_connected()
        messages = await client.get_messages(int(chat_id), limit=self.config.message_limit)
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


class _PersistentLoopRunner:
    def __init__(self) -> None:
        self._ready = threading.Event()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self._ready.wait()

    def _run_loop(self) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._ready.set()
        self._loop.run_forever()

    def __call__(self, coroutine: Awaitable[Any]) -> Any:
        if self._loop is None:
            raise RuntimeError("Telegram event loop is not ready")
        future = asyncio.run_coroutine_threadsafe(coroutine, self._loop)
        return future.result()
