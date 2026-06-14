from app.graph.state import TicketProcessState

FIELD_LABELS = {
    "reporter_name": "您的姓名",
    "contact": "联系方式",
    "device_type": "设备类型",
    "device_id": "设备编号或可定位标识",
    "location": "设备位置",
    "issue_description": "故障描述",
    "urgency": "紧急程度",
}


def clarification_node(state: TicketProcessState) -> TicketProcessState:
    missing = state.get("missing_fields", [])
    ask_fields = missing[:3]
    labels = [FIELD_LABELS.get(field, field) for field in ask_fields]
    state["reply"] = f"我还需要确认{ '、'.join(labels) }，便于维修人员准确处理。"
    state["next_action"] = "clarification"
    state["clarification_complete"] = False
    return state
