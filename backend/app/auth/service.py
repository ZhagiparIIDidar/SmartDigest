from secrets import token_urlsafe
from typing import Callable

from pwdlib import PasswordHash
from sqlalchemy import or_

from backend.app.auth.schemas import RegistrationRequest
from backend.app.db.models import Category, Profile, User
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
            access_token = token_urlsafe(32)
            self._active_tokens[access_token] = user.id
            return {"id": user.id, "username": user.username, "access_token": access_token}

    def user_id_from_token(self, token: str) -> int | None:
        return self._active_tokens.get(token)

    def get_current_user(self, user_id: int) -> dict[str, str]:
        with self.session_factory() as session:
            user = session.get(User, user_id)
            if user is None:
                raise ValueError("Invalid token")
            return {"id": str(user.id), "username": user.username}
