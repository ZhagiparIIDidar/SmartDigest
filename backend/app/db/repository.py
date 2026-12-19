from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.models import User


class UserRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, user: User) -> User:
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)
        return user

    def get_by_username(self, username: str) -> User | None:
        return self.session.scalar(select(User).where(User.username == username))
