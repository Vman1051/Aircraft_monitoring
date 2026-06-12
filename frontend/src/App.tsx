import { startTransition, useEffect, useState } from "react";
import type { FormEvent } from "react";

import {
  completeTask,
  createAggregate,
  createAircraft,
  createFlight,
  createTask,
  deleteAggregate,
  deleteAircraft,
  deleteFlight,
  executeOperationAction,
  explainOperationAlert,
  fetchAggregateAnalysisResults,
  fetchAggregateDegradationChart,
  fetchAggregateTelemetry,
  fetchAiExplanations,
  fetchAggregates,
  fetchAircraft,
  fetchAnalyticsSummary,
  fetchAuditLogs,
  fetchCurrentUser,
  fetchFlights,
  fetchOperationAlertDetail,
  fetchOperationAlerts,
  fetchOperationDashboard,
  fetchPredictionAttention,
  fetchPredictionQuality,
  fetchRecentAiExplanations,
  fetchSystemStatus,
  fetchTasks,
  login as loginRequest,
  saveAggregatePrediction,
  setAuthToken as setApiAuthToken,
  updateAggregate,
  updateAircraft,
  updateFlight,
  updateTask,
} from "./api";
import { ActionDialog, type ActionSubmitValues } from "./components/ActionDialog";
import { AiDialog, type AiSubmitValues } from "./components/AiDialog";
import { AppNavigation, type PageKey } from "./components/AppNavigation";
import { TaskCompletionDialog, type TaskCompletionSubmitValues } from "./components/TaskCompletionDialog";
import { TaskDialog, type TaskSubmitValues } from "./components/TaskDialog";
import { AboutPage } from "./pages/AboutPage";
import { AlertsPage } from "./pages/AlertsPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { FleetPage } from "./pages/FleetPage";
import { TasksPage } from "./pages/TasksPage";
import { selectAttentionQueueAlerts } from "./lib/alertRisk";
import type {
  Aggregate,
  AggregateCreateRequest,
  AggregatePrediction,
  AggregateUpdateRequest,
  AiExplanation,
  Aircraft,
  AircraftCreateRequest,
  AircraftUpdateRequest,
  AnalyticsSummary,
  AuditLog,
  AvailableAction,
  Flight,
  FlightCreateRequest,
  FlightUpdateRequest,
  OperationAlert,
  OperationAlertDetail,
  OperationAlertExplanationResponse,
  OperationDashboard,
  PredictionAttentionItem,
  PredictionQuality,
  SystemStatus,
  Task,
  User,
} from "./types";

type AppState = {
  systemStatus: SystemStatus | null;
  dashboard: OperationDashboard | null;
  alerts: OperationAlert[];
  aircraft: Aircraft[];
  aggregates: Aggregate[];
  flights: Flight[];
  analyticsSummary: AnalyticsSummary | null;
  predictionQuality: PredictionQuality | null;
  predictionAttention: PredictionAttentionItem[];
  auditLogs: AuditLog[];
  tasks: Task[];
};

type LoadedAppState = {
  systemStatus: SystemStatus;
  dashboard: OperationDashboard;
  alerts: OperationAlert[];
  aircraft: Aircraft[];
  aggregates: Aggregate[];
  flights: Flight[];
  analyticsSummary: AnalyticsSummary;
  predictionQuality: PredictionQuality;
  predictionAttention: PredictionAttentionItem[];
  auditLogs: AuditLog[];
  tasks: Task[];
};

const pageKeys: PageKey[] = ["dashboard", "alerts", "tasks", "fleet", "analytics", "about"];
const authStorageKey = "iam_auth_token";
const roleRank: Record<User["role"], number> = {
  viewer: 1,
  operator: 2,
  admin: 3,
};

export default function App() {
  const [activePage, setActivePage] = useState<PageKey>(() => getPageFromHash());
  const [storedAuthToken, setStoredAuthToken] = useState<string | null>(() =>
    window.localStorage.getItem(authStorageKey),
  );
  const [currentUser, setCurrentUser] = useState<User | null>(null);
  const [data, setData] = useState<AppState>({
    systemStatus: null,
    dashboard: null,
    alerts: [],
    aircraft: [],
    aggregates: [],
    flights: [],
    analyticsSummary: null,
    predictionQuality: null,
    predictionAttention: [],
    auditLogs: [],
    tasks: [],
  });
  const [selectedAlert, setSelectedAlert] = useState<OperationAlert | null>(null);
  const [alertDetail, setAlertDetail] = useState<OperationAlertDetail | null>(null);
  const [aiExplanation, setAiExplanation] = useState<OperationAlertExplanationResponse | null>(null);
  const [savedAiExplanations, setSavedAiExplanations] = useState<AiExplanation[]>([]);
  const [selectedSavedAiExplanation, setSelectedSavedAiExplanation] = useState<AiExplanation | null>(null);
  const [isAiDialogOpen, setIsAiDialogOpen] = useState(false);
  const [isTaskDialogOpen, setIsTaskDialogOpen] = useState(false);
  const [taskCompletionTarget, setTaskCompletionTarget] = useState<Task | null>(null);
  const [pendingAction, setPendingAction] = useState<AvailableAction | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isDetailLoading, setIsDetailLoading] = useState(false);
  const [isActionSubmitting, setIsActionSubmitting] = useState(false);
  const [isAiSubmitting, setIsAiSubmitting] = useState(false);
  const [isTaskSubmitting, setIsTaskSubmitting] = useState(false);
  const [isTaskCompletionSubmitting, setIsTaskCompletionSubmitting] = useState(false);
  const [isAuthLoading, setIsAuthLoading] = useState(Boolean(storedAuthToken));
  const [isAuthSubmitting, setIsAuthSubmitting] = useState(false);
  const [updatingTaskId, setUpdatingTaskId] = useState<number | null>(null);
  const [authError, setAuthError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [aiError, setAiError] = useState<string | null>(null);
  const [taskError, setTaskError] = useState<string | null>(null);
  const [taskCompletionError, setTaskCompletionError] = useState<string | null>(null);
  const [taskWorkflowError, setTaskWorkflowError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const canOperate = currentUser ? hasMinRole(currentUser, "operator") : false;
  const canAdmin = currentUser ? hasMinRole(currentUser, "admin") : false;

  useEffect(() => {
    function handleHashChange() {
      setActivePage(getPageFromHash());
    }

    window.addEventListener("hashchange", handleHashChange);
    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  useEffect(() => {
    let ignore = false;
    setApiAuthToken(storedAuthToken);

    async function restoreUser() {
      if (!storedAuthToken) {
        setCurrentUser(null);
        setIsAuthLoading(false);
        return;
      }

      try {
        setIsAuthLoading(true);
        setAuthError(null);
        const user = await fetchCurrentUser();
        if (!ignore) {
          setCurrentUser(user);
        }
      } catch (loadError) {
        if (!ignore) {
          window.localStorage.removeItem(authStorageKey);
          setStoredAuthToken(null);
          setApiAuthToken(null);
          setCurrentUser(null);
          setAuthError(getErrorMessage(loadError, "Сессия истекла. Войдите снова."));
        }
      } finally {
        if (!ignore) {
          setIsAuthLoading(false);
        }
      }
    }

    void restoreUser();

    return () => {
      ignore = true;
    };
  }, [storedAuthToken]);

  useEffect(() => {
    if (!currentUser) {
      return;
    }

    let ignore = false;

    async function loadDashboard() {
      try {
        setIsLoading(true);
        setError(null);
        const nextData = await loadAppData();

        if (ignore) {
          return;
        }

        setData(nextData);
        setSelectedAlert(nextData.alerts[0] ?? nextData.dashboard.alerts[0] ?? null);
      } catch (loadError) {
        if (!ignore) {
          setError(getErrorMessage(loadError, "Не удалось загрузить данные"));
        }
      } finally {
        if (!ignore) {
          setIsLoading(false);
        }
      }
    }

    void loadDashboard();

    return () => {
      ignore = true;
    };
  }, [currentUser]);

  useEffect(() => {
    if (!selectedAlert) {
      setAlertDetail(null);
      setSavedAiExplanations([]);
      setSelectedSavedAiExplanation(null);
      return;
    }

    const alert = selectedAlert;
    let ignore = false;

    async function loadDetail() {
      try {
        setIsDetailLoading(true);
        setError(null);
        const [detail, explanations] = await Promise.all([
          fetchOperationAlertDetail(alert.source_table, alert.source_id),
          fetchAiExplanations(alert.source_table, alert.source_id, 5),
        ]);

        if (!ignore) {
          setAlertDetail(detail);
          setSavedAiExplanations(explanations);
          setSelectedSavedAiExplanation(explanations[0] ?? null);
        }
      } catch (loadError) {
        if (!ignore) {
          setError(getErrorMessage(loadError, "Не удалось загрузить алерт"));
        }
      } finally {
        if (!ignore) {
          setIsDetailLoading(false);
        }
      }
    }

    void loadDetail();

    return () => {
      ignore = true;
    };
  }, [selectedAlert]);

  function handleNavigate(page: PageKey) {
    window.location.hash = page;
    setActivePage(page);
  }

  function handleSelectAlert(alert: OperationAlert) {
    startTransition(() => {
      setSelectedAlert(alert);
      setAlertDetail(null);
      setAiExplanation(null);
      setSavedAiExplanations([]);
      setSelectedSavedAiExplanation(null);
      setAiError(null);
      setNotice(null);
    });
  }

  function handleActionSelect(action: AvailableAction) {
    if (!canOperate) {
      setActionError("Для workflow-действий нужна роль инженера или администратора.");
      return;
    }
    setActionError(null);
    setPendingAction(action);
  }

  function handleAiExplainOpen() {
    if (!canOperate) {
      setAiError("AI-разбор доступен инженеру или администратору.");
      return;
    }
    setAiError(null);
    setIsAiDialogOpen(true);
  }

  async function handleAiSubmit(values: AiSubmitValues) {
    if (!alertDetail || !currentUser || !canOperate) {
      return;
    }

    try {
      setIsAiSubmitting(true);
      setAiError(null);
      const response = await explainOperationAlert(
        alertDetail.alert.source_table,
        alertDetail.alert.source_id,
        {
          question: cleanOptional(values.question),
          dry_run: false,
          include_prompt: false,
          save_result: true,
          created_by: currentUser.full_name ?? currentUser.username,
        },
      );

      setAiExplanation(response);
      if (response.ai_explanation_id) {
        const explanations = await fetchAiExplanations(
          alertDetail.alert.source_table,
          alertDetail.alert.source_id,
          5,
        );
        setSavedAiExplanations(explanations);
        setSelectedSavedAiExplanation(
          explanations.find((item) => item.ai_explanation_id === response.ai_explanation_id)
            ?? explanations[0]
            ?? null,
        );
      }
      setIsAiDialogOpen(false);
      setNotice("AI-разбор сформирован. Токены списаны только за этот запрос.");
    } catch (submitError) {
      setAiError(getErrorMessage(submitError, "Не удалось получить AI-разбор"));
    } finally {
      setIsAiSubmitting(false);
    }
  }

  function handleTaskCreateOpen() {
    if (!alertDetail) {
      return;
    }
    if (!canOperate) {
      setTaskError("Создание задач доступно инженеру или администратору.");
      return;
    }

    setTaskError(null);
    setIsTaskDialogOpen(true);
  }

  async function handleTaskSubmit(values: TaskSubmitValues) {
    if (!alertDetail || !currentUser || !canOperate) {
      return;
    }

    try {
      setIsTaskSubmitting(true);
      setTaskError(null);

      const task = await createTask({
        source_table: alertDetail.alert.source_table,
        source_id: alertDetail.alert.source_id,
        ai_explanation_id: aiExplanation?.ai_explanation_id
          ?? selectedSavedAiExplanation?.ai_explanation_id
          ?? undefined,
        title: values.title.trim(),
        description: cleanOptional(values.description),
        priority: values.priority,
        assigned_to: cleanOptional(values.assignedTo),
        created_by: currentUser.full_name ?? currentUser.username,
        due_date: cleanOptional(values.dueDate),
      });
      const nextData = await loadAppData();

      setData(nextData);
      setIsTaskDialogOpen(false);
      setNotice(`Задача №${task.task_id} создана и связана с текущим сигналом.`);
      handleNavigate("tasks");
    } catch (submitError) {
      setTaskError(getErrorMessage(submitError, "Не удалось создать задачу"));
    } finally {
      setIsTaskSubmitting(false);
    }
  }

  async function handleTaskStatusChange(task: Task, status: string) {
    if (!canOperate || !currentUser) {
      setTaskWorkflowError("Изменение задач доступно инженеру или администратору.");
      return;
    }
    if (task.status === status) {
      return;
    }
    if (status === "Выполнена") {
      setTaskCompletionError(null);
      setTaskCompletionTarget(task);
      return;
    }

    try {
      setUpdatingTaskId(task.task_id);
      setTaskWorkflowError(null);
      setNotice(null);
      await updateTask(task.task_id, {
        status,
        actor: currentUser.full_name ?? currentUser.username,
        comment: `Статус задачи изменен с "${task.status}" на "${status}" через панель задач.`,
      });
      const nextData = await loadAppData();

      setData(nextData);
      setNotice(`Статус задачи №${task.task_id} обновлен: ${status}.`);
    } catch (submitError) {
      setTaskWorkflowError(getErrorMessage(submitError, "Не удалось обновить задачу"));
    } finally {
      setUpdatingTaskId(null);
    }
  }

  async function handleTaskComplete(values: TaskCompletionSubmitValues) {
    if (!taskCompletionTarget || !currentUser || !canOperate) {
      return;
    }

    try {
      setIsTaskCompletionSubmitting(true);
      setTaskCompletionError(null);
      setNotice(null);
      const response = await completeTask(taskCompletionTarget.task_id, {
        result: values.result.trim(),
        source_resolution: values.sourceResolution,
        actor: currentUser.full_name ?? currentUser.username,
        comment: cleanOptional(values.comment),
      });
      const nextData = await loadAppData();

      setData(nextData);
      setTaskCompletionTarget(null);
      setNotice(buildTaskCompletionNotice(response.source_resolution, response.task.task_id));
    } catch (submitError) {
      setTaskCompletionError(getErrorMessage(submitError, "Не удалось завершить задачу"));
    } finally {
      setIsTaskCompletionSubmitting(false);
    }
  }

  async function handleSaveAggregatePrediction(aggregateId: number): Promise<AggregatePrediction> {
    if (!canOperate) {
      throw new Error("Сохранение прогноза доступно инженеру или администратору.");
    }
    const prediction = await saveAggregatePrediction(aggregateId);
    const nextData = await loadAppData();

    setData(nextData);
    return prediction;
  }

  async function handleCreateAircraft(payload: AircraftCreateRequest): Promise<Aircraft> {
    if (!canAdmin) {
      throw new Error("Создание воздушных судов доступно только администратору.");
    }

    const aircraft = await createAircraft(payload);
    const nextData = await loadAppData();
    setData(nextData);
    setNotice(`Борт ${aircraft.tail_number} добавлен в базу.`);
    return aircraft;
  }

  async function handleUpdateAircraft(aircraftId: number, payload: AircraftUpdateRequest): Promise<Aircraft> {
    if (!canOperate) {
      throw new Error("Редактирование воздушных судов доступно инженеру или администратору.");
    }

    const aircraft = await updateAircraft(aircraftId, payload);
    const nextData = await loadAppData();
    setData(nextData);
    setNotice(`Борт ${aircraft.tail_number} обновлен.`);
    return aircraft;
  }

  async function handleCreateFlight(payload: FlightCreateRequest): Promise<Flight> {
    if (!canAdmin) {
      throw new Error("Создание рейсов доступно только администратору.");
    }

    const flight = await createFlight(payload);
    const nextData = await loadAppData();
    setData(nextData);
    setNotice(`Рейс ${flight.flight_number ?? `#${flight.flight_id}`} добавлен в базу.`);
    return flight;
  }

  async function handleUpdateFlight(flightId: number, payload: FlightUpdateRequest): Promise<Flight> {
    if (!canOperate) {
      throw new Error("Редактирование рейсов доступно инженеру или администратору.");
    }

    const flight = await updateFlight(flightId, payload);
    const nextData = await loadAppData();
    setData(nextData);
    setNotice(`Рейс ${flight.flight_number ?? `#${flight.flight_id}`} обновлен.`);
    return flight;
  }

  async function handleDeleteFlight(flightId: number): Promise<void> {
    if (!canAdmin) {
      throw new Error("Удаление рейсов доступно только администратору.");
    }

    await deleteFlight(flightId);
    const nextData = await loadAppData();
    setData(nextData);
    setNotice("Рейс удален из базы.");
  }

  async function handleCreateAggregate(payload: AggregateCreateRequest): Promise<Aggregate> {
    if (!canAdmin) {
      throw new Error("Создание агрегатов доступно только администратору.");
    }

    const aggregate = await createAggregate(payload);
    const nextData = await loadAppData();
    setData(nextData);
    setNotice(`Агрегат ${aggregate.serial_number} добавлен в базу.`);
    return aggregate;
  }

  async function handleUpdateAggregate(aggregateId: number, payload: AggregateUpdateRequest): Promise<Aggregate> {
    if (!canOperate) {
      throw new Error("Редактирование агрегатов доступно инженеру или администратору.");
    }

    const aggregate = await updateAggregate(aggregateId, payload);
    const nextData = await loadAppData();
    setData(nextData);
    setNotice(`Агрегат ${aggregate.serial_number} обновлен.`);
    return aggregate;
  }

  async function handleDeleteAggregate(aggregateId: number): Promise<void> {
    if (!canAdmin) {
      throw new Error("Удаление агрегатов доступно только администратору.");
    }

    await deleteAggregate(aggregateId);
    const nextData = await loadAppData();
    setData(nextData);
    setNotice("Агрегат удален из базы.");
  }

  async function handleDeleteAircraft(aircraftId: number): Promise<void> {
    if (!canAdmin) {
      throw new Error("Удаление воздушных судов доступно только администратору.");
    }

    await deleteAircraft(aircraftId);
    const nextData = await loadAppData();
    setData(nextData);
    setNotice("Борт удален из базы.");
  }

  async function handleActionSubmit(values: ActionSubmitValues) {
    if (!pendingAction || !alertDetail || !currentUser || !canOperate) {
      return;
    }

    if (!pendingAction.target_status) {
      setActionError("Backend не передал целевой статус для этого действия.");
      return;
    }

    try {
      setIsActionSubmitting(true);
      setActionError(null);
      setError(null);

      const response = await executeOperationAction({
        action_type: pendingAction.action_type,
        source_id: alertDetail.alert.source_id,
        target_status: pendingAction.target_status,
        actor: currentUser.full_name ?? currentUser.username,
        comment: cleanOptional(values.comment),
        result: cleanOptional(values.result),
        completed_date: cleanOptional(values.completedDate),
      });
      const nextData = await loadAppData();

      setAlertDetail(response.alert_detail);
      setSelectedAlert(response.alert_detail.alert);
      setData(nextData);
      setPendingAction(null);
      setNotice("Статус обновлён, событие записано в журнал аудита.");
    } catch (submitError) {
      setActionError(getErrorMessage(submitError, "Не удалось выполнить действие"));
    } finally {
      setIsActionSubmitting(false);
    }
  }

  async function handleLogin(username: string, password: string) {
    try {
      setIsAuthSubmitting(true);
      setAuthError(null);
      const response = await loginRequest(username, password);
      window.localStorage.setItem(authStorageKey, response.access_token);
      setApiAuthToken(response.access_token);
      setStoredAuthToken(response.access_token);
      setCurrentUser(response.user);
      setNotice(`Вход выполнен: ${response.user.full_name ?? response.user.username}.`);
    } catch (loginError) {
      setAuthError(getErrorMessage(loginError, "Не удалось войти в систему"));
    } finally {
      setIsAuthSubmitting(false);
    }
  }

  function handleLogout() {
    window.localStorage.removeItem(authStorageKey);
    setApiAuthToken(null);
    setStoredAuthToken(null);
    setCurrentUser(null);
    setSelectedAlert(null);
    setAlertDetail(null);
    setNotice(null);
    setError(null);
  }

  if (isAuthLoading) {
    return <AuthShell message="Проверяем сессию..." />;
  }

  if (!currentUser) {
    return (
      <LoginPage
        error={authError}
        isSubmitting={isAuthSubmitting}
        onSubmit={handleLogin}
      />
    );
  }

  const page = renderPage({
    activePage,
    data,
    alertDetail,
    isDetailLoading,
    isLoading,
    selectedAlert,
    aiExplanation,
    savedAiExplanations,
    selectedSavedAiExplanation,
    onActionSelect: handleActionSelect,
    onAiExplain: handleAiExplainOpen,
    onSavedAiSelect: setSelectedSavedAiExplanation,
    onOpenAlertsPage: () => handleNavigate("alerts"),
    onSelectAlert: handleSelectAlert,
    onTaskStatusChange: handleTaskStatusChange,
    onTaskCreate: handleTaskCreateOpen,
    onSavePrediction: handleSaveAggregatePrediction,
    onCreateAircraft: handleCreateAircraft,
    onUpdateAircraft: handleUpdateAircraft,
    onDeleteAircraft: handleDeleteAircraft,
    onCreateFlight: handleCreateFlight,
    onUpdateFlight: handleUpdateFlight,
    onDeleteFlight: handleDeleteFlight,
    onCreateAggregate: handleCreateAggregate,
    onUpdateAggregate: handleUpdateAggregate,
    onDeleteAggregate: handleDeleteAggregate,
    taskWorkflowError,
    updatingTaskId,
    canOperate,
    canAdmin,
    currentUser,
  });

  return (
    <div className="app-frame">
      <AppNavigation
        activePage={activePage}
        currentUser={currentUser}
        onLogout={handleLogout}
        onNavigate={handleNavigate}
        systemStatus={data.systemStatus}
      />

      <main className="app-shell">
        <div className="ambient ambient-one" />
        <div className="ambient ambient-two" />

        {error ? <div className="error-card">{error}</div> : null}
        {notice ? <div className="success-card">{notice}</div> : null}

        {page}

        <ActionDialog
          action={pendingAction}
          alertTitle={alertDetail?.alert.title ?? null}
          error={actionError}
          isSubmitting={isActionSubmitting}
          onClose={() => setPendingAction(null)}
          onSubmit={handleActionSubmit}
        />

        <AiDialog
          alertTitle={alertDetail?.alert.title ?? null}
          error={aiError}
          isOpen={isAiDialogOpen}
          isSubmitting={isAiSubmitting}
          onClose={() => setIsAiDialogOpen(false)}
          onSubmit={handleAiSubmit}
        />

        <TaskDialog
          defaultDescription={buildTaskDefaultDescription(
            alertDetail,
            aiExplanation,
            selectedSavedAiExplanation,
          )}
          defaultPriority={buildTaskDefaultPriority(alertDetail)}
          defaultTitle={buildTaskDefaultTitle(alertDetail)}
          error={taskError}
          isOpen={isTaskDialogOpen}
          isSubmitting={isTaskSubmitting}
          onClose={() => setIsTaskDialogOpen(false)}
          onSubmit={handleTaskSubmit}
        />

        <TaskCompletionDialog
          error={taskCompletionError}
          isSubmitting={isTaskCompletionSubmitting}
          onClose={() => setTaskCompletionTarget(null)}
          onSubmit={handleTaskComplete}
          task={taskCompletionTarget}
        />
      </main>
    </div>
  );
}

function renderPage({
  activePage,
  data,
  alertDetail,
  isDetailLoading,
  isLoading,
  selectedAlert,
  aiExplanation,
  savedAiExplanations,
  selectedSavedAiExplanation,
  onActionSelect,
  onAiExplain,
  onSavedAiSelect,
  onOpenAlertsPage,
  onSelectAlert,
  onTaskStatusChange,
  onTaskCreate,
  onSavePrediction,
  onCreateAircraft,
  onUpdateAircraft,
  onDeleteAircraft,
  onCreateFlight,
  onUpdateFlight,
  onDeleteFlight,
  onCreateAggregate,
  onUpdateAggregate,
  onDeleteAggregate,
  taskWorkflowError,
  updatingTaskId,
  canOperate,
  canAdmin,
  currentUser,
}: {
  activePage: PageKey;
  data: AppState;
  alertDetail: OperationAlertDetail | null;
  isDetailLoading: boolean;
  isLoading: boolean;
  selectedAlert: OperationAlert | null;
  aiExplanation: OperationAlertExplanationResponse | null;
  savedAiExplanations: AiExplanation[];
  selectedSavedAiExplanation: AiExplanation | null;
  onActionSelect: (action: AvailableAction) => void;
  onAiExplain: () => void;
  onSavedAiSelect: (explanation: AiExplanation) => void;
  onOpenAlertsPage: () => void;
  onSelectAlert: (alert: OperationAlert) => void;
  onTaskStatusChange: (task: Task, status: string) => void;
  onTaskCreate: () => void;
  onSavePrediction: (aggregateId: number) => Promise<AggregatePrediction>;
  onCreateAircraft: (payload: AircraftCreateRequest) => Promise<Aircraft>;
  onUpdateAircraft: (aircraftId: number, payload: AircraftUpdateRequest) => Promise<Aircraft>;
  onDeleteAircraft: (aircraftId: number) => Promise<void>;
  onCreateFlight: (payload: FlightCreateRequest) => Promise<Flight>;
  onUpdateFlight: (flightId: number, payload: FlightUpdateRequest) => Promise<Flight>;
  onDeleteFlight: (flightId: number) => Promise<void>;
  onCreateAggregate: (payload: AggregateCreateRequest) => Promise<Aggregate>;
  onUpdateAggregate: (aggregateId: number, payload: AggregateUpdateRequest) => Promise<Aggregate>;
  onDeleteAggregate: (aggregateId: number) => Promise<void>;
  taskWorkflowError: string | null;
  updatingTaskId: number | null;
  canOperate: boolean;
  canAdmin: boolean;
  currentUser: User;
}) {
  if (activePage === "alerts") {
    return (
      <AlertsPage
        alertDetail={alertDetail}
        aiExplanation={aiExplanation}
        alerts={data.alerts}
        isDetailLoading={isDetailLoading}
        isLoading={isLoading}
        savedAiExplanations={savedAiExplanations}
        selectedSavedAiExplanation={selectedSavedAiExplanation}
        onAiExplain={onAiExplain}
        onActionSelect={onActionSelect}
        onSavedAiSelect={onSavedAiSelect}
        onSelectAlert={onSelectAlert}
        onTaskCreate={onTaskCreate}
        canOperate={canOperate}
        selectedAlert={selectedAlert}
      />
    );
  }

  if (activePage === "tasks") {
    return (
      <TasksPage
        auditLogs={data.auditLogs}
        error={taskWorkflowError}
        canOperate={canOperate}
        onStatusChange={onTaskStatusChange}
        tasks={data.tasks}
        updatingTaskId={updatingTaskId}
      />
    );
  }

  if (activePage === "fleet") {
    return (
      <FleetPage
        aggregates={data.aggregates}
        aircraft={data.aircraft}
        canAdmin={canAdmin}
        canOperate={canOperate}
        flights={data.flights}
        onCreateAggregate={onCreateAggregate}
        onCreateAircraft={onCreateAircraft}
        onCreateFlight={onCreateFlight}
        onDeleteAggregate={onDeleteAggregate}
        onDeleteAircraft={onDeleteAircraft}
        onDeleteFlight={onDeleteFlight}
        onUpdateAggregate={onUpdateAggregate}
        onUpdateAircraft={onUpdateAircraft}
        onUpdateFlight={onUpdateFlight}
      />
    );
  }

  if (activePage === "analytics") {
    return (
        <AnalyticsPage
          aggregates={data.aggregates}
          fetchAnalysisResults={fetchAggregateAnalysisResults}
          fetchDegradationChart={fetchAggregateDegradationChart}
          fetchTelemetry={fetchAggregateTelemetry}
          canOperate={canOperate}
        predictionAttention={data.predictionAttention}
        predictionQuality={data.predictionQuality}
        savePrediction={onSavePrediction}
      />
    );
  }

  if (activePage === "about") {
    return <AboutPage currentUser={currentUser} />;
  }

  return (
    <DashboardPage
      aircraft={data.aircraft}
      aggregates={data.aggregates}
      alerts={data.alerts}
      flightsCount={data.analyticsSummary?.flights_count ?? 0}
      isLoading={isLoading}
      onOpenAlertsPage={onOpenAlertsPage}
      onSelectAlert={onSelectAlert}
      predictionQuality={data.predictionQuality}
      selectedAlert={selectedAlert}
      summary={data.dashboard?.summary ?? null}
      systemStatus={data.systemStatus}
      tasks={data.tasks}
    />
  );
}

async function loadAppData(): Promise<LoadedAppState> {
  const [
    systemStatus,
    dashboard,
    alerts,
    aircraft,
    aggregates,
    flights,
    analyticsSummary,
    predictionQuality,
    predictionAttention,
    auditLogs,
    tasks,
    aiExplanations,
  ] = await Promise.all([
    fetchSystemStatus(),
    fetchOperationDashboard(6),
    fetchOperationAlerts(200),
    fetchAircraft(200),
    fetchAggregates(300),
    fetchFlights(200),
    fetchAnalyticsSummary(),
    fetchPredictionQuality(),
    fetchPredictionAttention(20),
    fetchAuditLogs(50),
    fetchTasks(100),
    fetchRecentAiExplanations(200),
  ]);

  const attentionQueueAlerts = selectAttentionQueueAlerts(alerts, undefined, aiExplanations);

  return {
    systemStatus,
    dashboard,
    alerts: attentionQueueAlerts,
    aircraft,
    aggregates,
    flights,
    analyticsSummary,
    predictionQuality,
    predictionAttention,
    auditLogs,
    tasks,
  };
}

function buildTaskDefaultTitle(alertDetail: OperationAlertDetail | null) {
  if (!alertDetail) {
    return "";
  }

  return `Проверить сигнал: ${alertDetail.alert.title}`;
}

function buildTaskDefaultDescription(
  alertDetail: OperationAlertDetail | null,
  aiExplanation: OperationAlertExplanationResponse | null,
  savedAiExplanation: AiExplanation | null,
) {
  if (!alertDetail) {
    return "";
  }

  aiExplanation = aiExplanation ?? savedAiExplanationToResponse(savedAiExplanation);
  const parts = [
    `Индекс риска: ${alertDetail.alert.risk_score}/100.`,
    alertDetail.alert.description,
    aiExplanation?.answer ? `AI-разбор:\n${aiExplanation.answer}` : "",
  ].filter(Boolean);

  return parts.join("\n\n");
}

function buildTaskDefaultPriority(alertDetail: OperationAlertDetail | null) {
  const riskScore = alertDetail?.alert.risk_score ?? 0;

  if (riskScore >= 85) {
    return "Критический";
  }
  if (riskScore >= 60) {
    return "Высокий";
  }
  if (riskScore >= 35) {
    return "Средний";
  }
  return "Низкий";
}

function savedAiExplanationToResponse(
  explanation: AiExplanation | null,
): OperationAlertExplanationResponse | null {
  if (!explanation) {
    return null;
  }

  return {
    ai_explanation_id: explanation.ai_explanation_id,
    source_table: explanation.source_table,
    source_id: explanation.source_id,
    alert_type: explanation.alert_type ?? "",
    severity: explanation.severity ?? "",
    answer: explanation.answer,
    prompt: null,
    dry_run: false,
    gigachat_configured: true,
  };
}

function cleanOptional(value: string | null | undefined) {
  if (value === null || value === undefined) {
    return undefined;
  }
  const cleaned = value.trim();
  return cleaned ? cleaned : undefined;
}

function getPageFromHash(): PageKey {
  const rawHash = window.location.hash.replace("#", "");
  if (rawHash === "aggregates") {
    return "fleet";
  }
  if (rawHash === "audit") {
    return "tasks";
  }

  const hash = rawHash as PageKey;
  return pageKeys.includes(hash) ? hash : "dashboard";
}

function buildTaskCompletionNotice(sourceResolution: string, taskId: number) {
  if (sourceResolution === "close_failure") {
    return `Задача №${taskId} завершена, связанный отказ переведен в статус "Закрыт".`;
  }
  return `Задача №${taskId} завершена, исходное событие оставлено без автоматического закрытия.`;
}

function AuthShell({ message }: { message: string }) {
  return (
    <main className="login-shell">
      <section className="login-card">
        <p className="eyebrow">IAM access</p>
        <h1>{message}</h1>
      </section>
    </main>
  );
}

function LoginPage({
  error,
  isSubmitting,
  onSubmit,
}: {
  error: string | null;
  isSubmitting: boolean;
  onSubmit: (username: string, password: string) => Promise<void>;
}) {
  const [username, setUsername] = useState("engineer");
  const [password, setPassword] = useState("engineer123");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await onSubmit(username, password);
  }

  return (
    <main className="login-shell">
      <div className="ambient ambient-one" />
      <div className="ambient ambient-two" />
      <form className="login-card" onSubmit={handleSubmit}>
        <p className="eyebrow">IAM access</p>
        <h1>Вход в систему мониторинга</h1>
        <p>
          Роли разделяют режимы работы: наблюдатель читает данные, инженер выполняет
          workflow, администратор управляет доступом.
        </p>

        {error ? <div className="error-card login-error">{error}</div> : null}

        <label className="form-field">
          <span>Логин</span>
          <input
            autoComplete="username"
            onChange={(event) => setUsername(event.target.value)}
            value={username}
          />
        </label>
        <label className="form-field">
          <span>Пароль</span>
          <input
            autoComplete="current-password"
            onChange={(event) => setPassword(event.target.value)}
            type="password"
            value={password}
          />
        </label>

        <button className="primary-button" disabled={isSubmitting} type="submit">
          {isSubmitting ? "Входим..." : "Войти"}
        </button>

        <div className="login-demo-users">
          <span>demo: viewer/viewer123</span>
          <span>engineer/engineer123</span>
          <span>admin/admin123</span>
        </div>
      </form>
    </main>
  );
}

function hasMinRole(user: User, minRole: User["role"]) {
  return roleRank[user.role] >= roleRank[minRole];
}

function getErrorMessage(error: unknown, fallback: string) {
  return error instanceof Error ? error.message : fallback;
}
