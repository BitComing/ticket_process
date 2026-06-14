from typing import Literal

from pydantic import BaseModel, Field

TicketStatus = Literal["created", "assigned", "in_progress", "resolved", "reopened", "closed"]


class TicketCreate(BaseModel):
    reporter_name: str
    contact: str
    device_type: str
    device_id: str
    location: str
    issue_description: str
    priority: str = "medium"
    source: str = "ai_customer_service"


class TicketUpdate(BaseModel):
    status: TicketStatus
    event_note: str | None = None


class TicketRead(BaseModel):
    ticket_id: str
    status: TicketStatus
    reporter_name: str
    contact: str
    device_type: str
    device_id: str
    location: str
    issue_description: str
    priority: str
    assigned_team: str | None = None
    estimated_response_minutes: int | None = None


class TicketCreateResponse(BaseModel):
    ticket_id: str
    status: TicketStatus
    assigned_team: str
    estimated_response_minutes: int


class TicketEventRead(BaseModel):
    ticket_id: str
    event_type: str
    payload: dict = Field(default_factory=dict)
