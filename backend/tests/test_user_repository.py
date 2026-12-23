from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.db.models import (
    Base,
    Category,
    Chat,
    Message,
    Profile,
    Subscription,
    User,
)
from backend.app.db.seed import DEFAULT_CATEGORIES, create_default_categories
from backend.app.db.repository import UserRepository


def test_user_can_be_saved_and_found_by_username() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        repository = UserRepository(session)
        user = User(
            username="student",
            email="student@example.com",
            password_hash="hashed-password",
        )

        repository.add(user)
        found_user = repository.get_by_username("student")

        assert found_user is not None
        assert found_user.id == user.id
        assert found_user.username == "student"


def test_duplicate_username_cannot_be_saved() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        repository = UserRepository(session)
        repository.add(
            User(
                username="student",
                email="student@example.com",
                password_hash="hashed-password",
            )
        )

        session.add(
            User(
                username="student",
                email="another@example.com",
                password_hash="another-hashed-password",
            )
        )

        with pytest.raises(IntegrityError):
            session.commit()

        session.rollback()
        user_count = session.scalar(select(func.count()).select_from(User))

        assert user_count == 1


def test_duplicate_email_cannot_be_saved() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        repository = UserRepository(session)
        repository.add(
            User(
                username="student",
                email="student@example.com",
                password_hash="hashed-password",
            )
        )

        session.add(
            User(
                username="another-student",
                email="student@example.com",
                password_hash="another-hashed-password",
            )
        )

        with pytest.raises(IntegrityError):
            session.commit()

        session.rollback()
        user_count = session.scalar(select(func.count()).select_from(User))

        assert user_count == 1


def test_user_has_one_profile() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        user = User(
            username="student",
            email="student@example.com",
            password_hash="hashed-password",
            profile=Profile(profile_type="student"),
        )
        session.add(user)
        session.commit()
        session.refresh(user)

        assert user.profile is not None
        assert user.profile.profile_type == "student"
        assert user.profile.user_id == user.id


def test_deleting_user_deletes_profile_and_subscriptions() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        user = User(
            username="student",
            email="student@example.com",
            password_hash="hashed-password",
            profile=Profile(profile_type="student"),
        )
        chat = Chat(name="Study chat", source="mock")
        user.subscriptions.append(Subscription(chat=chat))
        session.add(user)
        session.commit()
        user_id = user.id

        session.delete(user)
        session.commit()

        assert session.scalar(select(func.count()).select_from(Profile)) == 0
        assert session.scalar(select(func.count()).select_from(Subscription)) == 0
        assert session.get(User, user_id) is None


def test_user_can_subscribe_to_chat_only_once() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        user = User(
            username="student",
            email="student@example.com",
            password_hash="hashed-password",
        )
        chat = Chat(name="Study chat", source="mock")
        session.add_all([user, chat])
        session.commit()

        session.add_all(
            [
                Subscription(user_id=user.id, chat_id=chat.id),
                Subscription(user_id=user.id, chat_id=chat.id),
            ]
        )

        with pytest.raises(IntegrityError):
            session.commit()

        session.rollback()
        subscription_count = session.scalar(
            select(func.count()).select_from(Subscription)
        )

        assert subscription_count == 0


def test_message_belongs_to_chat_and_category_and_has_importance() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        chat = Chat(name="Study chat", source="mock")
        category = Category(name="Study")
        message = Message(
            chat=chat,
            category=category,
            author="Teacher",
            text="The exam is tomorrow",
            created_at=datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc),
            importance="high",
        )
        session.add(message)
        session.commit()
        session.refresh(message)

        assert message.chat_id == chat.id
        assert message.category_id == category.id
        assert message.importance == "high"


def test_default_categories_are_created_at_startup() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        create_default_categories(session)
        create_default_categories(session)

        categories = session.scalars(select(Category).order_by(Category.name)).all()
        category_names = {category.name for category in categories}

        assert category_names == set(DEFAULT_CATEGORIES)
        assert len(categories) == len(DEFAULT_CATEGORIES)
