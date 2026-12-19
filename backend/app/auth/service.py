from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe
from typing import Callable

from pwdlib import PasswordHash
from sqlalchemy import or_

from backend.app.auth.schemas import RegistrationRequest
from backend.app.db.models import Category, Profile, RefreshToken, User
from backend.app.db.seed import create_default_categories


PROFILE_CATEGORIES = {
    "student": ("tasks", "study", "university_events"),
    "elderly": ("family", "news", "cooking"),
    "working": ("work", "clients"),
}


class AuthService:
    """Account and token operations independent from HTTP routes."""

    def __init__(self, session_factory: Callable) -> None:
        self.session_factory = session_factory
        self.password_hash = PasswordHash.recommended()
        self._active_tokens: dict[str, int] = {}

    def register(self, request: RegistrationRequest) -> dict[str, str | int]:
        with self.session_factory() as session:
            create_default_categories(session)
            categories = session.query(Category).filter(
                Category.name.in_(PROFILE_CATEGORIES.get(request.profile_type, ()))
            ).all()
            user = User(
                username=request.username,
                email=request.email,
                password_hash=self.password_hash.hash(request.password),
                birth_date=request.birth_date,
                profile=Profile(
                    profile_type=request.profile_type,
                    work_subtype=request.work_subtype,
                    categories=categories,
                ),
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            return {
                "id": user.id,
                "username": user.username,
                "profile_type": request.profile_type,
            }

    def login(self, login: str, password: str) -> dict[str, str | int]:
        with self.session_factory() as session:
            user = (
                session.query(User)
                .filter(or_(User.username == login, User.email == login))
                .one_or_none()
            )
            if user is None or not self.password_hash.verify(password, user.password_hash):
                raise ValueError("Invalid credentials")
            access_token, refresh_token = self._issue_tokens(session, user)
            return {
                "id": user.id,
                "username": user.username,
                "access_token": access_token,
                "refresh_token": refresh_token,
            }

    def refresh(self, refresh_token: str) -> dict[str, str | int]:
        with self.session_factory() as session:
            token = session.query(RefreshToken).filter_by(
                token_hash=self._hash_token(refresh_token)
            ).one_or_none()
            now = datetime.now(timezone.utc)
            if (
                token is None
                or token.revoked_at is not None
                or token.expires_at.replace(tzinfo=timezone.utc) <= now
            ):
                raise ValueError("Invalid refresh token")
            token.revoked_at = now
            access_token, new_refresh_token = self._issue_tokens(session, token.user)
            return {
                "id": token.user.id,
                "username": token.user.username,
                "access_token": access_token,
                "refresh_token": new_refresh_token,
            }

    def logout(self, refresh_token: str) -> None:
        with self.session_factory() as session:
            token = session.query(RefreshToken).filter_by(
                token_hash=self._hash_token(refresh_token)
            ).one_or_none()
            if token is not None and token.revoked_at is None:
                token.revoked_at = datetime.now(timezone.utc)
                session.commit()

    def _issue_tokens(self, session, user: User) -> tuple[str, str]:
        access_token = token_urlsafe(32)
        refresh_token = token_urlsafe(48)
        self._active_tokens[access_token] = user.id
        session.add(
            RefreshToken(
                user_id=user.id,
                token_hash=self._hash_token(refresh_token),
                created_at=datetime.now(timezone.utc),
                expires_at=datetime.now(timezone.utc) + timedelta(days=30),
            )
        )
        session.commit()
        return access_token, refresh_token

    @staticmethod
    def _hash_token(token: str) -> str:
        return sha256(token.encode("utf-8")).hexdigest()

    def user_id_from_token(self, token: str) -> int | None:
        return self._active_tokens.get(token)

    def get_current_user(self, user_id: int) -> dict[str, str]:
        with self.session_factory() as session:
            user = session.get(User, user_id)
            if user is None:
                raise ValueError("Invalid token")
            return {"id": str(user.id), "username": user.username}
