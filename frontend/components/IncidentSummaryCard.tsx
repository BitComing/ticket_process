import type { IncidentState } from "@/lib/api";

const FIELDS: Array<[keyof IncidentState, string]> = [
  ["intent", "意图"],
  ["device_type", "设备类型"],
  ["device_id", "设备标识"],
  ["location", "位置"],
  ["issue_category", "故障分类"],
  ["priority", "优先级"],
  ["reporter_name", "报障人"],
  ["contact", "联系方式"],
];

export function IncidentSummaryCard({ state }: { state: IncidentState | null }) {
  return (
    <section className="card info-card">
      <h2>报障摘要</h2>
      {FIELDS.map(([key, label]) => (
        <div className="field" key={key}>
          <span>{label}</span>
          <span>{state?.[key] || "-"}</span>
        </div>
      ))}
      <div className="field">
        <span>故障描述</span>
        <span>{state?.issue_description || "-"}</span>
      </div>
      {state?.missing_fields?.length ? (
        <>
          <h2>待补充字段</h2>
          <div className="badges">
            {state.missing_fields.map((field) => (
              <span className="badge" key={field}>
                {field}
              </span>
            ))}
          </div>
        </>
      ) : null}
      {state?.self_service_steps?.length ? (
        <>
          <h2>自助排障步骤</h2>
          <ol className="steps">
            {state.self_service_steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </>
      ) : null}
    </section>
  );
}
