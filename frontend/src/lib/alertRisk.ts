import type { OperationAlert } from "../types";

export type AlertRiskFilter = "all" | "critical" | "warning" | "info";
export type AlertRiskTone = "critical" | "warning" | "info";
type AlertSource = Pick<OperationAlert, "source_table" | "source_id">;

export const criticalAlertRiskThreshold = 90;
export const warningAlertRiskThreshold = 65;
export const attentionQueueLimit = 76;

const attentionQueueTargetShare: Record<AlertRiskTone, number> = {
  critical: 0.34,
  warning: 0.5,
  info: 0.16,
};

export function alertRiskTone(alert: OperationAlert): AlertRiskTone {
  const riskScore = alert.risk_score ?? 0;

  if (riskScore >= criticalAlertRiskThreshold) {
    return "critical";
  }
  if (riskScore >= warningAlertRiskThreshold) {
    return "warning";
  }
  return "info";
}

export function matchesAlertRiskFilter(alert: OperationAlert, filter: AlertRiskFilter) {
  return filter === "all" || alertRiskTone(alert) === filter;
}

export function selectAttentionQueueAlerts(
  alerts: OperationAlert[],
  limit = attentionQueueLimit,
  preservedSources: AlertSource[] = [],
): OperationAlert[] {
  if (alerts.length <= limit) {
    return alerts;
  }

  const indexedAlerts = alerts.map((alert, index) => ({ alert, index }));
  const groups: Record<AlertRiskTone, typeof indexedAlerts> = {
    critical: [],
    warning: [],
    info: [],
  };

  indexedAlerts.forEach((item) => {
    groups[alertRiskTone(item.alert)].push(item);
  });

  const selected = new Map<string, (typeof indexedAlerts)[number]>();
  const targetCounts = allocateTargetCounts(limit);
  const preservedKeys = new Set(preservedSources.map(alertKey));

  indexedAlerts.forEach((item) => {
    if (preservedKeys.has(alertKey(item.alert))) {
      selected.set(alertKey(item.alert), item);
    }
  });

  (Object.keys(targetCounts) as AlertRiskTone[]).forEach((tone) => {
    const alreadySelectedInTone = [...selected.values()].filter(
      (item) => alertRiskTone(item.alert) === tone,
    ).length;
    let remaining = Math.max(targetCounts[tone] - alreadySelectedInTone, 0);

    for (const item of groups[tone]) {
      if (remaining <= 0) {
        break;
      }
      if (!selected.has(alertKey(item.alert))) {
        selected.set(alertKey(item.alert), item);
        remaining -= 1;
      }
    }
  });

  if (selected.size < limit) {
    indexedAlerts.forEach((item) => {
      if (selected.size < limit) {
        selected.set(alertKey(item.alert), item);
      }
    });
  }

  return [...selected.values()]
    .sort((left, right) => left.index - right.index)
    .slice(0, limit)
    .map((item) => item.alert);
}

function allocateTargetCounts(limit: number): Record<AlertRiskTone, number> {
  const critical = Math.round(limit * attentionQueueTargetShare.critical);
  const info = Math.round(limit * attentionQueueTargetShare.info);
  return {
    critical,
    warning: limit - critical - info,
    info,
  };
}

function alertKey(source: AlertSource) {
  return `${source.source_table}:${source.source_id}`;
}
