from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.security import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH, PasswordPolicyError, validate_password


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)
    display_name: str = Field(min_length=1, max_length=120)
    role: str = Field(default="client", pattern="^(client|trainer)$")
    trainer_email: EmailStr | None = None
    invite_code: str | None = Field(default=None, min_length=6, max_length=32)

    @field_validator("password")
    @classmethod
    def password_policy(cls, value: str) -> str:
        try:
            return validate_password(value)
        except PasswordPolicyError as exc:
            raise ValueError(str(exc)) from exc


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=PASSWORD_MAX_LENGTH)
    new_password: str = Field(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH)

    @field_validator("new_password")
    @classmethod
    def password_policy(cls, value: str) -> str:
        try:
            return validate_password(value)
        except PasswordPolicyError as exc:
            raise ValueError(str(exc)) from exc


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    must_change_password: bool = False
    csrf_token: str


class UserResponse(BaseModel):
    id: int
    public_id: str
    email: EmailStr
    display_name: str
    role: str
    trainer_id: int | None = None
    invite_code: str | None = None
    must_change_password: bool = False
    llm_data_consent_at: datetime | None = None

    model_config = {"from_attributes": True}
