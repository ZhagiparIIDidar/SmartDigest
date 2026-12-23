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
    def __init__(self, agent: Any, noise_filter=None) -> None:
        self.noise_filter = noise_filter
        self.agent = agent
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
        if not callable(getattr(self.agent, 'classify_batch', None)):
            return {m.id:self.process(m.text,message_id=m.id) for m in messages}
        items = [dict(id=str(m.id),text=m.text) for m in messages
                 if m.text and m.text.strip() and passes_content_filter(m.text)
                 and not (self.noise_filter and self.noise_filter.should_drop(m.text))]
        results = self.agent.classify_batch(items)
        return {m.id:results.get(str(m.id)) for m in messages}
