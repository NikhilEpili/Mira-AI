from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=120)
    role: str = Field(default="client", pattern="^(client|trainer)$")
    trainer_email: EmailStr | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    public_id: str
    email: EmailStr
    display_name: str
    role: str
    trainer_id: int | None = None

    model_config = {"from_attributes": True}