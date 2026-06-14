import json
from typing import Any

import httpx

from app.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL, DEEPSEEK_TIMEOUT_SECONDS
from app.graph.state import TicketProcessState

SYSTEM_PROMPT = """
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


class DeepSeekClient:
    def __init__(self) -> None:
        self.api_key = DEEPSEEK_API_KEY
        self.base_url = DEEPSEEK_BASE_URL.rstrip("/")
        self.model = DEEPSEEK_MODEL
        self.timeout = DEEPSEEK_TIMEOUT_SECONDS

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def analyze_incident(self, message: str, state: TicketProcessState) -> dict[str, Any] | None:
        if not self.enabled:
            return None

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "current_state": {
                                key: state.get(key)
                                for key in [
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
                            },
                            "latest_user_message": message,
                        },
                        ensure_ascii=False,
                    ),
                },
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
