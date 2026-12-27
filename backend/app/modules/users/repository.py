"""Data access for users. Only SQL queries live here; no business rules."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.users.models import User


def get_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def list_users(db: Session, *, skip: int = 0, limit: int = 50) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id).offset(skip).limit(limit)))


def add(db: Session, user: User) -> User:
    db.add(user)
    db.flush()  # assigns user.id without committing; the service owns the transaction
    return user
