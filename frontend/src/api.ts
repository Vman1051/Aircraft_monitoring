import type {
  Aggregate,
  AggregatePrediction,
  AnalysisResult,
  AiExplanation,
  Aircraft,
  AnalyticsSummary,
  AuditLog,
  DegradationChart,
  DegradationForecast,
  OperationActionExecuteRequest,
  OperationActionExecuteResponse,
  OperationAlert,
  OperationAlertDetail,
  OperationAlertExplanationRequest,
  OperationAlertExplanationResponse,
  OperationDashboard,
  PredictionAttentionItem,
  PredictionQuality,
  SystemStatus,
  Task,
  TaskCompleteRequest,
  TaskCompleteResponse,
  TaskCreateRequest,
  TaskUpdateRequest,
  TelemetryRecord,
} from "./types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export async function fetchSystemStatus(): Promise<SystemStatus> {
  return request<SystemStatus>("/api/system/status");
}

export async function fetchOperationDashboard(alertsLimit = 12): Promise<OperationDashboard> {
  return request<OperationDashboard>(`/api/operations/dashboard?alerts_limit=${alertsLimit}`);
}

export async function fetchOperationAlerts(limit = 100): Promise<OperationAlert[]> {
  return request<OperationAlert[]>(`/api/operations/alerts?limit=${limit}`);
}

export async function fetchOperationAlertDetail(
  sourceTable: string,
  sourceId: number,
): Promise<OperationAlertDetail> {
  return request<OperationAlertDetail>(`/api/operations/alerts/${sourceTable}/${sourceId}`);
}

export async function executeOperationAction(
  payload: OperationActionExecuteRequest,
): Promise<OperationActionExecuteResponse> {
  return request<OperationActionExecuteResponse>("/api/operations/actions/execute", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function explainOperationAlert(
  sourceTable: string,
  sourceId: number,
  payload: OperationAlertExplanationRequest,
): Promise<OperationAlertExplanationResponse> {
  return request<OperationAlertExplanationResponse>(
    `/api/llm/operations/alerts/${sourceTable}/${sourceId}/explain`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
  );
}

export async function fetchAiExplanations(
  sourceTable: string,
  sourceId: number,
  limit = 5,
): Promise<AiExplanation[]> {
  const params = new URLSearchParams({
    source_table: sourceTable,
    source_id: String(sourceId),
    limit: String(limit),
  });

  return request<AiExplanation[]>(`/api/ai-explanations?${params.toString()}`);
}

export async function fetchTasks(limit = 100): Promise<Task[]> {
  return request<Task[]>(`/api/tasks?limit=${limit}`);
}

export async function createTask(payload: TaskCreateRequest): Promise<Task> {
  return request<Task>("/api/tasks", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function updateTask(taskId: number, payload: TaskUpdateRequest): Promise<Task> {
  return request<Task>(`/api/tasks/${taskId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export async function completeTask(
  taskId: number,
  payload: TaskCompleteRequest,
): Promise<TaskCompleteResponse> {
  return request<TaskCompleteResponse>(`/api/tasks/${taskId}/complete`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchAircraft(limit = 100): Promise<Aircraft[]> {
  return request<Aircraft[]>(`/api/aircraft?limit=${limit}`);
}

export async function fetchAggregates(limit = 300): Promise<Aggregate[]> {
  return request<Aggregate[]>(`/api/aggregates?limit=${limit}`);
}

export async function fetchAggregateTelemetry(
  aggregateId: number,
  limit = 500,
): Promise<TelemetryRecord[]> {
  return request<TelemetryRecord[]>(`/api/aggregates/${aggregateId}/telemetry?limit=${limit}`);
}

export async function fetchAggregateAnalysisResults(
  aggregateId: number,
  limit = 100,
): Promise<AnalysisResult[]> {
  return request<AnalysisResult[]>(`/api/aggregates/${aggregateId}/analysis-results?limit=${limit}`);
}

export async function saveAggregatePrediction(aggregateId: number): Promise<AggregatePrediction> {
  return request<AggregatePrediction>(`/api/aggregates/${aggregateId}/prediction`, {
    method: "POST",
  });
}

export async function fetchAnalyticsSummary(): Promise<AnalyticsSummary> {
  return request<AnalyticsSummary>("/api/analytics/summary");
}

export async function fetchPredictionQuality(): Promise<PredictionQuality> {
  return request<PredictionQuality>("/api/analytics/predictions/quality");
}

export async function fetchPredictionAttention(limit = 20): Promise<PredictionAttentionItem[]> {
  return request<PredictionAttentionItem[]>(`/api/analytics/predictions/latest-attention?limit=${limit}`);
}

export async function fetchAggregateDegradationForecast(
  aggregateId: number,
  pointsCount = 10,
  cycleNumber?: number,
): Promise<DegradationForecast> {
  const params = new URLSearchParams({
    points_count: String(pointsCount),
  });
  if (cycleNumber !== undefined) {
    params.set("cycle_number", String(cycleNumber));
  }

  return request<DegradationForecast>(
    `/api/analytics/aggregates/${aggregateId}/degradation-forecast?${params.toString()}`,
  );
}

export async function fetchAggregateDegradationChart(
  aggregateId: number,
  pointsCount = 14,
  cycleNumber?: number,
): Promise<DegradationChart> {
  const params = new URLSearchParams({
    points_count: String(pointsCount),
  });
  if (cycleNumber !== undefined) {
    params.set("cycle_number", String(cycleNumber));
  }

  return request<DegradationChart>(
    `/api/analytics/aggregates/${aggregateId}/degradation-chart?${params.toString()}`,
  );
}

export async function fetchAuditLogs(limit = 50): Promise<AuditLog[]> {
  return request<AuditLog[]>(`/api/audit?limit=${limit}`);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
  });

  if (!response.ok) {
    const message = await readErrorMessage(response);
    throw new Error(message || `Request failed: ${response.status}`);
  }

  return response.json() as Promise<T>;
}

async function readErrorMessage(response: Response) {
  const rawMessage = await response.text();
  if (!rawMessage) {
    return "";
  }

  try {
    const parsed = JSON.parse(rawMessage) as { detail?: unknown };
    if (typeof parsed.detail === "string") {
      return parsed.detail;
    }
  } catch {
    return rawMessage;
  }

  return rawMessage;
}
