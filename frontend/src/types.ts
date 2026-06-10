export type Severity = "critical" | "warning" | "info" | "normal" | string;

export type UserRole = "viewer" | "operator" | "admin";

export type User = {
  user_id: number;
  username: string;
  full_name: string | null;
  role: UserRole;
  is_active: boolean;
  created_at: string;
};

export type LoginResponse = {
  access_token: string;
  token_type: string;
  expires_at: string;
  user: User;
};

export type UserCreateRequest = {
  username: string;
  password: string;
  full_name?: string;
  role: UserRole;
  is_active?: boolean;
};

export type ComponentStatus = {
  status: string;
  message: string | null;
  details: Record<string, unknown>;
};

export type TableStatus = {
  name: string;
  exists: boolean;
  row_count: number | null;
};

export type SystemStatus = {
  generated_at: string;
  app_name: string;
  app_version: string;
  overall_status: string;
  api: ComponentStatus;
  database: ComponentStatus;
  gigachat: ComponentStatus;
  prediction_model: ComponentStatus;
  degradation_model: ComponentStatus;
  tables: TableStatus[];
  counts: Record<string, number>;
  latest_analysis_at: string | null;
  latest_audit_at: string | null;
};

export type OperationSummary = {
  generated_at: string;
  overall_status: string;
  overall_message: string;
  aircraft_count: number;
  active_aircraft_count: number;
  aggregates_count: number;
  telemetry_enabled_aggregates_count: number;
  active_failures_count: number;
  high_severity_failures_count: number;
  active_maintenance_count: number;
  latest_predictions_count: number;
  prediction_attention_count: number;
  critical_alerts_count: number;
  warning_alerts_count: number;
  info_alerts_count: number;
  total_alerts_count: number;
};

export type OperationAlert = {
  alert_type: string;
  severity: Severity;
  risk_score: number;
  risk_factors: string[];
  aircraft_id: number | null;
  tail_number: string | null;
  aggregate_id: number | null;
  aggregate_serial_number: string | null;
  source_table: string;
  source_id: number;
  title: string;
  description: string;
  created_at: string | null;
  details: Record<string, unknown>;
};

export type OperationDashboard = {
  summary: OperationSummary;
  alerts: OperationAlert[];
};

export type TimelineEvent = {
  event_type: string;
  severity: Severity;
  event_date: string | null;
  aircraft_id: number | null;
  tail_number: string | null;
  aggregate_id: number | null;
  aggregate_serial_number: string | null;
  source_table: string;
  source_id: number;
  title: string;
  description: string;
  details: Record<string, unknown>;
};

export type AvailableAction = {
  action_type: string;
  label: string;
  target_status: string | null;
  method: string;
  endpoint: string;
  requires_result: boolean;
  supports_comment: boolean;
  description: string;
};

export type OperationAlertDetail = {
  alert: OperationAlert;
  source: Record<string, unknown>;
  aircraft: Record<string, unknown> | null;
  aggregate: Record<string, unknown> | null;
  flight: Record<string, unknown> | null;
  failure: Record<string, unknown> | null;
  maintenance: Record<string, unknown> | null;
  latest_analysis_result: Record<string, unknown> | null;
  related_failures: Record<string, unknown>[];
  related_maintenance: Record<string, unknown>[];
  related_tasks: Record<string, unknown>[];
  timeline: TimelineEvent[];
  available_actions: AvailableAction[];
  recommended_actions: string[];
};

export type OperationActionExecuteRequest = {
  action_type: string;
  source_id: number;
  target_status: string;
  actor?: string;
  comment?: string;
  result?: string;
  completed_date?: string;
};

export type OperationActionExecuteResponse = {
  action_type: string;
  source_table: string;
  source_id: number;
  updated_entity: Record<string, unknown>;
  alert_detail: OperationAlertDetail;
};

export type OperationAlertExplanationRequest = {
  question?: string;
  dry_run: boolean;
  include_prompt: boolean;
  save_result?: boolean;
  created_by?: string;
};

export type OperationAlertExplanationResponse = {
  ai_explanation_id: number | null;
  source_table: string;
  source_id: number;
  alert_type: string;
  severity: string;
  answer: string | null;
  prompt: string | null;
  dry_run: boolean;
  gigachat_configured: boolean;
};

export type AiExplanation = {
  ai_explanation_id: number;
  source_table: string;
  source_id: number;
  alert_type: string | null;
  severity: string | null;
  aircraft_id: number | null;
  aggregate_id: number | null;
  question: string | null;
  prompt: string;
  answer: string;
  model_name: string | null;
  created_by_user_id: number | null;
  created_by: string | null;
  created_at: string;
};

export type Task = {
  task_id: number;
  source_table: string;
  source_id: number;
  ai_explanation_id: number | null;
  aircraft_id: number | null;
  aggregate_id: number | null;
  title: string;
  description: string | null;
  priority: string;
  status: string;
  assigned_user_id: number | null;
  assigned_to: string | null;
  created_by_user_id: number | null;
  created_by: string | null;
  due_date: string | null;
  completion_result: string | null;
  source_resolution: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
};

export type TaskCreateRequest = {
  source_table: string;
  source_id: number;
  ai_explanation_id?: number;
  title: string;
  description?: string;
  priority: string;
  assigned_to?: string;
  created_by?: string;
  due_date?: string;
};

export type TaskUpdateRequest = {
  title?: string;
  description?: string;
  priority?: string;
  status?: string;
  assigned_to?: string;
  due_date?: string;
  actor?: string;
  comment?: string;
};

export type TaskCompleteRequest = {
  result: string;
  source_resolution: string;
  actor?: string;
  comment?: string;
};

export type TaskCompleteResponse = {
  task: Task;
  source_table: string;
  source_id: number;
  source_resolution: string;
  source_updated: Record<string, unknown> | null;
};

export type Aircraft = {
  aircraft_id: number;
  tail_number: string;
  model: string;
  manufacturer: string | null;
  aircraft_type: string | null;
  year_of_manufacture: number | null;
  status: string | null;
};

export type AircraftCreateRequest = {
  tail_number: string;
  model: string;
  manufacturer?: string;
  aircraft_type?: string;
  year_of_manufacture?: number;
  status?: string;
};

export type AircraftUpdateRequest = Partial<AircraftCreateRequest>;

export type Aggregate = {
  aggregate_id: number;
  aircraft_id: number;
  serial_number: string;
  position: string | null;
  model: string | null;
  manufacturer: string | null;
  installation_date: string | null;
  total_cycles: number | null;
  status: string | null;
  source_unit_number: number | null;
  aggregate_type: string;
};

export type AggregateCreateRequest = {
  aircraft_id: number;
  serial_number: string;
  position?: string;
  model?: string;
  manufacturer?: string;
  installation_date?: string;
  total_cycles?: number;
  status?: string;
  source_unit_number?: number;
  aggregate_type: string;
};

export type AggregateUpdateRequest = Partial<AggregateCreateRequest>;

export type Flight = {
  flight_id: number;
  aircraft_id: number;
  flight_number: string | null;
  departure_airport: string | null;
  arrival_airport: string | null;
  departure_time: string | null;
  arrival_time: string | null;
  flight_hours: number | string | null;
  weather_conditions: string | null;
  status: string | null;
};

export type FlightCreateRequest = {
  aircraft_id: number;
  flight_number?: string;
  departure_airport?: string;
  arrival_airport?: string;
  departure_time?: string;
  arrival_time?: string;
  flight_hours?: number;
  weather_conditions?: string;
  status?: string;
};

export type FlightUpdateRequest = Partial<FlightCreateRequest>;

export type TelemetryRecord = {
  telemetry_id: number;
  aggregate_id: number;
  cycle_number: number;
  operational_setting_1: number | string | null;
  operational_setting_2: number | string | null;
  operational_setting_3: number | string | null;
  sensor_1: number | string | null;
  sensor_2: number | string | null;
  sensor_3: number | string | null;
  sensor_4: number | string | null;
  sensor_5: number | string | null;
  sensor_6: number | string | null;
  sensor_7: number | string | null;
  sensor_8: number | string | null;
  sensor_9: number | string | null;
  sensor_10: number | string | null;
  sensor_11: number | string | null;
  sensor_12: number | string | null;
  sensor_13: number | string | null;
  sensor_14: number | string | null;
  sensor_15: number | string | null;
  sensor_16: number | string | null;
  sensor_17: number | string | null;
  sensor_18: number | string | null;
  sensor_19: number | string | null;
  sensor_20: number | string | null;
  sensor_21: number | string | null;
};

export type AnalysisResult = {
  analysis_id: number;
  aggregate_id: number;
  telemetry_id: number | null;
  cycle_number: number;
  predicted_rul: number;
  prediction_error: number | null;
  rul_status: string | null;
  anomaly_detected: boolean;
  anomaly_score: number | string | null;
  model_name: string | null;
  model_version: string | null;
  explanation: string | null;
  created_at: string;
};

export type AggregatePrediction = {
  saved: boolean;
  status: string;
  analysis_id: number | null;
  aggregate_id: number;
  telemetry_id: number | null;
  cycle_number: number;
  predicted_rul: number;
  prediction_error: number | null;
  rul_status: string | null;
  anomaly_detected: boolean;
  anomaly_score: number | string | null;
  model_name: string | null;
  model_version: string | null;
  explanation: string | null;
  created_at: string | null;
};

export type AnalyticsSummary = {
  aircraft_count: number;
  aggregates_count: number;
  flights_count: number;
  failures_count: number;
  active_failures_count: number;
  maintenance_count: number;
  active_maintenance_count: number;
  telemetry_enabled_aggregates_count: number;
};

export type PredictionQuality = {
  predictions_count: number;
  evaluated_count: number;
  mean_absolute_error: number | null;
  mean_signed_error: number | null;
  min_error: number | null;
  max_error: number | null;
  overestimated_count: number;
  underestimated_count: number;
  exact_count: number;
  latest_evaluated_at: string | null;
};

export type DegradationForecastPoint = {
  cycle_number: number;
  horizon: number;
  predicted_degradation_index: number;
};

export type DegradationForecast = {
  aggregate_id: number;
  current_cycle: number;
  current_degradation_index: number;
  boundary_cycle: number;
  predicted_rul: number;
  rul_model_name: string;
  rul_model_version: string;
  model_name: string;
  model_version: string;
  model_mae: number | null;
  points: DegradationForecastPoint[];
};

export type DegradationChartPoint = {
  cycle_number: number;
  degradation_index: number;
};

export type DegradationChart = {
  aggregate_id: number;
  current_cycle: number;
  current_degradation_index: number;
  boundary_cycle: number;
  predicted_rul: number;
  rul_status: string;
  state: "normal" | "warning" | "critical" | "exhausted";
  rul_model_name: string;
  rul_model_version: string;
  model_name: string;
  model_version: string;
  model_mae: number | null;
  history_points: DegradationChartPoint[];
  forecast_points: DegradationChartPoint[];
};

export type PredictionAttentionItem = {
  analysis_id: number;
  aggregate_id: number;
  tail_number: string;
  serial_number: string;
  aggregate_type: string;
  cycle_number: number;
  predicted_rul: number;
  rul_status: string | null;
  anomaly_detected: boolean;
  anomaly_score: number | null;
  model_name: string | null;
  model_version: string | null;
  created_at: string;
};

export type AuditLog = {
  audit_id: number;
  entity_type: string;
  entity_id: number;
  action: string;
  field_name: string | null;
  old_value: string | null;
  new_value: string | null;
  actor_user_id: number | null;
  actor: string | null;
  comment: string | null;
  details: Record<string, unknown> | null;
  created_at: string;
};
