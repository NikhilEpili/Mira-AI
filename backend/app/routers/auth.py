from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth_cookies import CSRF_HEADER_NAME, REFRESH_COOKIE_NAME, clear_refresh_cookie, set_refresh_cookie
from app.auth_errors import TRAINER_REGISTRATION_CLOSED
from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.models.user import ROLE_CLIENT, ROLE_TRAINER, User
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.security import (
    TOKEN_TYPE_REFRESH,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    new_csrf_token,
    new_invite_code,
    verify_password,
)
from app.services.session_rotation import rotate_user_tokens

router = APIRouter(prefix="/auth", tags=["auth"])

GENERIC_REGISTER_ERROR = "Unable to register with those details"
GENERIC_LOGIN_ERROR = "Invalid credentials"


def _issue_session(response: Response, user: User) -> TokenResponse:
    csrf_token = new_csrf_token()
    refresh_token = create_refresh_token(str(user.id), user.token_version, csrf_token=csrf_token)
    set_refresh_cookie(response, refresh_token)
    return TokenResponse(
        access_token=create_access_token(str(user.id), user.token_version),
        must_change_password=user.must_change_password,
        csrf_token=csrf_token,
    )


def _user_id_from_refresh_payload(payload: dict) -> tuple[int, int]:
    user_id = int(payload["sub"])
    token_version = int(payload.get("ver", 0))
    return user_id, token_version


async def _load_user_for_refresh(
    db: AsyncSession,
    payload: dict,
) -> User | None:
    try:
        user_id, token_version = _user_id_from_refresh_payload(payload)
    except (TypeError, ValueError):
        return None
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or user.token_version != token_version:
        return None
    return user


def _csrf_from_refresh_cookie(request: Request) -> str:
    token = request.cookies.get(REFRESH_COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF check failed")
    payload = decode_token(token, TOKEN_TYPE_REFRESH)
    if payload is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF check failed")
    csrf = payload.get("csrf")
    if not isinstance(csrf, str) or not csrf:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF check failed")
    header = request.headers.get(CSRF_HEADER_NAME)
    if header != csrf:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF check failed")
    return csrf


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    body: RegisterRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    role = ROLE_TRAINER if body.role == "trainer" else ROLE_CLIENT
    if role == ROLE_TRAINER and not settings.trainer_registration_open:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=TRAINER_REGISTRATION_CLOSED)

    existing = await db.execute(select(User).where(User.email == body.email.lower()))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=GENERIC_REGISTER_ERROR)

    trainer_id: int | None = None
    invite_code: str | None = None
    if role == ROLE_CLIENT:
        if not body.trainer_email or not body.invite_code:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=GENERIC_REGISTER_ERROR)
        trainer_result = await db.execute(
            select(User).where(
                User.email == body.trainer_email.lower(),
                User.role == ROLE_TRAINER,
                User.invite_code == body.invite_code.strip(),
            )
        )
        trainer = trainer_result.scalar_one_or_none()
        if trainer is None:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=GENERIC_REGISTER_ERROR)
        trainer_id = trainer.id
    else:
        invite_code = new_invite_code()

    user = User(
        email=body.email.lower(),
        hashed_password=hash_password(body.password),
        display_name=body.display_name.strip(),
        role=role,
        trainer_id=trainer_id,
        invite_code=invite_code,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return _issue_session(response, user)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, response: Response, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    result = await db.execute(select(User).where(User.email == body.email.lower()))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=GENERIC_LOGIN_ERROR)
    return _issue_session(response, user)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(request: Request, response: Response, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    _csrf_from_refresh_cookie(request)
    token = request.cookies.get(REFRESH_COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = decode_token(token, TOKEN_TYPE_REFRESH)
    if payload is None:
        clear_refresh_cookie(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = await _load_user_for_refresh(db, payload)
    if user is None:
        clear_refresh_cookie(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = await rotate_user_tokens(db, user)
    return _issue_session(response, user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> None:
    _csrf_from_refresh_cookie(request)
    token = request.cookies.get(REFRESH_COOKIE_NAME)
    if token:
        payload = decode_token(token, TOKEN_TYPE_REFRESH)
        if payload is not None:
            user = await _load_user_for_refresh(db, payload)
            if user is not None:
                await rotate_user_tokens(db, user)
    clear_refresh_cookie(response)


@router.post("/change-password", response_model=TokenResponse)
async def change_password(
    body: ChangePasswordRequest,
    request: Request,
    response: Response,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    _csrf_from_refresh_cookie(request)
    if not verify_password(body.current_password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=GENERIC_LOGIN_ERROR)
    user.hashed_password = hash_password(body.new_password)
    user.must_change_password = False
    user = await rotate_user_tokens(db, user)
    return _issue_session(response, user)


@router.get("/me", response_model=UserResponse)
async def me(user: User = Depends(get_current_user)) -> User:
    return user