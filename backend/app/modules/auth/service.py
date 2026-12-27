"""Authentication business logic: registration and credential checks."""

from sqlalchemy.orm import Session

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.auth.schemas import RegisterRequest
from app.modules.users import repository as user_repo
from app.modules.users.models import User, UserRole


def register_user(db: Session, data: RegisterRequest) -> User:
    if user_repo.get_by_email(db, data.email):
        raise ConflictError("An account with this email already exists")

    # Self-registration always creates a technician. Admins are created via scripts/create_admin.py.
    user = User(
        full_name=data.full_name,
        email=data.email,
        hashed_password=hash_password(data.password),
        role=UserRole.TECHNICIAN,
    )
    user_repo.add(db, user)
    db.commit()
    db.refresh(user)
    return user


def login(db: Session, email: str, password: str) -> str:
    user = user_repo.get_by_email(db, email.lower())
    # Same error for "no user" and "wrong password" so attackers can't discover emails.
    if not user or not verify_password(password, user.hashed_password):
        raise AuthenticationError("Incorrect email or password")
    return create_access_token(user.id)
