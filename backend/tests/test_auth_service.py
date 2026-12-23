from datetime import date

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.auth.schemas import RegistrationRequest
from backend.app.auth.service import AuthService
from backend.app.db.models import Base


def test_auth_service_registers_and_authenticates_without_http() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    service = AuthService(sessionmaker(bind=engine))

    service.register(
        RegistrationRequest(
            username="student",
            email="student@example.com",
            password="strong-password",
            birth_date=date(2005, 5, 20),
            profile_type="student",
        )
    )
    login = service.login("student", "strong-password")

    assert login["username"] == "student"
    assert service.user_id_from_token(str(login["access_token"])) == login["id"]


def test_refresh_token_rotates_and_old_token_stops_working() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    service = AuthService(sessionmaker(bind=engine))
    service.register(
        RegistrationRequest(
            username="student",
            email="student@example.com",
            password="strong-password",
            birth_date=date(2005, 5, 20),
            profile_type="student",
        )
    )
    login = service.login("student", "strong-password")

    refreshed = service.refresh(str(login["refresh_token"]))

    assert refreshed["username"] == "student"
    assert refreshed["refresh_token"] != login["refresh_token"]
    try:
        service.refresh(str(login["refresh_token"]))
    except ValueError as error:
        assert str(error) == "Invalid refresh token"
    else:
        raise AssertionError("revoked refresh token was accepted")


def test_logout_revokes_refresh_token() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    service = AuthService(sessionmaker(bind=engine))
    service.register(
        RegistrationRequest(
            username="student",
            email="student@example.com",
            password="strong-password",
            birth_date=date(2005, 5, 20),
            profile_type="student",
        )
    )
    login = service.login("student", "strong-password")

    service.logout(str(login["refresh_token"]))

    try:
        service.refresh(str(login["refresh_token"]))
    except ValueError as error:
        assert str(error) == "Invalid refresh token"
    else:
        raise AssertionError("logged-out refresh token was accepted")
