import { type FormEvent, useEffect, useState } from "react";

import { formatDate } from "../lib/format";
import type {
  Aggregate,
  AggregateCreateRequest,
  AggregateUpdateRequest,
  Aircraft,
  AircraftCreateRequest,
  AircraftUpdateRequest,
  Flight,
  FlightCreateRequest,
  FlightUpdateRequest,
} from "../types";

type AircraftFormValues = {
  tailNumber: string;
  model: string;
  manufacturer: string;
  aircraftType: string;
  yearOfManufacture: string;
  status: string;
};

type FlightFormValues = {
  aircraftId: string;
  flightNumber: string;
  departureAirport: string;
  arrivalAirport: string;
  departureTime: string;
  arrivalTime: string;
  flightHours: string;
  weatherConditions: string;
  status: string;
};

type AggregateFormValues = {
  aircraftId: string;
  serialNumber: string;
  aggregateType: string;
  position: string;
  model: string;
  manufacturer: string;
  installationDate: string;
  totalCycles: string;
  status: string;
  sourceUnitNumber: string;
};

type CreateRecordType = "aircraft" | "flight" | "aggregate";

export function FleetPage({
  aircraft,
  aggregates,
  flights,
  canOperate,
  canAdmin,
  onCreateAircraft,
  onUpdateAircraft,
  onDeleteAircraft,
  onCreateFlight,
  onUpdateFlight,
  onDeleteFlight,
  onCreateAggregate,
  onUpdateAggregate,
  onDeleteAggregate,
}: {
  aircraft: Aircraft[];
  aggregates: Aggregate[];
  flights: Flight[];
  canOperate: boolean;
  canAdmin: boolean;
  onCreateAircraft: (payload: AircraftCreateRequest) => Promise<Aircraft>;
  onUpdateAircraft: (aircraftId: number, payload: AircraftUpdateRequest) => Promise<Aircraft>;
  onDeleteAircraft: (aircraftId: number) => Promise<void>;
  onCreateFlight: (payload: FlightCreateRequest) => Promise<Flight>;
  onUpdateFlight: (flightId: number, payload: FlightUpdateRequest) => Promise<Flight>;
  onDeleteFlight: (flightId: number) => Promise<void>;
  onCreateAggregate: (payload: AggregateCreateRequest) => Promise<Aggregate>;
  onUpdateAggregate: (aggregateId: number, payload: AggregateUpdateRequest) => Promise<Aggregate>;
  onDeleteAggregate: (aggregateId: number) => Promise<void>;
}) {
  const [selectedAircraftId, setSelectedAircraftId] = useState<number | null>(aircraft[0]?.aircraft_id ?? null);
  const [createRecordType, setCreateRecordType] = useState<CreateRecordType>("aircraft");
  const [editingAircraft, setEditingAircraft] = useState<Aircraft | null>(null);
  const [isAircraftFormOpen, setIsAircraftFormOpen] = useState(false);
  const [aircraftFormError, setAircraftFormError] = useState<string | null>(null);
  const [isAircraftSubmitting, setIsAircraftSubmitting] = useState(false);
  const [editingFlight, setEditingFlight] = useState<Flight | null>(null);
  const [isFlightFormOpen, setIsFlightFormOpen] = useState(false);
  const [flightFormError, setFlightFormError] = useState<string | null>(null);
  const [isFlightSubmitting, setIsFlightSubmitting] = useState(false);
  const [editingAggregate, setEditingAggregate] = useState<Aggregate | null>(null);
  const [isAggregateFormOpen, setIsAggregateFormOpen] = useState(false);
  const [aggregateFormError, setAggregateFormError] = useState<string | null>(null);
  const [isAggregateSubmitting, setIsAggregateSubmitting] = useState(false);
  const [aircraftSearchDraft, setAircraftSearchDraft] = useState("");
  const [aircraftSearchQuery, setAircraftSearchQuery] = useState("");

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
  const visibleAircraft = filterAircraft(aircraft, aircraftSearchQuery);
  const selectedAircraft = aircraft.find((item) => item.aircraft_id === selectedAircraftId) ?? aircraft[0] ?? null;
  const selectedAggregates = selectedAircraft
    ? sortAggregates(aggregates.filter((item) => item.aircraft_id === selectedAircraft.aircraft_id))
    : [];
  const selectedFlights = selectedAircraft
    ? sortFlights(flights.filter((item) => item.aircraft_id === selectedAircraft.aircraft_id))
    : [];

  function closeRecordEditors() {
    setEditingAircraft(null);
    setIsAircraftFormOpen(false);
    setAircraftFormError(null);
    setEditingFlight(null);
    setIsFlightFormOpen(false);
    setFlightFormError(null);
    setEditingAggregate(null);
    setIsAggregateFormOpen(false);
    setAggregateFormError(null);
  }

  function openCreateRecordForm() {
    if (createRecordType === "aircraft") {
      openCreateAircraftForm();
      return;
    }
    if (createRecordType === "flight") {
      openCreateFlightForm();
      return;
    }
    openCreateAggregateForm();
  }

  function openCreateAircraftForm() {
    closeRecordEditors();
    setEditingAircraft(null);
    setAircraftFormError(null);
    setIsAircraftFormOpen(true);
  }

  function openEditAircraftForm(item: Aircraft) {
    closeRecordEditors();
    setEditingAircraft(item);
    setAircraftFormError(null);
    setIsAircraftFormOpen(true);
    setSelectedAircraftId(item.aircraft_id);
  }

  function openCreateFlightForm() {
    closeRecordEditors();
    setEditingFlight(null);
    setFlightFormError(null);
    setIsFlightFormOpen(true);
  }

  function openEditFlightForm(item: Flight) {
    closeRecordEditors();
    setEditingFlight(item);
    setFlightFormError(null);
    setIsFlightFormOpen(true);
    setSelectedAircraftId(item.aircraft_id);
  }

  function openCreateAggregateForm() {
    closeRecordEditors();
    setEditingAggregate(null);
    setAggregateFormError(null);
    setIsAggregateFormOpen(true);
  }

  function openEditAggregateForm(item: Aggregate) {
    closeRecordEditors();
    setEditingAggregate(item);
    setAggregateFormError(null);
    setIsAggregateFormOpen(true);
    setSelectedAircraftId(item.aircraft_id);
  }

  async function handleAircraftSubmit(values: AircraftFormValues) {
    try {
      setIsAircraftSubmitting(true);
      setAircraftFormError(null);
      const payload = aircraftFormValuesToPayload(values);
      const savedAircraft = editingAircraft
        ? await onUpdateAircraft(editingAircraft.aircraft_id, payload)
        : await onCreateAircraft(payload as AircraftCreateRequest);

      setSelectedAircraftId(savedAircraft.aircraft_id);
      setEditingAircraft(null);
      setIsAircraftFormOpen(false);
    } catch (error) {
      setAircraftFormError(error instanceof Error ? error.message : "Не удалось сохранить борт.");
    } finally {
      setIsAircraftSubmitting(false);
    }
  }

  async function handleFlightSubmit(values: FlightFormValues) {
    try {
      setIsFlightSubmitting(true);
      setFlightFormError(null);
      const payload = flightFormValuesToPayload(values);
      const savedFlight = editingFlight
        ? await onUpdateFlight(editingFlight.flight_id, payload)
        : await onCreateFlight(payload as FlightCreateRequest);

      setSelectedAircraftId(savedFlight.aircraft_id);
      setEditingFlight(null);
      setIsFlightFormOpen(false);
    } catch (error) {
      setFlightFormError(error instanceof Error ? error.message : "Не удалось сохранить рейс.");
    } finally {
      setIsFlightSubmitting(false);
    }
  }

  async function handleAggregateSubmit(values: AggregateFormValues) {
    try {
      setIsAggregateSubmitting(true);
      setAggregateFormError(null);
      const payload = aggregateFormValuesToPayload(values);
      const savedAggregate = editingAggregate
        ? await onUpdateAggregate(editingAggregate.aggregate_id, payload)
        : await onCreateAggregate(payload as AggregateCreateRequest);

      setSelectedAircraftId(savedAggregate.aircraft_id);
      setEditingAggregate(null);
      setIsAggregateFormOpen(false);
    } catch (error) {
      setAggregateFormError(error instanceof Error ? error.message : "Не удалось сохранить агрегат.");
    } finally {
      setIsAggregateSubmitting(false);
    }
  }

  async function handleAircraftDelete(item: Aircraft) {
    const confirmed = window.confirm(`Удалить борт ${item.tail_number}? Это действие доступно только для записей без связанных данных.`);
    if (!confirmed) {
      return;
    }

    try {
      setAircraftFormError(null);
      await onDeleteAircraft(item.aircraft_id);
      if (selectedAircraftId === item.aircraft_id) {
        setSelectedAircraftId(null);
      }
    } catch (error) {
      setAircraftFormError(error instanceof Error ? error.message : "Не удалось удалить борт.");
    }
  }

  async function handleFlightDelete(item: Flight) {
    const confirmed = window.confirm(`Удалить рейс ${item.flight_number ?? `#${item.flight_id}`}?`);
    if (!confirmed) {
      return;
    }

    try {
      setFlightFormError(null);
      await onDeleteFlight(item.flight_id);
    } catch (error) {
      setFlightFormError(error instanceof Error ? error.message : "Не удалось удалить рейс.");
    }
  }

  async function handleAggregateDelete(item: Aggregate) {
    const confirmed = window.confirm(`Удалить агрегат ${item.serial_number}?`);
    if (!confirmed) {
      return;
    }

    try {
      setAggregateFormError(null);
      await onDeleteAggregate(item.aggregate_id);
    } catch (error) {
      setAggregateFormError(error instanceof Error ? error.message : "Не удалось удалить агрегат.");
    }
  }

  function handleAircraftSearchSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const nextQuery = aircraftSearchDraft.trim();
    const nextVisibleAircraft = filterAircraft(aircraft, nextQuery);
    setAircraftSearchQuery(nextQuery);

    if (
      nextVisibleAircraft.length > 0
      && !nextVisibleAircraft.some((item) => item.aircraft_id === selectedAircraftId)
    ) {
      setSelectedAircraftId(nextVisibleAircraft[0].aircraft_id);
    }
  }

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
        <OverviewCard label="Рейсов" value={flights.length} />
        <OverviewCard label="С телеметрией" value={telemetryCount} />
      </section>

      <form className="fleet-toolbar" onSubmit={handleAircraftSearchSubmit}>
        <label className="fleet-search-field">
          <span>Поиск борта</span>
          <input
            onChange={(event) => setAircraftSearchDraft(event.target.value)}
            placeholder="RA-89001, Superjet, Boeing..."
            value={aircraftSearchDraft}
          />
        </label>
        <button className="ghost-button" type="submit">
          Поиск
        </button>
        {canAdmin ? (
          <div className="fleet-admin-actions">
            <label className="fleet-search-field fleet-record-type-field">
              <span>Тип записи</span>
              <select
                onChange={(event) => setCreateRecordType(event.target.value as CreateRecordType)}
                value={createRecordType}
              >
                <option value="aircraft">Судно</option>
                <option value="flight">Рейс</option>
                <option value="aggregate">Агрегат</option>
              </select>
            </label>
            <button className="primary-button" onClick={openCreateRecordForm} type="button">
              Добавить запись
            </button>
          </div>
        ) : null}
      </form>

      {isAircraftFormOpen ? (
        <AircraftEditor
          aircraft={editingAircraft}
          error={aircraftFormError}
          isSubmitting={isAircraftSubmitting}
          onCancel={() => {
            setEditingAircraft(null);
            setAircraftFormError(null);
            setIsAircraftFormOpen(false);
          }}
          onSubmit={handleAircraftSubmit}
        />
      ) : aircraftFormError ? (
        <div className="error-card">{aircraftFormError}</div>
      ) : null}

      {isFlightFormOpen ? (
        <FlightEditor
          aircraft={aircraft}
          defaultAircraftId={selectedAircraft?.aircraft_id ?? aircraft[0]?.aircraft_id ?? null}
          error={flightFormError}
          flight={editingFlight}
          isSubmitting={isFlightSubmitting}
          onCancel={closeRecordEditors}
          onSubmit={handleFlightSubmit}
        />
      ) : flightFormError ? (
        <div className="error-card">{flightFormError}</div>
      ) : null}

      {isAggregateFormOpen ? (
        <AggregateEditor
          aggregate={editingAggregate}
          aircraft={aircraft}
          defaultAircraftId={selectedAircraft?.aircraft_id ?? aircraft[0]?.aircraft_id ?? null}
          error={aggregateFormError}
          isSubmitting={isAggregateSubmitting}
          onCancel={closeRecordEditors}
          onSubmit={handleAggregateSubmit}
        />
      ) : aggregateFormError ? (
        <div className="error-card">{aggregateFormError}</div>
      ) : null}

      <section className="fleet-workspace">
        <div className="fleet-card-grid">
          {visibleAircraft.map((item) => {
            const aircraftAggregates = aggregates.filter((aggregate) => aggregate.aircraft_id === item.aircraft_id);
            const telemetryAggregates = aircraftAggregates.filter((aggregate) => aggregate.source_unit_number !== null);
            const aircraftFlights = flights.filter((flight) => flight.aircraft_id === item.aircraft_id);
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
                  <span>{aircraftFlights.length} рейсов</span>
                  {telemetryAggregates.length ? <span>{telemetryAggregates.length} FD001</span> : null}
                </div>
                <div className="fleet-card-actions">
                  <button
                    className={isSelected ? "primary-button fleet-card-button" : "ghost-button fleet-card-button"}
                    onClick={() => setSelectedAircraftId(item.aircraft_id)}
                    type="button"
                  >
                    {isSelected ? "Подробности открыты" : "Узнать подробности"}
                  </button>
                  {canOperate ? (
                    <button className="ghost-button fleet-card-button" onClick={() => openEditAircraftForm(item)} type="button">
                      Редактировать
                    </button>
                  ) : null}
                  {canAdmin ? (
                    <button
                      className="danger-button fleet-card-button"
                      disabled={aircraftAggregates.length > 0 || aircraftFlights.length > 0}
                      onClick={() => handleAircraftDelete(item)}
                      title="Удаление доступно только для борта без связанных записей."
                      type="button"
                    >
                      Удалить
                    </button>
                  ) : null}
                </div>
              </article>
            );
          })}
          {!visibleAircraft.length ? (
            <div className="empty-state fleet-empty-state">По запросу ничего не найдено.</div>
          ) : null}
        </div>

        <div className="fleet-detail-stack">
          <FleetFlightsPanel
            aircraft={selectedAircraft}
            canAdmin={canAdmin}
            canOperate={canOperate}
            flights={selectedFlights}
            onDeleteFlight={handleFlightDelete}
            onEditFlight={openEditFlightForm}
          />
          <FleetComponentsPanel
            aggregates={selectedAggregates}
            aircraft={selectedAircraft}
            canAdmin={canAdmin}
            canOperate={canOperate}
            onDeleteAggregate={handleAggregateDelete}
            onEditAggregate={openEditAggregateForm}
          />
        </div>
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

function AircraftEditor({
  aircraft,
  error,
  isSubmitting,
  onCancel,
  onSubmit,
}: {
  aircraft: Aircraft | null;
  error: string | null;
  isSubmitting: boolean;
  onCancel: () => void;
  onSubmit: (values: AircraftFormValues) => Promise<void>;
}) {
  const [values, setValues] = useState<AircraftFormValues>(() => aircraftToFormValues(aircraft));

  useEffect(() => {
    setValues(aircraftToFormValues(aircraft));
  }, [aircraft]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onSubmit(values);
  }

  return (
    <form className="aircraft-editor-panel" onSubmit={handleSubmit}>
      <div className="fleet-detail-heading">
        <div>
          <p className="eyebrow">Управление флотом</p>
          <h2>{aircraft ? `Редактирование ${aircraft.tail_number}` : "Новый борт"}</h2>
          <span>
            Создание и изменение карточек воздушных судов доступно администратору.
          </span>
        </div>
      </div>

      {error ? <div className="error-card aircraft-editor-error">{error}</div> : null}

      <div className="aircraft-editor-grid">
        <label className="form-field">
          <span>Бортовой номер</span>
          <input
            onChange={(event) => setValues({ ...values, tailNumber: event.target.value })}
            required
            value={values.tailNumber}
          />
        </label>
        <label className="form-field">
          <span>Модель</span>
          <input
            onChange={(event) => setValues({ ...values, model: event.target.value })}
            required
            value={values.model}
          />
        </label>
        <label className="form-field">
          <span>Производитель</span>
          <input
            onChange={(event) => setValues({ ...values, manufacturer: event.target.value })}
            value={values.manufacturer}
          />
        </label>
        <label className="form-field">
          <span>Тип ВС</span>
          <input
            onChange={(event) => setValues({ ...values, aircraftType: event.target.value })}
            value={values.aircraftType}
          />
        </label>
        <label className="form-field">
          <span>Год выпуска</span>
          <input
            max="2100"
            min="1900"
            onChange={(event) => setValues({ ...values, yearOfManufacture: event.target.value })}
            type="number"
            value={values.yearOfManufacture}
          />
        </label>
        <label className="form-field">
          <span>Статус</span>
          <select
            onChange={(event) => setValues({ ...values, status: event.target.value })}
            value={values.status}
          >
            <option value="">Не указан</option>
            <option value="В эксплуатации">В эксплуатации</option>
            <option value="На техническом обслуживании">На техническом обслуживании</option>
            <option value="На диагностике">На диагностике</option>
            <option value="На ремонте">На ремонте</option>
            <option value="Выведен из эксплуатации">Выведен из эксплуатации</option>
          </select>
        </label>
      </div>

      <div className="aircraft-editor-actions">
        <button className="primary-button" disabled={isSubmitting} type="submit">
          {isSubmitting ? "Сохраняем..." : aircraft ? "Сохранить изменения" : "Добавить борт"}
        </button>
        <button className="ghost-button" disabled={isSubmitting} onClick={onCancel} type="button">
          Отмена
        </button>
      </div>
    </form>
  );
}

function FlightEditor({
  aircraft,
  defaultAircraftId,
  error,
  flight,
  isSubmitting,
  onCancel,
  onSubmit,
}: {
  aircraft: Aircraft[];
  defaultAircraftId: number | null;
  error: string | null;
  flight: Flight | null;
  isSubmitting: boolean;
  onCancel: () => void;
  onSubmit: (values: FlightFormValues) => Promise<void>;
}) {
  const [values, setValues] = useState<FlightFormValues>(() => flightToFormValues(flight, defaultAircraftId));

  useEffect(() => {
    setValues(flightToFormValues(flight, defaultAircraftId));
  }, [flight, defaultAircraftId]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onSubmit(values);
  }

  return (
    <form className="aircraft-editor-panel" onSubmit={handleSubmit}>
      <div className="fleet-detail-heading">
        <div>
          <p className="eyebrow">Рейсы</p>
          <h2>{flight ? `Редактирование ${flight.flight_number ?? `рейса #${flight.flight_id}`}` : "Новый рейс"}</h2>
          <span>Администратор добавляет новые рейсы, инженер может корректировать существующие записи.</span>
        </div>
      </div>

      {error ? <div className="error-card aircraft-editor-error">{error}</div> : null}

      <div className="aircraft-editor-grid">
        <label className="form-field">
          <span>Воздушное судно</span>
          <select
            onChange={(event) => setValues({ ...values, aircraftId: event.target.value })}
            required
            value={values.aircraftId}
          >
            <option value="">Выберите борт</option>
            {aircraft.map((item) => (
              <option key={item.aircraft_id} value={item.aircraft_id}>
                {item.tail_number} · {item.model}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Номер рейса</span>
          <input
            onChange={(event) => setValues({ ...values, flightNumber: event.target.value })}
            value={values.flightNumber}
          />
        </label>
        <label className="form-field">
          <span>Аэропорт вылета</span>
          <input
            onChange={(event) => setValues({ ...values, departureAirport: event.target.value })}
            value={values.departureAirport}
          />
        </label>
        <label className="form-field">
          <span>Аэропорт прибытия</span>
          <input
            onChange={(event) => setValues({ ...values, arrivalAirport: event.target.value })}
            value={values.arrivalAirport}
          />
        </label>
        <label className="form-field">
          <span>Время вылета</span>
          <input
            onChange={(event) => setValues({ ...values, departureTime: event.target.value })}
            type="datetime-local"
            value={values.departureTime}
          />
        </label>
        <label className="form-field">
          <span>Время прибытия</span>
          <input
            onChange={(event) => setValues({ ...values, arrivalTime: event.target.value })}
            type="datetime-local"
            value={values.arrivalTime}
          />
        </label>
        <label className="form-field">
          <span>Длительность, ч</span>
          <input
            min="0"
            onChange={(event) => setValues({ ...values, flightHours: event.target.value })}
            step="0.1"
            type="number"
            value={values.flightHours}
          />
        </label>
        <label className="form-field">
          <span>Погодные условия</span>
          <input
            onChange={(event) => setValues({ ...values, weatherConditions: event.target.value })}
            value={values.weatherConditions}
          />
        </label>
        <label className="form-field">
          <span>Статус</span>
          <select
            onChange={(event) => setValues({ ...values, status: event.target.value })}
            value={values.status}
          >
            <option value="">Не указан</option>
            <option value="Выполнен">Выполнен</option>
            <option value="Запланирован">Запланирован</option>
            <option value="Отменён">Отменён</option>
            <option value="Задержан">Задержан</option>
          </select>
        </label>
      </div>

      <div className="aircraft-editor-actions">
        <button className="primary-button" disabled={isSubmitting} type="submit">
          {isSubmitting ? "Сохраняем..." : flight ? "Сохранить изменения" : "Добавить рейс"}
        </button>
        <button className="ghost-button" disabled={isSubmitting} onClick={onCancel} type="button">
          Отмена
        </button>
      </div>
    </form>
  );
}

function AggregateEditor({
  aggregate,
  aircraft,
  defaultAircraftId,
  error,
  isSubmitting,
  onCancel,
  onSubmit,
}: {
  aggregate: Aggregate | null;
  aircraft: Aircraft[];
  defaultAircraftId: number | null;
  error: string | null;
  isSubmitting: boolean;
  onCancel: () => void;
  onSubmit: (values: AggregateFormValues) => Promise<void>;
}) {
  const [values, setValues] = useState<AggregateFormValues>(() =>
    aggregateToFormValues(aggregate, defaultAircraftId),
  );

  useEffect(() => {
    setValues(aggregateToFormValues(aggregate, defaultAircraftId));
  }, [aggregate, defaultAircraftId]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onSubmit(values);
  }

  return (
    <form className="aircraft-editor-panel" onSubmit={handleSubmit}>
      <div className="fleet-detail-heading">
        <div>
          <p className="eyebrow">Агрегаты</p>
          <h2>{aggregate ? `Редактирование ${aggregate.serial_number}` : "Новый агрегат"}</h2>
          <span>Администратор добавляет новые агрегаты, инженер может корректировать существующие записи.</span>
        </div>
      </div>

      {error ? <div className="error-card aircraft-editor-error">{error}</div> : null}

      <div className="aircraft-editor-grid">
        <label className="form-field">
          <span>Воздушное судно</span>
          <select
            onChange={(event) => setValues({ ...values, aircraftId: event.target.value })}
            required
            value={values.aircraftId}
          >
            <option value="">Выберите борт</option>
            {aircraft.map((item) => (
              <option key={item.aircraft_id} value={item.aircraft_id}>
                {item.tail_number} · {item.model}
              </option>
            ))}
          </select>
        </label>
        <label className="form-field">
          <span>Серийный номер</span>
          <input
            onChange={(event) => setValues({ ...values, serialNumber: event.target.value })}
            required
            value={values.serialNumber}
          />
        </label>
        <label className="form-field">
          <span>Тип агрегата</span>
          <input
            onChange={(event) => setValues({ ...values, aggregateType: event.target.value })}
            required
            value={values.aggregateType}
          />
        </label>
        <label className="form-field">
          <span>Позиция</span>
          <input
            onChange={(event) => setValues({ ...values, position: event.target.value })}
            value={values.position}
          />
        </label>
        <label className="form-field">
          <span>Модель</span>
          <input
            onChange={(event) => setValues({ ...values, model: event.target.value })}
            value={values.model}
          />
        </label>
        <label className="form-field">
          <span>Производитель</span>
          <input
            onChange={(event) => setValues({ ...values, manufacturer: event.target.value })}
            value={values.manufacturer}
          />
        </label>
        <label className="form-field">
          <span>Дата установки</span>
          <input
            onChange={(event) => setValues({ ...values, installationDate: event.target.value })}
            type="date"
            value={values.installationDate}
          />
        </label>
        <label className="form-field">
          <span>Циклы</span>
          <input
            min="0"
            onChange={(event) => setValues({ ...values, totalCycles: event.target.value })}
            type="number"
            value={values.totalCycles}
          />
        </label>
        <label className="form-field">
          <span>FD001 unit</span>
          <input
            min="1"
            onChange={(event) => setValues({ ...values, sourceUnitNumber: event.target.value })}
            type="number"
            value={values.sourceUnitNumber}
          />
        </label>
        <label className="form-field">
          <span>Статус</span>
          <select
            onChange={(event) => setValues({ ...values, status: event.target.value })}
            value={values.status}
          >
            <option value="">Не указан</option>
            <option value="В эксплуатации">В эксплуатации</option>
            <option value="Требует проверки">Требует проверки</option>
            <option value="На техническом обслуживании">На техническом обслуживании</option>
            <option value="Выведен из эксплуатации">Выведен из эксплуатации</option>
          </select>
        </label>
      </div>

      <div className="aircraft-editor-actions">
        <button className="primary-button" disabled={isSubmitting} type="submit">
          {isSubmitting ? "Сохраняем..." : aggregate ? "Сохранить изменения" : "Добавить агрегат"}
        </button>
        <button className="ghost-button" disabled={isSubmitting} onClick={onCancel} type="button">
          Отмена
        </button>
      </div>
    </form>
  );
}

function aircraftToFormValues(aircraft: Aircraft | null): AircraftFormValues {
  return {
    tailNumber: aircraft?.tail_number ?? "",
    model: aircraft?.model ?? "",
    manufacturer: aircraft?.manufacturer ?? "",
    aircraftType: aircraft?.aircraft_type ?? "",
    yearOfManufacture: aircraft?.year_of_manufacture ? String(aircraft.year_of_manufacture) : "",
    status: aircraft?.status ?? "",
  };
}

function aircraftFormValuesToPayload(values: AircraftFormValues): AircraftCreateRequest {
  const year = values.yearOfManufacture.trim() ? Number(values.yearOfManufacture) : undefined;
  return {
    tail_number: values.tailNumber.trim(),
    model: values.model.trim(),
    manufacturer: cleanFormOptional(values.manufacturer),
    aircraft_type: cleanFormOptional(values.aircraftType),
    year_of_manufacture: Number.isFinite(year) ? year : undefined,
    status: cleanFormOptional(values.status),
  };
}

function flightToFormValues(flight: Flight | null, defaultAircraftId: number | null): FlightFormValues {
  return {
    aircraftId: String(flight?.aircraft_id ?? defaultAircraftId ?? ""),
    flightNumber: flight?.flight_number ?? "",
    departureAirport: flight?.departure_airport ?? "",
    arrivalAirport: flight?.arrival_airport ?? "",
    departureTime: toDateTimeLocalValue(flight?.departure_time ?? null),
    arrivalTime: toDateTimeLocalValue(flight?.arrival_time ?? null),
    flightHours: flight?.flight_hours !== null && flight?.flight_hours !== undefined ? String(flight.flight_hours) : "",
    weatherConditions: flight?.weather_conditions ?? "",
    status: flight?.status ?? "",
  };
}

function flightFormValuesToPayload(values: FlightFormValues): FlightCreateRequest {
  const aircraftId = Number(values.aircraftId);
  const flightHours = values.flightHours.trim() ? Number(values.flightHours) : undefined;
  return {
    aircraft_id: aircraftId,
    flight_number: cleanFormOptional(values.flightNumber),
    departure_airport: cleanFormOptional(values.departureAirport),
    arrival_airport: cleanFormOptional(values.arrivalAirport),
    departure_time: cleanFormOptional(values.departureTime),
    arrival_time: cleanFormOptional(values.arrivalTime),
    flight_hours: Number.isFinite(flightHours) ? flightHours : undefined,
    weather_conditions: cleanFormOptional(values.weatherConditions),
    status: cleanFormOptional(values.status),
  };
}

function aggregateToFormValues(aggregate: Aggregate | null, defaultAircraftId: number | null): AggregateFormValues {
  return {
    aircraftId: String(aggregate?.aircraft_id ?? defaultAircraftId ?? ""),
    serialNumber: aggregate?.serial_number ?? "",
    aggregateType: aggregate?.aggregate_type ?? "",
    position: aggregate?.position ?? "",
    model: aggregate?.model ?? "",
    manufacturer: aggregate?.manufacturer ?? "",
    installationDate: aggregate?.installation_date ?? "",
    totalCycles: aggregate?.total_cycles !== null && aggregate?.total_cycles !== undefined
      ? String(aggregate.total_cycles)
      : "",
    status: aggregate?.status ?? "",
    sourceUnitNumber: aggregate?.source_unit_number !== null && aggregate?.source_unit_number !== undefined
      ? String(aggregate.source_unit_number)
      : "",
  };
}

function aggregateFormValuesToPayload(values: AggregateFormValues): AggregateCreateRequest {
  const aircraftId = Number(values.aircraftId);
  const totalCycles = values.totalCycles.trim() ? Number(values.totalCycles) : undefined;
  const sourceUnitNumber = values.sourceUnitNumber.trim() ? Number(values.sourceUnitNumber) : undefined;

  return {
    aircraft_id: aircraftId,
    serial_number: values.serialNumber.trim(),
    aggregate_type: values.aggregateType.trim(),
    position: cleanFormOptional(values.position),
    model: cleanFormOptional(values.model),
    manufacturer: cleanFormOptional(values.manufacturer),
    installation_date: cleanFormOptional(values.installationDate),
    total_cycles: Number.isFinite(totalCycles) ? totalCycles : undefined,
    status: cleanFormOptional(values.status),
    source_unit_number: Number.isFinite(sourceUnitNumber) ? sourceUnitNumber : undefined,
  };
}

function cleanFormOptional(value: string) {
  const cleaned = value.trim();
  return cleaned ? cleaned : undefined;
}

function toDateTimeLocalValue(value: string | null) {
  if (!value) {
    return "";
  }
  return value.slice(0, 16);
}

function filterAircraft(items: Aircraft[], query: string) {
  const normalizedQuery = query.trim().toLocaleLowerCase("ru");
  if (!normalizedQuery) {
    return items;
  }

  return items.filter((item) => {
    const searchableText = [
      item.tail_number,
      item.model,
      item.manufacturer,
      item.aircraft_type,
      item.status,
      item.year_of_manufacture?.toString(),
    ]
      .filter(Boolean)
      .join(" ")
      .toLocaleLowerCase("ru");

    return searchableText.includes(normalizedQuery);
  });
}

function FleetComponentsPanel({
  aircraft,
  aggregates,
  canAdmin,
  canOperate,
  onDeleteAggregate,
  onEditAggregate,
}: {
  aircraft: Aircraft | null;
  aggregates: Aggregate[];
  canAdmin: boolean;
  canOperate: boolean;
  onDeleteAggregate: (aggregate: Aggregate) => void;
  onEditAggregate: (aggregate: Aggregate) => void;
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
              {(canOperate || canAdmin) ? (
                <div className="row-action-group">
                  {canOperate ? (
                    <button className="ghost-button compact-button" onClick={() => onEditAggregate(item)} type="button">
                      Редактировать
                    </button>
                  ) : null}
                  {canAdmin ? (
                    <button className="danger-button compact-button" onClick={() => onDeleteAggregate(item)} type="button">
                      Удалить
                    </button>
                  ) : null}
                </div>
              ) : null}
            </article>
          ))}
        </div>
      ) : (
        <p className="empty-state">Для выбранного борта пока нет агрегатов в базе.</p>
      )}
    </aside>
  );
}

function FleetFlightsPanel({
  aircraft,
  canAdmin,
  canOperate,
  flights,
  onDeleteFlight,
  onEditFlight,
}: {
  aircraft: Aircraft | null;
  canAdmin: boolean;
  canOperate: boolean;
  flights: Flight[];
  onDeleteFlight: (flight: Flight) => void;
  onEditFlight: (flight: Flight) => void;
}) {
  const recentFlights = flights.slice(0, 8);
  const completedCount = flights.filter((item) => item.status === "Выполнен").length;
  const weatherCount = flights.filter((item) => item.weather_conditions).length;
  const totalHours = flights.reduce((sum, item) => sum + (toNumber(item.flight_hours) ?? 0), 0);

  return (
    <aside className="fleet-detail-panel fleet-flights-panel">
      <div className="fleet-detail-heading">
        <div>
          <p className="eyebrow">Рейсы</p>
          <h2>{aircraft ? `Полёты ${aircraft.tail_number}` : "Борт не выбран"}</h2>
          <span>{aircraft ? "Маршруты, длительность, погода и эксплуатационный статус." : "Выберите воздушное судно"}</span>
        </div>
        <span className="count-chip">{flights.length}</span>
      </div>

      <div className="fleet-detail-summary">
        <span>
          <strong>{completedCount}</strong>
          выполнено
        </span>
        <span>
          <strong>{formatHours(totalHours)}</strong>
          часов
        </span>
        <span>
          <strong>{weatherCount}</strong>
          с погодой
        </span>
      </div>

      {recentFlights.length ? (
        <div className="flight-list">
          {recentFlights.map((flight) => (
            <article className="flight-row" key={flight.flight_id}>
              <div className="flight-row-main">
                <span className="component-type-badge">{flight.flight_number ?? `рейс #${flight.flight_id}`}</span>
                <strong>{formatRoute(flight)}</strong>
                <small>{formatFlightDate(flight.departure_time)} · {flight.status ?? "статус не указан"}</small>
              </div>
              <div className="component-meta">
                <span>{formatFlightHours(flight.flight_hours)}</span>
                <span>{flight.weather_conditions ?? "погода не указана"}</span>
              </div>
              {(canOperate || canAdmin) ? (
                <div className="row-action-group">
                  {canOperate ? (
                    <button className="ghost-button compact-button" onClick={() => onEditFlight(flight)} type="button">
                      Редактировать
                    </button>
                  ) : null}
                  {canAdmin ? (
                    <button className="danger-button compact-button" onClick={() => onDeleteFlight(flight)} type="button">
                      Удалить
                    </button>
                  ) : null}
                </div>
              ) : null}
            </article>
          ))}
        </div>
      ) : (
        <p className="empty-state">Для выбранного борта пока нет рейсов в базе.</p>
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

function sortFlights(items: Flight[]) {
  return [...items].sort((left, right) => {
    const leftTime = left.departure_time ? new Date(left.departure_time).getTime() : 0;
    const rightTime = right.departure_time ? new Date(right.departure_time).getTime() : 0;
    if (rightTime !== leftTime) {
      return rightTime - leftTime;
    }
    return right.flight_id - left.flight_id;
  });
}

function formatRoute(flight: Flight) {
  const departure = flight.departure_airport ?? "???";
  const arrival = flight.arrival_airport ?? "???";
  return `${departure} → ${arrival}`;
}

function formatFlightDate(value: string | null) {
  return value ? formatDate(value) : "дата не указана";
}

function formatFlightHours(value: number | string | null) {
  const hours = toNumber(value);
  return hours === null ? "часы не указаны" : `${hours.toFixed(1)} ч`;
}

function formatHours(value: number) {
  return value >= 100 ? Math.round(value).toString() : value.toFixed(1);
}

function toNumber(value: number | string | null) {
  if (value === null) {
    return null;
  }
  const numberValue = Number(value);
  return Number.isFinite(numberValue) ? numberValue : null;
}
