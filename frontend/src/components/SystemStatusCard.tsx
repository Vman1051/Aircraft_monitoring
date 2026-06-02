import { labelFor } from "../lib/format";
import type { SystemStatus } from "../types";

export function SystemStatusCard({
  status,
  isLoading,
}: {
  status: SystemStatus | null;
  isLoading: boolean;
}) {
  if (isLoading) {
    return <div className="system-card skeleton-block" />;
  }

  const overall = status?.overall_status ?? "unknown";

  return (
    <aside className="system-card">
      <div className="system-card-top">
        <span className={`status-dot status-${overall}`} />
        <span>{labelFor(overall)}</span>
      </div>
      <strong>{status?.app_version ?? "0.1.0"}</strong>
      <p>База: {labelFor(status?.database.status ?? "unknown")}</p>
      <p>GigaChat: {labelFor(status?.gigachat.status ?? "unknown")}</p>
      <p>ML-RUL: {labelFor(status?.prediction_model.status ?? "unknown")}</p>
      <p>ML-деградация: {labelFor(status?.degradation_model.status ?? "unknown")}</p>
    </aside>
  );
}
