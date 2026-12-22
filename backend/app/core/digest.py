from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from sqlalchemy import func, select

from backend.app.db.models import Category, Chat, Message, SourceSyncState, Subscription, User


IMPORTANCE_ORDER = {"high": 0, "medium": 1, "low": 2}


class DigestService:
    def __init__(
        self, session_factory: Callable, source: Any, pipeline: Any, avatar_storage=None
    ) -> None:
        self.session_factory = session_factory
        self.source = source
        self.pipeline = pipeline
        self.avatar_storage = avatar_storage

    def _source_for_user(self, user_id: int):
        for_user = getattr(self.source, "for_user", None)
        return for_user(user_id) if callable(for_user) else self.source

    def _chat_owner_id(self, user_id: int) -> int | None:
        return user_id if callable(getattr(self.source, "for_user", None)) else None

    def refresh_user(self, user_id: int) -> int:
        imported = 0
        source = self._source_for_user(user_id)
        with self.session_factory() as session:
            user = session.get(User, user_id)
            if user is None:
                raise ValueError(f"Unknown user: {user_id}")
            subscriptions = session.scalars(
                select(Subscription).where(Subscription.user_id == user_id)
            ).all()
            active_source_name = getattr(source, "source_name", None)
            for subscription in subscriptions:
                chat = session.get(Chat, subscription.chat_id)
                if chat is None:
                    continue
                if active_source_name and chat.source != active_source_name:
                    continue
                source_chat_id = chat.source_chat_id or str(chat.id)
                pending = {}
                for source_message in source.get_messages(source_chat_id):
                    already_saved = session.scalar(
                        select(Message.id).where(
                            Message.source_message_id == source_message.id
                        )
                    )
                    if already_saved is not None:
                        continue
                    pending[source_message.id] = source_message
                if not pending:
                    continue
                batch = getattr(self.pipeline, "process_batch", None)
                results = batch(list(pending.values())) if callable(batch) else None
                for source_message in pending.values():
                    result = (results.get(source_message.id) if results is not None else
                              self.pipeline.process(source_message.text, message_id=source_message.id))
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
                            is_task=result.get("is_task"),
                            deadline_text=result.get("deadline_text"),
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

    def sync_source_chats(
        self,
        user_id: int | None = None,
        force: bool = False,
        cache_ttl: timedelta = timedelta(minutes=10),
    ) -> list[dict[str, Any]]:
        source = self._source_for_user(user_id) if user_id is not None else self.source
        owner_id = self._chat_owner_id(user_id) if user_id is not None else None
        with self.session_factory() as session:
            source_name = getattr(source, "source_name", None)
            state = session.scalar(
                select(SourceSyncState).where(
                    SourceSyncState.source == source_name,
                    SourceSyncState.user_id == owner_id,
                )
            ) if source_name else None
            now = datetime.now(timezone.utc)
            last_synced_at = (
                state.last_synced_at.replace(tzinfo=timezone.utc)
                if state is not None and state.last_synced_at.tzinfo is None
                else state.last_synced_at if state is not None else None
            )
            should_fetch = force or state is None or (
                last_synced_at < now - cache_ttl
            )
            if not should_fetch and source_name:
                chats = session.scalars(
                    select(Chat).where(
                        Chat.source == source_name, Chat.owner_id == owner_id
                    ).order_by(Chat.name)
                ).all()
                subscribed_ids = set(
                    session.scalars(
                        select(Subscription.chat_id).where(Subscription.user_id == user_id)
                    ).all()
                ) if user_id is not None else set()
                return [self._chat_payload(chat, chat.id in subscribed_ids) for chat in chats]

            subscribed_ids = set()
            if user_id is not None:
                subscribed_ids = set(
                    session.scalars(
                        select(Subscription.chat_id).where(Subscription.user_id == user_id)
                    ).all()
                )
            result = []
            for source_chat in source.list_chats():
                if not source_chat.is_group:
                    continue
                chat = session.scalar(
                    select(Chat).where(
                        Chat.source == source_chat.source,
                        Chat.source_chat_id == source_chat.id,
                        Chat.owner_id == owner_id,
                    )
                )
                if chat is None:
                    chat = Chat(
                        name=source_chat.name,
                        source=source_chat.source,
                        source_chat_id=source_chat.id,
                        owner_id=owner_id,
                    )
                    session.add(chat)
                    session.flush()
                else:
                    chat.name = source_chat.name
                if source_chat.avatar and self.avatar_storage is not None:
                    chat.avatar_path = self.avatar_storage.save(
                        f"{source_chat.source}:{source_chat.id}", source_chat.avatar
                    )
                result.append(
                    self._chat_payload(chat, chat.id in subscribed_ids)
                )
            if source_name:
                if state is None:
                    state = SourceSyncState(
                        source=source_name,
                        user_id=owner_id,
                        last_synced_at=datetime.now(timezone.utc),
                    )
                    session.add(state)
                else:
                    state.last_synced_at = datetime.now(timezone.utc)
            session.commit()
            return result

    def get_chats_page(
        self, user_id: int, page: int = 1, page_size: int = 20, force: bool = False
    ) -> dict[str, Any]:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        self.sync_source_chats(user_id, force=force)
        with self.session_factory() as session:
            source_name = getattr(self._source_for_user(user_id), "source_name", None)
            owner_id = self._chat_owner_id(user_id)
            query = select(Chat)
            count_query = select(func.count(Chat.id))
            if source_name:
                query = query.where(Chat.source == source_name, Chat.owner_id == owner_id)
                count_query = count_query.where(Chat.source == source_name, Chat.owner_id == owner_id)
            chats = session.scalars(
                query.order_by(Chat.name).offset((page - 1) * page_size).limit(page_size)
            ).all()
            total = session.scalar(count_query) or 0
            subscribed_ids = set(
                session.scalars(
                    select(Subscription.chat_id).where(Subscription.user_id == user_id)
                ).all()
            )
            items = [self._chat_payload(chat, chat.id in subscribed_ids) for chat in chats]
            return {
                "items": items,
                "page": page,
                "page_size": page_size,
                "total": total,
                "has_next": page * page_size < total,
            }

    def _chat_payload(self, chat: Chat, subscribed: bool) -> dict[str, Any]:
        return {
            "id": chat.id,
            "name": chat.name,
            "source": chat.source,
            "subscribed": subscribed,
            "avatar_url": (
                self.avatar_storage.url(chat.avatar_path)
                if chat.avatar_path and self.avatar_storage is not None
                else None
            ),
        }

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

    def get_digest(self, user_id: int, page: int = 1, page_size: int = 20) -> dict[str, Any]:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        with self.session_factory() as session:
            query = (
                select(Message, Category.name)
                .join(Category, Message.category_id == Category.id)
                .join(Subscription, Subscription.chat_id == Message.chat_id)
                .join(Chat, Chat.id == Message.chat_id)
                .where(Subscription.user_id == user_id)
            )
            active_source_name = getattr(self._source_for_user(user_id), "source_name", None)
            if active_source_name:
                query = query.where(Chat.source == active_source_name)
            total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
            rows = session.execute(
                query.order_by(Message.created_at.desc(), Message.id.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
            grouped: dict[str, list[dict[str, Any]]] = {}
            for message, category_name in rows:
                grouped.setdefault(category_name, []).append(
                    self._message_payload(message, category_name)
                )
            for messages in grouped.values():
                messages.sort(key=lambda item: IMPORTANCE_ORDER[item["importance"]])
            return {
                "categories": grouped,
                "top": self._top_messages(grouped),
                "page": page,
                "page_size": page_size,
                "total": total,
                "has_next": page * page_size < total,
            }

    @staticmethod
    def _message_payload(message: Message, category_name: str | None = None) -> dict[str, Any]:
        return {
            "id": message.id,
            "text": message.text,
            "author": message.author,
            "importance": message.importance,
            "is_task": message.is_task,
            "deadline_text": message.deadline_text,
            "created_at": message.created_at.isoformat(),
            "group_name": message.chat.name if message.chat is not None else None,
            "category": category_name,
        }

    @staticmethod
    def _top_messages(grouped: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
        all_messages = [message for messages in grouped.values() for message in messages]
        all_messages.sort(key=lambda item: IMPORTANCE_ORDER[item["importance"]])
        return all_messages[:5]
