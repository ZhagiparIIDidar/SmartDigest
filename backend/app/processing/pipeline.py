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


class MessagePipeline:
    def __init__(self, agent: Any) -> None:
        self.agent = agent

    def process(self, text: str) -> dict[str, Any] | None:
        if not passes_length_filter(text) or not passes_content_filter(text):
            return None
        try:
            result = self.agent.analyze(text)
        except Exception:
            return {"status": "unprocessed"}
        category = result.get("category")
        importance = result.get("importance")
        return {
            "category": category if category in ALLOWED_CATEGORIES else "news",
            "importance": importance if importance in ALLOWED_IMPORTANCE else "low",
        }
