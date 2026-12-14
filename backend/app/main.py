from datetime import date
from typing import Callable

from fastapi import FastAPI, status
from pydantic import BaseModel, Field, field_validator
from pwdlib import PasswordHash

from backend.app.db.models import Profile, User


class RegistrationRequest(BaseModel):
    username: str
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    password: str = Field(min_length=8)
    birth_date: date
    profile_type: str

    @field_validator("birth_date")
    @classmethod
    def birth_date_must_not_be_in_the_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("birth_date must not be in the future")
        return value


def create_app(session_factory: Callable):
    app = FastAPI()
    password_hash = PasswordHash.recommended()

    @app.post("/auth/register", status_code=status.HTTP_201_CREATED)
    def register(request: RegistrationRequest) -> dict[str, str | int]:
        with session_factory() as session:
            user = User(
                username=request.username,
                email=request.email,
                password_hash=password_hash.hash(request.password),
                birth_date=request.birth_date,
                profile=Profile(profile_type=request.profile_type),
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            return {
                "id": user.id,
                "username": user.username,
                "profile_type": request.profile_type,
            }

    return app
