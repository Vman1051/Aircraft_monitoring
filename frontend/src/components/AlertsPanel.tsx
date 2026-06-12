import { formatDate } from "../lib/format";
import { alertRiskTone } from "../lib/alertRisk";
import type { OperationAlert } from "../types";
import { Pill } from "./Pill";

export function AlertsPanel({
  alerts,
  selectedAlert,
  onSelectAlert,
  isLoading,
  eyebrow = "Очередь внимания",
  title = "Активные сигналы",
  maxItems,
  className = "",
  showCount = true,
  showFootnote = true,
}: {
  alerts: OperationAlert[];
  selectedAlert: OperationAlert | null;
  onSelectAlert: (alert: OperationAlert) => void;
  isLoading: boolean;
  eyebrow?: string;
  title?: string;
  maxItems?: number;
  className?: string;
  showCount?: boolean;
  showFootnote?: boolean;
}) {
  const visibleAlerts = maxItems ? alerts.slice(0, maxItems) : alerts;

  return (
    <section className={`alerts-panel ${className}`}>
      <div className="panel-heading compact">
        <div>
          <p className="eyebrow">{eyebrow}</p>
          <h2>{title}</h2>
        </div>
        {showCount ? <span className="count-chip">{alerts.length}</span> : null}
      </div>

      <div className="alert-list">
        {isLoading ? (
          Array.from({ length: 5 }).map((_, index) => (
            <div className="alert-card skeleton-block" key={index} />
          ))
        ) : visibleAlerts.length ? (
          visibleAlerts.map((alert) => {
            const riskTone = alertRiskTone(alert);

            return (
              <button
                className={`alert-card ${
                  isSameAlert(alert, selectedAlert) ? "alert-card-active" : ""
                }`}
                key={`${alert.source_table}-${alert.source_id}`}
                onClick={() => onSelectAlert(alert)}
                type="button"
              >
                <span className={`alert-rail rail-${riskTone}`} />
                <span className="alert-content">
                  <span className="alert-meta">
                    <Pill severity={riskTone} />
                    <span className="risk-chip">Риск {alert.risk_score}/100</span>
                    <span>{formatDate(alert.created_at)}</span>
                  </span>
                  <strong>{alert.title}</strong>
                  <span>{alert.description}</span>
                </span>
              </button>
            );
          })
        ) : (
          <div className="empty-state">Активных сигналов нет</div>
        )}
      </div>

      {showFootnote && maxItems && alerts.length > maxItems ? (
        <p className="panel-footnote">Показано {maxItems} из {alerts.length}. Полный список в разделе “Сигналы”.</p>
      ) : null}
    </section>
  );
}

function isSameAlert(left: OperationAlert, right: OperationAlert | null) {
  return right?.source_table === left.source_table && right.source_id === left.source_id;
}
