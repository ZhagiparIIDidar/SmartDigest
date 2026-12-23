from datetime import datetime, timedelta, timezone
import re
from typing import Callable

from sqlalchemy import select

from backend.app.db.models import NoisePattern


DEFAULT_NOISE_PHRASES = (
    "привет",
    "как дела",
    "всем привет",
    "доброе утро",
    "добрый вечер",
    "спасибо",
    "ок",
    "понятно",
)
IGNORABLE_WORDS = {"о", "оо", "ну", "эх", "эм", "хм"}


def normalize_text(text: str) -> str:
    text = text.lower().replace("ё", "е")
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return " ".join(text.split())


def seed_default_noise_patterns(session_factory: Callable) -> None:
    now = datetime.now(timezone.utc)
    with session_factory() as session:
        for phrase in DEFAULT_NOISE_PHRASES:
            normalized = normalize_text(phrase)
            if session.scalar(
                select(NoisePattern.id).where(NoisePattern.normalized_text == normalized)
            ) is None:
                session.add(
                    NoisePattern(
                        normalized_text=normalized,
                        pattern_type="phrase" if " " in normalized else "word",
                        match_count=0,
                        confidence=1.0,
                        is_active=True,
                        last_seen_at=now,
                        expires_at=None,
                    )
                )
        session.commit()


class NoiseFilter:
    def __init__(self, session_factory: Callable, expiry_days: int = 30) -> None:
        self.session_factory = session_factory
        self.expiry_days = expiry_days

    def should_drop(self, text: str) -> bool:
        normalized = normalize_text(text)
        if not normalized:
            return True
        now = datetime.now(timezone.utc)
        with self.session_factory() as session:
            patterns = session.scalars(
                select(NoisePattern).where(NoisePattern.is_active.is_(True))
            ).all()
            active_patterns = [
                pattern
                for pattern in patterns
                if pattern.expires_at is None
                or pattern.expires_at.replace(tzinfo=timezone.utc) > now
            ]

        if any(normalized == pattern.normalized_text for pattern in active_patterns):
            return True

        words = [word for word in normalized.split() if word not in IGNORABLE_WORDS]
        if not words or len(words) > 4:
            return False
        noise_words = {
            word
            for pattern in active_patterns
            for word in pattern.normalized_text.split()
        }
        return all(word in noise_words for word in words)

    def record_noise(self, text: str, confidence: float = 1.0) -> None:
        normalized = normalize_text(text)
        if not normalized:
            return
        now = datetime.now(timezone.utc)
        with self.session_factory() as session:
            pattern = session.scalar(
                select(NoisePattern).where(NoisePattern.normalized_text == normalized)
            )
            if pattern is None:
                pattern = NoisePattern(
                    normalized_text=normalized,
                    pattern_type="phrase" if " " in normalized else "word",
                    match_count=0,
                    confidence=confidence,
                    is_active=confidence >= 0.8,
                    last_seen_at=now,
                    expires_at=now + timedelta(days=self.expiry_days),
                )
                session.add(pattern)
            else:
                pattern.match_count += 1
                pattern.confidence = min(1.0, max(pattern.confidence, confidence))
                pattern.is_active = pattern.confidence >= 0.8
                pattern.last_seen_at = now
                pattern.expires_at = now + timedelta(days=self.expiry_days)
            session.commit()

    def deactivate(self, text: str) -> None:
        normalized = normalize_text(text)
        with self.session_factory() as session:
            pattern = session.scalar(
                select(NoisePattern).where(NoisePattern.normalized_text == normalized)
            )
            if pattern is not None:
                pattern.is_active = False
                session.commit()
