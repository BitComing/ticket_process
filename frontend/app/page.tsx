"use client";

import { useMemo, useState } from "react";

import { ChatPanel } from "@/components/ChatPanel";
import { IncidentSummaryCard } from "@/components/IncidentSummaryCard";
import { TicketStatusCard } from "@/components/TicketStatusCard";
import { ChatResponse, IncidentState, sendChat, Ticket } from "@/lib/api";

type Message = {
  role: "user" | "assistant";
  content: string;
};

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([
    { role: "assistant", content: "您好，我是设备报障智能客服。请描述设备类型、位置和故障现象。" },
  ]);
  const [incidentState, setIncidentState] = useState<IncidentState | null>(null);
  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [loading, setLoading] = useState(false);
  const sessionId = useMemo(() => `sess-${Date.now()}`, []);

  async function handleSend(message: string) {
    setMessages((current) => [...current, { role: "user", content: message }]);
    setLoading(true);
    try {
      const response: ChatResponse = await sendChat(sessionId, message);
      setIncidentState(response.state);
      setTicket(response.ticket);
      setMessages((current) => [...current, { role: "assistant", content: response.reply }]);
    } catch (error) {
      setMessages((current) => [
        ...current,
        { role: "assistant", content: error instanceof Error ? error.message : "请求失败，请稍后重试。" },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="page">
      <div className="header">
        <h1>Multi-Agent 智能客服与工单处理系统</h1>
        <p>演示设备报障、信息澄清、自助排障、工单创建、状态跟进和闭环确认。</p>
      </div>
      <div className="dashboard">
        <ChatPanel disabled={loading} messages={messages} onSend={handleSend} />
        <aside className="side-panel">
          <IncidentSummaryCard state={incidentState} />
          <TicketStatusCard onQuickAction={handleSend} ticket={ticket} />
        </aside>
      </div>
    </main>
  );
}
