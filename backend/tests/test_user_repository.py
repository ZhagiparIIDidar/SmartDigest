from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.app.db.models import Base, User
from backend.app.db.repository import UserRepository


def test_user_can_be_saved_and_found_by_username() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        repository = UserRepository(session)
        user = User(
            username="student",
            email="student@example.com",
            password_hash="hashed-password",
        )

        repository.add(user)
        found_user = repository.get_by_username("student")

        assert found_user is not None
        assert found_user.id == user.id
        assert found_user.username == "student"
