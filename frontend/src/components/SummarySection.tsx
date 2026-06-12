import type { CSSProperties } from "react";

import { alertRiskTone } from "../lib/alertRisk";
import type { OperationAlert, OperationSummary } from "../types";
import { Pill } from "./Pill";

type RiskOverviewItem = {
  label: string;
  value: number;
  tone: "critical" | "warning" | "normal";
};

export function SummarySection({
  summary,
  alerts = [],
  isLoading,
  className = "",
  showStatusPill = true,
}: {
  summary: OperationSummary | null;
  alerts?: OperationAlert[];
  isLoading: boolean;
  className?: string;
  showStatusPill?: boolean;
}) {
  const criticalRiskCount = alerts.filter((alert) => alertRiskTone(alert) === "critical").length;
  const warningRiskCount = alerts.filter((alert) => alertRiskTone(alert) === "warning").length;
  const infoRiskCount = alerts.filter((alert) => alertRiskTone(alert) === "info").length;
  const riskItems: RiskOverviewItem[] = [
    { label: "Критично", value: criticalRiskCount, tone: "critical" },
    { label: "Внимание", value: warningRiskCount, tone: "warning" },
    { label: "Инфо", value: infoRiskCount, tone: "normal" },
  ];
  const riskTotal = riskItems.reduce((sum, item) => sum + item.value, 0);

  return (
    <section className={`summary-panel ${className}`}>
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Overview</p>
          <h2>{summary?.overall_message ?? "Загрузка состояния"}</h2>
        </div>
        {showStatusPill ? <Pill severity={summary?.overall_status ?? "info"} /> : null}
      </div>

      <div className="overview-risk-layout">
        <div
          aria-label={`Сигналы по уровню риска: ${riskTotal}`}
          className="overview-donut"
          role="img"
          style={{ background: buildRiskDonutGradient(riskItems) } as CSSProperties}
        >
          <div>
            <strong>{isLoading ? "..." : riskTotal}</strong>
            <span>сигналов</span>
          </div>
        </div>

        <div className="overview-risk-legend">
          {riskItems.map((item) => (
            <div className="overview-risk-row" key={item.label}>
              <span className={`overview-dot overview-dot-${item.tone}`} />
              <strong>{item.label}</strong>
              <span>{isLoading ? "..." : item.value}</span>
              <small>{formatShare(item.value, riskTotal)}</small>
            </div>
          ))}
        </div>
      </div>

      <div className="overview-status-grid">
        <article className="overview-status-card overview-status-danger">
          <span>Активные отказы</span>
          <strong>{isLoading ? "..." : summary?.active_failures_count ?? 0}</strong>
          <small>в активном статусе</small>
        </article>
        <article className="overview-status-card overview-status-maintenance">
          <span>RUL на контроле</span>
          <strong>{isLoading ? "..." : summary?.prediction_attention_count ?? 0}</strong>
          <small>низкий ресурс или аномалии</small>
        </article>
      </div>
    </section>
  );
}

function buildRiskDonutGradient(items: RiskOverviewItem[]) {
  const total = items.reduce((sum, item) => sum + item.value, 0);

  if (!total) {
    return "conic-gradient(rgba(255, 255, 255, 0.1) 0deg 360deg)";
  }

  let cursor = 0;
  const segments = items.map((item) => {
    const start = cursor;
    const end = cursor + (item.value / total) * 360;
    cursor = end;
    return `${riskToneColor(item.tone)} ${start.toFixed(2)}deg ${end.toFixed(2)}deg`;
  });

  return `conic-gradient(${segments.join(", ")})`;
}

function riskToneColor(tone: RiskOverviewItem["tone"]) {
  if (tone === "critical") {
    return "var(--red)";
  }
  if (tone === "warning") {
    return "var(--amber)";
  }
  return "var(--green)";
}

function formatShare(value: number, total: number) {
  if (!total) {
    return "0%";
  }
  return `${Math.round((value / total) * 100)}%`;
}
