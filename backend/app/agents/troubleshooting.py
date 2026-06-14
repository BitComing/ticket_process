from sqlalchemy.orm import Session

from app.graph.state import TicketProcessState
from app.services.kb_retriever import KbRetriever

NEGATIVE_CONFIRMATIONS = ["没解决", "未解决", "不行", "还不行", "不好", "无效"]
POSITIVE_CONFIRMATIONS = ["好了", "解决了", "正常了", "可以了", "已解决"]


def troubleshooting_node(state: TicketProcessState, db: Session) -> TicketProcessState:
    text = state.get("latest_user_message", "")
    if state.get("self_service_available") and any(word in text for word in POSITIVE_CONFIRMATIONS):
        state["self_service_confirmed"] = True
        state["closure_confirmed"] = True
        state["reply"] = "好的，已记录问题通过自助排障解决，本次报障流程已闭环。"
        state["next_action"] = "closed"
        return state
    if state.get("self_service_available") and any(word in text for word in NEGATIVE_CONFIRMATIONS):
        state["need_ticket"] = True
        state["self_service_confirmed"] = False
        return state

    match = KbRetriever(db).search(state.get("device_type"), state.get("issue_category"), state.get("issue_description"))
    state["troubleshooting_done"] = True
    if match and match.confidence >= 0.7:
        state["self_service_available"] = True
        state["kb_article_id"] = match.article_id
        state["self_service_steps"] = match.solution_steps
        steps = "\n".join(f"{index}. {step}" for index, step in enumerate(match.solution_steps, 1))
        state["reply"] = f"我先给您一组自助排障步骤：\n{steps}\n请您尝试后告诉我是否已解决。"
        state["next_action"] = "self_service_follow_up"
        state["need_ticket"] = False
    else:
        state["self_service_available"] = False
        state["need_ticket"] = True
    return state
