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
