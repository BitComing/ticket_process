from app.agents.intake import _apply_deepseek_result, _missing_fields
from app.graph.state import TicketProcessState
from app.services.deepseek_client import DeepSeekClient

FIELD_LABELS = {
    "reporter_name": "您的姓名",
    "contact": "联系方式",
    "device_type": "设备类型",
    "device_id": "设备编号或可定位标识",
    "location": "设备位置",
    "issue_description": "故障描述",
    "urgency": "紧急程度",
}


def _build_reply(missing_fields: list[str]) -> str:
    ask_fields = missing_fields[:3]
    labels = [FIELD_LABELS.get(field, field) for field in ask_fields]
    return f"我还需要确认{'、'.join(labels)}，便于维修人员准确处理。"


def clarification_node(state: TicketProcessState) -> TicketProcessState:
    missing = state.get("missing_fields", [])
    if not missing:
        state["reply"] = "报障信息已补充完整，我继续为您处理。"
        state["next_action"] = "clarification"
        state["clarification_complete"] = True
        return state

    text = state.get("latest_user_message", "")
    deepseek_result = DeepSeekClient().analyze_clarification(text, state, missing)
    if deepseek_result:
        _apply_deepseek_result(state, deepseek_result)

    state["intent"] = "device_incident"
    state["missing_fields"] = _missing_fields(state)
    state["clarification_complete"] = not bool(state["missing_fields"])

    if state["clarification_complete"]:
        state["reply"] = "报障信息已补充完整，我继续为您处理。"
    else:
        state["reply"] = _build_reply(state["missing_fields"])

    state["next_action"] = "clarification"
    return state
