import type { OperationSummary } from "../types";
import { Pill } from "./Pill";

export function SummarySection({
  summary,
  isLoading,
  className = "",
}: {
  summary: OperationSummary | null;
  isLoading: boolean;
  className?: string;
}) {
  const cards = [
    {
      label: "Критичные",
      value: summary?.critical_alerts_count,
      tone: "critical",
      caption: "требуют первого внимания",
    },
    {
      label: "Предупреждения",
      value: summary?.warning_alerts_count,
      tone: "warning",
      caption: "контроль и проверка",
    },
    {
      label: "Активные отказы",
      value: summary?.active_failures_count,
      tone: "danger",
      caption: "не закрыты в workflow",
    },
    {
      label: "Активное ТО",
      value: summary?.active_maintenance_count,
      tone: "maintenance",
      caption: "запланировано или в процессе",
    },
  ];

  return (
    <section className={`summary-panel ${className}`}>
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Сводка</p>
          <h2>{summary?.overall_message ?? "Загрузка состояния"}</h2>
        </div>
        <Pill severity={summary?.overall_status ?? "info"} />
      </div>

      <div className="metric-grid">
        {cards.map((card) => (
          <article className={`metric-card metric-${card.tone}`} key={card.label}>
            <span>{card.label}</span>
            <strong>{isLoading ? "..." : card.value ?? 0}</strong>
            <small>{card.caption}</small>
          </article>
        ))}
      </div>

      <div className="fleet-strip">
        <span>ВС: {summary?.active_aircraft_count ?? 0}/{summary?.aircraft_count ?? 0} в эксплуатации</span>
        <span>Агрегаты: {summary?.aggregates_count ?? 0}</span>
        <span>Телеметрия: {summary?.telemetry_enabled_aggregates_count ?? 0}</span>
        <span>RUL на контроле: {summary?.prediction_attention_count ?? 0}</span>
      </div>
    </section>
  );
}
