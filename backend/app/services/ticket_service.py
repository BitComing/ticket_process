from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.ticket import Ticket, TicketEvent
from app.schemas.ticket import TicketCreate, TicketRead, TicketUpdate

TEAM_BY_DEVICE = {
    "printer": "office_device_support",
    "projector": "av_support",
    "access_control": "facility_security_support",
    "scanner": "warehouse_device_support",
}

ETA_BY_PRIORITY = {
    "low": 120,
    "medium": 60,
    "high": 30,
    "critical": 10,
}


def _next_ticket_id(db: Session) -> str:
    count = db.query(func.count(Ticket.id)).scalar() or 0
    return f"TCK-{datetime.utcnow():%Y%m%d}-{count + 1:04d}"


def serialize_ticket(ticket: Ticket) -> TicketRead:
    return TicketRead(
        ticket_id=ticket.ticket_id,
        status=ticket.status,
        reporter_name=ticket.reporter_name,
        contact=ticket.contact,
        device_type=ticket.device_type,
        device_id=ticket.device_id,
        location=ticket.location,
        issue_description=ticket.issue_description,
        priority=ticket.priority,
        assigned_team=ticket.assigned_team,
        estimated_response_minutes=ticket.estimated_response_minutes,
    )


class TicketService:
    def __init__(self, db: Session):
        self.db = db

    def create_ticket(self, payload: TicketCreate) -> Ticket:
        ticket = Ticket(
            ticket_id=_next_ticket_id(self.db),
            reporter_name=payload.reporter_name,
            contact=payload.contact,
            device_type=payload.device_type,
            device_id=payload.device_id,
            location=payload.location,
            issue_description=payload.issue_description,
            priority=payload.priority,
            status="created",
            assigned_team=TEAM_BY_DEVICE.get(payload.device_type, "general_support"),
            estimated_response_minutes=ETA_BY_PRIORITY.get(payload.priority, 60),
        )
        self.db.add(ticket)
        self.db.flush()
        self._add_event(ticket.ticket_id, "created", payload.model_dump())
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def get_ticket(self, ticket_id: str) -> Ticket | None:
        return self.db.query(Ticket).filter(Ticket.ticket_id == ticket_id).first()

    def update_ticket(self, ticket_id: str, payload: TicketUpdate) -> Ticket | None:
        ticket = self.get_ticket(ticket_id)
        if not ticket:
            return None
        ticket.status = payload.status
        if payload.status == "closed":
            ticket.closed_at = datetime.utcnow()
        else:
            ticket.closed_at = None
        self._add_event(ticket.ticket_id, payload.status, payload.model_dump(exclude_none=True))
        self.db.commit()
        self.db.refresh(ticket)
        return ticket

    def _add_event(self, ticket_id: str, event_type: str, payload: dict) -> None:
        self.db.add(TicketEvent(ticket_id=ticket_id, event_type=event_type, payload=payload))
