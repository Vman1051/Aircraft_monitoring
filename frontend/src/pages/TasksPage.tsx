import { useState } from "react";

import { formatDate } from "../lib/format";
import type { AuditLog, Task } from "../types";

const TASK_STATUS_OPEN = "Открыта";
const TASK_STATUS_IN_PROGRESS = "В работе";
const TASK_STATUS_DONE = "Выполнена";
const TASK_STATUS_CANCELLED = "Отменена";

const statusFilters = [
  { value: "all", label: "Все" },
  { value: TASK_STATUS_OPEN, label: "Открытые" },
  { value: TASK_STATUS_IN_PROGRESS, label: "В работе" },
  { value: TASK_STATUS_DONE, label: "Выполненные" },
  { value: TASK_STATUS_CANCELLED, label: "Отмененные" },
];

const priorityFilters = [
  { value: "all", label: "Все приоритеты" },
  { value: "Критический", label: "Критические" },
  { value: "Высокий", label: "Высокие" },
  { value: "Средний", label: "Средние" },
  { value: "Низкий", label: "Низкие" },
];

type TaskDescriptionSection = {
  title: string;
  items: string[];
};

type TasksPageProps = {
  tasks: Task[];
  auditLogs: AuditLog[];
  error: string | null;
  updatingTaskId: number | null;
  canOperate: boolean;
  onStatusChange: (task: Task, status: string) => void;
};

export function TasksPage({
  tasks,
  auditLogs,
  error,
  updatingTaskId,
  canOperate,
  onStatusChange,
}: TasksPageProps) {
  const [statusFilter, setStatusFilter] = useState("all");
  const [priorityFilter, setPriorityFilter] = useState("all");

  const filteredTasks = tasks.filter((task) => {
    const statusMatches = statusFilter === "all" || task.status === statusFilter;
    const priorityMatches = priorityFilter === "all" || task.priority === priorityFilter;
    return statusMatches && priorityMatches;
  });

  const openCount = countByStatus(tasks, TASK_STATUS_OPEN);
  const inProgressCount = countByStatus(tasks, TASK_STATUS_IN_PROGRESS);
  const doneCount = countByStatus(tasks, TASK_STATUS_DONE);
  const overdueCount = tasks.filter(isOverdue).length;
  const visibleAuditLogs = auditLogs.slice(0, 8);

  return (
    <>
      <section className="page-header">
        <p className="eyebrow">Задачи</p>
        <h1>Работы и наряды</h1>
      </section>

      <section className="overview-strip">
        <OverviewCard label="Всего задач" value={tasks.length} />
        <OverviewCard label="Открыто" value={openCount} />
        <OverviewCard label="В работе" value={inProgressCount} />
        <OverviewCard label="Просрочено" value={overdueCount} tone="danger" />
      </section>

      <section className="tasks-workspace">
        <div className="list-panel task-board">
          <div className="panel-heading compact">
            <div>
              <p className="eyebrow">Workflow</p>
              <h2>Очередь задач</h2>
            </div>
            <span className="count-chip">
              {filteredTasks.length} из {tasks.length}
            </span>
          </div>

          <div className="task-toolbar">
            <FilterGroup
              activeValue={statusFilter}
              filters={statusFilters}
              onChange={setStatusFilter}
            />
            <FilterGroup
              activeValue={priorityFilter}
              filters={priorityFilters}
              onChange={setPriorityFilter}
            />
          </div>

          {error ? <p className="inline-error">{error}</p> : null}

          {filteredTasks.length ? (
            <div className="task-list">
              {filteredTasks.map((task) => (
                <TaskCard
                  isUpdating={updatingTaskId === task.task_id}
                  canOperate={canOperate}
                  key={task.task_id}
                  onStatusChange={onStatusChange}
                  task={task}
                />
              ))}
            </div>
          ) : (
            <p className="muted">
              Под выбранные фильтры задач нет. Первую задачу можно создать из AI-разбора
              в разделе “Сигналы”.
            </p>
          )}

          {doneCount ? (
            <p className="panel-footnote">
              Выполненные задачи остаются в списке как история действий.
            </p>
          ) : null}
          {!canOperate ? (
            <p className="panel-footnote">
              Режим наблюдателя: изменение статусов доступно инженеру или администратору.
            </p>
          ) : null}
        </div>

        <aside className="list-panel task-audit-panel">
          <div className="panel-heading compact">
            <div>
              <p className="eyebrow">Audit trail</p>
              <h2>Журнал workflow</h2>
            </div>
            <span className="count-chip">{auditLogs.length}</span>
          </div>

          {visibleAuditLogs.length ? (
            <div className="audit-timeline">
              {visibleAuditLogs.map((log) => (
                <article className="audit-timeline-card" key={log.audit_id}>
                  <div>
                    <strong>{formatAuditTitle(log)}</strong>
                    <p>{formatAuditChange(log)}</p>
                    {log.comment ? <small>{log.comment}</small> : null}
                  </div>
                  <span>{log.actor ?? "system"} · {formatDate(log.created_at)}</span>
                </article>
              ))}
            </div>
          ) : (
            <p className="muted">Журнал пока пуст. Он начнёт заполняться после workflow-действий.</p>
          )}

          {auditLogs.length > visibleAuditLogs.length ? (
            <p className="panel-footnote">
              Показаны последние {visibleAuditLogs.length} из {auditLogs.length}.
            </p>
          ) : null}
        </aside>
      </section>
    </>
  );
}

function TaskCard({
  task,
  isUpdating,
  canOperate,
  onStatusChange,
}: {
  task: Task;
  isUpdating: boolean;
  canOperate: boolean;
  onStatusChange: (task: Task, status: string) => void;
}) {
  const actions = getTaskActions(task.status);

  return (
    <article className={`task-card ${isOverdue(task) ? "task-card-overdue" : ""}`}>
      <div className="task-card-main">
        <div className="task-card-kicker">
          <span className={`task-priority ${priorityClassName(task.priority)}`}>
            {task.priority}
          </span>
          <span className={`task-status ${statusClassName(task.status)}`}>
            {task.status}
          </span>
          {task.ai_explanation_id ? (
            <span className="task-link-chip">AI #{task.ai_explanation_id}</span>
          ) : null}
          {task.source_resolution ? (
            <span className="task-link-chip">{sourceResolutionLabel(task.source_resolution)}</span>
          ) : null}
        </div>

        <h3>{task.title}</h3>
        <TaskDescription description={task.description} />
        {task.completion_result ? (
          <p className="task-completion-result">
            <strong>Результат:</strong> {task.completion_result}
          </p>
        ) : null}

        <div className="task-context-row">
          <span>{formatTaskSource(task)}</span>
          <span>{task.assigned_to ?? "без исполнителя"}</span>
          <span>{task.due_date ? `до ${formatDate(task.due_date)}` : "без срока"}</span>
          <span>создано {formatDate(task.created_at)}</span>
        </div>
      </div>

      <div className="task-actions">
        {actions.length ? (
          actions.map((action) => (
            <button
              className={action.tone === "danger" ? "ghost-button danger-button" : "ghost-button"}
              disabled={isUpdating || !canOperate}
              key={action.status}
              onClick={() => onStatusChange(task, action.status)}
              type="button"
            >
              {isUpdating ? "Обновляю..." : action.label}
            </button>
          ))
        ) : (
          <span className="task-final-note">Процесс завершен</span>
        )}
      </div>
    </article>
  );
}

function TaskDescription({ description }: { description: string | null }) {
  const sections = buildTaskDescriptionSections(description);

  if (!description) {
    return <p className="task-description-plain">Описание не указано</p>;
  }

  if (!sections.length) {
    return <p className="task-description-plain">{description}</p>;
  }

  return (
    <div className="task-ai-description">
      <span className="task-ai-label">AI-разбор</span>
      <div className="task-ai-section-grid">
        {sections.map((section) => (
          <section className="task-ai-section" key={section.title}>
            <h4>{section.title}</h4>
            <ul>
              {section.items.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </div>
  );
}

function FilterGroup({
  activeValue,
  filters,
  onChange,
}: {
  activeValue: string;
  filters: { value: string; label: string }[];
  onChange: (value: string) => void;
}) {
  return (
    <div className="filter-row task-filter-row">
      {filters.map((filter) => (
        <button
          className={`filter-chip ${activeValue === filter.value ? "filter-chip-active" : ""}`}
          key={filter.value}
          onClick={() => onChange(filter.value)}
          type="button"
        >
          {filter.label}
        </button>
      ))}
    </div>
  );
}

function OverviewCard({
  label,
  value,
  tone = "normal",
}: {
  label: string;
  value: number;
  tone?: "normal" | "danger";
}) {
  return (
    <article className={`overview-card overview-card-${tone}`}>
      <span>{label}</span>
      <strong>{value}</strong>
    </article>
  );
}

function getTaskActions(status: string) {
  if (status === TASK_STATUS_OPEN) {
    return [
      { label: "Взять в работу", status: TASK_STATUS_IN_PROGRESS },
      { label: "Отменить", status: TASK_STATUS_CANCELLED, tone: "danger" },
    ];
  }

  if (status === TASK_STATUS_IN_PROGRESS) {
    return [
      { label: "Завершить", status: TASK_STATUS_DONE },
      { label: "Вернуть в открытые", status: TASK_STATUS_OPEN },
      { label: "Отменить", status: TASK_STATUS_CANCELLED, tone: "danger" },
    ];
  }

  if (status === TASK_STATUS_DONE) {
    return [{ label: "Вернуть в работу", status: TASK_STATUS_IN_PROGRESS }];
  }

  if (status === TASK_STATUS_CANCELLED) {
    return [{ label: "Открыть заново", status: TASK_STATUS_OPEN }];
  }

  return [];
}

function countByStatus(tasks: Task[], status: string) {
  return tasks.filter((task) => task.status === status).length;
}

function isOverdue(task: Task) {
  if (!task.due_date || task.status === TASK_STATUS_DONE || task.status === TASK_STATUS_CANCELLED) {
    return false;
  }

  const today = new Date();
  today.setHours(0, 0, 0, 0);
  return new Date(task.due_date) < today;
}

function formatTaskSource(task: Task) {
  return `${task.source_table} #${task.source_id}`;
}

function buildTaskDescriptionSections(description: string | null): TaskDescriptionSection[] {
  if (!description) {
    return [];
  }

  const normalized = normalizeTaskText(description).replace(/^AI-разбор:\s*/i, "");
  const sectionMatches = [...normalized.matchAll(/(?:^|\s)(\d+)\.\s+([\s\S]*?)(?=\s+\d+\.\s+|$)/g)];

  if (sectionMatches.length < 2) {
    return [];
  }

  return sectionMatches
    .map((match) => buildTaskDescriptionSection(match[1], match[2]))
    .filter((section): section is TaskDescriptionSection => section !== null);
}

function buildTaskDescriptionSection(numberLabel: string, rawSection: string): TaskDescriptionSection | null {
  const section = normalizeTaskText(rawSection);
  if (!section) {
    return null;
  }

  const colonIndex = section.indexOf(":");
  const hasExplicitTitle = colonIndex > 0 && colonIndex <= 90;
  const title = hasExplicitTitle ? section.slice(0, colonIndex).trim() : `Пункт ${numberLabel}`;
  const body = hasExplicitTitle ? section.slice(colonIndex + 1).trim() : section;
  const items = splitTaskSectionBody(body);

  return {
    title,
    items: items.length ? items : [body],
  };
}

function splitTaskSectionBody(body: string) {
  const normalized = normalizeTaskText(body);
  if (!normalized) {
    return [];
  }

  const bulletParts = normalized
    .split(/\s+-\s+/)
    .map((item) => item.trim())
    .filter(Boolean);

  if (bulletParts.length > 1) {
    return bulletParts;
  }

  return normalized
    .split(/(?<=[.!?])\s+(?=[А-ЯA-ZЁ])/u)
    .map((item) => item.trim())
    .filter(Boolean);
}

function normalizeTaskText(value: string) {
  return value
    .replace(/\*\*/g, "")
    .replace(/[–—]/g, "-")
    .replace(/\s+/g, " ")
    .trim();
}

function formatAuditTitle(log: AuditLog) {
  return `${entityTypeLabel(log.entity_type)} #${log.entity_id}`;
}

function formatAuditChange(log: AuditLog) {
  const field = log.field_name ? `${fieldNameLabel(log.field_name)}: ` : "";
  const oldValue = log.old_value ?? "-";
  const newValue = log.new_value ?? "-";
  return `${actionLabel(log.action)} · ${field}${oldValue} → ${newValue}`;
}

function entityTypeLabel(entityType: string) {
  if (entityType === "tasks") {
    return "Задача";
  }
  if (entityType === "failure_events") {
    return "Отказ";
  }
  if (entityType === "maintenance_events") {
    return "ТО";
  }
  return entityType;
}

function actionLabel(action: string) {
  if (action === "status_update") {
    return "Изменение статуса";
  }
  if (action === "task_completed") {
    return "Завершение задачи";
  }
  if (action === "created") {
    return "Создание";
  }
  if (action === "updated") {
    return "Обновление";
  }
  return action;
}

function fieldNameLabel(fieldName: string) {
  if (fieldName === "status") {
    return "статус";
  }
  if (fieldName === "completion_result") {
    return "результат";
  }
  return fieldName;
}

function sourceResolutionLabel(sourceResolution: string) {
  if (sourceResolution === "close_failure") {
    return "отказ закрыт";
  }
  return "событие не закрыто";
}

function priorityClassName(priority: string) {
  if (priority === "Критический") {
    return "priority-critical";
  }
  if (priority === "Высокий") {
    return "priority-high";
  }
  if (priority === "Низкий") {
    return "priority-low";
  }
  return "priority-medium";
}

function statusClassName(status: string) {
  if (status === TASK_STATUS_DONE) {
    return "status-done";
  }
  if (status === TASK_STATUS_IN_PROGRESS) {
    return "status-progress";
  }
  if (status === TASK_STATUS_CANCELLED) {
    return "status-cancelled";
  }
  return "status-open";
}
