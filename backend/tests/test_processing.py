from backend.app.processing.filters import passes_length_filter


def test_short_message_is_dropped() -> None:
    assert passes_length_filter("hi") is False
