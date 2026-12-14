from backend.app.processing.filters import passes_content_filter, passes_length_filter


def test_short_message_is_dropped() -> None:
    assert passes_length_filter("hi") is False


def test_message_at_length_boundary_passes() -> None:
    assert passes_length_filter("1234567890") is True


def test_empty_and_whitespace_messages_are_dropped() -> None:
    assert passes_length_filter("") is False
    assert passes_length_filter("   \t\n") is False


def test_greetings_are_dropped_by_content_filter() -> None:
    assert passes_content_filter("привет") is False
    assert passes_content_filter("как дела") is False


def test_greeting_with_important_content_passes() -> None:
    assert passes_content_filter("Привет, завтра экзамен") is True


def test_greeting_filter_ignores_case_and_punctuation() -> None:
    assert passes_content_filter("ПРИВЕТ!!!") is False
    assert passes_content_filter("  Как Дела? ") is False
