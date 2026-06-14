from typing import Literal

from pydantic import BaseModel, Field

DeviceType = Literal["printer", "projector", "access_control", "scanner", "unknown"]
Priority = Literal["low", "medium", "high", "critical"]

REQUIRED_FIELDS = [
    "reporter_name",
    "contact",
    "device_type",
    "device_id",
    "location",
    "issue_description",
    "urgency",
]


class IncidentSnapshot(BaseModel):
    intent: str | None = None
    device_type: str | None = None
    device_id: str | None = None
    location: str | None = None
    issue_category: str | None = None
    issue_description: str | None = None
    urgency: str | None = None
    priority: str | None = None
    reporter_name: str | None = None
    contact: str | None = None
    impact_scope: str | None = None
    occurred_at: str | None = None
    attempted_actions: list[str] = Field(default_factory=list)
    attachments: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    self_service_steps: list[str] = Field(default_factory=list)
    kb_article_id: str | None = None
