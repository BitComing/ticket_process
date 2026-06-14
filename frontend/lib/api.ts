export type IncidentState = {
  intent?: string | null;
  device_type?: string | null;
  device_id?: string | null;
  location?: string | null;
  issue_category?: string | null;
  issue_description?: string | null;
  urgency?: string | null;
  priority?: string | null;
  reporter_name?: string | null;
  contact?: string | null;
  missing_fields: string[];
  self_service_steps: string[];
  kb_article_id?: string | null;
};

export type Ticket = {
  ticket_id: string;
  status: string;
  reporter_name: string;
  contact: string;
  device_type: string;
  device_id: string;
  location: string;
  issue_description: string;
  priority: string;
  assigned_team?: string | null;
  estimated_response_minutes?: number | null;
};

export type ChatResponse = {
  session_id: string;
  reply: string;
  state: IncidentState;
  ticket: Ticket | null;
  next_action: string;
};

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "http://localhost:8000";

export async function sendChat(sessionId: string, message: string): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, user_id: "demo-user", message }),
  });
  if (!response.ok) {
    throw new Error("发送消息失败，请确认后端服务已启动。");
  }
  return response.json();
}
