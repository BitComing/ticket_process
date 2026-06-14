from sqlalchemy.orm import Session

from app.graph.state import TicketProcessState
from app.schemas.ticket import TicketCreate
from app.services.ticket_service import TicketService


def ticket_node(state: TicketProcessState, db: Session) -> TicketProcessState:
    if state.get("ticket_id"):
        return state
    ticket = TicketService(db).create_ticket(
        TicketCreate(
            reporter_name=state["reporter_name"],
            contact=state["contact"],
            device_type=state["device_type"],
            device_id=state["device_id"],
            location=state["location"],
            issue_description=state["issue_description"],
            priority=state.get("priority", "medium"),
        )
    )
    state["ticket_id"] = ticket.ticket_id
    state["ticket_status"] = ticket.status
    state["assigned_team"] = ticket.assigned_team
    state["estimated_response_minutes"] = ticket.estimated_response_minutes
    state["follow_up_required"] = True
    state["need_ticket"] = False
    return state
