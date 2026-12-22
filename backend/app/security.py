import re
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import bcrypt
from jose import JWTError, jwt

from app.config import settings

ALGORITHM = "HS256"
TOKEN_TYPE_ACCESS = "access"
TOKEN_TYPE_REFRESH = "refresh"
PASSWORD_MIN_LENGTH = 10
PASSWORD_MAX_LENGTH = 128
_PASSWORD_COMPLEXITY = re.compile(r"^(?=.*[A-Za-z])(?=.*\d).+$")


class PasswordPolicyError(ValueError):
    pass


def validate_password(password: str) -> str:
    if len(password) < PASSWORD_MIN_LENGTH or len(password) > PASSWORD_MAX_LENGTH:
        raise PasswordPolicyError(
            f"Password must be {PASSWORD_MIN_LENGTH}-{PASSWORD_MAX_LENGTH} characters"
        )
    if not _PASSWORD_COMPLEXITY.match(password):
        raise PasswordPolicyError("Password must include at least one letter and one number")
    return password


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    if len(plain) > PASSWORD_MAX_LENGTH:
        return False
    return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))


def new_invite_code() -> str:
    return secrets.token_urlsafe(9)


def create_token(
    subject: str,
    *,
    token_type: str,
    token_version: int,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    expire = datetime.now(UTC) + expires_delta
    payload: dict[str, Any] = {
        "sub": subject,
        "typ": token_type,
        "ver": token_version,
        "exp": expire,
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def new_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def create_access_token(subject: str, token_version: int = 0) -> str:
    return create_token(
        subject,
        token_type=TOKEN_TYPE_ACCESS,
        token_version=token_version,
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
    )


def create_refresh_token(subject: str, token_version: int = 0, *, csrf_token: str) -> str:
    return create_token(
        subject,
        token_type=TOKEN_TYPE_REFRESH,
        token_version=token_version,
        expires_delta=timedelta(days=settings.refresh_token_expire_days),
        extra_claims={"csrf": csrf_token},
    )


def decode_token(token: str, expected_type: str) -> dict[str, Any] | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except JWTError:
        return None
    if payload.get("typ") != expected_type:
        return None
    sub = payload.get("sub")
    if sub is None:
        return None
    return payload


def user_id_from_access_token(token: str) -> str | None:
    payload = decode_token(token, TOKEN_TYPE_ACCESS)
    if payload is None:
        return None
    sub = payload.get("sub")
    return str(sub) if sub is not None else None
