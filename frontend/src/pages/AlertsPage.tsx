import { type CSSProperties, useEffect, useRef, useState } from "react";

import { AlertsPanel } from "../components/AlertsPanel";
import { DetailPanel } from "../components/DetailPanel";
import { type AlertRiskFilter, matchesAlertRiskFilter } from "../lib/alertRisk";
import type {
  AiExplanation,
  AvailableAction,
  OperationAlert,
  OperationAlertDetail,
  OperationAlertExplanationResponse,
} from "../types";

const riskFilters: { value: AlertRiskFilter; label: string }[] = [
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
  const [riskFilter, setRiskFilter] = useState<AlertRiskFilter>("all");
  const detailPanelRef = useRef<HTMLDivElement>(null);
  const [detailPanelHeight, setDetailPanelHeight] = useState<number | null>(null);
  const filteredAlerts =
    riskFilter === "all"
      ? alerts
      : alerts.filter((alert) => matchesAlertRiskFilter(alert, riskFilter));
  const syncedListStyle = detailPanelHeight
    ? ({ "--detail-panel-height": `${detailPanelHeight}px` } as CSSProperties)
    : undefined;

  useEffect(() => {
    const node = detailPanelRef.current;
    if (!node) {
      return;
    }

    const updateHeight = () => {
      const nextHeight = Math.ceil(node.getBoundingClientRect().height);
      setDetailPanelHeight((currentHeight) => (
        currentHeight === nextHeight ? currentHeight : nextHeight
      ));
    };

    updateHeight();
    const observer = new ResizeObserver(updateHeight);
    observer.observe(node);
    window.addEventListener("resize", updateHeight);

    return () => {
      observer.disconnect();
      window.removeEventListener("resize", updateHeight);
    };
  }, []);

  return (
    <>
      <PageHeader
        eyebrow="Сигналы"
        title="Полная очередь внимания"
      />

      <div className="filter-row">
        {riskFilters.map((filter) => (
          <button
            className={`filter-chip ${riskFilter === filter.value ? "filter-chip-active" : ""}`}
            key={filter.value}
            onClick={() => setRiskFilter(filter.value)}
            type="button"
          >
            {filter.label}
          </button>
        ))}
      </div>

      <section className="alerts-workspace">
        <div className="alerts-list-sync" style={syncedListStyle}>
        <AlertsPanel
          alerts={filteredAlerts}
          className="alerts-panel-full"
          eyebrow="Список"
          isLoading={isLoading}
          onSelectAlert={onSelectAlert}
          selectedAlert={selectedAlert}
          title="Сигналы"
        />
        </div>
        <div className="alerts-detail-sync-target" ref={detailPanelRef}>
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
        </div>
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
