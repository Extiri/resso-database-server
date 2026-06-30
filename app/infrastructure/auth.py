from typing import Optional

from fastapi import Request, HTTPException, status
from app.infrastructure.config import settings


class AuthData:
    def __init__(self, username: Optional[str]):
        self.username = username


async def verify_token(request: Request) -> AuthData:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header. Expected: Bearer <token>",
        )

    token = auth_header[7:]

    if not settings.tokens:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Server token not configured. Set RESSO_TOKENS or RESSO_TOKEN in environment.",
        )

    if token not in settings.tokens:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )

    return AuthData(username=settings.tokens[token])
