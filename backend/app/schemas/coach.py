from datetime import datetime

from pydantic import BaseModel, Field


class CoachChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class CoachMessageResponse(BaseModel):
    id: int
    role: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CoachChatResponse(BaseModel):
    reply: CoachMessageResponse
    history: list[CoachMessageResponse]
