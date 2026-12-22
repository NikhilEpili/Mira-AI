from fastapi import APIRouter, Depends, HTTPException, status

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_client_user
from app.models.fitness import CoachMessage, FitnessProfile
from app.models.user import User
from app.schemas.coach import CoachChatRequest, CoachChatResponse, CoachMessageResponse
from app.services.chat_guardrails import SAFE_CRISIS_REPLY, sanitize_user_message
from app.services.coach_messages import history_for_llm, new_encrypted_message, to_response
from app.services.llm_consent import require_llm_data_consent
from app.services.mira_chat import process_client_chat

router = APIRouter(prefix="/chat", tags=["chat"])


async def _history_response(db: AsyncSession, user_id: int) -> list[CoachMessageResponse]:
    result = await db.execute(
        select(CoachMessage)
        .where(CoachMessage.user_id == user_id)
        .order_by(CoachMessage.created_at.asc())
        .limit(50)
    )
    return [to_response(m, user_id) for m in result.scalars().all()]


@router.get("/history", response_model=list[CoachMessageResponse])
async def chat_history(
    user: User = Depends(get_client_user),
    db: AsyncSession = Depends(get_db),
) -> list[CoachMessageResponse]:
    require_llm_data_consent(user)
    return await _history_response(db, user.id)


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
    require_llm_data_consent(user)

    guard = sanitize_user_message(body.message)
    if not guard.allowed:
        if guard.crisis:
            reply_text = SAFE_CRISIS_REPLY
            user_msg = new_encrypted_message(user.id, "user", "[crisis message withheld]")
            db.add(user_msg)
            await db.flush()
            assistant_msg = new_encrypted_message(user.id, "assistant", reply_text)
            db.add(assistant_msg)
            await db.commit()
            await db.refresh(assistant_msg)
            return CoachChatResponse(
                reply=to_response(assistant_msg, user.id),
                history=await _history_response(db, user.id),
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message blocked by safety filters",
        )

    history_result = await db.execute(
        select(CoachMessage)
        .where(CoachMessage.user_id == user.id)
        .order_by(CoachMessage.created_at.desc())
        .limit(20)
    )
    prior = list(reversed(list(history_result.scalars().all())))
    history_payload = history_for_llm(prior, user.id)

    user_msg = new_encrypted_message(user.id, "user", guard.sanitized_text)
    db.add(user_msg)
    await db.flush()

    reply_text = await process_client_chat(
        db, user, profile, history_payload, guard.sanitized_text
    )
    assistant_msg = new_encrypted_message(user.id, "assistant", reply_text)
    db.add(assistant_msg)
    await db.commit()
    await db.refresh(assistant_msg)

    return CoachChatResponse(
        reply=to_response(assistant_msg, user.id),
        history=await _history_response(db, user.id),
    )
