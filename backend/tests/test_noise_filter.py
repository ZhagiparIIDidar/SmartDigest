from datetime import datetime, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.models import Base, NoisePattern
from backend.app.processing.noise import NoiseFilter, normalize_text, seed_default_noise_patterns


def make_session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine, sessionmaker(bind=engine)


def test_noise_text_is_normalized() -> None:
    assert normalize_text("  ПРИВЕТ!!!   Как дела? ") == "привет как дела"


def test_exact_noise_phrase_is_dropped() -> None:
    engine, session_factory = make_session_factory()
    seed_default_noise_patterns(session_factory)

    assert NoiseFilter(session_factory).should_drop("ПРИВЕТ!!!") is True
    assert NoiseFilter(session_factory).should_drop("как дела?") is True


def test_short_message_made_of_noise_words_is_dropped() -> None:
    engine, session_factory = make_session_factory()
    seed_default_noise_patterns(session_factory)

    assert NoiseFilter(session_factory).should_drop("оо как дела") is True


def test_long_message_with_noise_and_new_meaning_is_kept() -> None:
    engine, session_factory = make_session_factory()
    seed_default_noise_patterns(session_factory)

    assert NoiseFilter(session_factory).should_drop(
        "всем привет как у вас дела сегодня будет тест"
    ) is False


def test_noise_patterns_expire() -> None:
    engine, session_factory = make_session_factory()
    with Session(engine) as session:
        session.add(
            NoisePattern(
                normalized_text="старый шум",
                pattern_type="phrase",
                confidence=1.0,
                is_active=True,
                expires_at=datetime(2020, 1, 1, tzinfo=timezone.utc),
                last_seen_at=datetime.now(timezone.utc),
            )
        )
        session.commit()

    assert NoiseFilter(session_factory).should_drop("старый шум") is False


def test_noise_pattern_can_be_added_and_deactivated() -> None:
    engine, session_factory = make_session_factory()
    noise = NoiseFilter(session_factory)

    noise.record_noise("новая шумовая фраза")
    assert noise.should_drop("Новая шумовая фраза") is True

    noise.deactivate("новая шумовая фраза")
    assert noise.should_drop("новая шумовая фраза") is False
