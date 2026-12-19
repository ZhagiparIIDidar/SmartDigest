from datetime import datetime, timezone

from backend.app.sources.base import SourceChat, SourceMessage


class MockSource:
    source_name = "mock"

    def __init__(self) -> None:
        self._chats = [
            SourceChat(id="study", name="Study group", source="mock", is_group=True),
            SourceChat(id="family", name="Family group", source="mock", is_group=True),
        ]

    def list_chats(self) -> list[SourceChat]:
        return list(self._chats)

    def get_messages(self, chat_id: str) -> list[SourceMessage]:
        if chat_id not in {chat.id for chat in self._chats}:
            raise ValueError(f"Unknown chat: {chat_id}")
        return [
            SourceMessage(
                id=f"message-{chat_id}",
                chat_id=chat_id,
                author="Teacher",
                text="The exam is tomorrow",
                created_at=datetime.now(timezone.utc),
            )
        ]
