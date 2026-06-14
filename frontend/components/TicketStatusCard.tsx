import type { Ticket } from "@/lib/api";

export function TicketStatusCard({ onQuickAction, ticket }: { onQuickAction: (message: string) => void; ticket: Ticket | null }) {
  return (
    <section className="card info-card">
      <h2>工单状态</h2>
      {ticket ? (
        <>
          <div className="field">
            <span>工单号</span>
            <span>{ticket.ticket_id}</span>
          </div>
          <div className="field">
            <span>状态</span>
            <span>{ticket.status}</span>
          </div>
          <div className="field">
            <span>处理团队</span>
            <span>{ticket.assigned_team || "-"}</span>
          </div>
          <div className="field">
            <span>预计响应</span>
            <span>{ticket.estimated_response_minutes ? `${ticket.estimated_response_minutes} 分钟` : "-"}</span>
          </div>
        </>
      ) : (
        <p>尚未创建工单。系统会先补齐信息并尝试自助排障。</p>
      )}
      <div className="quick-actions">
        <button onClick={() => onQuickAction("好了，已经解决了")} type="button">
          已解决
        </button>
        <button className="secondary" onClick={() => onQuickAction("还不行，没解决")} type="button">
          未解决
        </button>
        <button className="secondary" onClick={() => onQuickAction("我想查看工单状态")} type="button">
          查看工单状态
        </button>
      </div>
    </section>
  );
}
