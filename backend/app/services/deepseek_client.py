import json
from typing import Any

import httpx

from app.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, DEEPSEEK_TIMEOUT_SECONDS
from app.graph.state import TicketProcessState

CURRENT_STATE_FIELDS = [
    "intent",
    "device_type",
    "device_id",
    "location",
    "issue_category",
    "issue_description",
    "urgency",
    "priority",
    "reporter_name",
    "contact",
    "impact_scope",
    "occurred_at",
]

INTAKE_SYSTEM_PROMPT = """
你是设备报障客服系统的 Intake Agent。请只输出 JSON，不要输出解释。

任务：
1. 判断用户是否在描述设备报障。
2. 抽取设备类型、故障分类、位置、设备编号、故障描述、报障人、联系方式、影响范围、发生时间。
3. 判断紧急程度和优先级。

字段约束：
- intent: device_incident 或 general
- device_type: printer、projector、access_control、scanner、unknown
- issue_category: paper_jam、no_display、card_no_response、network_failure、power_failure、physical_damage、unknown
- priority/urgency: low、medium、high、critical
- 缺失或无法判断的字段用 null 或 unknown

输出格式：
{
  "intent": "device_incident",
  "device_type": "printer",
  "issue_category": "paper_jam",
  "priority": "medium",
  "urgency": "medium",
  "extracted_fields": {
    "reporter_name": null,
    "contact": null,
    "device_id": null,
    "location": null,
    "issue_description": null,
    "impact_scope": null,
    "occurred_at": null
  }
}
""".strip()

CLARIFICATION_SYSTEM_PROMPT = """
你是设备报障客服系统的 Clarification Agent。当前对话已经确定为设备报障场景，请只输出 JSON，不要输出解释。

任务：
1. 基于 current_state、missing_fields 和 latest_user_message 补齐缺失字段。
2. 不要把 intent 改成 general；intent 固定输出 device_incident。
3. 仅在用户明确提供了更正信息时更新对应字段，否则优先保留已有字段。
4. 无法确认的字段继续输出 null 或 unknown。

字段约束：
- intent: device_incident
- device_type: printer、projector、access_control、scanner、unknown
- issue_category: paper_jam、no_display、card_no_response、network_failure、power_failure、physical_damage、unknown
- priority/urgency: low、medium、high、critical

输出格式：
{
  "intent": "device_incident",
  "device_type": "printer",
  "issue_category": "paper_jam",
  "priority": "medium",
  "urgency": "medium",
  "extracted_fields": {
    "reporter_name": null,
    "contact": null,
    "device_id": null,
    "location": null,
    "issue_description": null,
    "impact_scope": null,
    "occurred_at": null
  }
}
""".strip()

TROUBLESHOOTING_SYSTEM_PROMPT = """
你是设备报障客服系统的 Troubleshooting Agent。请只输出 JSON，不要输出解释。

任务：
1. 基于 current_state、knowledge_base_match、latest_user_message 判断当前是否适合提供自助排障。
2. 如果用户是在反馈自助排障结果，请判断结果是 resolved、unresolved 还是 unknown。
3. 如果适合自助排障，生成简洁明确的中文回复，指导用户继续尝试并反馈结果。
4. 如果不适合自助排障，明确建议转人工工单。

字段约束：
- resolution_status: resolved、unresolved、unknown
- recommended_action: self_service、create_ticket
- reply: 直接给用户的中文回复文本

输出格式：
{
  "resolution_status": "unknown",
  "recommended_action": "self_service",
  "reply": "我先给您一组自助排障步骤：..."
}
""".strip()


class DeepSeekClient:
    def __init__(self) -> None:
        self.api_key = DEEPSEEK_API_KEY
        self.base_url = DEEPSEEK_BASE_URL.rstrip("/")
        self.model = DEEPSEEK_MODEL
        self.timeout = DEEPSEEK_TIMEOUT_SECONDS

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def _request_json(self, system_prompt: str, user_payload: dict[str, Any]) -> dict[str, Any] | None:
        if not self.enabled:
            return None

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": json.dumps(user_payload, ensure_ascii=False)},
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0,
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        try:
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            parsed = json.loads(content)
        except (httpx.HTTPError, KeyError, IndexError, TypeError, json.JSONDecodeError):
            return None

        return parsed if isinstance(parsed, dict) else None

    def analyze_incident(self, message: str, state: TicketProcessState) -> dict[str, Any] | None:
        return self._request_json(
            INTAKE_SYSTEM_PROMPT,
            {
                "current_state": {key: state.get(key) for key in CURRENT_STATE_FIELDS},
                "latest_user_message": message,
            },
        )

    def analyze_clarification(
        self,
        message: str,
        state: TicketProcessState,
        missing_fields: list[str],
    ) -> dict[str, Any] | None:
        return self._request_json(
            CLARIFICATION_SYSTEM_PROMPT,
            {
                "current_state": {key: state.get(key) for key in CURRENT_STATE_FIELDS},
                "missing_fields": missing_fields,
                "latest_user_message": message,
            },
        )

    def analyze_troubleshooting(
        self,
        message: str,
        state: TicketProcessState,
        knowledge_base_match: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        return self._request_json(
            TROUBLESHOOTING_SYSTEM_PROMPT,
            {
                "current_state": {key: state.get(key) for key in CURRENT_STATE_FIELDS},
                "knowledge_base_match": knowledge_base_match,
                "latest_user_message": message,
            },
        )
