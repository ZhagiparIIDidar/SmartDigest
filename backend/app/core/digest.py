from datetime import datetime, timezone
from typing import Any, Callable

from sqlalchemy import select

from backend.app.db.models import Category, Chat, Message, Subscription, User


IMPORTANCE_ORDER = {"high": 0, "medium": 1, "low": 2}


class DigestService:
    def __init__(
        self, session_factory: Callable, source: Any, pipeline: Any, avatar_storage=None
    ) -> None:
        self.session_factory = session_factory
        self.source = source
        self.pipeline = pipeline
        self.avatar_storage = avatar_storage

    def refresh_user(self, user_id: int) -> int:
        imported = 0
        with self.session_factory() as session:
            user = session.get(User, user_id)
            if user is None:
                raise ValueError(f"Unknown user: {user_id}")
            subscriptions = session.scalars(
                select(Subscription).where(Subscription.user_id == user_id)
            ).all()
            active_source_name = getattr(self.source, "source_name", None)
            for subscription in subscriptions:
                chat = session.get(Chat, subscription.chat_id)
                if chat is None:
                    continue
                if active_source_name and chat.source != active_source_name:
                    continue
                source_chat_id = chat.source_chat_id or str(chat.id)
                for source_message in self.source.get_messages(source_chat_id):
                    already_saved = session.scalar(
                        select(Message.id).where(
                            Message.source_message_id == source_message.id
                        )
                    )
                    if already_saved is not None:
                        continue
                    result = self.pipeline.process(
                        source_message.text, message_id=source_message.id
                    )
                    if not result or result.get("status") == "unprocessed":
                        continue
                    category = session.scalar(
                        select(Category).where(Category.name == result["category"])
                    )
                    if category is None:
                        category = Category(name=result["category"])
                        session.add(category)
                        session.flush()
                    session.add(
                        Message(
                            source_message_id=source_message.id,
                            chat_id=chat.id,
                            category_id=category.id,
                            author=source_message.author,
                            text=source_message.text,
                            created_at=source_message.created_at,
                            importance=result["importance"],
                            processed_at=datetime.now(timezone.utc),
                        )
                    )
                    imported += 1
            session.commit()
        return imported

    def get_refresh_interval(self, user_id: int) -> int:
        with self.session_factory() as session:
            user = session.get(User, user_id)
            if user is None or user.profile is None:
                raise ValueError(f"Unknown user: {user_id}")
            return user.profile.refresh_interval_minutes

    def subscribe(self, user_id: int, chat_id: int) -> None:
        with self.session_factory() as session:
            if session.get(User, user_id) is None or session.get(Chat, chat_id) is None:
                raise ValueError("Unknown user or chat")
            existing = session.scalar(
                select(Subscription).where(
                    Subscription.user_id == user_id,
                    Subscription.chat_id == chat_id,
                )
            )
            if existing is None:
                session.add(Subscription(user_id=user_id, chat_id=chat_id))
                session.commit()

    def sync_source_chats(self, user_id: int | None = None) -> list[dict[str, Any]]:
        with self.session_factory() as session:
            subscribed_ids = set()
            if user_id is not None:
                subscribed_ids = set(
                    session.scalars(
                        select(Subscription.chat_id).where(Subscription.user_id == user_id)
                    ).all()
                )
            result = []
            for source_chat in self.source.list_chats():
                if not source_chat.is_group:
                    continue
                chat = session.scalar(
                    select(Chat).where(
                        Chat.source == source_chat.source,
                        Chat.source_chat_id == source_chat.id,
                    )
                )
                if chat is None:
                    chat = Chat(
                        name=source_chat.name,
                        source=source_chat.source,
                        source_chat_id=source_chat.id,
                    )
                    session.add(chat)
                    session.flush()
                if source_chat.avatar and self.avatar_storage is not None:
                    chat.avatar_path = self.avatar_storage.save(
                        f"{source_chat.source}:{source_chat.id}", source_chat.avatar
                    )
                result.append(
                    {
                        "id": chat.id,
                        "name": chat.name,
                        "source": chat.source,
                        "subscribed": chat.id in subscribed_ids,
                        "avatar_url": (
                            self.avatar_storage.url(chat.avatar_path)
                            if chat.avatar_path and self.avatar_storage is not None
                            else None
                        ),
                    }
                )
            session.commit()
            return result

    def get_subscriptions(self, user_id: int) -> list[dict[str, Any]]:
        with self.session_factory() as session:
            chats = session.scalars(
                select(Chat)
                .join(Subscription, Subscription.chat_id == Chat.id)
                .where(Subscription.user_id == user_id)
            ).all()
            return [
                {"id": chat.id, "name": chat.name, "source": chat.source, "subscribed": True}
                for chat in chats
            ]

    def set_refresh_interval(self, user_id: int, minutes: int) -> None:
        if minutes not in {15, 60, 180}:
            raise ValueError("Unsupported refresh interval")
        with self.session_factory() as session:
            user = session.get(User, user_id)
            if user is None or user.profile is None:
                raise ValueError(f"Unknown user: {user_id}")
            user.profile.refresh_interval_minutes = minutes
            session.commit()

    def unsubscribe(self, user_id: int, chat_id: int) -> None:
        with self.session_factory() as session:
            subscription = session.scalar(
                select(Subscription).where(
                    Subscription.user_id == user_id,
                    Subscription.chat_id == chat_id,
                )
            )
            if subscription is not None:
                session.delete(subscription)
                session.commit()

    def get_digest(self, user_id: int) -> dict[str, Any]:
        with self.session_factory() as session:
            query = (
                select(Message, Category.name)
                .join(Category, Message.category_id == Category.id)
                .join(Subscription, Subscription.chat_id == Message.chat_id)
                .join(Chat, Chat.id == Message.chat_id)
                .where(Subscription.user_id == user_id)
            )
            active_source_name = getattr(self.source, "source_name", None)
            if active_source_name:
                query = query.where(Chat.source == active_source_name)
            rows = session.execute(query).all()
            grouped: dict[str, list[dict[str, Any]]] = {}
            for message, category_name in rows:
                grouped.setdefault(category_name, []).append(
                    self._message_payload(message)
                )
            for messages in grouped.values():
                messages.sort(key=lambda item: IMPORTANCE_ORDER[item["importance"]])
            return {"categories": grouped, "top": self._top_messages(grouped)}

    @staticmethod
    def _message_payload(message: Message) -> dict[str, Any]:
        return {
            "id": message.id,
            "text": message.text,
            "author": message.author,
            "importance": message.importance,
            "created_at": message.created_at.isoformat(),
        }

    @staticmethod
    def _top_messages(grouped: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
        all_messages = [message for messages in grouped.values() for message in messages]
        all_messages.sort(key=lambda item: IMPORTANCE_ORDER[item["importance"]])
        return all_messages[:5]
