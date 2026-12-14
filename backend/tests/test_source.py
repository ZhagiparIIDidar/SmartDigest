from backend.app.sources.mock import MockSource


def test_mock_source_returns_chats_in_common_format() -> None:
    chats = MockSource().list_chats()

    assert chats
    assert all(chat.id for chat in chats)
    assert all(chat.name for chat in chats)
    assert all(chat.source == "mock" for chat in chats)
