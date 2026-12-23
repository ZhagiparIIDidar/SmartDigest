import os
from pathlib import Path

from backend.app.sources.mock import MockSource


def create_configured_source():
    api_id = os.getenv("TELEGRAM_API_ID")
    api_hash = os.getenv("TELEGRAM_API_HASH")
    session_path = os.getenv("TELEGRAM_SESSION_PATH")
    if not all((api_id, api_hash, session_path)):
        return MockSource()

    configured_path = Path(os.path.expanduser(session_path))
    configured_path.parent.mkdir(parents=True, exist_ok=True)

    from backend.app.sources.telegram.adapter import TelegramConfig, TelegramSource

    return TelegramSource(
        TelegramConfig(
            api_id=int(api_id),
            api_hash=api_hash,
            session_path=session_path,
        )
    )
