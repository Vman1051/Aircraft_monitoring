from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.connection import SessionLocal
from src.database.models import Aggregate, AnalysisResult, TelemetryRecord
from src.ml.artifact import (
    DEGRADATION_MODEL_NAME,
    DEGRADATION_MODEL_PATH,
    DEGRADATION_MODEL_VERSION,
)
from src.ml.features import FEATURE_COLUMNS, telemetry_record_to_feature_row
from src.ml.predictor import predict_aggregate_rul, predict_aggregate_rul_at_record


BASELINE_WINDOW_SIZE = 20
TRAINING_HORIZONS = (1, 2, 3, 4, 5, 7, 10, 14, 20, 30, 40, 50, 75, 100)
FORECAST_POINTS_COUNT = 10
CHART_HISTORY_POINTS_COUNT = 90
CHART_SMOOTHING_WINDOW_SIZE = 8

DEGRADATION_SENSOR_DIRECTIONS = {
    "sensor_2": 1,
    "sensor_3": 1,
    "sensor_4": 1,
    "sensor_7": -1,
    "sensor_11": 1,
    "sensor_12": -1,
    "sensor_15": 1,
    "sensor_20": -1,
    "sensor_21": -1,
}

DEGRADATION_FEATURE_COLUMNS = [
    *FEATURE_COLUMNS,
    "current_degradation_index",
    "forecast_horizon",
    "future_cycle_number",
]

_MODEL_ARTIFACT_CACHE: tuple[float, dict[str, Any]] | None = None


class DegradationModelNotTrainedError(RuntimeError):
    """Raised when the degradation forecast artifact is missing."""


class DegradationForecastError(RuntimeError):
    """Raised when a degradation forecast cannot be built."""


@dataclass(frozen=True)
class DegradationTrainingResult:
    model_name: str
    model_version: str
    artifact_path: Path
    training_rows: int
    test_rows: int
    train_aggregates_count: int
    test_aggregates_count: int
    mae: float
    rmse: float
    r2: float
    trained_at: datetime


@dataclass(frozen=True)
class DegradationTrainingRow:
    aggregate_id: int
    record: TelemetryRecord
    current_degradation_index: float
    forecast_horizon: int
    target_degradation_index: float


@dataclass(frozen=True)
class DegradationForecastPoint:
    cycle_number: int
    horizon: int
    predicted_degradation_index: float


@dataclass(frozen=True)
class DegradationForecast:
    aggregate_id: int
    current_cycle: int
    current_degradation_index: float
    boundary_cycle: int
    predicted_rul: int
    rul_model_name: str
    rul_model_version: str
    model_name: str
    model_version: str
    model_mae: float | None
    points: list[DegradationForecastPoint]


@dataclass(frozen=True)
class DegradationChartPoint:
    cycle_number: int
    degradation_index: float


@dataclass(frozen=True)
class DegradationChart:
    aggregate_id: int
    current_cycle: int
    current_degradation_index: float
    boundary_cycle: int
    predicted_rul: int
    rul_status: str
    state: str
    rul_model_name: str
    rul_model_version: str
    model_name: str
    model_version: str
    model_mae: float | None
    history_points: list[DegradationChartPoint]
    forecast_points: list[DegradationChartPoint]


def train_fd001_degradation_model(
    db: Session,
    *,
    artifact_path: Path = DEGRADATION_MODEL_PATH,
    random_state: int = 42,
) -> DegradationTrainingResult:
    rows = _load_training_rows(db)
    if len(rows) < 100:
        raise ValueError("Not enough FD001 telemetry rows to train the degradation model")

    aggregate_ids = sorted({row.aggregate_id for row in rows})
    if len(aggregate_ids) >= 5:
        train_ids, test_ids = train_test_split(
            aggregate_ids,
            test_size=0.2,
            random_state=random_state,
        )
        train_id_set = set(train_ids)
        train_rows = [row for row in rows if row.aggregate_id in train_id_set]
        test_rows = [row for row in rows if row.aggregate_id not in train_id_set]
    else:
        train_rows, test_rows = train_test_split(rows, test_size=0.2, random_state=random_state)
        train_ids = sorted({row.aggregate_id for row in train_rows})
        test_ids = sorted({row.aggregate_id for row in test_rows})

    if not train_rows or not test_rows:
        raise ValueError("Cannot build train/test split for FD001 degradation telemetry")

    x_train, y_train = _build_xy(train_rows)
    x_test, y_test = _build_xy(test_rows)

    model = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            (
                "regressor",
                GradientBoostingRegressor(
                    n_estimators=220,
                    learning_rate=0.04,
                    max_depth=3,
                    random_state=random_state,
                ),
            ),
        ]
    )
    model.fit(x_train, y_train)

    predictions = np.clip(model.predict(x_test), 0, 100)
    trained_at = datetime.now(UTC)
    mae = float(mean_absolute_error(y_test, predictions))
    rmse = float(mean_squared_error(y_test, predictions) ** 0.5)
    r2 = float(r2_score(y_test, predictions))

    artifact = {
        "model": model,
        "model_name": DEGRADATION_MODEL_NAME,
        "model_version": DEGRADATION_MODEL_VERSION,
        "feature_columns": DEGRADATION_FEATURE_COLUMNS,
        "target": "future_degradation_index",
        "training_horizons": TRAINING_HORIZONS,
        "trained_at": trained_at.isoformat(),
        "training_rows": len(train_rows),
        "test_rows": len(test_rows),
        "train_aggregate_ids": sorted(train_ids),
        "test_aggregate_ids": sorted(test_ids),
        "metrics": {
            "mae": mae,
            "rmse": rmse,
            "r2": r2,
        },
    }

    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, artifact_path)

    return DegradationTrainingResult(
        model_name=DEGRADATION_MODEL_NAME,
        model_version=DEGRADATION_MODEL_VERSION,
        artifact_path=artifact_path,
        training_rows=len(train_rows),
        test_rows=len(test_rows),
        train_aggregates_count=len(set(train_ids)),
        test_aggregates_count=len(set(test_ids)),
        mae=mae,
        rmse=rmse,
        r2=r2,
        trained_at=trained_at,
    )


def predict_aggregate_degradation_forecast(
    db: Session,
    aggregate_id: int,
    *,
    cycle_number: int | None = None,
    points_count: int = FORECAST_POINTS_COUNT,
) -> DegradationForecast:
    model_artifact = _load_model_artifact()
    if model_artifact is None:
        raise DegradationModelNotTrainedError("FD001 degradation forecast model is not trained")

    telemetry_records = _load_telemetry_records(db, aggregate_id)
    if len(telemetry_records) < BASELINE_WINDOW_SIZE:
        raise DegradationForecastError("Not enough telemetry records for degradation forecast")

    selected_record = _select_forecast_record(telemetry_records, cycle_number=cycle_number)
    aggregate = db.get(Aggregate, aggregate_id)
    if aggregate is None:
        raise DegradationForecastError("Aggregate not found")

    degradation_by_cycle = _calculate_degradation_by_cycle(telemetry_records)
    current_degradation_index = degradation_by_cycle.get(selected_record.cycle_number)
    if current_degradation_index is None:
        raise DegradationForecastError("Cannot calculate current degradation index")

    saved_analysis = (
        _load_saved_analysis_for_cycle(db, aggregate_id, selected_record.cycle_number)
        if cycle_number is not None
        else None
    )

    if saved_analysis is not None:
        predicted_rul = max(saved_analysis.predicted_rul, 0)
        rul_model_name = saved_analysis.model_name or "analysis_results"
        rul_model_version = saved_analysis.model_version or "saved"
    elif cycle_number is None:
        rul_prediction = predict_aggregate_rul(db, aggregate_id)
        predicted_rul = max(rul_prediction.predicted_rul, 0)
        rul_model_name = rul_prediction.model_name
        rul_model_version = rul_prediction.model_version
    else:
        rul_prediction = predict_aggregate_rul_at_record(
            aggregate=aggregate,
            latest_record=selected_record,
            previous_records=_previous_records_for_prediction(telemetry_records, selected_record),
        )
        predicted_rul = max(rul_prediction.predicted_rul, 0)
        rul_model_name = rul_prediction.model_name
        rul_model_version = rul_prediction.model_version

    horizons = _build_forecast_horizons(predicted_rul, points_count=points_count)
    model = model_artifact["model"]

    if horizons:
        feature_rows = np.asarray(
            [
                _build_feature_row(
                    selected_record,
                    current_degradation_index=current_degradation_index,
                    forecast_horizon=horizon,
                )
                for horizon in horizons
            ],
            dtype=float,
        )
        predicted_indexes = np.clip(model.predict(feature_rows), 0, 100)
    else:
        predicted_indexes = np.asarray([], dtype=float)

    return DegradationForecast(
        aggregate_id=aggregate_id,
        current_cycle=selected_record.cycle_number,
        current_degradation_index=current_degradation_index,
        boundary_cycle=selected_record.cycle_number + predicted_rul,
        predicted_rul=predicted_rul,
        rul_model_name=rul_model_name,
        rul_model_version=rul_model_version,
        model_name=str(model_artifact.get("model_name") or DEGRADATION_MODEL_NAME),
        model_version=str(model_artifact.get("model_version") or DEGRADATION_MODEL_VERSION),
        model_mae=_metric_to_float(model_artifact, "mae"),
        points=[
            DegradationForecastPoint(
                cycle_number=selected_record.cycle_number + horizon,
                horizon=horizon,
                predicted_degradation_index=round(float(predicted_index), 3),
            )
            for horizon, predicted_index in zip(horizons, predicted_indexes, strict=True)
        ],
    )


def predict_aggregate_degradation_chart(
    db: Session,
    aggregate_id: int,
    *,
    cycle_number: int | None = None,
    points_count: int = FORECAST_POINTS_COUNT,
    history_points_count: int = CHART_HISTORY_POINTS_COUNT,
) -> DegradationChart:
    forecast = predict_aggregate_degradation_forecast(
        db,
        aggregate_id,
        cycle_number=cycle_number,
        points_count=points_count,
    )
    telemetry_records = _load_telemetry_records(db, aggregate_id)
    chart_index_by_cycle = _calculate_chart_degradation_by_cycle(telemetry_records)
    if not chart_index_by_cycle:
        raise DegradationForecastError("Cannot calculate chart degradation index")

    current_index = chart_index_by_cycle.get(forecast.current_cycle)
    if current_index is None:
        raise DegradationForecastError("Cannot calculate current chart degradation index")

    min_history_cycle = _build_chart_min_history_cycle(forecast.current_cycle, forecast.predicted_rul)
    visible_history_points = [
        DegradationChartPoint(
            cycle_number=cycle_number,
            degradation_index=round(index, 3),
        )
        for cycle_number, index in sorted(chart_index_by_cycle.items())
        if min_history_cycle <= cycle_number <= forecast.current_cycle
    ]
    if len(visible_history_points) < 2:
        visible_history_points = [
            DegradationChartPoint(
                cycle_number=cycle_number,
                degradation_index=round(index, 3),
            )
            for cycle_number, index in sorted(chart_index_by_cycle.items())
            if cycle_number <= forecast.current_cycle
        ][-history_points_count:]
    else:
        visible_history_points = _sample_degradation_chart_points(
            visible_history_points,
            max_points=history_points_count,
        )

    forecast_points = _build_chart_forecast_points(
        forecast=forecast,
        current_chart_index=current_index,
    )
    saved_analysis = _load_saved_analysis_for_cycle(db, aggregate_id, forecast.current_cycle)

    return DegradationChart(
        aggregate_id=forecast.aggregate_id,
        current_cycle=forecast.current_cycle,
        current_degradation_index=round(current_index, 3),
        boundary_cycle=forecast.current_cycle + forecast.predicted_rul,
        predicted_rul=forecast.predicted_rul,
        rul_status=saved_analysis.rul_status if saved_analysis is not None and saved_analysis.rul_status else _build_rul_status_from_rul(forecast.predicted_rul),
        state=_build_degradation_chart_state(forecast.predicted_rul),
        rul_model_name=forecast.rul_model_name,
        rul_model_version=forecast.rul_model_version,
        model_name=forecast.model_name,
        model_version=forecast.model_version,
        model_mae=forecast.model_mae,
        history_points=visible_history_points,
        forecast_points=forecast_points,
    )


def get_degradation_model_identity() -> tuple[str, str] | None:
    model_artifact = _load_model_artifact()
    if model_artifact is None:
        return None
    return (
        str(model_artifact.get("model_name") or DEGRADATION_MODEL_NAME),
        str(model_artifact.get("model_version") or DEGRADATION_MODEL_VERSION),
    )


def _load_training_rows(db: Session) -> list[DegradationTrainingRow]:
    rows: list[DegradationTrainingRow] = []
    records_by_aggregate = _load_records_by_aggregate(db)

    for aggregate_id, records in records_by_aggregate.items():
        degradation_by_cycle = _calculate_degradation_by_cycle(records)
        record_by_cycle = {record.cycle_number: record for record in records}

        for record in records:
            current_degradation_index = degradation_by_cycle.get(record.cycle_number)
            if current_degradation_index is None:
                continue

            for horizon in TRAINING_HORIZONS:
                future_record = record_by_cycle.get(record.cycle_number + horizon)
                if future_record is None:
                    continue
                target_degradation_index = degradation_by_cycle.get(future_record.cycle_number)
                if target_degradation_index is None:
                    continue
                rows.append(
                    DegradationTrainingRow(
                        aggregate_id=aggregate_id,
                        record=record,
                        current_degradation_index=current_degradation_index,
                        forecast_horizon=horizon,
                        target_degradation_index=target_degradation_index,
                    )
                )

    return rows


def _load_records_by_aggregate(db: Session) -> dict[int, list[TelemetryRecord]]:
    telemetry_records = list(
        db.scalars(
            select(TelemetryRecord)
            .join(Aggregate, Aggregate.aggregate_id == TelemetryRecord.aggregate_id)
            .where(Aggregate.source_unit_number.is_not(None))
            .order_by(TelemetryRecord.aggregate_id, TelemetryRecord.cycle_number, TelemetryRecord.telemetry_id)
        )
    )
    records_by_aggregate: dict[int, list[TelemetryRecord]] = {}
    for record in telemetry_records:
        records_by_aggregate.setdefault(record.aggregate_id, []).append(record)
    return records_by_aggregate


def _load_telemetry_records(db: Session, aggregate_id: int) -> list[TelemetryRecord]:
    return list(
        db.scalars(
            select(TelemetryRecord)
            .where(TelemetryRecord.aggregate_id == aggregate_id)
            .order_by(TelemetryRecord.cycle_number, TelemetryRecord.telemetry_id)
        )
    )


def _load_saved_analysis_for_cycle(
    db: Session,
    aggregate_id: int,
    cycle_number: int,
) -> AnalysisResult | None:
    return db.scalars(
        select(AnalysisResult)
        .where(
            AnalysisResult.aggregate_id == aggregate_id,
            AnalysisResult.cycle_number == cycle_number,
        )
        .order_by(AnalysisResult.analysis_id.desc())
        .limit(1)
    ).first()


def _select_forecast_record(
    telemetry_records: list[TelemetryRecord],
    *,
    cycle_number: int | None,
) -> TelemetryRecord:
    if cycle_number is None:
        return telemetry_records[-1]

    for record in reversed(telemetry_records):
        if record.cycle_number <= cycle_number:
            return record

    raise DegradationForecastError("Telemetry record for requested cycle was not found")


def _previous_records_for_prediction(
    telemetry_records: list[TelemetryRecord],
    selected_record: TelemetryRecord,
) -> list[TelemetryRecord]:
    previous_records = [
        record
        for record in telemetry_records
        if (
            record.cycle_number < selected_record.cycle_number
            or (
                record.cycle_number == selected_record.cycle_number
                and record.telemetry_id < selected_record.telemetry_id
            )
        )
    ]
    return list(reversed(previous_records[-12:]))


def _calculate_degradation_by_cycle(records: list[TelemetryRecord]) -> dict[int, float]:
    baselines = _build_sensor_baselines(records)
    if not baselines:
        return {}

    return {
        record.cycle_number: _calculate_record_degradation_index(record, baselines)
        for record in records
    }


def _calculate_chart_degradation_by_cycle(records: list[TelemetryRecord]) -> dict[int, float]:
    raw_degradation_by_cycle = _calculate_degradation_by_cycle(records)
    if not raw_degradation_by_cycle:
        return {}

    smoothed_values: list[tuple[int, float]] = []
    sorted_items = sorted(raw_degradation_by_cycle.items())
    for index, (cycle_number, _) in enumerate(sorted_items):
        window = sorted_items[max(0, index - CHART_SMOOTHING_WINDOW_SIZE + 1):index + 1]
        smoothed_value = sum(value for _, value in window) / len(window)
        smoothed_values.append((cycle_number, smoothed_value))

    cumulative_values: dict[int, float] = {}
    current_peak = 0.0
    for cycle_number, value in smoothed_values:
        current_peak = max(current_peak, value)
        cumulative_values[cycle_number] = _clamp(current_peak, 0, 100)
    return cumulative_values


def _build_chart_min_history_cycle(current_cycle: int, predicted_rul: int) -> int:
    history_span = int(_clamp(max(predicted_rul, 1) * 1.6, 45, 120))
    return max(1, current_cycle - history_span)


def _sample_degradation_chart_points(
    points: list[DegradationChartPoint],
    *,
    max_points: int,
) -> list[DegradationChartPoint]:
    if len(points) <= max_points:
        return points

    step = (len(points) - 1) / (max_points - 1)
    return [
        points[round(index * step)]
        for index in range(max_points)
    ]


def _build_chart_forecast_points(
    *,
    forecast: DegradationForecast,
    current_chart_index: float,
) -> list[DegradationChartPoint]:
    if forecast.predicted_rul <= 0 or not forecast.points:
        return []

    points = [
        DegradationChartPoint(
            cycle_number=forecast.current_cycle,
            degradation_index=round(current_chart_index, 3),
        )
    ]
    previous_index = current_chart_index
    for forecast_point in forecast.points:
        model_delta = forecast_point.predicted_degradation_index - forecast.current_degradation_index
        next_index = _clamp(max(previous_index, current_chart_index + model_delta), 0, 100)
        points.append(
            DegradationChartPoint(
                cycle_number=forecast_point.cycle_number,
                degradation_index=round(next_index, 3),
            )
        )
        previous_index = next_index
    return points


def _build_degradation_chart_state(predicted_rul: int) -> str:
    if predicted_rul <= 0:
        return "exhausted"
    if predicted_rul <= 20:
        return "critical"
    if predicted_rul <= 50:
        return "warning"
    return "normal"


def _build_rul_status_from_rul(predicted_rul: int) -> str:
    if predicted_rul <= 20:
        return "Критический"
    if predicted_rul <= 50:
        return "Требует внимания"
    return "Норма"


def _build_sensor_baselines(records: list[TelemetryRecord]) -> dict[str, float]:
    baseline_records = records[:BASELINE_WINDOW_SIZE]
    baselines: dict[str, float] = {}

    for sensor_name in DEGRADATION_SENSOR_DIRECTIONS:
        values = [
            value
            for value in (_to_float(getattr(record, sensor_name)) for record in baseline_records)
            if value is not None
        ]
        if values:
            baselines[sensor_name] = sum(values) / len(values)

    return baselines


def _calculate_record_degradation_index(
    record: TelemetryRecord,
    baselines: dict[str, float],
) -> float:
    contributions = [
        _calculate_sensor_contribution(record, sensor_name, baseline)
        for sensor_name, baseline in baselines.items()
    ]
    finite_contributions = [value for value in contributions if np.isfinite(value)]
    if not finite_contributions:
        return 0.0
    return float(sum(finite_contributions) / len(finite_contributions))


def _calculate_sensor_contribution(
    record: TelemetryRecord,
    sensor_name: str,
    baseline: float,
) -> float:
    value = _to_float(getattr(record, sensor_name))
    if value is None or baseline == 0:
        return 0.0

    relative_delta = ((value - baseline) / abs(baseline)) * DEGRADATION_SENSOR_DIRECTIONS[sensor_name]
    return _clamp(relative_delta * 35 * 100, 0, 100)


def _build_xy(rows: list[DegradationTrainingRow]) -> tuple[np.ndarray, np.ndarray]:
    x = np.asarray(
        [
            _build_feature_row(
                row.record,
                current_degradation_index=row.current_degradation_index,
                forecast_horizon=row.forecast_horizon,
            )
            for row in rows
        ],
        dtype=float,
    )
    y = np.asarray([row.target_degradation_index for row in rows], dtype=float)
    return x, y


def _build_feature_row(
    record: TelemetryRecord,
    *,
    current_degradation_index: float,
    forecast_horizon: int,
) -> list[float]:
    return [
        *telemetry_record_to_feature_row(record),
        current_degradation_index,
        float(forecast_horizon),
        float(record.cycle_number + forecast_horizon),
    ]


def _build_forecast_horizons(predicted_rul: int, *, points_count: int) -> list[int]:
    if predicted_rul <= 0:
        return []

    safe_points_count = max(3, min(points_count, 14))
    return sorted({
        max(1, round(predicted_rul * step / safe_points_count))
        for step in range(1, safe_points_count + 1)
    })


def _load_model_artifact() -> dict[str, Any] | None:
    global _MODEL_ARTIFACT_CACHE

    if not DEGRADATION_MODEL_PATH.exists():
        _MODEL_ARTIFACT_CACHE = None
        return None

    model_mtime = DEGRADATION_MODEL_PATH.stat().st_mtime
    if _MODEL_ARTIFACT_CACHE is not None and _MODEL_ARTIFACT_CACHE[0] == model_mtime:
        return _MODEL_ARTIFACT_CACHE[1]

    artifact = joblib.load(DEGRADATION_MODEL_PATH)
    if not isinstance(artifact, dict):
        return None
    if artifact.get("feature_columns") != DEGRADATION_FEATURE_COLUMNS:
        return None

    _MODEL_ARTIFACT_CACHE = (model_mtime, artifact)
    return artifact


def _metric_to_float(model_artifact: dict[str, Any], metric_name: str) -> float | None:
    metrics = model_artifact.get("metrics") or {}
    value = metrics.get(metric_name)
    return None if value is None else float(value)


def _to_float(value: Decimal | int | float | None) -> float | None:
    if value is None:
        return None
    return float(value)


def _clamp(value: float, min_value: float, max_value: float) -> float:
    return min(max(value, min_value), max_value)


def main() -> int:
    parser = argparse.ArgumentParser(description="Train FD001 future degradation model from PostgreSQL telemetry.")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEGRADATION_MODEL_PATH,
        help=f"Path to output joblib artifact. Default: {DEGRADATION_MODEL_PATH}",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        result = train_fd001_degradation_model(db, artifact_path=args.output)
    finally:
        db.close()

    print(f"Model: {result.model_name} {result.model_version}")
    print(f"Artifact: {result.artifact_path}")
    print(f"Rows: train={result.training_rows}, test={result.test_rows}")
    print(f"Aggregates: train={result.train_aggregates_count}, test={result.test_aggregates_count}")
    print(f"Metrics: MAE={result.mae:.3f}, RMSE={result.rmse:.3f}, R2={result.r2:.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
