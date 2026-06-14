from sqlalchemy.orm import Session

from app.agents.clarification import clarification_node
from app.agents.follow_up import follow_up_node
from app.agents.intake import intake_node
from app.agents.ticket import ticket_node
from app.agents.troubleshooting import troubleshooting_node
from app.graph.routing import route_after_follow_up, route_after_intake, route_after_ticket, route_after_troubleshooting
from app.graph.state import TicketProcessState


def run_workflow(state: TicketProcessState, db: Session) -> TicketProcessState:
    if state.get("ticket_id"):
        state = follow_up_node(state, db)
        route_after_follow_up(state)
        return state

    state = intake_node(state)
    route = route_after_intake(state)
    if route == "general_response":
        return state
    if route == "clarification":
        return clarification_node(state)

    state = troubleshooting_node(state, db)
    route = route_after_troubleshooting(state)
    if route == "end":
        return state
    if route == "ticket":
        state = ticket_node(state, db)
        route_after_ticket(state)
        return follow_up_node(state, db)
    if route == "follow_up":
        state = follow_up_node(state, db)
        route_after_follow_up(state)
        return state
    return state
