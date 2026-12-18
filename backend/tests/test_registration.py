from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import Session, sessionmaker
from pwdlib import PasswordHash

from backend.app.db.models import Base, Profile, User
from backend.app.main import create_app


def test_successful_registration_creates_user_and_profile() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    client = TestClient(create_app(session_factory))

    response = client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "strong-password",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )

    assert response.status_code == 201
    assert response.json()["username"] == "student"
    assert response.json()["profile_type"] == "student"

    with Session(engine) as session:
        user = session.query(User).filter_by(username="student").one()
        assert user.profile is not None
        assert user.profile.profile_type == "student"
        assert user.birth_date == date(2005, 5, 20)


def test_registered_password_is_stored_as_a_hash() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    client = TestClient(create_app(session_factory))

    client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "strong-password",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )

    with Session(engine) as session:
        user = session.query(User).filter_by(username="student").one()
        assert user.password_hash != "strong-password"
        assert PasswordHash.recommended().verify("strong-password", user.password_hash)


def test_weak_password_is_rejected() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    client = TestClient(create_app(sessionmaker(bind=engine)))

    response = client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "short",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )

    assert response.status_code == 422


def test_invalid_email_is_rejected() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    client = TestClient(create_app(sessionmaker(bind=engine)))

    response = client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "not-an-email",
            "password": "strong-password",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )

    assert response.status_code == 422


def test_future_birth_date_is_rejected() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    client = TestClient(create_app(sessionmaker(bind=engine)))

    response = client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "strong-password",
            "birth_date": "2027-01-01",
            "profile_type": "student",
        },
    )

    assert response.status_code == 422


def test_user_can_log_in_by_username() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    client = TestClient(create_app(session_factory))

    client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "strong-password",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )

    response = client.post(
        "/auth/login",
        json={"login": "student", "password": "strong-password"},
    )

    assert response.status_code == 200
    assert response.json()["username"] == "student"


def test_user_can_log_in_by_email() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    client = TestClient(create_app(session_factory))

    client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "strong-password",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )

    response = client.post(
        "/auth/login",
        json={"login": "student@example.com", "password": "strong-password"},
    )

    assert response.status_code == 200
    assert response.json()["username"] == "student"


def test_invalid_password_returns_401() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine)
    client = TestClient(create_app(session_factory))

    client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "strong-password",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )

    response = client.post(
        "/auth/login",
        json={"login": "student", "password": "wrong-password"},
    )

    assert response.status_code == 401


def test_nonexistent_user_returns_same_401_as_invalid_password() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    client = TestClient(create_app(sessionmaker(bind=engine)))

    response = client.post(
        "/auth/login",
        json={"login": "missing", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid credentials"


def test_protected_address_requires_authentication() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    client = TestClient(create_app(sessionmaker(bind=engine)))

    response = client.get("/auth/me")

    assert response.status_code == 401


def test_authenticated_user_can_access_current_user() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    client = TestClient(create_app(sessionmaker(bind=engine)))
    client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "strong-password",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )
    login = client.post(
        "/auth/login",
        json={"login": "student", "password": "strong-password"},
    )

    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {login.json()['access_token']}"},
    )

    assert response.status_code == 200
    assert response.json()["username"] == "student"


def test_student_profile_gets_default_categories() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    client = TestClient(create_app(sessionmaker(bind=engine)))

    response = client.post(
        "/auth/register",
        json={
            "username": "student",
            "email": "student@example.com",
            "password": "strong-password",
            "birth_date": "2005-05-20",
            "profile_type": "student",
        },
    )

    assert response.status_code == 201
    with Session(engine) as session:
        user = session.query(User).filter_by(username="student").one()
        assert {category.name for category in user.profile.categories} == {
            "tasks",
            "study",
            "university_events",
        }


def test_working_profile_requires_work_subtype() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    client = TestClient(create_app(sessionmaker(bind=engine)))

    response = client.post(
        "/auth/register",
        json={
            "username": "worker",
            "email": "worker@example.com",
            "password": "strong-password",
            "birth_date": "1990-05-20",
            "profile_type": "working",
        },
    )

    assert response.status_code == 422
