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
    candidates = [configured_path]
    if configured_path.suffix != ".session":
        candidates.append(Path(f"{configured_path}.session"))
    if not any(candidate.exists() for candidate in candidates):
        expected = " or ".join(str(candidate) for candidate in candidates)
        raise RuntimeError(
            f"Telegram session not found ({expected}). "
            "Set TELEGRAM_SESSION_PATH to the existing authorized Telethon session."
        )

    from backend.app.sources.telegram.adapter import TelegramConfig, TelegramSource

    return TelegramSource(
        TelegramConfig(
            api_id=int(api_id),
            api_hash=api_hash,
            session_path=session_path,
        )
    )
