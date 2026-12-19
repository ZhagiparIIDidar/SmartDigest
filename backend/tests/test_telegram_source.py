from datetime import datetime, timezone

from backend.app.sources.telegram.adapter import TelegramConfig, TelegramSource


class FakeDialog:
    def __init__(self, dialog_id: int, name: str, is_group: bool) -> None:
        self.id = dialog_id
        self.name = name
        self.is_group = is_group


class FakeSender:
    username = "teacher"
    first_name = "Teacher"
    last_name = None


class FakeMessage:
    id = 7
    message = "Exam tomorrow"
    text = "Exam tomorrow"
    media = None
    date = datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)
    sender = FakeSender()
    sender_id = 42


class FakeClient:
    async def get_dialogs(self):
        return [
            FakeDialog(100, "Study group", True),
            FakeDialog(200, "Private chat", False),
        ]

    async def get_messages(self, chat_id: int, limit: int):
        assert chat_id == 100
        assert limit == 25
        return [FakeMessage()]

    async def download_profile_photo(self, entity, file):
        return b"fake-avatar"


def test_telegram_adapter_returns_only_group_chats_and_text_messages() -> None:
    source = TelegramSource(
        TelegramConfig(123, "hash", "session", message_limit=25),
        client=FakeClient(),
    )

    chats = source.list_chats()
    messages = source.get_messages("100")

    assert len(chats) == 1
    assert chats[0].id == "100"
    assert messages[0].id == "telegram:100:7"
    assert messages[0].author == "teacher"
    assert messages[0].text == "Exam tomorrow"


def test_telegram_adapter_returns_group_avatar_bytes() -> None:
    source = TelegramSource(
        TelegramConfig(123, "hash", "session"),
        client=FakeClient(),
    )

    chats = source.list_chats()

    assert chats[0].avatar == b"fake-avatar"


def test_telegram_adapter_reuses_one_event_loop_for_multiple_requests() -> None:
    source = TelegramSource(
        TelegramConfig(123, "hash", "session"),
        client=FakeClient(),
    )

    assert len(source.list_chats()) == 1
    assert len(source.list_chats()) == 1
