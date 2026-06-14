import re

from app.graph.state import TicketProcessState
from app.schemas.incident import REQUIRED_FIELDS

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
}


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


def intake_node(state: TicketProcessState) -> TicketProcessState:
    text = state.get("latest_user_message", "")
    state.setdefault("messages", [])
    if any(keyword in text for keywords in DEVICE_KEYWORDS.values() for keyword in keywords):
        state["intent"] = "device_incident"
    elif state.get("intent") == "device_incident":
        state["intent"] = "device_incident"
    else:
        state["intent"] = "general"

    if state["intent"] != "device_incident":
        state["reply"] = "当前 demo 聚焦设备报障场景。请描述需要报修的设备、位置和故障现象。"
        state["next_action"] = "general_response"
        return state

    device_type = _detect_device_type(text)
    issue_category = _detect_issue_category(text)
    state["device_type"] = state.get("device_type") if state.get("device_type") not in {None, "unknown"} else device_type
    state["issue_category"] = state.get("issue_category") if state.get("issue_category") not in {None, "unknown"} else issue_category
    state["priority"] = state.get("priority") or _detect_priority(text)
    state["urgency"] = state.get("urgency") or state["priority"]
    state["issue_description"] = state.get("issue_description") or text

    for key, extractor in {
        "contact": _extract_contact,
        "reporter_name": _extract_reporter,
        "device_id": _extract_device_id,
        "location": _extract_location,
    }.items():
        value = extractor(text)
        if value:
            state[key] = value

    state["missing_fields"] = _missing_fields(state)
    state["intake_complete"] = not bool(state["missing_fields"])
    return state
