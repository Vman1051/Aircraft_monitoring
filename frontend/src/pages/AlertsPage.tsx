import { useState } from "react";

import { AlertsPanel } from "../components/AlertsPanel";
import { DetailPanel } from "../components/DetailPanel";
import type {
  AiExplanation,
  AvailableAction,
  OperationAlert,
  OperationAlertDetail,
  OperationAlertExplanationResponse,
} from "../types";

const severityFilters = [
  { value: "all", label: "Все" },
  { value: "critical", label: "Критичные" },
  { value: "warning", label: "Предупреждения" },
  { value: "info", label: "Инфо" },
];

export function AlertsPage({
  alerts,
  selectedAlert,
  alertDetail,
  aiExplanation,
  savedAiExplanations,
  selectedSavedAiExplanation,
  isLoading,
  isDetailLoading,
  onSelectAlert,
  onActionSelect,
  onAiExplain,
  onSavedAiSelect,
  onTaskCreate,
  canOperate,
}: {
  alerts: OperationAlert[];
  selectedAlert: OperationAlert | null;
  alertDetail: OperationAlertDetail | null;
  aiExplanation: OperationAlertExplanationResponse | null;
  savedAiExplanations: AiExplanation[];
  selectedSavedAiExplanation: AiExplanation | null;
  isLoading: boolean;
  isDetailLoading: boolean;
  onSelectAlert: (alert: OperationAlert) => void;
  onActionSelect: (action: AvailableAction) => void;
  onAiExplain: () => void;
  onSavedAiSelect: (explanation: AiExplanation) => void;
  onTaskCreate: () => void;
  canOperate: boolean;
}) {
  const [severityFilter, setSeverityFilter] = useState("all");
  const filteredAlerts =
    severityFilter === "all"
      ? alerts
      : alerts.filter((alert) => alert.severity === severityFilter);

  return (
    <>
      <PageHeader
        eyebrow="Сигналы"
        title="Полная очередь внимания"
      />

      <div className="filter-row">
        {severityFilters.map((filter) => (
          <button
            className={`filter-chip ${severityFilter === filter.value ? "filter-chip-active" : ""}`}
            key={filter.value}
            onClick={() => setSeverityFilter(filter.value)}
            type="button"
          >
            {filter.label}
          </button>
        ))}
      </div>

      <section className="alerts-workspace">
        <AlertsPanel
          alerts={filteredAlerts}
          className="alerts-panel-full"
          eyebrow="Список"
          isLoading={isLoading}
          onSelectAlert={onSelectAlert}
          selectedAlert={selectedAlert}
          title="Сигналы"
        />
        <DetailPanel
          aiExplanation={aiExplanation}
          detail={alertDetail}
          isLoading={isDetailLoading}
          savedAiExplanations={savedAiExplanations}
          selectedSavedAiExplanation={selectedSavedAiExplanation}
          onAiExplain={onAiExplain}
          onActionSelect={onActionSelect}
          onSavedAiSelect={onSavedAiSelect}
          onTaskCreate={onTaskCreate}
          canOperate={canOperate}
          selectedAlert={selectedAlert}
        />
      </section>
    </>
  );
}

function PageHeader({
  eyebrow,
  title,
}: {
  eyebrow: string;
  title: string;
}) {
  return (
    <section className="page-header">
      <p className="eyebrow">{eyebrow}</p>
      <h1>{title}</h1>
    </section>
  );
}
