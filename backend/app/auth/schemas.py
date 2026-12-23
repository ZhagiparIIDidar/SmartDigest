from datetime import date

from pydantic import BaseModel, Field, field_validator, model_validator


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


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str


class RefreshIntervalRequest(BaseModel):
    minutes: int


class TelegramPhoneRequest(BaseModel):
    phone: str = Field(min_length=5, max_length=30)


class TelegramCodeRequest(TelegramPhoneRequest):
    code: str = Field(min_length=3, max_length=10)


class TelegramPasswordRequest(BaseModel):
    password: str = Field(min_length=1, max_length=255)
