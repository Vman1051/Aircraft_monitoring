import { formatDate, formatValue, labelForField } from "../lib/format";
import { alertRiskTone } from "../lib/alertRisk";
import type {
  AiExplanation,
  AvailableAction,
  OperationAlert,
  OperationAlertDetail,
  OperationAlertExplanationResponse,
  TimelineEvent,
} from "../types";
import { Pill } from "./Pill";

export function DetailPanel({
  detail,
  selectedAlert,
  isLoading,
  aiExplanation,
  savedAiExplanations,
  selectedSavedAiExplanation,
  onActionSelect,
  onAiExplain,
  onSavedAiSelect,
  onTaskCreate,
  canOperate,
}: {
  detail: OperationAlertDetail | null;
  selectedAlert: OperationAlert | null;
  isLoading: boolean;
  aiExplanation: OperationAlertExplanationResponse | null;
  savedAiExplanations: AiExplanation[];
  selectedSavedAiExplanation: AiExplanation | null;
  onActionSelect: (action: AvailableAction) => void;
  onAiExplain: () => void;
  onSavedAiSelect: (explanation: AiExplanation) => void;
  onTaskCreate: () => void;
  canOperate: boolean;
}) {
  if (!selectedAlert) {
    return (
      <section className="detail-panel empty-detail">
        <p className="eyebrow">Контекст</p>
        <h2>Выберите сигнал</h2>
        <p>Здесь появятся агрегат, рейс, RUL, связанные события и рекомендации.</p>
      </section>
    );
  }

  if (isLoading || !detail) {
    return <section className="detail-panel skeleton-block" />;
  }

  return (
    <section className="detail-panel">
      <div className="panel-heading">
        <div>
          <p className="eyebrow">Контекст события</p>
          <h2>{detail.alert.title}</h2>
        </div>
        <div className="detail-heading-meta">
          <Pill severity={alertRiskTone(detail.alert)} />
          <span className="risk-chip risk-chip-large">Риск {detail.alert.risk_score}/100</span>
        </div>
      </div>

      <div className="detail-matrix">
        <InfoTile title="Воздушное судно" data={detail.aircraft} keys={["tail_number", "model", "status"]} />
        <InfoTile
          title="Агрегат"
          data={detail.aggregate}
          keys={["serial_number", "aggregate_type", "status"]}
        />
        <ContextTile detail={detail} />
      </div>

      <RiskFactors factors={detail.alert.risk_factors} />

      <div className="detail-workspace">
        <div className="detail-workspace-main">
          <Timeline events={detail.timeline} />

          <section className="recommendations">
        <h3>Рекомендации системы</h3>
            <div className="recommendation-list">
              {detail.recommended_actions.map((action) => (
                <span key={action}>{action}</span>
              ))}
            </div>
          </section>

          <RelatedTasks tasks={detail.related_tasks ?? []} />

          <ActionDock actions={detail.available_actions} canOperate={canOperate} onActionSelect={onActionSelect} />
        </div>

        <aside className="detail-workspace-side">
          <AiInsight
            aiExplanationId={
              aiExplanation?.ai_explanation_id
              ?? selectedSavedAiExplanation?.ai_explanation_id
              ?? null
            }
            answer={aiExplanation?.answer ?? selectedSavedAiExplanation?.answer ?? null}
            isSavedAnswer={!aiExplanation?.answer && Boolean(selectedSavedAiExplanation)}
            onAiExplain={onAiExplain}
            onSavedAiSelect={onSavedAiSelect}
            onTaskCreate={onTaskCreate}
            canOperate={canOperate}
            savedAiExplanations={savedAiExplanations}
            selectedSavedAiExplanation={selectedSavedAiExplanation}
          />
        </aside>
      </div>
    </section>
  );
}

function RiskFactors({ factors }: { factors: string[] }) {
  if (!factors.length) {
    return null;
  }

  return (
    <section className="risk-factors">
      <h3>Факторы риска</h3>
      <div>
        {factors.map((factor) => (
          <span key={factor}>{factor}</span>
        ))}
      </div>
    </section>
  );
}

function InfoTile({
  title,
  data,
  keys,
}: {
  title: string;
  data: Record<string, unknown> | null;
  keys: string[];
}) {
  return (
    <article className="info-tile">
      <h3>{title}</h3>
      {data ? (
        keys.map((key) => (
          <p key={key}>
            <span>{labelForField(key)}</span>
            <strong>{formatValue(data[key])}</strong>
          </p>
        ))
      ) : (
        <p className="muted">Нет данных</p>
      )}
    </article>
  );
}

function ContextTile({ detail }: { detail: OperationAlertDetail }) {
  const shouldShowRul = supportsRul(detail);

  if (shouldShowRul) {
    return <RulTile data={detail.latest_analysis_result} aggregate={detail.aggregate} />;
  }

  if (detail.failure) {
    return (
      <InfoTile
        title="Отказ"
        data={detail.failure}
        keys={["failure_type", "severity", "flight_phase", "status"]}
      />
    );
  }

  if (detail.maintenance) {
    return (
      <InfoTile
        title="Техническое обслуживание"
        data={detail.maintenance}
        keys={["maintenance_type", "maintenance_reason", "planned_date", "status"]}
      />
    );
  }

  if (detail.flight) {
    return (
      <InfoTile
        title="Рейс"
        data={detail.flight}
        keys={["flight_number", "departure_airport", "arrival_airport", "status"]}
      />
    );
  }

  return (
    <InfoTile
      title="Событие"
      data={detail.source}
      keys={["status", "severity", "created_at"]}
    />
  );
}

function supportsRul(detail: OperationAlertDetail) {
  if (detail.latest_analysis_result) {
    return true;
  }

  if (detail.alert.source_table === "analysis_results") {
    return true;
  }

  return detail.aggregate?.source_unit_number !== null && detail.aggregate?.source_unit_number !== undefined;
}

function RulTile({
  data,
  aggregate,
}: {
  data: Record<string, unknown> | null;
  aggregate: Record<string, unknown> | null;
}) {
  const hasTelemetry = aggregate?.source_unit_number !== null && aggregate?.source_unit_number !== undefined;

  return (
    <article className="info-tile">
      <h3>Последний RUL</h3>
      {data ? (
        <>
          <p>
            <span>Остаточный ресурс</span>
            <strong>{formatValue(data.predicted_rul)} циклов</strong>
          </p>
          <p>
            <span>Статус RUL</span>
            <strong>{formatValue(data.rul_status)}</strong>
          </p>
          <p>
            <span>Аномалия</span>
            <strong>{formatValue(data.anomaly_score)}</strong>
          </p>
          <small className="info-note">
            RUL появляется после сохранённого прогноза по телеметрии агрегата.
          </small>
        </>
      ) : (
        <>
          <p className="muted">Нет сохранённого RUL-прогноза.</p>
          <small className="info-note">
            {hasTelemetry
              ? "У агрегата есть телеметрия, но прогноз ещё не запускался или не был сохранён."
              : "Для этого агрегата нет FD001-телеметрии, поэтому RUL-прогноз пока недоступен."}
          </small>
        </>
      )}
    </article>
  );
}

function RelatedTasks({ tasks }: { tasks: Record<string, unknown>[] }) {
  if (!tasks.length) {
    return null;
  }

  return (
    <section className="related-tasks-panel">
      <div className="panel-heading compact">
        <div>
          <p className="eyebrow">Workflow context</p>
          <h3>Связанные задачи</h3>
        </div>
        <span className="count-chip">{tasks.length}</span>
      </div>
      <div className="related-task-list">
        {tasks.slice(0, 3).map((task) => (
          <article className="related-task-card" key={String(task.task_id)}>
            <div>
              <strong>{String(task.title ?? `Задача #${task.task_id}`)}</strong>
              <p>{String(task.completion_result || task.description || "Результат пока не указан")}</p>
            </div>
            <div className="related-task-meta">
              <span>{String(task.status ?? "-")}</span>
              <span>{sourceResolutionLabel(task.source_resolution)}</span>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

function sourceResolutionLabel(value: unknown) {
  if (value === "close_failure") {
    return "отказ закрыт";
  }
  if (value === "task_only") {
    return "событие активно";
  }
  return "без решения";
}

function Timeline({ events }: { events: TimelineEvent[] }) {
  return (
    <section className="timeline">
      <h3>Лента событий</h3>
      <div className="timeline-list">
        {events.slice(0, 6).map((event) => (
          <article className="timeline-item" key={`${event.source_table}-${event.source_id}`}>
            <span className={`timeline-dot rail-${timelineTone(event)}`} />
            <div>
              <strong>{event.title}</strong>
              <p>{event.description}</p>
              <small>{formatDate(event.event_date)}</small>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

function timelineTone(event: TimelineEvent) {
  const rulStatus = String(event.details?.rul_status ?? "");

  if (rulStatus === "Критический") {
    return "critical";
  }
  if (rulStatus === "Требует внимания") {
    return "warning";
  }
  if (rulStatus === "Норма") {
    return "normal";
  }
  return event.severity;
}

function ActionDock({
  actions,
  canOperate,
  onActionSelect,
}: {
  actions: AvailableAction[];
  canOperate: boolean;
  onActionSelect: (action: AvailableAction) => void;
}) {
  return (
    <section className="action-dock">
      <h3>Доступные действия</h3>
      {actions.length ? (
        <div className="action-list">
          {actions.map((action) => (
            <button
              className="action-button"
              disabled={!canOperate}
              key={`${action.action_type}-${action.target_status}`}
              onClick={() => onActionSelect(action)}
              type="button"
            >
              {action.label}
              <small>{action.description}</small>
            </button>
          ))}
        </div>
      ) : (
        <p className="muted">Для этого события нет доступных workflow-действий.</p>
      )}
      {!canOperate && actions.length ? (
        <p className="panel-footnote">Режим наблюдателя: workflow-действия доступны инженеру или администратору.</p>
      ) : null}
    </section>
  );
}

function SavedAiHistory({
  explanations,
  selectedId,
  onSelect,
}: {
  explanations: AiExplanation[];
  selectedId: number | null;
  onSelect: (explanation: AiExplanation) => void;
}) {
  if (!explanations.length) {
    return (
      <div className="ai-history-empty">
        <strong>Сохраненных разборов пока нет</strong>
        <span>После первого AI-запроса результат появится здесь и его можно будет использовать повторно.</span>
      </div>
    );
  }

  return (
    <div className="ai-history-list">
      <div className="ai-history-heading">
        <strong>Сохраненные AI-разборы</strong>
        <span>{explanations.length}</span>
      </div>
      {explanations.map((explanation) => (
        <button
          className={`ai-history-item ${
            selectedId === explanation.ai_explanation_id ? "ai-history-item-active" : ""
          }`}
          key={explanation.ai_explanation_id}
          onClick={() => onSelect(explanation)}
          type="button"
        >
          <span>#{explanation.ai_explanation_id}</span>
          <strong>{formatDate(explanation.created_at)}</strong>
          <small>{explanation.question || "Стандартный инженерный разбор"}</small>
        </button>
      ))}
    </div>
  );
}

function AiInsight({
  aiExplanationId,
  answer,
  isSavedAnswer,
  onAiExplain,
  onSavedAiSelect,
  onTaskCreate,
  canOperate,
  savedAiExplanations,
  selectedSavedAiExplanation,
}: {
  aiExplanationId: number | null;
  answer: string | null;
  isSavedAnswer: boolean;
  onAiExplain: () => void;
  onSavedAiSelect: (explanation: AiExplanation) => void;
  onTaskCreate: () => void;
  canOperate: boolean;
  savedAiExplanations: AiExplanation[];
  selectedSavedAiExplanation: AiExplanation | null;
}) {
  return (
    <section className="ai-insight-panel">
      <SavedAiHistory
        explanations={savedAiExplanations}
        onSelect={onSavedAiSelect}
        selectedId={selectedSavedAiExplanation?.ai_explanation_id ?? null}
      />
      <div>
        <p className="eyebrow">GigaChat</p>
        <h3>AI-разбор события</h3>
        <p>
          Короткая интерпретация для инженера: факты, осторожные выводы и следующие шаги.
        </p>
      </div>

      {answer ? (
        <div className="ai-answer-stack">
          {isSavedAnswer ? (
            <small className="ai-save-note">Показан сохраненный разбор. Новый запрос к GigaChat не выполнялся.</small>
          ) : null}
          <div className="ai-answer">{answer}</div>
          <div className="ai-followup-actions">
            <button className="primary-button" disabled={!canOperate} onClick={onTaskCreate} type="button">
              Создать задачу
            </button>
            <button className="ghost-button" disabled={!canOperate} onClick={onAiExplain} type="button">
              Новый AI-разбор
            </button>
          </div>
          {aiExplanationId ? (
            <small className="ai-save-note">AI-разбор сохранен: #{aiExplanationId}</small>
          ) : (
            <small className="ai-save-note">Ответ показан на экране, но не получил ID сохранения.</small>
          )}
        </div>
      ) : (
        <button className="ai-explain-button" disabled={!canOperate} onClick={onAiExplain} type="button">
          Сформировать AI-разбор
          <small>
            {canOperate
              ? "Запрос к GigaChat только после подтверждения"
              : "Доступно инженеру или администратору"}
          </small>
        </button>
      )}
    </section>
  );
}
