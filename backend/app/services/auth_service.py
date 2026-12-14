"""Authentication and user profile business logic."""

from datetime import datetime, timezone

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.app.core.exceptions import AppError, ConflictError, UnauthorizedError
from backend.app.core.security import decode_access_token, hash_password, verify_password
from backend.app.models.user import RevokedToken, User
from backend.app.schemas.auth import (
    PasswordChangeRequest,
    UserLoginRequest,
    UserProfileUpdateRequest,
    UserRegisterRequest,
)


def register_user(db: Session, payload: UserRegisterRequest) -> User:
    """Create a new user account with hashed password."""
    normalized_email = payload.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise ConflictError("An account with this email already exists")

    user = User(
        name=payload.name,
        email=normalized_email,
        password_hash=hash_password(payload.password),
        currency_symbol=payload.currency_symbol,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, payload: UserLoginRequest) -> User:
    """Validate user credentials and return the authenticated user."""
    normalized_email = payload.email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")
    return user


def revoke_token(db: Session, token: str | None) -> None:
    """Persistently revoke a JWT so logout invalidates Bearer and cookie sessions."""
    if not token:
        return
    try:
        payload = decode_access_token(token)
        jti = str(payload["jti"])
        exp_ts = int(payload["exp"])
    except Exception:
        return

    now = datetime.now(timezone.utc)
    db.execute(delete(RevokedToken).where(RevokedToken.expires_at < now))

    existing = db.scalar(select(RevokedToken).where(RevokedToken.jti == jti))
    if existing is None:
        db.add(
            RevokedToken(
                jti=jti,
                expires_at=datetime.fromtimestamp(exp_ts, tz=timezone.utc),
            )
        )
    db.commit()


def update_profile(db: Session, user: User, payload: UserProfileUpdateRequest) -> User:
    """Update authenticated user's profile settings."""
    user.name = payload.name
    user.currency_symbol = payload.currency_symbol
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, user: User, payload: PasswordChangeRequest) -> None:
    """Verify current password and update to a new hashed password."""
    if not verify_password(payload.current_password, user.password_hash):
        raise AppError("Current password is incorrect", status_code=400)
    if verify_password(payload.new_password, user.password_hash):
        raise AppError("New password must be different from the current password", status_code=400)

    user.password_hash = hash_password(payload.new_password)
    db.commit()
