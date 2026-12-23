from typing import Any

from backend.app.processing.filters import passes_content_filter, passes_length_filter

ALLOWED_CATEGORIES = {
    "tasks",
    "study",
    "news",
    "family",
    "work",
    "clients",
    "hobbies",
}
ALLOWED_IMPORTANCE = {"low", "medium", "high"}
TASK_HINTS = ("сдать", "сделать", "нужно", "до ", "дедлайн")


class MessagePipeline:
    def __init__(self, agent: Any, noise_filter: Any | None = None) -> None:
        self.agent = agent
        self.noise_filter = noise_filter
        self._processed_message_ids: set[str] = set()

    def process(
        self, text: str, message_id: str | None = None
    ) -> dict[str, Any] | None:
        if message_id is not None and message_id in self._processed_message_ids:
            return None
        if message_id is not None:
            self._processed_message_ids.add(message_id)
        if self.noise_filter is not None and self.noise_filter.should_drop(text):
            return None
        if not passes_length_filter(text) or not passes_content_filter(text):
            return None
        try:
            result = self.agent.analyze(text)
        except Exception:
            return {"status": "unprocessed"}
        category = result.get("category")
        importance = result.get("importance")
        return {
            "category": (
                "tasks"
                if any(hint in text.lower() for hint in TASK_HINTS)
                else category if category in ALLOWED_CATEGORIES else "news"
            ),
            "importance": importance if importance in ALLOWED_IMPORTANCE else "low",
        }

    def process_batch(self, messages):
        """Classify a batch with the AI agent and keep a local fallback."""
        classify_batch = getattr(self.agent, "classify_batch", None)
        if not callable(classify_batch):
            return {
                message.id: self.process(message.text, message_id=message.id)
                for message in messages
            }

        items = [
            {"id": str(message.id), "text": message.text}
            for message in messages
            if message.text
            and message.text.strip()
            and passes_content_filter(message.text)
            and not (
                self.noise_filter is not None
                and self.noise_filter.should_drop(message.text)
            )
        ]
        results = classify_batch(items)
        return {
            message.id: results.get(str(message.id)) for message in messages
        }
