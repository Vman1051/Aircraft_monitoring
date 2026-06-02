import type { CSSProperties } from "react";

import { AlertsPanel } from "../components/AlertsPanel";
import { SummarySection } from "../components/SummarySection";
import { SystemStatusCard } from "../components/SystemStatusCard";
import type {
  Aggregate,
  Aircraft,
  AnalyticsSummary,
  OperationAlert,
  OperationSummary,
  SystemStatus,
} from "../types";

type ChartItem = {
  label: string;
  value: number;
  tone?: "critical" | "warning" | "normal" | "info";
};

export function DashboardPage({
  systemStatus,
  summary,
  analytics,
  alerts,
  aircraft,
  aggregates,
  selectedAlert,
  isLoading,
  onSelectAlert,
  onOpenAlertsPage,
}: {
  systemStatus: SystemStatus | null;
  summary: OperationSummary | null;
  analytics: AnalyticsSummary | null;
  alerts: OperationAlert[];
  aircraft: Aircraft[];
  aggregates: Aggregate[];
  selectedAlert: OperationAlert | null;
  isLoading: boolean;
  onSelectAlert: (alert: OperationAlert) => void;
  onOpenAlertsPage: () => void;
}) {
  function handlePrioritySelect(alert: OperationAlert) {
    onSelectAlert(alert);
    onOpenAlertsPage();
  }

  return (
    <>
      <section className="hero-panel dashboard-hero">
        <div>
          <p className="eyebrow">Intelligent Aircraft Monitoring</p>
          <h1>Операторская панель технического состояния</h1>
        </div>

        <SystemStatusCard status={systemStatus} isLoading={isLoading} />
      </section>

      <section className="dashboard-home-grid">
        <SummarySection className="summary-panel-dashboard" summary={summary} isLoading={isLoading} />

        <AlertsPanel
          alerts={alerts}
          className="alerts-panel-preview"
          eyebrow="Топ очереди"
          isLoading={isLoading}
          maxItems={4}
          onSelectAlert={handlePrioritySelect}
          selectedAlert={selectedAlert}
          title="Приоритетные сигналы"
        />

        <DataReadinessPanel analytics={analytics} aggregates={aggregates} />

        <AlertSeverityDonut
          items={buildAlertSeverityItems(summary)}
          title="Сигналы по критичности"
          eyebrow="Alert mix"
        />
        <FleetReadinessGrid aircraft={aircraft} />
        <AggregateControlPanel aggregates={aggregates} />
      </section>
    </>
  );
}

function DataReadinessPanel({
  analytics,
  aggregates,
}: {
  analytics: AnalyticsSummary | null;
  aggregates: Aggregate[];
}) {
  const telemetryCount = analytics?.telemetry_enabled_aggregates_count ?? 0;
  const aggregatesCount = analytics?.aggregates_count ?? aggregates.length;
  const telemetryShare = aggregatesCount ? Math.round((telemetryCount / aggregatesCount) * 100) : 0;

  return (
    <section className="data-readiness-panel">
      <div>
        <p className="eyebrow">Контур данных</p>
        <h2>Покрытие телеметрией</h2>
      </div>

      <div className="readiness-meter" style={{ "--meter-value": `${telemetryShare}%` } as CSSProperties}>
        <strong>{telemetryShare}%</strong>
        <span>агрегатов с телеметрией</span>
      </div>

      <div className="readiness-stats">
        <span>
          <strong>{analytics?.flights_count ?? 0}</strong>
          рейсов
        </span>
        <span>
          <strong>{analytics?.failures_count ?? 0}</strong>
          отказов
        </span>
        <span>
          <strong>{analytics?.maintenance_count ?? 0}</strong>
          событий ТО
        </span>
      </div>
    </section>
  );
}

function AlertSeverityDonut({
  eyebrow,
  title,
  items,
}: {
  eyebrow: string;
  title: string;
  items: ChartItem[];
}) {
  const total = items.reduce((sum, item) => sum + item.value, 0);

  return (
    <section className="mini-chart-card donut-chart-card">
      <div className="panel-heading compact">
        <div>
          <p className="eyebrow">{eyebrow}</p>
          <h2>{title}</h2>
        </div>
      </div>

      <div className="donut-chart-layout">
        <div
          aria-label={`Всего сигналов: ${total}`}
          className="donut-chart"
          role="img"
          style={{ background: buildDonutGradient(items) } as CSSProperties}
        >
          <div>
            <strong>{total}</strong>
            <span>сигналов</span>
          </div>
        </div>

        <div className="donut-legend">
          {items.map((item) => (
            <div className="donut-legend-row" key={item.label}>
              <span className={`donut-dot donut-dot-${item.tone ?? "info"}`} />
              <strong>{item.label}</strong>
              <span>{item.value}</span>
              <small>{formatShare(item.value, total)}</small>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function FleetReadinessGrid({ aircraft }: { aircraft: Aircraft[] }) {
  const readyCount = aircraft.filter((item) => fleetStatusTone(item.status) === "normal").length;
  const attentionCount = aircraft.filter((item) => fleetStatusTone(item.status) === "warning").length;
  const groundedCount = aircraft.filter((item) => fleetStatusTone(item.status) === "critical").length;
  const readyShare = aircraft.length ? Math.round((readyCount / aircraft.length) * 100) : 0;

  return (
    <section className="mini-chart-card fleet-readiness-card">
      <div className="panel-heading compact">
        <div>
          <p className="eyebrow">Fleet</p>
          <h2>Готовность флота</h2>
        </div>
        <span className="count-chip">{readyShare}%</span>
      </div>

      <div className="fleet-dot-grid" aria-label={`Готовность флота: ${readyCount} из ${aircraft.length}`}>
        {aircraft.map((item) => (
          <span
            className={`fleet-dot fleet-dot-${fleetStatusTone(item.status)}`}
            key={item.aircraft_id}
            title={`${item.tail_number}: ${item.status ?? "статус не указан"}`}
          >
            {item.tail_number.replace("RA-", "").slice(-2)}
          </span>
        ))}
      </div>

      <div className="fleet-readiness-summary">
        <span>
          <strong>{readyCount}</strong>
          в эксплуатации
        </span>
        <span>
          <strong>{attentionCount}</strong>
          требуют внимания
        </span>
        <span>
          <strong>{groundedCount}</strong>
          выведены
        </span>
      </div>
    </section>
  );
}

function AggregateControlPanel({ aggregates }: { aggregates: Aggregate[] }) {
  const groups = buildAggregateControlGroups(aggregates);
  const total = aggregates.length;
  const inServiceCount = groups.find((item) => item.key === "in_service")?.value ?? 0;
  const inServiceShare = total ? Math.round((inServiceCount / total) * 100) : 0;

  return (
    <section className="mini-chart-card aggregate-control-card">
      <div className="panel-heading compact">
        <div>
          <p className="eyebrow">Components</p>
          <h2>Контроль агрегатов</h2>
        </div>
        <span className="count-chip">{total}</span>
      </div>

      <div className="aggregate-control-meter">
        <div>
          <strong>{inServiceShare}%</strong>
          <span>в эксплуатации</span>
        </div>
        <div className="stacked-meter" aria-label={`Статусы агрегатов, всего ${total}`}>
          {groups
            .filter((item) => item.value > 0)
            .map((item) => (
              <span
                className={`stacked-meter-segment stacked-meter-${item.tone}`}
                key={item.key}
                style={{ width: `${(item.value / Math.max(total, 1)) * 100}%` }}
                title={`${item.label}: ${item.value}`}
              />
            ))}
        </div>
      </div>

      <div className="aggregate-control-list">
        {groups.map((item) => (
          <div className="aggregate-control-row" key={item.key}>
            <span className={`donut-dot donut-dot-${item.tone}`} />
            <strong>{item.label}</strong>
            <span>{item.value}</span>
            <small>{formatShare(item.value, total)}</small>
          </div>
        ))}
      </div>
    </section>
  );
}

function buildAlertSeverityItems(summary: OperationSummary | null): ChartItem[] {
  return [
    { label: "Критично", value: summary?.critical_alerts_count ?? 0, tone: "critical" },
    { label: "Внимание", value: summary?.warning_alerts_count ?? 0, tone: "warning" },
    { label: "Инфо", value: summary?.info_alerts_count ?? 0, tone: "normal" },
  ];
}

function buildDonutGradient(items: ChartItem[]) {
  const total = items.reduce((sum, item) => sum + item.value, 0);

  if (!total) {
    return "conic-gradient(rgba(255, 255, 255, 0.1) 0deg 360deg)";
  }

  let cursor = 0;
  const segments = items.map((item) => {
    const start = cursor;
    const end = cursor + (item.value / total) * 360;
    cursor = end;
    return `${toneColor(item.tone)} ${start.toFixed(2)}deg ${end.toFixed(2)}deg`;
  });

  return `conic-gradient(${segments.join(", ")})`;
}

function formatShare(value: number, total: number) {
  if (!total) {
    return "0%";
  }
  return `${Math.round((value / total) * 100)}%`;
}

function toneColor(tone: ChartItem["tone"]) {
  if (tone === "critical") {
    return "var(--red)";
  }
  if (tone === "warning") {
    return "var(--amber)";
  }
  if (tone === "normal") {
    return "var(--green)";
  }
  return "var(--cyan)";
}

function fleetStatusTone(status: string | null): NonNullable<ChartItem["tone"]> {
  if (status === "В эксплуатации") {
    return "normal";
  }
  if (status?.includes("Вывед")) {
    return "critical";
  }
  if (status?.includes("обслуж") || status?.includes("ремонт") || status?.includes("диагност")) {
    return "warning";
  }
  return "info";
}

function buildAggregateControlGroups(aggregates: Aggregate[]) {
  const groups = [
    { key: "in_service", label: "В эксплуатации", value: 0, tone: "normal" as const },
    { key: "attention", label: "На контроле", value: 0, tone: "warning" as const },
    { key: "maintenance", label: "ТО/ремонт", value: 0, tone: "info" as const },
    { key: "retired", label: "Выведены", value: 0, tone: "critical" as const },
  ];

  aggregates.forEach((aggregate) => {
    const status = aggregate.status ?? "";

    if (status === "В эксплуатации") {
      groups[0].value += 1;
    } else if (status.includes("обслуж") || status.includes("ремонт")) {
      groups[2].value += 1;
    } else if (status.includes("Вывед")) {
      groups[3].value += 1;
    } else {
      groups[1].value += 1;
    }
  });

  return groups;
}
