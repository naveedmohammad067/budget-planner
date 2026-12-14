"""FastAPI dependencies for database sessions and authenticated user resolution."""

from fastapi import Depends, Request
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.core.exceptions import UnauthorizedError
from backend.app.core.security import AUTH_COOKIE_NAME, decode_access_token
from backend.app.database import get_db
from backend.app.models.user import RevokedToken, User


def extract_token_from_request(request: Request) -> str | None:
    """Extract JWT from Authorization Bearer header or secure HTTP-only cookie."""
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if token:
            return token
    cookie_token = request.cookies.get(AUTH_COOKIE_NAME)
    if cookie_token:
        return cookie_token.strip()
    return None


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Resolve and validate the authenticated user from verified JWT credentials."""
    token = extract_token_from_request(request)
    if not token:
        raise UnauthorizedError("Authentication required")

    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])
        jti = str(payload["jti"])
    except (InvalidTokenError, ValueError, KeyError) as exc:
        raise UnauthorizedError("Invalid or expired authentication token") from exc

    revoked = db.scalar(select(RevokedToken.id).where(RevokedToken.jti == jti))
    if revoked is not None:
        raise UnauthorizedError("Session has been logged out")

    user = db.get(User, user_id)
    if user is None:
        raise UnauthorizedError("Authenticated user no longer exists")

    return user
