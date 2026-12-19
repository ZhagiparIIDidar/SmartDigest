import os
from pathlib import Path
from typing import Callable

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from backend.app.auth.schemas import (
    LoginRequest,
    LogoutRequest,
    RefreshIntervalRequest,
    RefreshRequest,
    RegistrationRequest,
)
from backend.app.auth.service import AuthService
from backend.app.core.digest import DigestService
from backend.app.db.models import User
from backend.app.media import AvatarStorage
from backend.app.processing.noise import NoiseFilter, seed_default_noise_patterns
from backend.app.processing.pipeline import MessagePipeline
from backend.app.scheduler import DigestScheduler
from backend.app.sources.mock import MockSource


class DefaultAgent:
    def analyze(self, text: str) -> dict[str, str]:
        return {"category": "news", "importance": "medium"}


def create_app(session_factory: Callable, source=None, pipeline=None, enable_scheduler=False):
    app = FastAPI()
    auth_service = AuthService(session_factory)
    seed_default_noise_patterns(session_factory)
    source = source or MockSource()
    pipeline = pipeline or MessagePipeline(
        DefaultAgent(), NoiseFilter(session_factory)
    )
    avatar_storage = AvatarStorage(Path(os.getenv("DAY_NEWS_MEDIA_ROOT", "media")) / "chat-avatars")
    digest_service = DigestService(session_factory, source, pipeline, avatar_storage)
    scheduler = DigestScheduler(digest_service) if enable_scheduler else None

    cors_origins = os.getenv("DAY_NEWS_CORS_ORIGINS", "http://localhost:5173").split(",")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in cors_origins],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    from fastapi.staticfiles import StaticFiles

    app.mount("/media/chat-avatars", StaticFiles(directory=str(avatar_storage.root)), name="chat-avatars")

    @app.post("/auth/register", status_code=status.HTTP_201_CREATED)
    def register(request: RegistrationRequest) -> dict[str, str | int]:
        result = auth_service.register(request)
        if scheduler is not None:
            scheduler.schedule_user(int(result["id"]))
        return result

    @app.post("/auth/login")
    def login(request: LoginRequest) -> dict[str, str | int]:
        try:
            return auth_service.login(request.login, request.password)
        except ValueError as error:
            raise HTTPException(status_code=401, detail=str(error)) from error

    @app.post("/auth/refresh")
    def refresh(request: RefreshRequest):
        try:
            return auth_service.refresh(request.refresh_token)
        except ValueError as error:
            raise HTTPException(status_code=401, detail=str(error)) from error

    @app.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
    def logout(request: LogoutRequest):
        auth_service.logout(request.refresh_token)

    bearer = HTTPBearer()

    def authenticated_user_id(
        credentials: HTTPAuthorizationCredentials = Depends(bearer),
    ) -> int:
        user_id = auth_service.user_id_from_token(credentials.credentials)
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id

    @app.get("/auth/me")
    def current_user(
        user_id: int = Depends(authenticated_user_id),
    ) -> dict[str, str]:
        try:
            return auth_service.get_current_user(user_id)
        except ValueError as error:
            raise HTTPException(status_code=401, detail=str(error)) from error

    @app.get("/chats")
    def list_chats(
        page: int | None = Query(None, ge=1),
        page_size: int = Query(20, ge=1, le=100),
        refresh: bool = False,
        user_id: int = Depends(authenticated_user_id),
    ):
        if page is None:
            return digest_service.sync_source_chats(user_id, force=refresh)
        return digest_service.get_chats_page(user_id, page, page_size, force=refresh)

    @app.get("/subscriptions")
    def list_subscriptions(user_id: int = Depends(authenticated_user_id)):
        return digest_service.get_subscriptions(user_id)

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
    def get_digest(
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
        user_id: int = Depends(authenticated_user_id),
    ):
        return digest_service.get_digest(user_id, page, page_size)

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
