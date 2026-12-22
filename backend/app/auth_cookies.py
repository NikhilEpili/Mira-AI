from fastapi import Response

from app.config import settings

REFRESH_COOKIE_NAME = "mira_refresh"
CSRF_HEADER_NAME = "x-mira-csrf"


def set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.cookies_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path="/api/v1/auth",
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE_NAME,
        path="/api/v1/auth",
        secure=settings.cookies_secure,
        httponly=True,
        samesite=settings.cookie_samesite,
    )
