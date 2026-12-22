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
    TelegramCodeRequest,
    TelegramPasswordRequest,
    TelegramPhoneRequest,
)
from backend.app.auth.service import AuthService
from backend.app.core.tasks import TaskUpdate, list_tasks, update_task
from backend.app.core.digest import DigestService
from backend.app.processing.assistant import Question, answer
from backend.app.db.models import User
from backend.app.media import AvatarStorage
from backend.app.processing.noise import NoiseFilter, seed_default_noise_patterns
from backend.app.processing.pipeline import MessagePipeline
from backend.app.processing.gemini_agent import GeminiAgent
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
        GeminiAgent(), NoiseFilter(session_factory)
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

    @app.get("/sources/status")
    def sources_status(user_id: int = Depends(authenticated_user_id)):
        source_name = getattr(source, "source_name", "")
        telegram = source.for_user(user_id) if source_name == "telegram" and hasattr(source, "for_user") else source
        if source_name == "telegram" and hasattr(telegram, "auth_status"):
            try:
                connected = telegram.auth_status()
            except Exception:
                connected = False
            return {"source": "telegram", "configured": True, "connected": connected}
        return {"source": None, "configured": False, "connected": False}

    def telegram_source_or_error(user_id: int):
        if not all(hasattr(source, name) for name in ("auth_status", "request_code", "confirm_code")):
            raise HTTPException(status_code=503, detail="Telegram-источник не настроен")
        return source.for_user(user_id) if hasattr(source, "for_user") else source

    @app.get("/telegram/auth/status")
    def telegram_auth_status(user_id: int = Depends(authenticated_user_id)):
        telegram = telegram_source_or_error(user_id)
        try:
            return {"authorized": telegram.auth_status()}
        except Exception as error:
            raise HTTPException(status_code=502, detail=f"Не удалось проверить Telegram: {error}") from error

    @app.post("/telegram/auth/request-code")
    def telegram_request_code(
        request: TelegramPhoneRequest,
        user_id: int = Depends(authenticated_user_id),
    ):
        telegram = telegram_source_or_error(user_id)
        try:
            telegram.request_code(request.phone)
            return {"status": "code_sent"}
        except Exception as error:
            raise HTTPException(status_code=400, detail=f"Не удалось отправить код Telegram: {error}") from error

    @app.post("/telegram/auth/confirm-code")
    def telegram_confirm_code(
        request: TelegramCodeRequest,
        user_id: int = Depends(authenticated_user_id),
    ):
        telegram = telegram_source_or_error(user_id)
        try:
            authorized = telegram.confirm_code(request.code)
            return {"authorized": authorized, "requires_password": not authorized}
        except Exception as error:
            raise HTTPException(status_code=400, detail=f"Неверный код Telegram: {error}") from error

    @app.post("/telegram/auth/confirm-password")
    def telegram_confirm_password(
        request: TelegramPasswordRequest,
        user_id: int = Depends(authenticated_user_id),
    ):
        telegram = telegram_source_or_error(user_id)
        if not hasattr(telegram, "confirm_password"):
            raise HTTPException(status_code=503, detail="Telegram-источник не настроен")
        try:
            telegram.confirm_password(request.password)
            return {"authorized": True}
        except Exception as error:
            raise HTTPException(status_code=400, detail=f"Неверный пароль Telegram: {error}") from error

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

    from backend.app.processing.summary import summary

    @app.get("/tasks")
    def tasks(user_id: int = Depends(authenticated_user_id)):
        return list_tasks(digest_service, user_id)

    @app.put("/tasks/{message_id}")
    def edit_task(message_id: int, data: TaskUpdate, user_id: int = Depends(authenticated_user_id)):
        return update_task(digest_service, user_id, message_id, data)

    @app.post("/digest/ask")
    def ask_digest(request: Question, user_id: int = Depends(authenticated_user_id)):
        return answer(digest_service, user_id, request)

    @app.get("/digest/summary")
    def read_summary(user_id: int = Depends(authenticated_user_id)):
        return summary(digest_service, session_factory, user_id)

    @app.post("/digest/summary")
    def make_summary(user_id: int = Depends(authenticated_user_id)):
        return summary(digest_service, session_factory, user_id, create=True)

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
