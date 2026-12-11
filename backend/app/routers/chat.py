from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_client_user
from app.models.fitness import CoachMessage, FitnessProfile
from app.models.user import User
from app.schemas.coach import CoachChatRequest, CoachChatResponse, CoachMessageResponse
from app.services.mira_chat import process_client_chat

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/history", response_model=list[CoachMessageResponse])
async def chat_history(
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> list[CoachMessage]:
    result = await db.execute(
        select(CoachMessage)
        .where(CoachMessage.user_id == user.id)
        .order_by(CoachMessage.created_at.asc())
        .limit(50)
    )
    return list(result.scalars().all())


@router.post("", response_model=CoachChatResponse)
async def chat(
    body: CoachChatRequest,
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> CoachChatResponse:
    profile_result = await db.execute(select(FitnessProfile).where(FitnessProfile.user_id == user.id))
    profile = profile_result.scalar_one_or_none()
    if profile is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Complete your profile first")

    history_result = await db.execute(
        select(CoachMessage)
        .where(CoachMessage.user_id == user.id)
        .order_by(CoachMessage.created_at.desc())
        .limit(20)
    )
    prior = list(reversed(list(history_result.scalars().all())))
    history_payload = [{"role": m.role, "content": m.content} for m in prior]

    user_msg = CoachMessage(user_id=user.id, role="user", content=body.message.strip())
    db.add(user_msg)
    await db.flush()

    reply_text = await process_client_chat(db, user, profile, history_payload, body.message)
    assistant_msg = CoachMessage(user_id=user.id, role="assistant", content=reply_text)
    db.add(assistant_msg)
    await db.commit()
    await db.refresh(user_msg)
    await db.refresh(assistant_msg)

    full_history = await db.execute(
        select(CoachMessage)
        .where(CoachMessage.user_id == user.id)
        .order_by(CoachMessage.created_at.asc())
        .limit(50)
    )
    messages = list(full_history.scalars().all())
    return CoachChatResponse(
        reply=CoachMessageResponse.model_validate(assistant_msg),
        history=[CoachMessageResponse.model_validate(m) for m in messages],
    )