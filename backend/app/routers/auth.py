"""Authentication and user profile API endpoints."""

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from backend.app.config import get_settings
from backend.app.core.security import AUTH_COOKIE_NAME, create_access_token
from backend.app.database import get_db
from backend.app.dependencies import extract_token_from_request, get_current_user
from backend.app.models.user import User
from backend.app.schemas.auth import (
    AuthResponse,
    MessageResponse,
    PasswordChangeRequest,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
    UserResponse,
)
from backend.app.services import auth_service

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _set_auth_cookie(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    user = auth_service.register_user(db, payload)
    token, _jti, _exp = create_access_token(user.id)
    _set_auth_cookie(response, token)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: UserLoginRequest, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    user = auth_service.authenticate_user(db, payload)
    token, _jti, _exp = create_access_token(user.id)
    _set_auth_cookie(response, token)
    return AuthResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/logout", response_model=MessageResponse)
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> MessageResponse:
    token = extract_token_from_request(request)
    auth_service.revoke_token(db, token)
    response.delete_cookie(key=AUTH_COOKIE_NAME, path="/")
    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.put("/profile", response_model=UserResponse)
def update_profile(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    updated = auth_service.update_profile(db, current_user, payload)
    return UserResponse.model_validate(updated)


@router.put("/password", response_model=MessageResponse)
def change_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    auth_service.change_password(db, current_user, payload)
    return MessageResponse(message="Password updated successfully")
