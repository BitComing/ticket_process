from app.graph.state import TicketProcessState


def route_after_intake(state: TicketProcessState) -> str:
    if state.get("intent") != "device_incident":
        return "general_response"
    if state.get("missing_fields"):
        return "clarification"
    return "troubleshooting"


def route_after_clarification(state: TicketProcessState) -> str:
    if state.get("missing_fields"):
        return "end"
    return "troubleshooting"


def route_after_troubleshooting(state: TicketProcessState) -> str:
    if state.get("self_service_confirmed"):
        return "end"
    if state.get("need_ticket"):
        return "ticket"
    return "follow_up"


def route_after_ticket(state: TicketProcessState) -> str:
    return "follow_up"


def route_after_follow_up(state: TicketProcessState) -> str:
    if state.get("closure_confirmed"):
        return "end"
    if state.get("need_ticket") and not state.get("ticket_id"):
        return "ticket"
    if state.get("ticket_status") in {"resolved", "reopened", "in_progress", "assigned", "created"}:
        return "end"
    return "end"
