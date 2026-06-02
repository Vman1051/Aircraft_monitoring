import { formatDate } from "../lib/format";
import type { AuditLog } from "../types";

export function AuditPage({ logs }: { logs: AuditLog[] }) {
  return (
    <>
      <section className="page-header">
        <p className="eyebrow">Журнал</p>
        <h1>История действий</h1>
      </section>

      <section className="list-panel">
        <div className="panel-heading compact">
          <div>
            <p className="eyebrow">Audit trail</p>
            <h2>Последние записи</h2>
          </div>
          <span className="count-chip">{logs.length}</span>
        </div>

        {logs.length ? (
          logs.map((log) => (
            <article className="audit-card" key={log.audit_id}>
              <div>
                <strong>{log.entity_type} #{log.entity_id}</strong>
                <p>{log.action}: {log.old_value ?? "-"} → {log.new_value ?? "-"}</p>
              </div>
              <small>{log.actor ?? "system"} · {formatDate(log.created_at)}</small>
            </article>
          ))
        ) : (
          <p className="muted">Журнал пока пуст. Он начнёт заполняться после workflow-действий.</p>
        )}
      </section>
    </>
  );
}
