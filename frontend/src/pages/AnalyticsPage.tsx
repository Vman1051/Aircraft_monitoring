import { useEffect, useState } from "react";

import { formatDate } from "../lib/format";
import type {
  Aggregate,
  AggregatePrediction,
  AnalysisResult,
  DegradationChart,
  PredictionAttentionItem,
  PredictionQuality,
  TelemetryRecord,
} from "../types";

type SensorKey =
  | "sensor_2"
  | "sensor_3"
  | "sensor_4"
  | "sensor_7"
  | "sensor_11"
  | "sensor_12"
  | "sensor_15"
  | "sensor_20"
  | "sensor_21";

type ChartPoint = {
  x: number;
  y: number;
};

type ChartVariant = "line" | "riskTrend";

type SensorContribution = {
  key: SensorKey;
  label: string;
  value: number;
};

type RulHistoryItem = {
  analysisId: number;
  cycle: number;
  predictedRul: number;
  predictionError: number | null;
  status: string | null;
  modelName: string | null;
  modelVersion: string | null;
};

type SensorOption = {
  key: SensorKey;
  label: string;
  description: string;
};

const sensorOptions: SensorOption[] = [
  { key: "sensor_2", label: "T24", description: "температурный канал" },
  { key: "sensor_3", label: "T30", description: "температура компрессора" },
  { key: "sensor_4", label: "T50", description: "температура турбины" },
  { key: "sensor_7", label: "P30", description: "давление компрессора" },
  { key: "sensor_11", label: "Ps30", description: "статическое давление" },
  { key: "sensor_12", label: "phi", description: "расход/режим" },
  { key: "sensor_15", label: "BPR", description: "байпасный контур" },
  { key: "sensor_20", label: "W31", description: "расход воздуха" },
  { key: "sensor_21", label: "W32", description: "расход воздуха" },
];

const degradationSensorDirections: Record<SensorKey, 1 | -1> = {
  sensor_2: 1,
  sensor_3: 1,
  sensor_4: 1,
  sensor_7: -1,
  sensor_11: 1,
  sensor_12: -1,
  sensor_15: 1,
  sensor_20: -1,
  sensor_21: -1,
};

const BASELINE_WINDOW_SIZE = 20;

export function AnalyticsPage({
  predictionAttention,
  predictionQuality,
  aggregates,
  fetchTelemetry,
  fetchAnalysisResults,
  fetchDegradationChart,
  savePrediction,
  canOperate,
}: {
  predictionAttention: PredictionAttentionItem[];
  predictionQuality: PredictionQuality | null;
  aggregates: Aggregate[];
  fetchTelemetry: (aggregateId: number, limit?: number) => Promise<TelemetryRecord[]>;
  fetchAnalysisResults: (aggregateId: number, limit?: number) => Promise<AnalysisResult[]>;
  fetchDegradationChart: (
    aggregateId: number,
    pointsCount?: number,
    cycleNumber?: number,
  ) => Promise<DegradationChart>;
  savePrediction: (aggregateId: number) => Promise<AggregatePrediction>;
  canOperate: boolean;
}) {
  const [selectedAggregateId, setSelectedAggregateId] = useState<number | null>(null);
  const [selectedSensor, setSelectedSensor] = useState<SensorKey>("sensor_4");
  const [telemetry, setTelemetry] = useState<TelemetryRecord[]>([]);
  const [analysisResults, setAnalysisResults] = useState<AnalysisResult[]>([]);
  const [degradationChart, setDegradationChart] = useState<DegradationChart | null>(null);
  const [isTelemetryLoading, setIsTelemetryLoading] = useState(false);
  const [isPredictionSaving, setIsPredictionSaving] = useState(false);
  const [telemetryError, setTelemetryError] = useState<string | null>(null);
  const [predictionActionMessage, setPredictionActionMessage] = useState<string | null>(null);
  const [predictionActionError, setPredictionActionError] = useState<string | null>(null);

  const telemetryAggregates = aggregates.filter((item) => item.source_unit_number !== null);
  const selectedAggregate = telemetryAggregates.find((item) => item.aggregate_id === selectedAggregateId) ?? null;
  const latestAnalysis = [...analysisResults].sort(compareAnalysisByNewest)[0] ?? null;

  useEffect(() => {
    const attentionAggregateId = predictionAttention.find((item) =>
      telemetryAggregates.some((aggregate) => aggregate.aggregate_id === item.aggregate_id),
    )?.aggregate_id;
    const fallbackAggregateId = telemetryAggregates[0]?.aggregate_id ?? null;
    const nextAggregateId = attentionAggregateId ?? fallbackAggregateId;
    const selectedStillExists = telemetryAggregates.some((item) => item.aggregate_id === selectedAggregateId);

    if (nextAggregateId !== null && !selectedStillExists) {
      setSelectedAggregateId(nextAggregateId);
    }
  }, [aggregates, predictionAttention, selectedAggregateId]);

  useEffect(() => {
    if (selectedAggregateId === null) {
      setTelemetry([]);
      setAnalysisResults([]);
      setDegradationChart(null);
      return;
    }

    const aggregateId = selectedAggregateId;
    let ignore = false;

    async function loadTelemetryLab() {
      try {
        setIsTelemetryLoading(true);
        setTelemetryError(null);
        const [nextTelemetry, nextAnalysisResults] = await Promise.all([
          fetchTelemetry(aggregateId, 500),
          fetchAnalysisResults(aggregateId, 100),
        ]);
        const forecastCycle = getLatestAnalysisCycle(nextAnalysisResults);
        const nextDegradationChart = await fetchDegradationChart(aggregateId, 14, forecastCycle)
          .catch(() => null);

        if (!ignore) {
          setTelemetry(nextTelemetry);
          setAnalysisResults(nextAnalysisResults);
          setDegradationChart(nextDegradationChart);
        }
      } catch (error) {
        if (!ignore) {
          setTelemetryError(error instanceof Error ? error.message : "Не удалось загрузить телеметрию");
        }
      } finally {
        if (!ignore) {
          setIsTelemetryLoading(false);
        }
      }
    }

    void loadTelemetryLab();

    return () => {
      ignore = true;
    };
  }, [fetchAnalysisResults, fetchDegradationChart, fetchTelemetry, selectedAggregateId]);

  async function handleSavePrediction() {
    if (selectedAggregateId === null) {
      return;
    }

    try {
      setIsPredictionSaving(true);
      setPredictionActionError(null);
      setPredictionActionMessage(null);
      const prediction = await savePrediction(selectedAggregateId);
      const nextAnalysisResults = await fetchAnalysisResults(selectedAggregateId, 100);
      const forecastCycle = getLatestAnalysisCycle(nextAnalysisResults);
      const nextDegradationChart = await fetchDegradationChart(selectedAggregateId, 14, forecastCycle)
        .catch(() => null);

      setAnalysisResults(nextAnalysisResults);
      setDegradationChart(nextDegradationChart);
      setPredictionActionMessage(buildPredictionActionMessage(prediction));
    } catch (error) {
      setPredictionActionError(error instanceof Error ? error.message : "Не удалось сохранить прогноз");
    } finally {
      setIsPredictionSaving(false);
    }
  }

  const sensorPoints = buildTelemetryPoints(telemetry, selectedSensor);
  const degradationPoints = buildDegradationIndexPoints(telemetry);
  const sensorContributions = buildLatestSensorContributions(telemetry);
  const rulHistory = buildRulHistory(analysisResults);
  const latestTelemetry = telemetry.at(-1) ?? null;
  const latestSensorValue = latestTelemetry ? toNumber(latestTelemetry[selectedSensor]) : null;
  const latestDegradationIndex = degradationPoints.at(-1)?.y ?? null;
  const cycleRange = buildCycleRange(telemetry);
  const topPredictionAttention = predictionAttention.slice(0, 6);

  return (
    <>
      <section className="page-header">
        <p className="eyebrow">Аналитика</p>
        <h1>Аналитика RUL и телеметрии</h1>
      </section>

      <PredictionQualityPanel quality={predictionQuality} />

      <section className="telemetry-lab-panel">
        <div className="telemetry-lab-header">
          <div>
            <p className="eyebrow">FD001 telemetry lab</p>
            <h2>Тренды агрегата по циклам</h2>
          </div>

          <label className="telemetry-select">
            <span>Агрегат</span>
            <select
              disabled={!telemetryAggregates.length}
              value={selectedAggregateId ?? ""}
              onChange={(event) => setSelectedAggregateId(Number(event.target.value))}
            >
              {telemetryAggregates.map((aggregate) => (
                <option key={aggregate.aggregate_id} value={aggregate.aggregate_id}>
                  {aggregate.serial_number} · unit {aggregate.source_unit_number}
                </option>
              ))}
            </select>
          </label>
        </div>

        {predictionActionMessage ? <div className="success-card">{predictionActionMessage}</div> : null}
        {predictionActionError ? <div className="error-card">{predictionActionError}</div> : null}

        <div className="telemetry-lab-layout">
          {telemetryError ? <div className="error-card telemetry-lab-wide">{telemetryError}</div> : null}

          <aside className="telemetry-context-card telemetry-context-panel">
            <div className="telemetry-context-main">
              <p className="eyebrow">Контекст</p>
              <h3>{selectedAggregate?.serial_number ?? "Нет агрегата с телеметрией"}</h3>
              <p>
                {selectedAggregate
                  ? `${selectedAggregate.aggregate_type} · ${selectedAggregate.position ?? "позиция не указана"}`
                  : "Для графиков нужен агрегат, связанный с FD001 unit_number."}
              </p>

              <div className="telemetry-stat-grid">
                <span>
                  <strong>{telemetry.length}</strong>
                  записей
                </span>
                <span>
                  <strong>{cycleRange}</strong>
                  циклы
                </span>
                <span>
                  <strong>{latestSensorValue !== null ? formatNumeric(latestSensorValue) : "-"}</strong>
                  {selectedSensor}
                </span>
                <span>
                  <strong>{latestDegradationIndex !== null ? Math.round(latestDegradationIndex) : "-"}</strong>
                  индекс деградации
                </span>
              </div>

              <div className="prediction-action-card context-prediction-action">
                <button
                  className="primary-button"
                  disabled={selectedAggregateId === null || isPredictionSaving || !canOperate}
                  onClick={handleSavePrediction}
                  type="button"
                >
                  {isPredictionSaving ? "Расчёт..." : "Рассчитать и сохранить прогноз"}
                </button>
                <small>
                  {canOperate
                    ? "Сохраняет ML-прогноз по последнему циклу или показывает уже сохранённый результат."
                    : "Сохранение прогноза доступно инженеру или администратору."}
                </small>
              </div>
            </div>
          </aside>

          {isTelemetryLoading ? (
            <div className="chart-card skeleton-block telemetry-lab-wide" />
          ) : (
            <>
              <SensorTrendPanel
                emptyText="Нет телеметрии для выбранного агрегата."
                points={sensorPoints}
                selectedSensor={selectedSensor}
                subtitle={getSensorDescription(selectedSensor)}
              />

              <RulHistoryPanel
                degradationChart={degradationChart}
                items={rulHistory}
                latestAnalysis={latestAnalysis}
              />

              <ContributionBars
                items={sensorContributions}
                onSensorSelect={setSelectedSensor}
                selectedSensor={selectedSensor}
              />
            </>
          )}
        </div>
      </section>

      <section className="list-panel">
        <div className="panel-heading compact">
          <div>
            <p className="eyebrow">RUL attention</p>
            <h2>RUL на контроле</h2>
          </div>
          <span className="count-chip">
            {topPredictionAttention.length === predictionAttention.length
              ? predictionAttention.length
              : `${topPredictionAttention.length}/${predictionAttention.length}`}
          </span>
        </div>

        {topPredictionAttention.length ? (
          topPredictionAttention.map((item) => (
            <article className="prediction-card" key={item.analysis_id}>
              <div>
                <strong>{item.tail_number} · {item.serial_number}</strong>
                <p>{item.aggregate_type} · цикл {item.cycle_number}</p>
              </div>
              <div>
                <span className="big-number">{item.predicted_rul}</span>
                <small>{item.rul_status ?? "без статуса"} · {formatDate(item.created_at)}</small>
              </div>
            </article>
          ))
        ) : (
          <p className="muted">Нет прогнозов, требующих внимания.</p>
        )}
      </section>
    </>
  );
}

function PredictionQualityPanel({ quality }: { quality: PredictionQuality | null }) {
  const meanSignedError = quality?.mean_signed_error ?? null;
  const biasText = buildBiasText(meanSignedError);

  return (
    <section className="quality-panel">
      <div className="quality-heading">
        <div>
          <p className="eyebrow">ML quality</p>
          <h2>Качество ML-прогноза RUL</h2>
        </div>
        <span>{quality?.latest_evaluated_at ? formatDate(quality.latest_evaluated_at) : "нет оценки"}</span>
      </div>

      <div className="quality-grid">
        <QualityMetric
          label="MAE"
          value={formatCycles(quality?.mean_absolute_error ?? null)}
          hint="средняя абсолютная ошибка"
        />
        <QualityMetric
          label="Смещение"
          value={formatSignedCycles(meanSignedError)}
          hint={biasText}
        />
        <QualityMetric
          label="Оценено"
          value={`${quality?.evaluated_count ?? 0}/${quality?.predictions_count ?? 0}`}
          hint="прогнозов с prediction_error"
        />
        <QualityMetric
          label="Диапазон"
          value={formatErrorRange(quality)}
          hint="минимум и максимум ошибки"
        />
      </div>

      <div className="quality-bias-row">
        <span>
          <strong>{quality?.overestimated_count ?? 0}</strong>
          завысили RUL
        </span>
        <span>
          <strong>{quality?.underestimated_count ?? 0}</strong>
          занизили RUL
        </span>
        <span>
          <strong>{quality?.exact_count ?? 0}</strong>
          точных попаданий
        </span>
      </div>
    </section>
  );
}

function QualityMetric({
  label,
  value,
  hint,
}: {
  label: string;
  value: string;
  hint: string;
}) {
  return (
    <article className="quality-metric-card">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{hint}</small>
    </article>
  );
}

function buildPredictionActionMessage(prediction: AggregatePrediction) {
  const actionText = prediction.status === "existing"
    ? "ML-прогноз уже был сохранён ранее"
    : "ML-прогноз сохранён";
  const modelText = prediction.model_name
    ? `${prediction.model_name}${prediction.model_version ? ` ${prediction.model_version}` : ""}`
    : "модель не указана";
  const analysisText = prediction.analysis_id ? `, анализ #${prediction.analysis_id}` : "";

  return `${actionText}: RUL ${prediction.predicted_rul}, цикл ${prediction.cycle_number}${analysisText}. Модель: ${modelText}.`;
}

function getLatestAnalysisCycle(results: AnalysisResult[]) {
  return [...results].sort(compareAnalysisByNewest)[0]?.cycle_number;
}

function LineChart({
  title,
  subtitle,
  yLabel,
  points,
  tone,
  variant = "line",
  emptyText,
}: {
  title: string;
  subtitle: string;
  yLabel: string;
  points: ChartPoint[];
  tone: "amber" | "cyan";
  variant?: ChartVariant;
  emptyText: string;
}) {
  const chart = buildSvgChart(points, variant);

  return (
    <article className="chart-card">
      <div className="chart-heading">
        <div>
          <h3>{title}</h3>
          <p>{subtitle}</p>
        </div>
        <span>{yLabel}</span>
      </div>

      {chart ? (
        <svg className={`line-chart line-chart-${tone}`} viewBox="0 0 720 260" role="img">
          <defs>
            <linearGradient id={`chart-area-${tone}`} x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor="currentColor" stopOpacity="0.24" />
              <stop offset="100%" stopColor="currentColor" stopOpacity="0" />
            </linearGradient>
          </defs>
          <path className="line-chart-grid" d="M52 36 H690 M52 92 H690 M52 148 H690 M52 204 H690" />
          {variant === "riskTrend" ? (
            <>
              <rect className="risk-zone risk-zone-normal" height="60" rx="12" width="638" x="52" y="154" />
              <rect className="risk-zone risk-zone-warning" height="58" rx="12" width="638" x="52" y="96" />
              <rect className="risk-zone risk-zone-critical" height="60" rx="12" width="638" x="52" y="36" />
              <path className="line-chart-area" d={chart.areaPath} fill={`url(#chart-area-${tone})`} />
              <polyline className="line-chart-line line-chart-line-soft" points={chart.polyline} />
            </>
          ) : (
            <>
              <path className="line-chart-area" d={chart.areaPath} fill={`url(#chart-area-${tone})`} />
              <polyline className="line-chart-line" points={chart.polyline} />
            </>
          )}
          {chart.dots.map((point) => (
            <circle cx={point.x} cy={point.y} key={`${point.x}-${point.y}`} r="4" />
          ))}
          <text x="52" y="236">{chart.minX}</text>
          <text x="690" y="236" textAnchor="end">{chart.maxX}</text>
          <text x="52" y="28">{formatNumeric(chart.maxY)}</text>
          <text x="52" y="220">{formatNumeric(chart.minY)}</text>
        </svg>
      ) : (
        <p className="empty-state">{emptyText}</p>
      )}
    </article>
  );
}

function SensorTrendPanel({
  emptyText,
  points,
  selectedSensor,
  subtitle,
}: {
  emptyText: string;
  points: ChartPoint[];
  selectedSensor: SensorKey;
  subtitle: string;
}) {
  const chart = buildSvgChart(points);

  return (
    <article className="chart-card sensor-trend-card">
      <div className="chart-heading">
        <div>
          <h3>{`Сенсорный тренд: ${selectedSensor}`}</h3>
          <p>{subtitle}</p>
        </div>
        <span>значение сенсора</span>
      </div>

      {chart ? (
        <svg className="line-chart line-chart-cyan" viewBox="0 0 720 260" role="img">
          <defs>
            <linearGradient id="sensor-trend-area-cyan" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor="currentColor" stopOpacity="0.24" />
              <stop offset="100%" stopColor="currentColor" stopOpacity="0" />
            </linearGradient>
          </defs>
          <path className="line-chart-grid" d="M52 36 H690 M52 92 H690 M52 148 H690 M52 204 H690" />
          <path className="line-chart-area" d={chart.areaPath} fill="url(#sensor-trend-area-cyan)" />
          <polyline className="line-chart-line" points={chart.polyline} />
          {chart.dots.map((point) => (
            <circle cx={point.x} cy={point.y} key={`${point.x}-${point.y}`} r="4" />
          ))}
          <text x="52" y="236">{chart.minX}</text>
          <text x="690" y="236" textAnchor="end">{chart.maxX}</text>
          <text x="52" y="28">{formatNumeric(chart.maxY)}</text>
          <text x="52" y="220">{formatNumeric(chart.minY)}</text>
        </svg>
      ) : (
        <p className="empty-state">{emptyText}</p>
      )}
    </article>
  );
}

function buildTelemetryPoints(records: TelemetryRecord[], sensor: SensorKey): ChartPoint[] {
  return records
    .map((record) => ({
      x: record.cycle_number,
      y: toNumber(record[sensor]),
    }))
    .filter((point): point is ChartPoint => point.y !== null);
}

function buildSvgChart(points: ChartPoint[], variant: ChartVariant = "line") {
  if (points.length < 2) {
    return null;
  }

  const width = 720;
  const height = 260;
  const padding = { top: 34, right: 30, bottom: 46, left: 52 };

  const minX = Math.min(...points.map((point) => point.x));
  const maxX = Math.max(...points.map((point) => point.x));
  const minY = Math.min(...points.map((point) => point.y));
  const maxY = Math.max(...points.map((point) => point.y));
  const xRange = maxX - minX || 1;
  const yRange = maxY - minY || 1;

  const projected = points.map((point) => {
    const x = padding.left + ((point.x - minX) / xRange) * (width - padding.left - padding.right);
    const y = height - padding.bottom - ((point.y - minY) / yRange) * (height - padding.top - padding.bottom);
    return { x: roundSvgNumber(x), y: roundSvgNumber(y) };
  });
  const polyline = projected.map((point) => `${point.x},${point.y}`).join(" ");
  const first = projected[0];
  const last = projected.at(-1);

  if (!first || !last) {
    return null;
  }

  const baselineY = height - padding.bottom;
  const bars = projected.map((point, index) => {
    const nextPoint = projected[index + 1];
    const previousPoint = projected[index - 1];
    const neighborDistance = nextPoint
      ? nextPoint.x - point.x
      : previousPoint
        ? point.x - previousPoint.x
        : 5;
    const width = clamp(neighborDistance * 0.62, 2, 8);

    return {
      height: Math.max(baselineY - point.y, 2),
      width,
      x: roundSvgNumber(point.x - width / 2),
      y: point.y,
    };
  });

  return {
    areaPath: `M${first.x},${height - padding.bottom} L${polyline.replaceAll(" ", " L")} L${last.x},${height - padding.bottom} Z`,
    bars,
    dots: projected.filter((_, index) => index === 0 || index === projected.length - 1),
    maxX,
    maxY,
    minX,
    minY,
    polyline,
  };
}

function buildCycleRange(records: TelemetryRecord[]) {
  if (!records.length) {
    return "-";
  }

  const cycles = records.map((record) => record.cycle_number);
  return `${Math.min(...cycles)}-${Math.max(...cycles)}`;
}

function getSensorDescription(sensor: SensorKey) {
  const option = sensorOptions.find((item) => item.key === sensor);
  return option ? `${option.label}: ${option.description}` : sensor;
}

function ContributionBars({
  items,
  onSensorSelect,
  selectedSensor,
}: {
  items: SensorContribution[];
  onSensorSelect: (sensor: SensorKey) => void;
  selectedSensor: SensorKey;
}) {
  const maxValue = Math.max(...items.map((item) => item.value), 1);

  return (
    <article className="chart-card contribution-card">
      <div className="chart-heading">
        <div>
          <h3>Какие сенсоры усиливают риск</h3>
        </div>
        <span>вклад 0-100</span>
      </div>

      {items.length ? (
        <div className="contribution-bars">
          {items.map((item) => (
            <button
              className={`contribution-row contribution-button ${selectedSensor === item.key ? "contribution-button-active" : ""}`}
              key={item.key}
              onClick={() => onSensorSelect(item.key)}
              type="button"
            >
              <span>
                <strong>{item.label}</strong>
                {item.key}
              </span>
              <div className="contribution-track">
                <i style={{ width: `${Math.max((item.value / maxValue) * 100, item.value ? 8 : 0)}%` }} />
              </div>
              <b>{Math.round(item.value)}</b>
            </button>
          ))}
        </div>
      ) : (
        <p className="empty-state">Недостаточно телеметрии для сравнения сенсоров.</p>
      )}

    </article>
  );
}

function RulHistoryPanel({
  degradationChart,
  items,
  latestAnalysis,
}: {
  degradationChart: DegradationChart | null;
  items: RulHistoryItem[];
  latestAnalysis: AnalysisResult | null;
}) {
  const firstItem = items[0] ?? null;
  const latestItem = items.at(-1) ?? null;
  const forecastBoundaryCycle = latestItem ? latestItem.cycle + latestItem.predictedRul : null;

  return (
    <article className="chart-card rul-history-card">
      <div className="chart-heading">
        <div>
          <h3>ML-прогноз деградации</h3>
          <p>Оранжевая линия — фактический индекс по телеметрии FD001. Синяя линия — будущие точки индекса, предсказанные ML-моделью.</p>
        </div>
        <span>{items.length} точек</span>
      </div>

      {items.length ? (
        <>
          <RulModelSignalChart
            degradationChart={degradationChart}
            items={items}
          />

          <div className="rul-history-summary">
            <span>
              <strong>{firstItem?.predictedRul ?? "-"}</strong>
              первый RUL
            </span>
            <span>
              <strong>{latestItem?.predictedRul ?? "-"}</strong>
              последний RUL
            </span>
            <span>
              <strong>{latestAnalysis?.rul_status ?? "-"}</strong>
              текущий статус
            </span>
            <span>
              <strong>{forecastBoundaryCycle ?? "-"}</strong>
              ожидаемая граница
            </span>
          </div>
        </>
      ) : (
        <p className="empty-state">Для выбранного агрегата пока нет сохранённых RUL-анализов.</p>
      )}
    </article>
  );
}

function RulModelSignalChart({
  degradationChart,
  items,
}: {
  degradationChart: DegradationChart | null;
  items: RulHistoryItem[];
}) {
  const chart = buildRulModelSignalChart(degradationChart, items);

  if (!chart) {
    return (
      <p className="empty-state">
        Недостаточно телеметрии или ML-модель деградации ещё не обучена.
      </p>
    );
  }

  return (
    <div className={`rul-model-frame rul-model-frame-${chart.state}`}>
      <svg className="rul-model-chart" viewBox="0 0 720 300" role="img">
        <defs>
          <linearGradient id="rul-model-history-gradient" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="currentColor" stopOpacity="0.24" />
            <stop offset="100%" stopColor="currentColor" stopOpacity="0" />
          </linearGradient>
          <linearGradient id="rul-model-signal-gradient" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="currentColor" stopOpacity="0.22" />
            <stop offset="100%" stopColor="currentColor" stopOpacity="0" />
          </linearGradient>
        </defs>
        <path className="line-chart-grid" d="M52 38 H690 M52 98 H690 M52 158 H690 M52 218 H690" />
        <line
          className="rul-model-boundary-line"
          x1={chart.boundaryPoint.x}
          x2={chart.boundaryPoint.x}
          y1="38"
          y2="218"
        />
        <path className="rul-model-history-area" d={chart.historyAreaPath} />
        {chart.modelAreaPath ? <path className="rul-model-signal-area" d={chart.modelAreaPath} /> : null}
        <polyline className="rul-model-history-line" points={chart.historyPolyline} />
        {chart.modelPolyline ? <polyline className="rul-model-signal-line" points={chart.modelPolyline} /> : null}
        <line
          className="rul-model-current-line"
          x1={chart.currentPoint.x}
          x2={chart.currentPoint.x}
          y1="38"
          y2="218"
        />
        {chart.modelDots.map((point) => (
          <circle
            className="rul-model-signal-dot"
            cx={point.x}
            cy={point.y}
            key={`model-${point.cycle}`}
            r="4"
          />
        ))}
        <circle className="rul-model-current-dot" cx={chart.currentPoint.x} cy={chart.currentPoint.y} r="5" />
        <text x="52" y="30">{chart.maxValueLabel}</text>
        <text x="52" y="224">{chart.minValueLabel}</text>
        <text x="52" y="270">{chart.minCycle}</text>
        <text x={chart.currentPoint.x} y="264" textAnchor="middle">сейчас {chart.currentCycle}</text>
        <text x={chart.boundaryPoint.x} y="284" textAnchor="middle">граница {chart.boundaryCycle}</text>
        {chart.maxCycle !== chart.boundaryCycle ? (
          <text x="690" y="270" textAnchor="end">{chart.maxCycle}</text>
        ) : null}
      </svg>

      <div className="rul-model-legend">
        <span><i className="legend-model-history" /> фактический индекс</span>
        {chart.modelPolyline ? <span><i className="legend-model-signal" /> ML-прогноз индекса</span> : null}
        <span><i className="legend-model-boundary" /> RUL-граница</span>
      </div>
    </div>
  );
}

function buildDegradationIndexPoints(records: TelemetryRecord[]): ChartPoint[] {
  const baselines = buildSensorBaselines(records);
  if (!baselines.size) {
    return [];
  }

  return records.map((record) => ({
    x: record.cycle_number,
    y: calculateRecordDegradationIndex(record, baselines),
  }));
}

function buildRulHistory(results: AnalysisResult[]): RulHistoryItem[] {
  const deduplicatedByCycle = new Map<number, AnalysisResult>();

  [...results]
    .sort((left, right) => left.analysis_id - right.analysis_id)
    .forEach((result) => deduplicatedByCycle.set(result.cycle_number, result));

  return [...deduplicatedByCycle.values()]
    .sort((left, right) => left.cycle_number - right.cycle_number)
    .map((result) => ({
      analysisId: result.analysis_id,
      cycle: result.cycle_number,
      predictedRul: result.predicted_rul,
      predictionError: result.prediction_error,
      status: result.rul_status,
      modelName: result.model_name,
      modelVersion: result.model_version,
    }));
}

function buildRulModelSignalChart(
  degradationChart: DegradationChart | null,
  items: RulHistoryItem[],
) {
  if (!degradationChart || degradationChart.history_points.length < 2 || !items.length) {
    return null;
  }

  const width = 720;
  const height = 300;
  const padding = { top: 38, right: 30, bottom: 62, left: 52 };
  const latestCycle = degradationChart.current_cycle;
  const boundaryCycle = degradationChart.boundary_cycle;
  const historyPoints = degradationChart.history_points.map((point) => ({
    x: point.cycle_number,
    y: clamp(point.degradation_index, 0, 100),
  }));
  const modelPoints = degradationChart.forecast_points.map((point) => ({
    x: point.cycle_number,
    y: clamp(point.degradation_index, 0, 100),
  }));
  const hasForecast = modelPoints.length >= 2;
  const minCycle = historyPoints[0]?.x ?? latestCycle;
  const maxCycle = Math.max(
    boundaryCycle,
    historyPoints.at(-1)?.x ?? latestCycle,
    hasForecast ? modelPoints.at(-1)?.x ?? latestCycle : latestCycle,
  );
  const xRange = maxCycle - minCycle || 1;
  const yValues = [
    ...historyPoints.map((point) => point.y),
    ...modelPoints.map((point) => point.y),
    degradationChart.current_degradation_index,
  ];
  const rawMinValue = Math.min(...yValues);
  const rawMaxValue = Math.max(...yValues);
  const rawRange = rawMaxValue - rawMinValue;
  const yPadding = Math.max(rawRange * 0.22, 2);
  let minValue = clamp(rawMinValue - yPadding, 0, 100);
  let maxValue = clamp(rawMaxValue + yPadding, 0, 100);

  if (maxValue - minValue < 1) {
    minValue = clamp(rawMinValue - 0.5, 0, 100);
    maxValue = clamp(rawMaxValue + 0.5, 0, 100);
  }

  const yRange = maxValue - minValue || 1;

  function projectX(cycle: number) {
    return padding.left + ((cycle - minCycle) / xRange) * (width - padding.left - padding.right);
  }

  function project(point: ChartPoint) {
    const x = projectX(point.x);
    const y = height - padding.bottom - ((point.y - minValue) / yRange) * (height - padding.top - padding.bottom);

    return {
      x: roundSvgNumber(x),
      y: roundSvgNumber(y),
    };
  }

  const projectedHistory = historyPoints.map(project);
  const projectedModel = modelPoints.map((point) => ({
    ...project(point),
    cycle: point.x,
  }));
  const firstHistoryPoint = projectedHistory[0];
  const latestHistoryPoint = projectedHistory.at(-1);

  if (!firstHistoryPoint || !latestHistoryPoint) {
    return null;
  }

  const historyPolyline = projectedHistory.map((point) => `${point.x},${point.y}`).join(" ");
  const modelPolyline = hasForecast ? projectedModel.map((point) => `${point.x},${point.y}`).join(" ") : null;
  const firstModelPoint = hasForecast ? projectedModel[0] : null;
  const latestModelPoint = hasForecast ? projectedModel.at(-1) : null;
  const currentPoint = project({
    x: latestCycle,
    y: clamp(degradationChart.current_degradation_index, 0, 100),
  });
  const boundaryPoint = {
    x: roundSvgNumber(projectX(boundaryCycle)),
    y: padding.top,
  };

  return {
    boundaryCycle,
    boundaryPoint,
    currentCycle: latestCycle,
    currentPoint,
    historyAreaPath: `M${firstHistoryPoint.x},${height - padding.bottom} L${historyPolyline.replaceAll(" ", " L")} L${latestHistoryPoint.x},${height - padding.bottom} Z`,
    historyPolyline,
    maxCycle,
    maxValueLabel: formatChartTick(maxValue),
    minCycle,
    minValueLabel: formatChartTick(minValue),
    modelAreaPath: firstModelPoint && latestModelPoint && modelPolyline
      ? `M${firstModelPoint.x},${height - padding.bottom} L${modelPolyline.replaceAll(" ", " L")} L${latestModelPoint.x},${height - padding.bottom} Z`
      : null,
    modelDots: hasForecast ? projectedModel.slice(1) : [],
    modelPolyline,
    state: degradationChart.state,
  };
}

function buildLatestSensorContributions(records: TelemetryRecord[]): SensorContribution[] {
  const baselines = buildSensorBaselines(records);
  const latestRecord = records.at(-1);

  if (!latestRecord || !baselines.size) {
    return [];
  }

  return sensorOptions
    .map((sensor) => ({
      key: sensor.key,
      label: sensor.label,
      value: calculateSensorContribution(latestRecord, sensor.key, baselines),
    }))
    .sort((left, right) => right.value - left.value);
}

function buildSensorBaselines(records: TelemetryRecord[]) {
  const baselines = new Map<SensorKey, number>();
  const baselineRecords = records.slice(0, BASELINE_WINDOW_SIZE);

  sensorOptions.forEach((sensor) => {
    const values = baselineRecords
      .map((record) => toNumber(record[sensor.key]))
      .filter((value): value is number => value !== null);

    if (values.length) {
      baselines.set(sensor.key, values.reduce((sum, value) => sum + value, 0) / values.length);
    }
  });

  return baselines;
}

function calculateRecordDegradationIndex(record: TelemetryRecord, baselines: Map<SensorKey, number>) {
  const contributions = sensorOptions
    .map((sensor) => calculateSensorContribution(record, sensor.key, baselines))
    .filter((value) => Number.isFinite(value));

  if (!contributions.length) {
    return 0;
  }

  return contributions.reduce((sum, value) => sum + value, 0) / contributions.length;
}

function calculateSensorContribution(
  record: TelemetryRecord,
  sensor: SensorKey,
  baselines: Map<SensorKey, number>,
) {
  const baseline = baselines.get(sensor);
  const value = toNumber(record[sensor]);

  if (baseline === undefined || baseline === 0 || value === null) {
    return 0;
  }

  const relativeDelta = ((value - baseline) / Math.abs(baseline)) * degradationSensorDirections[sensor];
  return clamp(relativeDelta * 35 * 100, 0, 100);
}

function toNumber(value: number | string | null): number | null {
  if (value === null) {
    return null;
  }

  const numberValue = Number(value);
  return Number.isFinite(numberValue) ? numberValue : null;
}

function roundSvgNumber(value: number) {
  return Math.round(value * 100) / 100;
}

function formatChartTick(value: number) {
  if (Math.abs(value) >= 10) {
    return value.toFixed(1);
  }
  return value.toFixed(2);
}

function formatNumeric(value: number) {
  return Math.abs(value) >= 100 ? value.toFixed(1) : value.toFixed(3);
}

function formatCycles(value: number | null) {
  if (value === null) {
    return "-";
  }
  return `${value.toFixed(1)} ц.`;
}

function formatSignedCycles(value: number | null) {
  if (value === null) {
    return "-";
  }
  return `${value > 0 ? "+" : ""}${value.toFixed(1)} ц.`;
}

function formatErrorRange(quality: PredictionQuality | null) {
  if (!quality || quality.min_error === null || quality.max_error === null) {
    return "-";
  }
  return `${quality.min_error}…${quality.max_error}`;
}

function buildBiasText(value: number | null) {
  if (value === null) {
    return "ошибка пока не рассчитана";
  }
  if (value > 0) {
    return "модель в среднем оптимистична";
  }
  if (value < 0) {
    return "модель в среднем осторожна";
  }
  return "среднее смещение отсутствует";
}

function compareAnalysisByNewest(left: AnalysisResult, right: AnalysisResult) {
  return new Date(right.created_at).getTime() - new Date(left.created_at).getTime();
}

function clamp(value: number, min: number, max: number) {
  return Math.min(Math.max(value, min), max);
}
