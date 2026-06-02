import type { Aggregate } from "../types";

export function AggregatesPage({ aggregates }: { aggregates: Aggregate[] }) {
  const telemetryCount = aggregates.filter((item) => item.source_unit_number !== null).length;
  const inServiceCount = aggregates.filter((item) => item.status === "В эксплуатации").length;

  return (
    <>
      <section className="page-header">
        <p className="eyebrow">Агрегаты</p>
        <h1>Бортовые узлы и системы</h1>
      </section>

      <section className="overview-strip">
        <OverviewCard label="Всего агрегатов" value={aggregates.length} />
        <OverviewCard label="В эксплуатации" value={inServiceCount} />
        <OverviewCard label="С телеметрией" value={telemetryCount} />
      </section>

      <section className="table-panel">
        <div className="table-row table-row-head">
          <span>Серийный</span>
          <span>Тип</span>
          <span>Борт</span>
          <span>Циклы</span>
          <span>Статус</span>
        </div>
        {aggregates.slice(0, 80).map((item) => (
          <div className="table-row" key={item.aggregate_id}>
            <strong>{item.serial_number}</strong>
            <span>{item.aggregate_type}</span>
            <span>#{item.aircraft_id}</span>
            <span>{item.total_cycles ?? "-"}</span>
            <span>{item.status ?? "-"}</span>
          </div>
        ))}
      </section>
    </>
  );
}

function OverviewCard({ label, value }: { label: string; value: number }) {
  return (
    <article className="overview-card">
      <span>{label}</span>
      <strong>{value}</strong>
    </article>
  );
}
