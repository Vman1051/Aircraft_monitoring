import { AlertsPanel } from "../components/AlertsPanel";
import { SummarySection } from "../components/SummarySection";
import { SystemStatusCard } from "../components/SystemStatusCard";
import type {
  Aggregate,
  Aircraft,
  OperationAlert,
  OperationSummary,
  PredictionQuality,
  SystemStatus,
  Task,
} from "../types";

type ChartItem = {
  label: string;
  value: number;
  tone?: "critical" | "warning" | "normal" | "info";
};

export function DashboardPage({
  systemStatus,
  summary,
  predictionQuality,
  alerts,
  aircraft,
  aggregates,
  flightsCount,
  tasks,
  selectedAlert,
  isLoading,
  onSelectAlert,
  onOpenAlertsPage,
}: {
  systemStatus: SystemStatus | null;
  summary: OperationSummary | null;
  predictionQuality: PredictionQuality | null;
  alerts: OperationAlert[];
  aircraft: Aircraft[];
  aggregates: Aggregate[];
  flightsCount: number;
  tasks: Task[];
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
        <SummarySection
          alerts={alerts}
          className="summary-panel-dashboard"
          summary={summary}
          isLoading={isLoading}
          showStatusPill={false}
        />

        <AlertsPanel
          alerts={alerts}
          className="alerts-panel-preview"
          eyebrow="Top queue"
          isLoading={isLoading}
          maxItems={4}
          onSelectAlert={handlePrioritySelect}
          selectedAlert={selectedAlert}
          showCount={false}
          showFootnote={false}
          title="Приоритетные сигналы"
        />

        <AnalyticsSnapshotPanel quality={predictionQuality} />

        <WorkflowOverviewPanel tasks={tasks} />
        <FleetReadinessGrid aircraft={aircraft} flightsCount={flightsCount} />
        <AggregateControlPanel aggregates={aggregates} />
      </section>
    </>
  );
}

function AnalyticsSnapshotPanel({ quality }: { quality: PredictionQuality | null }) {
  const evaluatedCount = quality?.evaluated_count ?? 0;
  const predictionsCount = quality?.predictions_count ?? 0;

  return (
    <section className="data-readiness-panel">
      <div>
        <p className="eyebrow">ML analytics</p>
        <h2>Качество прогноза</h2>
      </div>

      <div className="ml-quality-focus">
        <span>MAE</span>
        <strong>{formatCycles(quality?.mean_absolute_error ?? null)}</strong>
        <small>средняя абсолютная ошибка RUL</small>
      </div>

      <div className="ml-analytics-grid">
        <span>
          <strong>{formatSignedCycles(quality?.mean_signed_error ?? null)}</strong>
          смещение
        </span>
        <span>
          <strong>{evaluatedCount}/{predictionsCount}</strong>
          оценено
        </span>
        <span>
          <strong>{formatErrorRange(quality)}</strong>
          диапазон ошибки
        </span>
        <span>
          <strong>{quality?.exact_count ?? 0}</strong>
          точных попаданий
        </span>
      </div>
    </section>
  );
}

function WorkflowOverviewPanel({ tasks }: { tasks: Task[] }) {
  const now = Date.now();
  const openCount = tasks.filter((task) => task.status === "Открыта").length;
  const inProgressCount = tasks.filter((task) => task.status === "В работе").length;
  const completedCount = tasks.filter((task) => task.status === "Выполнена").length;
  const linkedSignalsCount = new Set(tasks.map((task) => `${task.source_table}:${task.source_id}`)).size;
  const overdueCount = tasks.filter((task) => {
    if (!task.due_date || task.status === "Выполнена" || task.status === "Отменена") {
      return false;
    }
    return new Date(task.due_date).getTime() < now;
  }).length;

  return (
    <section className="mini-chart-card workflow-overview-card">
      <div className="panel-heading compact">
        <div>
          <p className="eyebrow">Workflow</p>
          <h2>Работы по сигналам</h2>
        </div>
        <span className="count-chip">{tasks.length}</span>
      </div>

      <div className="workflow-score">
        <strong>{linkedSignalsCount}</strong>
        <span>сигналов с задачами</span>
      </div>

      <div className="workflow-grid">
        <WorkflowMetric label="Открыто" value={openCount} tone="info" />
        <WorkflowMetric label="В работе" value={inProgressCount} tone="warning" />
        <WorkflowMetric label="Выполнено" value={completedCount} tone="normal" />
        <WorkflowMetric label="Просрочено" value={overdueCount} tone="critical" />
      </div>
    </section>
  );
}

function WorkflowMetric({
  label,
  value,
  tone,
}: {
  label: string;
  value: number;
  tone: NonNullable<ChartItem["tone"]>;
}) {
  return (
    <article className={`workflow-metric workflow-metric-${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </article>
  );
}

function FleetReadinessGrid({ aircraft, flightsCount }: { aircraft: Aircraft[]; flightsCount: number }) {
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
        <span>
          <strong>{flightsCount}</strong>
          рейсов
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

function formatCycles(value: number | null) {
  if (value === null) {
    return "-";
  }
  return `${formatDecimal(value)} циклов`;
}

function formatSignedCycles(value: number | null) {
  if (value === null) {
    return "-";
  }
  const sign = value > 0 ? "+" : "";
  return `${sign}${formatDecimal(value)} циклов`;
}

function formatErrorRange(quality: PredictionQuality | null) {
  if (!quality || quality.min_error === null || quality.max_error === null) {
    return "-";
  }
  return `${quality.min_error}…${quality.max_error} циклов`;
}

function formatDecimal(value: number) {
  return value.toLocaleString("ru-RU", {
    maximumFractionDigits: 1,
    minimumFractionDigits: 1,
  });
}

function formatShare(value: number, total: number) {
  if (!total) {
    return "0%";
  }
  return `${Math.round((value / total) * 100)}%`;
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
