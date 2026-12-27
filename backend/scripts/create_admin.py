"""Create (or promote) an admin user.

Usage (from the backend folder):
    python -m scripts.create_admin "Admin Name" admin@example.com StrongPass123
"""

import sys

import app.db.models  # noqa: F401
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.modules.users import repository as user_repo
from app.modules.users.models import User, UserRole


def main(full_name: str, email: str, password: str) -> None:
    email = email.lower()
    with SessionLocal() as db:
        user = user_repo.get_by_email(db, email)
        if user:
            user.role = UserRole.ADMIN
            print(f"Promoted existing user {email} to admin")
        else:
            user_repo.add(
                db,
                User(
                    full_name=full_name,
                    email=email,
                    hashed_password=hash_password(password),
                    role=UserRole.ADMIN,
                ),
            )
            print(f"Created admin {email}")
        db.commit()


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit('Usage: python -m scripts.create_admin "Full Name" email password')
    main(*sys.argv[1:])
