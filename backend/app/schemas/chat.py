from pydantic import BaseModel

from app.schemas.incident import IncidentSnapshot
from app.schemas.ticket import TicketRead


class ChatRequest(BaseModel):
    session_id: str
    user_id: str | None = None
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    state: IncidentSnapshot
    ticket: TicketRead | None = None
    next_action: str
