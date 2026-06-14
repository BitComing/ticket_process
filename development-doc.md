# Multi-Agent 智能客服与工单处理系统 Demo 开发文档

## 1. 项目目标

本 demo 目标是用 multi-Agent 架构实现一个面向“设备报障”垂直场景的智能客服与工单处理系统，验证系统从用户报障到问题澄清、知识库自助排障、工单创建、状态跟进、闭环确认的端到端能力。

核心验证点：

- 能否识别用户报障意图，并完成故障分类与优先级判断。
- 能否发现报障信息缺失，并通过多轮对话补齐关键字段。
- 能否在创建工单前尝试知识库自助排障，减少无效工单。
- 能否调用 Mock ticket API 完成工单创建、查询和状态更新。
- 能否持续跟进工单处理结果，推动用户确认并完成闭环。
- 能否通过 LangGraph 将多个 Agent 编排为稳定、可解释的规则路由流程。

## 2. 垂直业务场景

### 2.1 场景范围

本 demo 聚焦“设备报障”场景，适用于企业内部 IT、物业设施、工业设备、门店设备等报修流程。

示例用户输入：

- “会议室投影仪打不开了。”
- “3 楼打印机一直卡纸，急着用。”
- “门禁刷卡没反应，员工进不来。”
- “仓库扫码枪无法联网。”

### 2.2 设备报障关键字段

报障信息必须尽量结构化，便于后续派单和跟进。

必填字段：

| 字段 | 说明 | 示例 |
| --- | --- | --- |
| reporter_name | 报障人姓名 | 张三 |
| contact | 联系方式 | 手机号、邮箱、企业 IM |
| device_type | 设备类型 | 打印机、投影仪、门禁、扫码枪 |
| device_id | 设备编号或可定位标识 | PRN-3F-01、会议室 A 投影仪 |
| location | 设备位置 | 3 楼前台、A101 会议室 |
| issue_description | 故障描述 | 无法开机、卡纸、无法联网 |
| urgency | 紧急程度 | low / medium / high / critical |

可选字段：

| 字段 | 说明 | 示例 |
| --- | --- | --- |
| occurred_at | 故障发生时间 | 2026-06-14 09:30 |
| impact_scope | 影响范围 | 单人、单部门、全楼层 |
| attempted_actions | 用户已尝试操作 | 重启、换线、清理卡纸 |
| attachments | 图片、日志、截图 | 故障照片 |

## 3. 系统角色与 Agent 分工

### 3.1 Supervisor / Orchestrator

职责：

- 基于 LangGraph 实现整体流程编排。
- 使用规则路由，而不是完全依赖 LLM 自主决策。
- 根据状态字段决定下一步进入哪个 Agent。
- 维护全局会话状态、工单状态和闭环状态。

关键路由规则：

| 条件 | 下一节点 |
| --- | --- |
| 新用户消息进入 | Intake Agent |
| 必填字段缺失 | Clarification Agent |
| 必填字段完整且未排障 | Troubleshooting Agent |
| 知识库可自助解决 | Follow-up Agent |
| 知识库无法解决或用户确认无效 | Ticket Agent |
| 工单已创建但未闭环 | Follow-up Agent |
| 用户确认解决 | End |

### 3.2 Intake Agent

职责：

- 判断用户意图是否为设备报障。
- 识别设备类型、故障类型、位置、影响范围等实体。
- 对故障进行初步分类。
- 判断初始优先级。
- 检查必填字段是否缺失。

输入：

- 用户自然语言消息。
- 当前会话上下文。

输出：

```json
{
  "intent": "device_incident",
  "device_type": "printer",
  "issue_category": "paper_jam",
  "priority": "medium",
  "extracted_fields": {
    "location": "3 楼前台",
    "issue_description": "打印机一直卡纸"
  },
  "missing_fields": ["reporter_name", "contact", "device_id"]
}
```

### 3.3 Clarification Agent

职责：

- 按照必填字段 schema 补齐缺失信息。
- 一次只问用户最关键、最少量的问题，避免表单式轰炸。
- 将用户补充内容写回全局状态。
- 当所有必填字段完整后，将流程交回 Supervisor。

示例问题：

- “请问这台打印机的设备编号或具体位置标识是什么？”
- “方便留下您的姓名和联系方式，便于维修人员联系吗？”
- “这个问题是否影响多人使用，还是只有您这边受影响？”

输出：

```json
{
  "collected_fields": {
    "reporter_name": "张三",
    "contact": "13800000000",
    "device_id": "PRN-3F-01"
  },
  "missing_fields": []
}
```

### 3.4 Troubleshooting Agent

职责：

- 根据设备类型、故障分类和故障描述检索知识库。
- 判断是否存在可自助解决方案。
- 生成简洁的排障步骤。
- 记录用户是否尝试以及尝试结果。
- 如果用户反馈问题仍未解决，则交给 Ticket Agent 创建工单。

知识库能力：

- 使用 PostgreSQL + pgvector 存储设备故障知识条目。
- 根据故障描述做向量检索。
- 按设备类型、故障分类过滤候选文档。

输出：

```json
{
  "self_service_available": true,
  "confidence": 0.82,
  "kb_article_id": "KB-PRINTER-001",
  "solution_steps": [
    "打开打印机前盖，检查是否有纸张残留。",
    "取出卡纸后重新放置纸盒。",
    "重启打印机并打印测试页。"
  ],
  "need_ticket": false
}
```

### 3.5 Ticket Agent

职责：

- 将结构化报障信息转换为工单创建请求。
- 调用 Mock ticket API 创建工单。
- 查询工单详情与当前状态。
- 更新工单状态，例如 pending、assigned、in_progress、resolved、closed。
- 将外部 API 返回结果写回会话状态。

Mock ticket API 能力：

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | /mock-tickets | 创建工单 |
| GET | /mock-tickets/{ticket_id} | 查询工单详情 |
| PATCH | /mock-tickets/{ticket_id} | 更新工单状态 |

创建工单请求示例：

```json
{
  "reporter_name": "张三",
  "contact": "13800000000",
  "device_type": "printer",
  "device_id": "PRN-3F-01",
  "location": "3 楼前台",
  "issue_description": "打印机一直卡纸",
  "priority": "medium",
  "source": "ai_customer_service"
}
```

创建工单响应示例：

```json
{
  "ticket_id": "TCK-20260614-0001",
  "status": "created",
  "assigned_team": "office_device_support",
  "estimated_response_minutes": 30
}
```

### 3.6 Follow-up Agent

职责：

- 推动工单从创建走向闭环，而不是建单即结束。
- 根据工单状态生成后续话术。
- 在 resolved 状态下询问用户是否确认解决。
- 根据用户反馈关闭工单或重新打开工单。
- 对超时未处理、用户未确认的工单做提醒。

闭环规则：

| 工单状态 | Follow-up 行为 |
| --- | --- |
| created | 告知工单号和预计响应时间 |
| assigned | 告知已分配处理团队 |
| in_progress | 告知正在处理中 |
| resolved | 询问用户是否已解决 |
| closed | 结束会话并输出总结 |
| reopened | 说明已重新打开并继续跟进 |

示例话术：

- “已为您创建工单 TCK-20260614-0001，预计 30 分钟内有工程师响应。”
- “工单当前已分配给 office_device_support 团队。”
- “维修人员已标记问题解决，请问您这边是否确认设备恢复正常？”
- “收到，我已将工单重新打开，并补充您的反馈。”

## 4. 端到端流程设计

### 4.1 主流程

```mermaid
flowchart TD
    A[用户输入] --> B[Intake Agent]
    B --> C{是否设备报障}
    C -- 否 --> Z[普通客服回复或拒绝处理]
    C -- 是 --> D{必填字段完整?}
    D -- 否 --> E[Clarification Agent]
    E --> D
    D -- 是 --> F[Troubleshooting Agent]
    F --> G{可自助解决?}
    G -- 是 --> H[返回排障步骤]
    H --> I{用户确认解决?}
    I -- 是 --> Y[闭环结束]
    I -- 否 --> J[Ticket Agent 创建工单]
    G -- 否 --> J
    J --> K[Follow-up Agent]
    K --> L{工单是否关闭?}
    L -- 否 --> K
    L -- 是 --> Y
```

### 4.2 状态机字段

LangGraph 全局状态建议定义为：

```python
class TicketProcessState(TypedDict, total=False):
    session_id: str
    user_id: str
    messages: list[dict]

    intent: str
    device_type: str
    device_id: str
    location: str
    issue_category: str
    issue_description: str
    urgency: str
    priority: str
    reporter_name: str
    contact: str
    impact_scope: str
    occurred_at: str
    attempted_actions: list[str]
    attachments: list[str]

    missing_fields: list[str]
    intake_complete: bool
    clarification_complete: bool

    kb_article_id: str
    self_service_available: bool
    self_service_steps: list[str]
    self_service_confirmed: bool

    ticket_id: str
    ticket_status: str
    assigned_team: str
    estimated_response_minutes: int

    follow_up_required: bool
    closure_confirmed: bool
    next_action: str
```

### 4.3 路由函数示例

```python
def route_after_intake(state: TicketProcessState) -> str:
    if state.get("intent") != "device_incident":
        return "general_response"
    if state.get("missing_fields"):
        return "clarification"
    return "troubleshooting"


def route_after_troubleshooting(state: TicketProcessState) -> str:
    if state.get("self_service_available") and not state.get("self_service_confirmed"):
        return "follow_up"
    if state.get("self_service_confirmed"):
        return "end"
    return "ticket"


def route_after_ticket(state: TicketProcessState) -> str:
    return "follow_up"


def route_after_follow_up(state: TicketProcessState) -> str:
    if state.get("closure_confirmed"):
        return "end"
    if state.get("ticket_status") in {"resolved", "reopened", "in_progress", "assigned", "created"}:
        return "follow_up"
    return "end"
```

## 5. 技术方案

### 5.1 总体架构

```mermaid
flowchart LR
    U[用户] --> FE[Next.js Web UI]
    FE --> API[FastAPI Backend]
    API --> LG[LangGraph Orchestrator]
    LG --> IA[Intake Agent]
    LG --> CA[Clarification Agent]
    LG --> TA[Troubleshooting Agent]
    LG --> TK[Ticket Agent]
    LG --> FA[Follow-up Agent]
    TA --> DB[(PostgreSQL + pgvector)]
    TK --> MAPI[Mock Ticket API]
    IA --> LLM[DeepSeek API]
    CA --> LLM
    TA --> LLM
    FA --> LLM
```

### 5.2 后端

技术栈：

- Python 3.11+
- FastAPI
- LangGraph
- PostgreSQL
- pgvector
- SQLAlchemy 或 asyncpg
- DeepSeek API

后端模块建议：

```text
backend/
  app/
    main.py
    api/
      chat.py
      mock_tickets.py
    agents/
      intake.py
      clarification.py
      troubleshooting.py
      ticket.py
      follow_up.py
    graph/
      state.py
      workflow.py
      routing.py
    services/
      deepseek_client.py
      kb_retriever.py
      ticket_client.py
    models/
      ticket.py
      kb_article.py
    schemas/
      chat.py
      ticket.py
      incident.py
```

### 5.3 前端

技术栈：

- Next.js
- TypeScript
- React
- Tailwind CSS 或其他 UI 方案

前端页面建议：

```text
frontend/
  app/
    page.tsx
  components/
    ChatPanel.tsx
    MessageList.tsx
    MessageInput.tsx
    TicketStatusCard.tsx
    IncidentSummaryCard.tsx
  lib/
    api.ts
```

核心交互：

- 用户输入报障描述。
- 展示 Agent 回复和追问。
- 展示结构化报障摘要。
- 展示自助排障步骤。
- 展示工单号、状态、处理团队和预计响应时间。
- 支持用户点击“已解决”“未解决”“查看工单状态”。

### 5.4 数据库设计

#### kb_articles

```sql
CREATE TABLE kb_articles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    article_id TEXT UNIQUE NOT NULL,
    device_type TEXT NOT NULL,
    issue_category TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    solution_steps JSONB NOT NULL,
    embedding VECTOR(1536),
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    updated_at TIMESTAMP NOT NULL DEFAULT now()
);
```

#### tickets

```sql
CREATE TABLE tickets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ticket_id TEXT UNIQUE NOT NULL,
    reporter_name TEXT NOT NULL,
    contact TEXT NOT NULL,
    device_type TEXT NOT NULL,
    device_id TEXT NOT NULL,
    location TEXT NOT NULL,
    issue_description TEXT NOT NULL,
    priority TEXT NOT NULL,
    status TEXT NOT NULL,
    assigned_team TEXT,
    estimated_response_minutes INTEGER,
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    updated_at TIMESTAMP NOT NULL DEFAULT now(),
    closed_at TIMESTAMP
);
```

#### ticket_events

```sql
CREATE TABLE ticket_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ticket_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT now()
);
```

#### conversations

```sql
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id TEXT UNIQUE NOT NULL,
    user_id TEXT,
    state JSONB NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT now(),
    updated_at TIMESTAMP NOT NULL DEFAULT now()
);
```

## 6. API 设计

### 6.1 Chat API

#### POST /api/chat

用途：发送用户消息并推进 LangGraph 流程。

请求：

```json
{
  "session_id": "sess-001",
  "user_id": "user-001",
  "message": "3 楼前台打印机一直卡纸，急着用。"
}
```

响应：

```json
{
  "session_id": "sess-001",
  "reply": "我需要再确认一下设备编号，以及您的姓名和联系方式，便于维修人员联系。",
  "state": {
    "intent": "device_incident",
    "device_type": "printer",
    "issue_category": "paper_jam",
    "priority": "high",
    "missing_fields": ["reporter_name", "contact", "device_id"]
  },
  "ticket": null,
  "next_action": "clarification"
}
```

### 6.2 Mock Ticket API

#### POST /mock-tickets

创建工单。

#### GET /mock-tickets/{ticket_id}

查询工单。

#### PATCH /mock-tickets/{ticket_id}

更新工单。

请求示例：

```json
{
  "status": "resolved",
  "event_note": "工程师已清理卡纸并完成测试打印。"
}
```

## 7. DeepSeek API 使用方式

DeepSeek API 用于 Agent 的自然语言理解、结构化抽取、话术生成和知识库答案整理。

建议约束：

- 所有 Agent 输出尽量使用 JSON schema 约束。
- Supervisor 不直接让 LLM 决定流程跳转，流程跳转由规则函数控制。
- 对工单创建、状态更新等动作使用确定性代码执行，LLM 只负责生成候选结构化参数。
- 对用户可见回复需要结合当前状态生成，不直接暴露内部字段名。

各 Agent LLM 使用点：

| Agent | LLM 用途 |
| --- | --- |
| Intake Agent | 意图识别、实体抽取、分类、优先级初判 |
| Clarification Agent | 根据缺失字段生成自然追问 |
| Troubleshooting Agent | 结合知识库生成排障步骤 |
| Ticket Agent | 将报障信息整理为工单摘要 |
| Follow-up Agent | 根据状态生成跟进话术 |

## 8. Demo 验收路径

### 8.1 路径一：信息缺失后补齐并建单

1. 用户：“打印机坏了。”
2. Intake Agent 识别为设备报障，但缺少位置、设备标识、联系人等字段。
3. Clarification Agent 追问关键信息。
4. 用户补充：“3 楼前台，编号 PRN-3F-01，我叫张三，电话 13800000000。”
5. Troubleshooting Agent 检索知识库。
6. 若无法自助解决，Ticket Agent 创建工单。
7. Follow-up Agent 返回工单号和预计响应时间。

验收标准：

- 系统没有在字段缺失时直接创建工单。
- 补齐字段后能够继续流程。
- 工单创建参数完整。

### 8.2 路径二：知识库自助解决，无需建单

1. 用户：“会议室 A 投影仪没有画面。”
2. 系统补齐必要字段。
3. Troubleshooting Agent 命中知识库。
4. 系统返回检查 HDMI 输入源、重启投影仪等步骤。
5. 用户确认“好了”。
6. Follow-up Agent 关闭会话，不创建工单。

验收标准：

- 命中知识库后优先自助排障。
- 用户确认解决后不创建无效工单。
- 会话有明确闭环状态。

### 8.3 路径三：已建工单后持续跟进

1. 用户报障并创建工单。
2. Mock ticket API 将工单状态更新为 assigned / in_progress / resolved。
3. Follow-up Agent 查询工单状态并通知用户。
4. resolved 后询问用户是否确认解决。
5. 用户确认后关闭工单。

验收标准：

- 系统能查询并展示工单状态。
- resolved 不等于 closed，必须经过用户确认。
- 用户确认后状态进入 closed。

### 8.4 路径四：用户否认解决后重新打开

1. 工单状态为 resolved。
2. Follow-up Agent 询问用户是否已解决。
3. 用户反馈“还不行”。
4. Ticket Agent 将工单更新为 reopened。
5. Follow-up Agent 告知用户已重新打开。

验收标准：

- 用户否认解决时不能直接关闭。
- 工单状态应从 resolved 转为 reopened。
- 用户反馈应记录到 ticket_events。

## 9. 开发里程碑

### Milestone 1：基础后端与 Mock Ticket API

交付内容：

- FastAPI 项目初始化。
- Mock ticket API。
- Ticket 数据模型。
- 本地 PostgreSQL 连接。

验收：

- 能创建、查询、更新 mock 工单。

### Milestone 2：LangGraph 编排与状态机

交付内容：

- TicketProcessState。
- Supervisor / Orchestrator。
- 规则路由函数。
- Agent 节点占位实现。

验收：

- 不接 LLM 的情况下，可用固定输入跑通主流程。

### Milestone 3：Intake 与 Clarification

交付内容：

- DeepSeek API 接入。
- Intake Agent 结构化抽取。
- Clarification Agent 缺失字段追问。

验收：

- 输入模糊报障时，能识别缺失字段并追问。

### Milestone 4：知识库与 Troubleshooting

交付内容：

- kb_articles 表。
- pgvector 检索。
- Troubleshooting Agent。
- 初始化若干设备故障知识条目。

验收：

- 常见故障能命中知识库并返回排障步骤。

### Milestone 5：工单闭环与前端展示

交付内容：

- Ticket Agent。
- Follow-up Agent。
- Next.js 聊天界面。
- 工单状态卡片。

验收：

- 用户可从前端完成报障、澄清、自助排障、建单、跟进、确认关闭的完整链路。

## 10. 风险与约束

| 风险 | 说明 | 处理方式 |
| --- | --- | --- |
| LLM 输出不稳定 | 抽取字段可能缺失或格式错误 | 使用 JSON schema、服务端校验和重试 |
| Agent 路由不可控 | 完全交给 LLM 容易跳错流程 | Supervisor 使用规则路由 |
| 工单过早创建 | 信息不完整会造成无效工单 | 必填字段完整前禁止建单 |
| 自助排障误判 | 错误建议可能拖延处理 | 低置信度直接建单，高置信度才自助 |
| 闭环缺失 | 建单后没人推动确认 | Follow-up Agent 明确负责状态推进 |
| demo 范围膨胀 | 多 Agent 容易过度设计 | 优先保证端到端闭环，少做复杂权限和派单策略 |

## 11. 最小可行 Demo 范围

MVP 必须包含：

- 单一聊天入口。
- 设备报障意图识别。
- 必填字段检查与追问。
- 至少 3 类设备：打印机、投影仪、门禁。
- 至少 5 条知识库样例。
- Mock ticket API。
- 工单创建、查询、状态更新。
- 用户确认解决后关闭。

MVP 可以暂不包含：

- 真实派单系统集成。
- 权限系统。
- 多租户。
- 复杂 SLA。
- 文件上传。
- 人工坐席接管。

## 12. 推荐测试用例

| 编号 | 输入 | 预期结果 |
| --- | --- | --- |
| TC-001 | “打印机坏了” | 识别设备报障，追问缺失字段 |
| TC-002 | “3 楼打印机 PRN-3F-01 卡纸，我是张三，电话 13800000000” | 字段完整，进入排障或建单 |
| TC-003 | “投影仪没有画面” | 命中知识库，返回自助排障步骤 |
| TC-004 | 用户反馈“没解决” | 创建工单 |
| TC-005 | 工单状态 resolved，用户说“好了” | 关闭工单 |
| TC-006 | 工单状态 resolved，用户说“还不行” | 重新打开工单 |
| TC-007 | “我想查一下工单 TCK-20260614-0001” | 查询并返回工单状态 |

## 13. 开发优先级建议

优先级从高到低：

1. 跑通 LangGraph 状态机和规则路由。
2. 跑通 Mock ticket API。
3. 接入 Intake / Clarification 的结构化输出。
4. 接入知识库检索和 Troubleshooting。
5. 实现 Follow-up 闭环。
6. 做 Next.js 前端体验优化。

本 demo 的关键不是做一个“会聊天”的客服，而是证明 multi-Agent 可以可靠地把用户问题推进到可追踪、可处理、可确认的业务闭环。