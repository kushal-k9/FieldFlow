from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.rate_limit import auth_limiter
from app.db.session import DbSession
from app.modules.auth import service
from app.modules.auth.dependencies import CurrentUser
from app.modules.auth.schemas import RegisterRequest, TokenResponse
from app.modules.users.schemas import UserRead

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(auth_limiter)],
)
def register(data: RegisterRequest, db: DbSession):
    return service.register_user(db, data)


@router.post("/login", response_model=TokenResponse, dependencies=[Depends(auth_limiter)])
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession):
    """OAuth2 form login. Send the email in the `username` field."""
    token = service.login(db, form.username, form.password)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser):
    return user
