from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.db.models import Base, Category, Chat, Message, Profile, Subscription, User
from backend.app.digest import DigestService
from backend.app.main import create_app


class FakeSource:
    source_name = "mock"

    def __init__(self) -> None:
        self.requested_chat_ids: list[str] = []

    def get_messages(self, chat_id: str):
        self.requested_chat_ids.append(chat_id)
        return [
            type(
                "SourceMessage",
                (),
                {
                    "id": f"message-{chat_id}",
                    "chat_id": chat_id,
                    "author": "Author",
                    "text": f"Important message from {chat_id}",
                    "created_at": datetime.now(timezone.utc),
                },
            )()
        ]


class FakePipeline:
    def process(self, text: str, message_id: str):
        return {"category": "news", "importance": "high"}


def make_session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine, sessionmaker(bind=engine)


def test_refresh_uses_only_user_subscriptions() -> None:
    engine, session_factory = make_session_factory()
    with Session(engine) as session:
        user = User(username="student", email="student@example.com", password_hash="hash")
        selected = Chat(name="Selected", source="mock", source_chat_id="selected")
        ignored = Chat(name="Ignored", source="mock", source_chat_id="ignored")
        user.subscriptions.append(Subscription(chat=selected))
        session.add_all([user, ignored])
        session.commit()
        user_id = user.id

    source = FakeSource()
    service = DigestService(session_factory, source, FakePipeline())

    imported = service.refresh_user(user_id)

    assert imported == 1
    assert source.requested_chat_ids == ["selected"]
    with Session(engine) as session:
        assert session.scalar(select(Message.text)) == "Important message from selected"


def test_refresh_skips_subscriptions_from_another_source() -> None:
    engine, session_factory = make_session_factory()
    with Session(engine) as session:
        user = User(username="student", email="student@example.com", password_hash="hash")
        old_mock_chat = Chat(name="Old mock", source="mock", source_chat_id="study")
        user.subscriptions.append(Subscription(chat=old_mock_chat))
        session.add(user)
        session.commit()
        user_id = user.id

    class TelegramLikeSource(FakeSource):
        source_name = "telegram"

    service = DigestService(session_factory, TelegramLikeSource(), FakePipeline())

    assert service.refresh_user(user_id) == 0


def test_refresh_interval_comes_from_user_profile() -> None:
    engine, session_factory = make_session_factory()
    with Session(engine) as session:
        user = User(
            username="student",
            email="student@example.com",
            password_hash="hash",
            profile=Profile(profile_type="student", refresh_interval_minutes=15),
        )
        session.add(user)
        session.commit()
        user_id = user.id

    service = DigestService(session_factory, FakeSource(), FakePipeline())

    assert service.get_refresh_interval(user_id) == 15


def test_refresh_does_not_import_already_processed_messages() -> None:
    engine, session_factory = make_session_factory()
    with Session(engine) as session:
        user = User(username="student", email="student@example.com", password_hash="hash")
        chat = Chat(name="Selected", source="mock", source_chat_id="selected")
        user.subscriptions.append(Subscription(chat=chat))
        session.add(user)
        session.commit()
        user_id = user.id

    service = DigestService(session_factory, FakeSource(), FakePipeline())

    assert service.refresh_user(user_id) == 1
    assert service.refresh_user(user_id) == 0
    with Session(engine) as session:
        assert session.scalar(select(Message.id)) is not None
        assert session.query(Message).count() == 1


def test_digest_groups_by_category_and_sorts_by_importance() -> None:
    engine, session_factory = make_session_factory()
    with Session(engine) as session:
        user = User(username="student", email="student@example.com", password_hash="hash")
        chat = Chat(name="Selected", source="mock", source_chat_id="selected")
        user.subscriptions.append(Subscription(chat=chat))
        study = Category(name="study")
        news = Category(name="news")
        session.add_all([user, study, news])
        session.flush()
        session.add_all(
            [
                Message(
                    chat_id=chat.id,
                    category_id=study.id,
                    author="A",
                    text="Medium study",
                    created_at=datetime.now(timezone.utc),
                    importance="medium",
                ),
                Message(
                    chat_id=chat.id,
                    category_id=study.id,
                    author="B",
                    text="High study",
                    created_at=datetime.now(timezone.utc),
                    importance="high",
                ),
                Message(
                    chat_id=chat.id,
                    category_id=news.id,
                    author="C",
                    text="Low news",
                    created_at=datetime.now(timezone.utc),
                    importance="low",
                ),
            ]
        )
        session.commit()
        user_id = user.id

    digest = DigestService(session_factory, FakeSource(), FakePipeline()).get_digest(user_id)

    assert set(digest["categories"]) == {"study", "news"}
    assert [item["importance"] for item in digest["categories"]["study"]] == [
        "high",
        "medium",
    ]
    assert digest["top"][0]["text"] == "High study"


def test_subscribe_and_unsubscribe_chat() -> None:
    engine, session_factory = make_session_factory()
    with Session(engine) as session:
        user = User(username="student", email="student@example.com", password_hash="hash")
        chat = Chat(name="Selected", source="mock", source_chat_id="selected")
        session.add_all([user, chat])
        session.commit()
        user_id, chat_id = user.id, chat.id

    service = DigestService(session_factory, FakeSource(), FakePipeline())

    service.subscribe(user_id, chat_id)
    with Session(engine) as session:
        assert session.query(Subscription).count() == 1
    service.unsubscribe(user_id, chat_id)
    with Session(engine) as session:
        assert session.query(Subscription).count() == 0


def test_user_cannot_see_another_users_digest_data() -> None:
    engine, session_factory = make_session_factory()
    with Session(engine) as session:
        first = User(username="first", email="first@example.com", password_hash="hash")
        second = User(username="second", email="second@example.com", password_hash="hash")
        chat = Chat(name="First chat", source="mock", source_chat_id="first")
        category = Category(name="news")
        first.subscriptions.append(Subscription(chat=chat))
        session.add_all([first, second, category])
        session.flush()
        session.add(
            Message(
                chat_id=chat.id,
                category_id=category.id,
                author="Author",
                text="Private message",
                created_at=datetime.now(timezone.utc),
                importance="high",
            )
        )
        session.commit()
        second_id = second.id

    digest = DigestService(session_factory, FakeSource(), FakePipeline()).get_digest(second_id)

    assert digest["categories"] == {}
    assert digest["top"] == []


def test_api_refreshes_and_returns_digest_for_subscribed_chat() -> None:
    engine, session_factory = make_session_factory()
    client = TestClient(create_app(session_factory))
    client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "strong-password",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )
    token = client.post(
        "/auth/login",
        json={"login": "student", "password": "strong-password"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    chats = client.get("/chats", headers=headers)
    assert chats.status_code == 200
    assert chats.json()[0]["subscribed"] is False
    chat_id = chats.json()[0]["id"]
    assert client.post(f"/subscriptions/{chat_id}", headers=headers).status_code == 201
    assert client.get("/subscriptions", headers=headers).json()[0]["id"] == chat_id

    refreshed = client.post("/digest/refresh", headers=headers)

    assert refreshed.status_code == 200
    assert refreshed.json()["imported"] == 1
    assert refreshed.json()["digest"]["top"]


def test_api_updates_refresh_interval_and_unsubscribes() -> None:
    engine, session_factory = make_session_factory()
    client = TestClient(create_app(session_factory))
    client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "strong-password",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )
    token = client.post(
        "/auth/login",
        json={"login": "student", "password": "strong-password"},
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    settings = client.put(
        "/settings/refresh-interval",
        headers=headers,
        json={"minutes": 15},
    )
    assert settings.status_code == 200
    assert settings.json()["minutes"] == 15

    chat_id = client.get("/chats", headers=headers).json()[0]["id"]
    client.post(f"/subscriptions/{chat_id}", headers=headers)
    removed = client.delete(f"/subscriptions/{chat_id}", headers=headers)

    assert removed.status_code == 200
    assert removed.json()["subscribed"] is False


def test_chat_avatar_is_saved_and_exposed_as_url(tmp_path) -> None:
    engine, session_factory = make_session_factory()

    class AvatarSource(FakeSource):
        def list_chats(self):
            return [
                type(
                    "SourceChat",
                    (),
                    {
                        "id": "selected",
                        "name": "Selected",
                        "source": "mock",
                        "is_group": True,
                        "avatar": b"fake-avatar",
                    },
                )()
            ]

    from backend.app.core.digest import DigestService
    from backend.app.media import AvatarStorage

    service = DigestService(
        session_factory,
        AvatarSource(),
        FakePipeline(),
        avatar_storage=AvatarStorage(tmp_path),
    )

    chats = service.sync_source_chats()

    assert chats[0]["avatar_url"].startswith("/media/chat-avatars/")
    assert list(tmp_path.glob("*.jpg"))


def test_chat_metadata_cache_avoids_second_source_request() -> None:
    engine, session_factory = make_session_factory()

    class CachedSource(FakeSource):
        def __init__(self) -> None:
            super().__init__()
            self.list_calls = 0

        def list_chats(self):
            self.list_calls += 1
            return [
                type(
                    "SourceChat",
                    (),
                    {
                        "id": "cached",
                        "name": "Cached group",
                        "source": "mock",
                        "is_group": True,
                        "avatar": None,
                    },
                )()
            ]

    source = CachedSource()
    service = DigestService(session_factory, source, FakePipeline())

    service.sync_source_chats()
    service.sync_source_chats()

    assert source.list_calls == 1
