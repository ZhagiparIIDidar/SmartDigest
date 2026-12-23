import pytest

from backend.app.sources.mock import MockSource


def assert_source_contract(source) -> None:
    chats = source.list_chats()
    assert chats
    assert all(chat.id and chat.name and chat.source for chat in chats)
    assert all(chat.is_group for chat in chats)
    messages = source.get_messages(chats[0].id)
    assert all(message.chat_id == chats[0].id for message in messages)
    assert all(message.text and message.author and message.created_at for message in messages)


def test_mock_source_returns_chats_in_common_format() -> None:
    chats = MockSource().list_chats()

    assert chats
    assert all(chat.id for chat in chats)
    assert all(chat.name for chat in chats)
    assert all(chat.source == "mock" for chat in chats)


def test_mock_source_returns_only_group_chats() -> None:
    chats = MockSource().list_chats()

    assert all(chat.is_group for chat in chats)


def test_mock_source_passes_common_adapter_contract() -> None:
    assert_source_contract(MockSource())


def test_mock_source_returns_messages_in_common_format() -> None:
    messages = MockSource().get_messages("study")

    assert messages
    assert all(message.chat_id == "study" for message in messages)
    assert all(message.author for message in messages)
    assert all(message.text for message in messages)
    assert all(message.created_at for message in messages)


def test_mock_source_returns_text_only_messages() -> None:
    messages = MockSource().get_messages("study")

    assert all(message.text for message in messages)
    assert all(not message.attachments for message in messages)


def test_mock_source_rejects_unknown_chat() -> None:
    with pytest.raises(ValueError, match="Unknown chat: missing"):
        MockSource().get_messages("missing")
