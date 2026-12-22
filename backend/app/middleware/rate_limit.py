"""In-memory sliding-window rate limiting for API routes."""

from __future__ import annotations

from typing import Callable

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from app.config import settings
from app.middleware.client_ip import client_ip
from app.middleware.sliding_window import SlidingWindowLimiter
from app.security import user_id_from_access_token

limiter = SlidingWindowLimiter()


def _user_id_from_request(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        return None
    token = auth[7:].strip()
    if not token:
        return None
    return user_id_from_access_token(token)


def _route_limit(path: str, method: str) -> tuple[int, int] | None:
    if method != "POST":
        return None
    normalized = path.rstrip("/")
    if normalized.endswith("/auth/login") or normalized.endswith("/auth/register"):
        return settings.auth_rate_limit_per_minute, 60
    if normalized.endswith("/auth/refresh") or normalized.endswith("/auth/change-password"):
        return settings.auth_rate_limit_per_minute, 60
    if normalized.endswith("/coach/chat") or normalized.endswith("/chat"):
        return settings.chat_rate_limit_per_minute, 60
    return None


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        limit_rule = _route_limit(request.url.path, request.method.upper())
        if limit_rule is None:
            return await call_next(request)

        limit, window = limit_rule
        user_id = _user_id_from_request(request)
        key = f"user:{user_id}" if user_id else f"ip:{client_ip(request)}"
        allowed, retry_after = await limiter.allow(key, limit, window)
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Try again shortly."},
                headers={"Retry-After": str(retry_after)},
            )
        return await call_next(request)
