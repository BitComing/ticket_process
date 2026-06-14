from sqlalchemy.orm import Session

from app.graph.state import TicketProcessState
from app.services.deepseek_client import DeepSeekClient
from app.services.kb_retriever import KbMatch, KbRetriever

NEGATIVE_CONFIRMATIONS = ["没解决", "未解决", "不行", "还不行", "不好", "无效"]
POSITIVE_CONFIRMATIONS = ["好了", "解决了", "正常了", "可以了", "已解决"]
VALID_RESOLUTION_STATUS = {"resolved", "unresolved", "unknown"}
VALID_RECOMMENDED_ACTIONS = {"self_service", "create_ticket"}


def _kb_match_payload(match: KbMatch | None) -> dict | None:
    if not match:
        return None
    return {
        "article_id": match.article_id,
        "confidence": match.confidence,
        "solution_steps": match.solution_steps,
    }


def _resolve_with_rules(state: TicketProcessState, text: str) -> str | None:
    if state.get("self_service_available") and any(word in text for word in POSITIVE_CONFIRMATIONS):
        return "resolved"
    if state.get("self_service_available") and any(word in text for word in NEGATIVE_CONFIRMATIONS):
        return "unresolved"
    return None


def _resolve_with_model(state: TicketProcessState, text: str) -> tuple[str | None, dict | None]:
    result = DeepSeekClient().analyze_troubleshooting(text, state, None)
    if not result:
        return None, None
    resolution_status = result.get("resolution_status")
    if resolution_status not in VALID_RESOLUTION_STATUS:
        return None, result
    return resolution_status, result


def troubleshooting_node(state: TicketProcessState, db: Session) -> TicketProcessState:
    text = state.get("latest_user_message", "")

    resolution_status = _resolve_with_rules(state, text)
    model_result = None
    if resolution_status is None and state.get("self_service_available"):
        resolution_status, model_result = _resolve_with_model(state, text)

    if resolution_status == "resolved":
        state["self_service_confirmed"] = True
        state["closure_confirmed"] = True
        state["reply"] = "好的，已记录问题通过自助排障解决，本次报障流程已闭环。"
        state["next_action"] = "closed"
        return state
    if resolution_status == "unresolved":
        state["need_ticket"] = True
        state["self_service_confirmed"] = False
        return state

    match = KbRetriever(db).search(state.get("device_type"), state.get("issue_category"), state.get("issue_description"))
    state["troubleshooting_done"] = True
    if match and match.confidence >= 0.7:
        kb_payload = _kb_match_payload(match)
        if model_result is None:
            model_result = DeepSeekClient().analyze_troubleshooting(text, state, kb_payload)

        recommended_action = model_result.get("recommended_action") if model_result else None
        reply = model_result.get("reply") if model_result else None
        if recommended_action not in VALID_RECOMMENDED_ACTIONS:
            recommended_action = "self_service"

        if recommended_action == "create_ticket":
            state["self_service_available"] = False
            state["need_ticket"] = True
            return state

        state["self_service_available"] = True
        state["kb_article_id"] = match.article_id
        state["self_service_steps"] = match.solution_steps
        steps = "\n".join(f"{index}. {step}" for index, step in enumerate(match.solution_steps, 1))
        state["reply"] = reply or f"我先给您一组自助排障步骤：\n{steps}\n请您尝试后告诉我是否已解决。"
        state["next_action"] = "self_service_follow_up"
        state["need_ticket"] = False
    else:
        state["self_service_available"] = False
        state["need_ticket"] = True
    return state
