from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class SourceChat:
    id: str
    name: str
    source: str
    is_group: bool
    avatar: bytes | None = None


@dataclass(frozen=True)
class SourceMessage:
    id: str
    chat_id: str
    author: str
    text: str
    created_at: datetime
    attachments: tuple[str, ...] = ()


class MessageSource(Protocol):
    def list_chats(self) -> list[SourceChat]: ...

    def get_messages(self, chat_id: str) -> list[SourceMessage]: ...
