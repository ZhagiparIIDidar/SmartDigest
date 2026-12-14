from typing import Any

from backend.app.processing.filters import passes_content_filter, passes_length_filter


class MessagePipeline:
    def __init__(self, agent: Any) -> None:
        self.agent = agent

    def process(self, text: str) -> dict[str, Any] | None:
        if not passes_length_filter(text) or not passes_content_filter(text):
            return None
        return self.agent.analyze(text)
