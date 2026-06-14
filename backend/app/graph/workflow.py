from sqlalchemy.orm import Session

from langgraph.graph import END, START, StateGraph

from app.agents.clarification import clarification_node
from app.agents.follow_up import follow_up_node
from app.agents.intake import intake_node
from app.agents.ticket import ticket_node
from app.agents.troubleshooting import troubleshooting_node
from app.graph.routing import (
    route_after_clarification,
    route_after_follow_up,
    route_after_intake,
    route_after_ticket,
    route_after_troubleshooting,
)
from app.graph.state import TicketProcessState


def _route_from_start(state: TicketProcessState) -> str:
    if state.get("ticket_id"):
        return "follow_up"
    return "intake"


def build_workflow(db: Session):
    graph = StateGraph(TicketProcessState)

    graph.add_node("intake", intake_node)
    graph.add_node("clarification", clarification_node)
    graph.add_node("troubleshooting", lambda state: troubleshooting_node(state, db))
    graph.add_node("ticket", lambda state: ticket_node(state, db))
    graph.add_node("follow_up", lambda state: follow_up_node(state, db))

    graph.add_conditional_edges(
        START,
        _route_from_start,
        {
            "intake": "intake",
            "follow_up": "follow_up",
        },
    )
    graph.add_conditional_edges(
        "intake",
        route_after_intake,
        {
            "general_response": END,
            "clarification": "clarification",
            "troubleshooting": "troubleshooting",
        },
    )
    graph.add_conditional_edges(
        "clarification",
        route_after_clarification,
        {
            "end": END,
            "troubleshooting": "troubleshooting",
        },
    )
    graph.add_conditional_edges(
        "troubleshooting",
        route_after_troubleshooting,
        {
            "end": END,
            "ticket": "ticket",
            "follow_up": "follow_up",
        },
    )
    graph.add_conditional_edges(
        "ticket",
        route_after_ticket,
        {
            "follow_up": "follow_up",
        },
    )
    graph.add_conditional_edges(
        "follow_up",
        route_after_follow_up,
        {
            "end": END,
            "ticket": "ticket",
            "follow_up": END,
        },
    )

    return graph.compile()


def run_workflow(state: TicketProcessState, db: Session) -> TicketProcessState:
    graph = build_workflow(db)
    return graph.invoke(state)
