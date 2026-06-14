from typing import TypedDict


class TicketProcessState(TypedDict, total=False):
    session_id: str
    user_id: str | None
    messages: list[dict]
    latest_user_message: str
    reply: str

    intent: str
    device_type: str
    device_id: str
    location: str
    issue_category: str
    issue_description: str
    urgency: str
    priority: str
    reporter_name: str
    contact: str
    impact_scope: str
    occurred_at: str
    attempted_actions: list[str]
    attachments: list[str]

    missing_fields: list[str]
    intake_complete: bool
    clarification_complete: bool

    kb_article_id: str
    self_service_available: bool
    self_service_steps: list[str]
    self_service_confirmed: bool
    troubleshooting_done: bool
    need_ticket: bool

    ticket_id: str
    ticket_status: str
    assigned_team: str
    estimated_response_minutes: int

    follow_up_required: bool
    closure_confirmed: bool
    next_action: str
