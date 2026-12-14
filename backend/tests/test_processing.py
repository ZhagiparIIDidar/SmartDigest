from backend.app.processing.filters import passes_content_filter, passes_length_filter
from backend.app.processing.pipeline import MessagePipeline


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


def test_dropped_message_is_not_sent_to_agent() -> None:
    class SpyAgent:
        def __init__(self) -> None:
            self.calls = 0

        def analyze(self, text: str) -> dict[str, str]:
            self.calls += 1
            return {"category": "news", "importance": "low"}

    agent = SpyAgent()
    result = MessagePipeline(agent).process("привет")

    assert result is None
    assert agent.calls == 0


def test_agent_result_contains_allowed_category_and_importance() -> None:
    class FakeAgent:
        def analyze(self, text: str) -> dict[str, str]:
            return {"category": "study", "importance": "high"}

    result = MessagePipeline(FakeAgent()).process("экзамен завтра в десять")

    assert result is not None
    assert result["category"] in {"tasks", "study", "news", "family", "work", "clients", "hobbies"}
    assert result["importance"] in {"low", "medium", "high"}


def test_invalid_agent_result_uses_safe_fallback() -> None:
    class FakeAgent:
        def analyze(self, text: str) -> dict[str, str]:
            return {"category": "unknown", "importance": "urgent"}

    result = MessagePipeline(FakeAgent()).process("экзамен завтра в десять")

    assert result == {"category": "news", "importance": "low"}


def test_agent_failure_marks_message_unprocessed() -> None:
    class FailingAgent:
        def analyze(self, text: str) -> dict[str, str]:
            raise TimeoutError("agent timed out")

    result = MessagePipeline(FailingAgent()).process("экзамен завтра в десять")

    assert result == {"status": "unprocessed"}


def test_same_message_is_not_processed_twice() -> None:
    class SpyAgent:
        def __init__(self) -> None:
            self.calls = 0

        def analyze(self, text: str) -> dict[str, str]:
            self.calls += 1
            return {"category": "study", "importance": "medium"}

    agent = SpyAgent()
    pipeline = MessagePipeline(agent)

    first = pipeline.process("экзамен завтра в десять", message_id="message-1")
    second = pipeline.process("экзамен завтра в десять", message_id="message-1")

    assert first is not None
    assert second is None
    assert agent.calls == 1


def test_task_with_deadline_is_classified_as_task() -> None:
    class FakeAgent:
        def analyze(self, text: str) -> dict[str, str]:
            return {"category": "study", "importance": "medium"}

    result = MessagePipeline(FakeAgent()).process("сдать отчёт до пятницы")

    assert result is not None
    assert result["category"] == "tasks"
