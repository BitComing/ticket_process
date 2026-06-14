import re
from typing import Any

from app.graph.state import TicketProcessState
from app.schemas.incident import REQUIRED_FIELDS
from app.services.deepseek_client import DeepSeekClient

DEVICE_KEYWORDS = {
    "printer": ["打印机", "打印", "卡纸"],
    "projector": ["投影仪", "投影", "HDMI", "画面"],
    "access_control": ["门禁", "刷卡", "进不来"],
    "scanner": ["扫码枪", "扫码", "扫描枪"],
}

ISSUE_KEYWORDS = {
    "paper_jam": ["卡纸", "堵纸"],
    "no_display": ["没有画面", "无画面", "黑屏"],
    "card_no_response": ["刷卡没反应", "没反应", "无反应"],
    "network_failure": ["无法联网", "联网", "网络", "wifi", "无线"],
    "power_failure": ["打不开", "无法开机", "没电"],
    "physical_damage": ["摔坏", "破裂", "损坏", "坏了"],
}

VALID_DEVICE_TYPES = {"printer", "projector", "access_control", "scanner", "unknown"}
VALID_PRIORITIES = {"low", "medium", "high", "critical"}
VALID_ISSUE_CATEGORIES = {*ISSUE_KEYWORDS.keys(), "unknown"}


def _detect_device_type(text: str) -> str:
    for device_type, keywords in DEVICE_KEYWORDS.items():
        if any(keyword.lower() in text.lower() for keyword in keywords):
            return device_type
    return "unknown"


def _detect_issue_category(text: str) -> str:
    for issue_category, keywords in ISSUE_KEYWORDS.items():
        if any(keyword.lower() in text.lower() for keyword in keywords):
            return issue_category
    return "unknown"


def _detect_priority(text: str) -> str:
    if any(word in text for word in ["全楼", "全公司", "进不来", "停摆"]):
        return "critical"
    if any(word in text for word in ["急", "马上", "多人", "部门"]):
        return "high"
    if any(word in text for word in ["不急", "低优先级", "有空"]):
        return "low"
    return "medium"


def _extract_contact(text: str) -> str | None:
    phone = re.search(r"1[3-9]\d{9}", text)
    if phone:
        return phone.group(0)
    email = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", text)
    return email.group(0) if email else None


def _extract_reporter(text: str) -> str | None:
    match = re.search(r"(?:我是|我叫|报障人)([一-龥A-Za-z]{2,12})", text)
    return match.group(1) if match else None


def _extract_device_id(text: str) -> str | None:
    match = re.search(r"(?:编号|设备号|设备编号)?\s*([A-Z]{2,5}-[A-Z0-9]+(?:-[A-Z0-9]+)*)", text, re.I)
    if match:
        return match.group(1).upper()
    room = re.search(r"([A-Z]?\d{2,4}\s*会议室|会议室\s*[A-Z0-9]+)", text, re.I)
    return room.group(1).replace(" ", "") if room else None


def _extract_location(text: str) -> str | None:
    patterns = [
        r"([一二三四五六七八九十\d]+\s*楼[^，。,；;\s]*)",
        r"([A-Z]?\d{2,4}\s*会议室)",
        r"(会议室\s*[A-Z0-9]+)",
        r"(仓库[^，。,；;\s]*)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return match.group(1).replace(" ", "")
    return None


def _missing_fields(state: TicketProcessState) -> list[str]:
    return [field for field in REQUIRED_FIELDS if not state.get(field) or state.get(field) == "unknown"]


def _usable(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return value.strip() not in {"", "unknown"}
    if isinstance(value, list):
        return bool(value)
    return True


def _set_if_missing(state: TicketProcessState, key: str, value: Any) -> None:
    if _usable(value) and not _usable(state.get(key)):
        state[key] = value


def _apply_deepseek_result(state: TicketProcessState, result: dict[str, Any]) -> None:
    intent = result.get("intent")
    if state.get("intent") == "device_incident":
        state["intent"] = "device_incident"
    elif intent in {"device_incident", "general"}:
        state["intent"] = intent

    device_type = result.get("device_type")
    if device_type in VALID_DEVICE_TYPES:
        _set_if_missing(state, "device_type", device_type)

    issue_category = result.get("issue_category")
    if issue_category in VALID_ISSUE_CATEGORIES:
        _set_if_missing(state, "issue_category", issue_category)

    priority = result.get("priority")
    if priority in VALID_PRIORITIES:
        _set_if_missing(state, "priority", priority)

    urgency = result.get("urgency")
    if urgency in VALID_PRIORITIES:
        _set_if_missing(state, "urgency", urgency)

    extracted_fields = result.get("extracted_fields") or {}
    if not isinstance(extracted_fields, dict):
        return

    for key in [
        "reporter_name",
        "contact",
        "device_id",
        "location",
        "issue_description",
        "impact_scope",
        "occurred_at",
    ]:
        _set_if_missing(state, key, extracted_fields.get(key))


def _apply_rule_result(state: TicketProcessState, text: str) -> None:
    if any(keyword in text for keywords in DEVICE_KEYWORDS.values() for keyword in keywords):
        state["intent"] = "device_incident"
    elif state.get("intent") == "device_incident":
        state["intent"] = "device_incident"
    else:
        state["intent"] = "general"

    _set_if_missing(state, "device_type", _detect_device_type(text))
    _set_if_missing(state, "issue_category", _detect_issue_category(text))
    _set_if_missing(state, "priority", _detect_priority(text))
    _set_if_missing(state, "urgency", state.get("priority"))
    _set_if_missing(state, "issue_description", text)

    for key, extractor in {
        "contact": _extract_contact,
        "reporter_name": _extract_reporter,
        "device_id": _extract_device_id,
        "location": _extract_location,
    }.items():
        _set_if_missing(state, key, extractor(text))


def intake_node(state: TicketProcessState) -> TicketProcessState:
    text = state.get("latest_user_message", "")
    state.setdefault("messages", [])

    deepseek_result = DeepSeekClient().analyze_incident(text, state)
    if deepseek_result:
        _apply_deepseek_result(state, deepseek_result)

    _apply_rule_result(state, text)

    if state["intent"] != "device_incident":
        state["reply"] = "当前 demo 聚焦设备报障场景。请描述需要报修的设备、位置和故障现象。"
        state["next_action"] = "general_response"
        return state

    state["missing_fields"] = _missing_fields(state)
    state["intake_complete"] = not bool(state["missing_fields"])
    return state
