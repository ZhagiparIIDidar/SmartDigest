from datetime import date, datetime

from sqlalchemy import Column, Date, DateTime, ForeignKey, String, Table, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


profile_categories = Table(
    "profile_categories",
    Base.metadata,
    Column("profile_id", ForeignKey("profiles.id"), primary_key=True),
    Column("category_id", ForeignKey("categories.id"), primary_key=True),
)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    birth_date: Mapped[date | None] = mapped_column(nullable=True)
    profile: Mapped["Profile"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    subscriptions: Mapped[list["Subscription"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    user: Mapped[User] = relationship(back_populates="refresh_tokens")


class NoisePattern(Base):
    __tablename__ = "noise_patterns"

    id: Mapped[int] = mapped_column(primary_key=True)
    normalized_text: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    pattern_type: Mapped[str] = mapped_column(String(20), nullable=False)
    match_count: Mapped[int] = mapped_column(default=0, nullable=False)
    confidence: Mapped[float] = mapped_column(default=1.0, nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), unique=True, nullable=False
    )
    profile_type: Mapped[str] = mapped_column(String(50), nullable=False)
    work_subtype: Mapped[str | None] = mapped_column(String(50), nullable=True)
    refresh_interval_minutes: Mapped[int] = mapped_column(default=60, nullable=False)
    user: Mapped[User] = relationship(back_populates="profile")
    categories: Mapped[list["Category"]] = relationship(
        secondary=profile_categories,
        back_populates="profiles",
    )


class Chat(Base):
    __tablename__ = "chats"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source: Mapped[str] = mapped_column(String(50), nullable=False)
    source_chat_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    avatar_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    owner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    subscriptions: Mapped[list["Subscription"]] = relationship(
        back_populates="chat",
    )


class SourceSyncState(Base):
    __tablename__ = "source_sync_states"
    __table_args__ = (UniqueConstraint("source", "user_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(50), nullable=False)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    last_synced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class Subscription(Base):
    __tablename__ = "subscriptions"
    __table_args__ = (UniqueConstraint("user_id", "chat_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    chat_id: Mapped[int] = mapped_column(ForeignKey("chats.id"), nullable=False)
    user: Mapped[User] = relationship(back_populates="subscriptions")
    chat: Mapped[Chat] = relationship(back_populates="subscriptions")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    messages: Mapped[list["Message"]] = relationship(back_populates="category")
    profiles: Mapped[list[Profile]] = relationship(
        secondary=profile_categories,
        back_populates="categories",
    )


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_message_id: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True
    )
    chat_id: Mapped[int] = mapped_column(ForeignKey("chats.id"), nullable=False)
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id"), nullable=False
    )
    author: Mapped[str] = mapped_column(String(255), nullable=False)
    text: Mapped[str] = mapped_column(String(5000), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_task: Mapped[bool | None] = mapped_column(nullable=True)
    deadline_text: Mapped[str | None] = mapped_column(String(4000))
    importance: Mapped[str] = mapped_column(String(20), nullable=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    chat: Mapped[Chat] = relationship()
    category: Mapped[Category] = relationship(back_populates="messages")


class DigestSummary(Base):
    __tablename__ = "digest_summaries"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    fingerprint: Mapped[str] = mapped_column(String(64))
    content: Mapped[str] = mapped_column(String(20000))


class TaskState(Base):
    __tablename__ = "task_states"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    message_id: Mapped[int] = mapped_column(ForeignKey("messages.id"), primary_key=True)
    done: Mapped[bool] = mapped_column(default=False)
    due: Mapped[date | None] = mapped_column(Date)
    hidden: Mapped[bool] = mapped_column(default=False)
