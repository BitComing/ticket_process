from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.graph.workflow import run_workflow
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.incident import IncidentSnapshot
from app.services.conversation_service import ConversationService
from app.services.ticket_service import TicketService, serialize_ticket

router = APIRouter(prefix="/api", tags=["chat"])


def _snapshot_state(state: dict) -> IncidentSnapshot:
    return IncidentSnapshot(**{key: value for key, value in state.items() if key in IncidentSnapshot.model_fields})


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    conversations = ConversationService(db)
    state = conversations.get_or_create_state(payload.session_id, payload.user_id)
    state["session_id"] = payload.session_id
    state["user_id"] = payload.user_id
    state["latest_user_message"] = payload.message
    state.setdefault("messages", []).append({"role": "user", "content": payload.message})

    state = run_workflow(state, db)
    state.setdefault("messages", []).append({"role": "assistant", "content": state.get("reply", "")})
    conversations.save_state(payload.session_id, payload.user_id, state)

    ticket = None
    if state.get("ticket_id"):
        ticket_model = TicketService(db).get_ticket(state["ticket_id"])
        ticket = serialize_ticket(ticket_model) if ticket_model else None

    return ChatResponse(
        session_id=payload.session_id,
        reply=state.get("reply", ""),
        state=_snapshot_state(state),
        ticket=ticket,
        next_action=state.get("next_action", "end"),
    )
