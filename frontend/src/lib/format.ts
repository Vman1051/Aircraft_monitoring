import type { Severity } from "../types";

const severityLabel: Record<string, string> = {
  critical: "Критично",
  warning: "Внимание",
  info: "Инфо",
  normal: "Норма",
  ok: "OK",
  degraded: "Неполная готовность",
  error: "Ошибка",
};

const fieldLabels: Record<string, string> = {
  tail_number: "Борт",
  model: "Модель",
  status: "Статус",
  serial_number: "Серийный",
  aggregate_type: "Тип",
  predicted_rul: "RUL",
  rul_status: "Статус RUL",
  anomaly_score: "Аномалия",
  failure_type: "Тип отказа",
  severity: "Серьёзность",
  flight_phase: "Фаза",
  maintenance_type: "Тип ТО",
  maintenance_reason: "Причина",
  planned_date: "Плановая дата",
  completed_date: "Дата завершения",
  flight_number: "Рейс",
  departure_airport: "Вылет",
  arrival_airport: "Прилёт",
  created_at: "Создано",
};

export function labelFor(value: Severity | string) {
  return severityLabel[value] ?? value;
}

export function labelForField(field: string) {
  return fieldLabels[field] ?? field;
}

export function formatValue(value: unknown) {
  if (value === null || value === undefined || value === "") {
    return "-";
  }

  if (typeof value === "number") {
    return Number.isInteger(value) ? String(value) : value.toFixed(4);
  }

  return String(value);
}

export function formatDate(value: string | null) {
  if (!value) {
    return "без даты";
  }

  const date = parseApiDate(value);

  if (Number.isNaN(date.getTime())) {
    return value;
  }

  const hasTime = value.includes("T") || value.includes(" ");
  const formatOptions: Intl.DateTimeFormatOptions = {
    day: "2-digit",
    month: "short",
  };

  if (hasTime) {
    formatOptions.hour = "2-digit";
    formatOptions.minute = "2-digit";
  }

  return new Intl.DateTimeFormat("ru-RU", formatOptions).format(date);
}

function parseApiDate(value: string) {
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    const [year, month, day] = value.split("-").map(Number);
    return new Date(year, month - 1, day);
  }

  return new Date(value);
}
