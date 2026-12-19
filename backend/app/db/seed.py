from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.db.models import Category


DEFAULT_CATEGORIES = (
    "tasks",
    "study",
    "university_events",
    "family",
    "news",
    "cooking",
    "work",
    "clients",
    "hobbies",
)


def create_default_categories(session: Session) -> None:
    existing_names = set(session.scalars(select(Category.name)).all())
    missing_categories = [
        Category(name=name)
        for name in DEFAULT_CATEGORIES
        if name not in existing_names
    ]
    session.add_all(missing_categories)
    session.commit()
