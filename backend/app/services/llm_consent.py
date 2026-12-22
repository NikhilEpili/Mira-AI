from fastapi import HTTPException, status

from app.auth_errors import LLM_CONSENT_REQUIRED
from app.models.user import User


def require_llm_data_consent(user: User) -> None:
    if user.llm_data_consent_at is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=LLM_CONSENT_REQUIRED)