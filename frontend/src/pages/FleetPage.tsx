import { useEffect, useState } from "react";

import type { Aircraft, Aggregate } from "../types";

export function FleetPage({ aircraft, aggregates }: { aircraft: Aircraft[]; aggregates: Aggregate[] }) {
  const [selectedAircraftId, setSelectedAircraftId] = useState<number | null>(aircraft[0]?.aircraft_id ?? null);

  useEffect(() => {
    if (!aircraft.length) {
      setSelectedAircraftId(null);
      return;
    }

    const selectedStillExists = aircraft.some((item) => item.aircraft_id === selectedAircraftId);
    if (!selectedStillExists) {
      setSelectedAircraftId(aircraft[0].aircraft_id);
    }
  }, [aircraft, selectedAircraftId]);

  const activeCount = aircraft.filter((item) => item.status === "В эксплуатации").length;
  const telemetryCount = aggregates.filter((item) => item.source_unit_number !== null).length;
  const selectedAircraft = aircraft.find((item) => item.aircraft_id === selectedAircraftId) ?? aircraft[0] ?? null;
  const selectedAggregates = selectedAircraft
    ? sortAggregates(aggregates.filter((item) => item.aircraft_id === selectedAircraft.aircraft_id))
    : [];

  return (
    <>
      <section className="page-header">
        <p className="eyebrow">Флот</p>
        <h1>Флот и бортовые системы</h1>
      </section>

      <section className="overview-strip">
        <OverviewCard label="Всего ВС" value={aircraft.length} />
        <OverviewCard label="В эксплуатации" value={activeCount} />
        <OverviewCard label="Типов ВС" value={new Set(aircraft.map((item) => item.aircraft_type)).size} />
        <OverviewCard label="Агрегатов" value={aggregates.length} />
        <OverviewCard label="С телеметрией" value={telemetryCount} />
      </section>

      <section className="fleet-workspace">
        <div className="fleet-card-grid">
          {aircraft.map((item) => {
            const aircraftAggregates = aggregates.filter((aggregate) => aggregate.aircraft_id === item.aircraft_id);
            const telemetryAggregates = aircraftAggregates.filter((aggregate) => aggregate.source_unit_number !== null);
            const isSelected = selectedAircraft?.aircraft_id === item.aircraft_id;

            return (
              <article
                className={`entity-card fleet-aircraft-card ${isSelected ? "fleet-aircraft-card-selected" : ""}`}
                key={item.aircraft_id}
              >
                <div>
                  <span className="entity-kicker">{item.tail_number}</span>
                  <h2>{item.model}</h2>
                </div>
                <p>{item.manufacturer ?? "Производитель не указан"} · {item.aircraft_type ?? "тип не указан"}</p>
                <div className="entity-meta">
                  <span>{item.year_of_manufacture ?? "-"} г.</span>
                  <span>{item.status ?? "статус не указан"}</span>
                  <span>{aircraftAggregates.length} агрег.</span>
                  {telemetryAggregates.length ? <span>{telemetryAggregates.length} FD001</span> : null}
                </div>
                <button
                  className={isSelected ? "primary-button fleet-card-button" : "ghost-button fleet-card-button"}
                  onClick={() => setSelectedAircraftId(item.aircraft_id)}
                  type="button"
                >
                  {isSelected ? "Комплектующие открыты" : "Показать комплектующие"}
                </button>
              </article>
            );
          })}
        </div>

        <FleetComponentsPanel aircraft={selectedAircraft} aggregates={selectedAggregates} />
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

function FleetComponentsPanel({
  aircraft,
  aggregates,
}: {
  aircraft: Aircraft | null;
  aggregates: Aggregate[];
}) {
  const telemetryCount = aggregates.filter((item) => item.source_unit_number !== null).length;
  const engineCount = aggregates.filter((item) => item.aggregate_type === "Двигатель").length;
  const inServiceCount = aggregates.filter((item) => item.status === "В эксплуатации").length;

  return (
    <aside className="fleet-detail-panel">
      <div className="fleet-detail-heading">
        <div>
          <p className="eyebrow">Комплектующие</p>
          <h2>{aircraft ? aircraft.tail_number : "Борт не выбран"}</h2>
          <span>{aircraft ? `${aircraft.model} · ${aircraft.status ?? "статус не указан"}` : "Выберите воздушное судно"}</span>
        </div>
        <span className="count-chip">{aggregates.length}</span>
      </div>

      <div className="fleet-detail-summary">
        <span>
          <strong>{engineCount}</strong>
          двигателей
        </span>
        <span>
          <strong>{inServiceCount}</strong>
          в эксплуатации
        </span>
        <span>
          <strong>{telemetryCount}</strong>
          с FD001
        </span>
      </div>

      {aggregates.length ? (
        <div className="component-list">
          {aggregates.map((item) => (
            <article className="component-row" key={item.aggregate_id}>
              <div>
                <span className="component-type-badge">{item.aggregate_type}</span>
                <strong>{item.serial_number}</strong>
                <small>{item.position ?? item.model ?? "позиция не указана"}</small>
              </div>
              <div className="component-meta">
                <span>{item.status ?? "статус не указан"}</span>
                <span>{item.total_cycles ?? "-"} циклов</span>
                {item.source_unit_number !== null ? <span>FD001 unit {item.source_unit_number}</span> : null}
              </div>
            </article>
          ))}
        </div>
      ) : (
        <p className="empty-state">Для выбранного борта пока нет агрегатов в базе.</p>
      )}
    </aside>
  );
}

function sortAggregates(items: Aggregate[]) {
  return [...items].sort((left, right) => {
    const telemetryDifference = Number(right.source_unit_number !== null) - Number(left.source_unit_number !== null);
    if (telemetryDifference !== 0) {
      return telemetryDifference;
    }

    const typeDifference = left.aggregate_type.localeCompare(right.aggregate_type, "ru");
    if (typeDifference !== 0) {
      return typeDifference;
    }

    return left.serial_number.localeCompare(right.serial_number, "ru");
  });
}
