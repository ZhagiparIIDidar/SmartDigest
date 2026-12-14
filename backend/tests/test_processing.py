from backend.app.processing.filters import passes_length_filter


def test_short_message_is_dropped() -> None:
    assert passes_length_filter("hi") is False


def test_message_at_length_boundary_passes() -> None:
    assert passes_length_filter("1234567890") is True


def test_empty_and_whitespace_messages_are_dropped() -> None:
    assert passes_length_filter("") is False
    assert passes_length_filter("   \t\n") is False
