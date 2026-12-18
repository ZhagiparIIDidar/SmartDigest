from datetime import date
from secrets import token_urlsafe
from typing import Callable

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator, model_validator
from pwdlib import PasswordHash
from sqlalchemy import or_

from backend.app.digest import DigestService
from backend.app.db.models import Category, Profile, User
from backend.app.db.seed import create_default_categories
from backend.app.processing.pipeline import MessagePipeline
from backend.app.scheduler import DigestScheduler
from backend.app.sources.mock import MockSource


PROFILE_CATEGORIES = {
    "student": ("tasks", "study", "university_events"),
    "elderly": ("family", "news", "cooking"),
    "working": ("work", "clients"),
}


class RegistrationRequest(BaseModel):
    username: str
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=8)
    birth_date: date
    profile_type: str
    work_subtype: str | None = None

    @field_validator("birth_date")
    @classmethod
    def birth_date_must_not_be_in_the_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("birth_date must not be in the future")
        return value

    @model_validator(mode="after")
    def working_profile_requires_subtype(self):
        if self.profile_type == "working" and not self.work_subtype:
            raise ValueError("work_subtype is required for working profile")
        return self


class LoginRequest(BaseModel):
    login: str
    password: str


class RefreshIntervalRequest(BaseModel):
    minutes: int


class DefaultAgent:
    def analyze(self, text: str) -> dict[str, str]:
        return {"category": "news", "importance": "medium"}


def create_app(session_factory: Callable, source=None, pipeline=None, enable_scheduler=False):
    app = FastAPI()
    password_hash = PasswordHash.recommended()
    active_tokens: dict[str, int] = {}
    source = source or MockSource()
    pipeline = pipeline or MessagePipeline(DefaultAgent())
    digest_service = DigestService(session_factory, source, pipeline)
    scheduler = DigestScheduler(digest_service) if enable_scheduler else None

    @app.post("/auth/register", status_code=status.HTTP_201_CREATED)
    def register(request: RegistrationRequest) -> dict[str, str | int]:
        with session_factory() as session:
            create_default_categories(session)
            categories = session.query(Category).filter(
                Category.name.in_(PROFILE_CATEGORIES.get(request.profile_type, ()))
            ).all()
            user = User(
                username=request.username,
                email=request.email,
                password_hash=password_hash.hash(request.password),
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
            if scheduler is not None:
                scheduler.schedule_user(user.id)
            return {
                "id": user.id,
                "username": user.username,
                "profile_type": request.profile_type,
            }

    @app.post("/auth/login")
    def login(request: LoginRequest) -> dict[str, str | int]:
        with session_factory() as session:
            user = (
                session.query(User)
                .filter(or_(User.username == request.login, User.email == request.login))
                .one_or_none()
            )
            if user is None or not password_hash.verify(request.password, user.password_hash):
                raise HTTPException(status_code=401, detail="Invalid credentials")
            access_token = token_urlsafe(32)
            active_tokens[access_token] = user.id
            return {
                "id": user.id,
                "username": user.username,
                "access_token": access_token,
            }

    bearer = HTTPBearer()

    def authenticated_user_id(
        credentials: HTTPAuthorizationCredentials = Depends(bearer),
    ) -> int:
        user_id = active_tokens.get(credentials.credentials)
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id

    @app.get("/auth/me")
    def current_user(
        user_id: int = Depends(authenticated_user_id),
    ) -> dict[str, str]:
        with session_factory() as session:
            user = session.get(User, user_id)
            if user is None:
                raise HTTPException(status_code=401, detail="Invalid token")
            return {"id": str(user.id), "username": user.username}

    @app.get("/chats")
    def list_chats(user_id: int = Depends(authenticated_user_id)) -> list[dict[str, str | int]]:
        return digest_service.sync_source_chats()

    @app.post("/subscriptions/{chat_id}", status_code=status.HTTP_201_CREATED)
    def subscribe(chat_id: int, user_id: int = Depends(authenticated_user_id)):
        try:
            digest_service.subscribe(user_id, chat_id)
        except ValueError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error
        return {"chat_id": chat_id, "subscribed": True}

    @app.delete("/subscriptions/{chat_id}")
    def unsubscribe(chat_id: int, user_id: int = Depends(authenticated_user_id)):
        digest_service.unsubscribe(user_id, chat_id)
        return {"chat_id": chat_id, "subscribed": False}

    @app.get("/digest")
    def get_digest(user_id: int = Depends(authenticated_user_id)):
        return digest_service.get_digest(user_id)

    @app.post("/digest/refresh")
    def refresh_digest(user_id: int = Depends(authenticated_user_id)):
        imported = digest_service.refresh_user(user_id)
        return {"imported": imported, "digest": digest_service.get_digest(user_id)}

    @app.put("/settings/refresh-interval")
    def set_refresh_interval(
        request: RefreshIntervalRequest,
        user_id: int = Depends(authenticated_user_id),
    ):
        try:
            digest_service.set_refresh_interval(user_id, request.minutes)
        except ValueError as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        if scheduler is not None:
            scheduler.schedule_user(user_id)
        return {"minutes": request.minutes}

    if scheduler is not None:
        @app.on_event("startup")
        def start_digest_scheduler():
            scheduler.start()

        @app.on_event("shutdown")
        def stop_digest_scheduler():
            scheduler.shutdown()

    return app
