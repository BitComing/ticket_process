from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas.ticket import TicketCreate, TicketCreateResponse, TicketRead, TicketUpdate
from app.services.ticket_service import TicketService, serialize_ticket

router = APIRouter(prefix="/mock-tickets", tags=["mock-tickets"])


@router.post("", response_model=TicketCreateResponse)
def create_ticket(payload: TicketCreate, db: Session = Depends(get_db)) -> TicketCreateResponse:
    ticket = TicketService(db).create_ticket(payload)
    return TicketCreateResponse(
        ticket_id=ticket.ticket_id,
        status=ticket.status,
        assigned_team=ticket.assigned_team or "general_support",
        estimated_response_minutes=ticket.estimated_response_minutes or 60,
    )


@router.get("/{ticket_id}", response_model=TicketRead)
def get_ticket(ticket_id: str, db: Session = Depends(get_db)) -> TicketRead:
    ticket = TicketService(db).get_ticket(ticket_id)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return serialize_ticket(ticket)


@router.patch("/{ticket_id}", response_model=TicketRead)
def update_ticket(ticket_id: str, payload: TicketUpdate, db: Session = Depends(get_db)) -> TicketRead:
    ticket = TicketService(db).update_ticket(ticket_id, payload)
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return serialize_ticket(ticket)
