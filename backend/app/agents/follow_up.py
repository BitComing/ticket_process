from sqlalchemy.orm import Session

from app.graph.state import TicketProcessState
from app.schemas.ticket import TicketUpdate
from app.services.ticket_service import TicketService

NEGATIVE_CONFIRMATIONS = ["没解决", "未解决", "不行", "还不行", "不好", "无效"]
POSITIVE_CONFIRMATIONS = ["好了", "解决了", "正常了", "可以了", "已解决"]


def follow_up_node(state: TicketProcessState, db: Session) -> TicketProcessState:
    service = TicketService(db)
    text = state.get("latest_user_message", "")
    ticket_id = state.get("ticket_id")

    if not ticket_id and state.get("self_service_available"):
        state.setdefault("next_action", "self_service_follow_up")
        return state

    if not ticket_id:
        state["reply"] = "当前还没有创建工单。请先补齐报障信息。"
        state["next_action"] = "clarification"
        return state

    ticket = service.get_ticket(ticket_id)
    if not ticket:
        state["reply"] = "没有查询到对应工单，请确认工单号是否正确。"
        state["next_action"] = "ticket_not_found"
        return state

    if ticket.status == "resolved" and any(word in text for word in POSITIVE_CONFIRMATIONS):
        ticket = service.update_ticket(ticket.ticket_id, TicketUpdate(status="closed", event_note="用户确认问题已解决"))
        state["closure_confirmed"] = True
    elif ticket.status == "resolved" and any(word in text for word in NEGATIVE_CONFIRMATIONS):
        ticket = service.update_ticket(ticket.ticket_id, TicketUpdate(status="reopened", event_note=text or "用户反馈问题仍未解决"))
        state["closure_confirmed"] = False

    state["ticket_status"] = ticket.status
    state["assigned_team"] = ticket.assigned_team
    state["estimated_response_minutes"] = ticket.estimated_response_minutes

    replies = {
        "created": f"已为您创建工单 {ticket.ticket_id}，预计 {ticket.estimated_response_minutes} 分钟内有工程师响应。",
        "assigned": f"工单 {ticket.ticket_id} 当前已分配给 {ticket.assigned_team} 团队。",
        "in_progress": f"工单 {ticket.ticket_id} 正在处理中，请您稍候。",
        "resolved": f"维修人员已标记工单 {ticket.ticket_id} 已解决，请问您这边是否确认设备恢复正常？",
        "closed": f"感谢确认，工单 {ticket.ticket_id} 已关闭，本次报障流程已闭环。",
        "reopened": f"收到，我已将工单 {ticket.ticket_id} 重新打开，并补充您的反馈。",
    }
    state["reply"] = replies[ticket.status]
    state["next_action"] = "closed" if ticket.status == "closed" else "follow_up"
    return state
