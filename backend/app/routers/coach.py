from fastapi import APIRouter

from app.routers.chat import chat, chat_history
from app.schemas.coach import CoachChatResponse, CoachMessageResponse

router = APIRouter(prefix="/coach", tags=["coach"])

router.add_api_route("/history", chat_history, methods=["GET"], response_model=list[CoachMessageResponse])
router.add_api_route("/chat", chat, methods=["POST"], response_model=CoachChatResponse)
