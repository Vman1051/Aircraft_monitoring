from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import joblib
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models import Aggregate, TelemetryRecord
from src.ml.artifact import BASELINE_MODEL_NAME, BASELINE_MODEL_VERSION, DEFAULT_MODEL_PATH
from src.ml.features import FEATURE_COLUMNS, telemetry_record_to_feature_row


MODEL_NAME = BASELINE_MODEL_NAME
MODEL_VERSION = BASELINE_MODEL_VERSION
EXPECTED_FAILURE_CYCLE = 220
RECENT_WINDOW_SIZE = 12

RUL_STATUS_NORMAL = "\u041d\u043e\u0440\u043c\u0430"
RUL_STATUS_WARNING = "\u0422\u0440\u0435\u0431\u0443\u0435\u0442 \u0432\u043d\u0438\u043c\u0430\u043d\u0438\u044f"
RUL_STATUS_CRITICAL = "\u041a\u0440\u0438\u0442\u0438\u0447\u0435\u0441\u043a\u0438\u0439"

WARNING_RUL_THRESHOLD = 50
CRITICAL_RUL_THRESHOLD = 20
WARNING_ANOMALY_THRESHOLD = Decimal("0.45")
CRITICAL_ANOMALY_THRESHOLD = Decimal("0.75")

# Direction shows which sensor movement is suspicious for FD001-like degradation.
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

_MODEL_ARTIFACT_CACHE: tuple[float, dict[str, Any]] | None = None


class PredictionError(RuntimeError):
    """Base prediction error."""


class AggregateNotFoundError(PredictionError):
    """Raised when aggregate does not exist."""


class TelemetryNotFoundError(PredictionError):
    """Raised when aggregate has no telemetry."""


@dataclass(frozen=True)
class BaselinePrediction:
    aggregate_id: int
    telemetry_id: int
    cycle_number: int
    predicted_rul: int
    rul_status: str
    anomaly_detected: bool
    anomaly_score: Decimal
    model_name: str
    model_version: str
    explanation: str


def predict_aggregate_rul(db: Session, aggregate_id: int) -> BaselinePrediction:
    aggregate = db.get(Aggregate, aggregate_id)
    if aggregate is None:
        raise AggregateNotFoundError("Aggregate not found")

    telemetry_records = _load_recent_telemetry(db, aggregate_id)
    if not telemetry_records:
        raise TelemetryNotFoundError("Telemetry records not found for aggregate")

    latest_record = telemetry_records[0]
    previous_records = telemetry_records[1:]
    return predict_aggregate_rul_at_record(
        aggregate=aggregate,
        latest_record=latest_record,
        previous_records=previous_records,
    )


def predict_aggregate_rul_at_record(
    aggregate: Aggregate,
    latest_record: TelemetryRecord,
    previous_records: list[TelemetryRecord],
) -> BaselinePrediction:
    model_artifact = _load_ml_model_artifact()
    if model_artifact is not None:
        predicted_rul = _predict_ml_rul(model_artifact, latest_record)
        model_name = str(model_artifact.get("model_name") or MODEL_NAME)
        model_version = str(model_artifact.get("model_version") or MODEL_VERSION)
    else:
        predicted_rul = max(0, EXPECTED_FAILURE_CYCLE - latest_record.cycle_number)
        model_name = MODEL_NAME
        model_version = MODEL_VERSION

    anomaly_score = _calculate_anomaly_score(latest_record, previous_records)
    anomaly_detected = anomaly_score >= WARNING_ANOMALY_THRESHOLD or predicted_rul <= CRITICAL_RUL_THRESHOLD
    rul_status = _build_rul_status(predicted_rul, anomaly_score)

    return BaselinePrediction(
        aggregate_id=aggregate.aggregate_id,
        telemetry_id=latest_record.telemetry_id,
        cycle_number=latest_record.cycle_number,
        predicted_rul=predicted_rul,
        rul_status=rul_status,
        anomaly_detected=anomaly_detected,
        anomaly_score=anomaly_score,
        model_name=model_name,
        model_version=model_version,
        explanation=_build_explanation(
            aggregate=aggregate,
            latest_record=latest_record,
            predicted_rul=predicted_rul,
            rul_status=rul_status,
            anomaly_score=anomaly_score,
            previous_records_count=len(previous_records),
            model_artifact=model_artifact,
            model_name=model_name,
            model_version=model_version,
        ),
    )


def get_active_model_identity() -> tuple[str, str]:
    model_artifact = _load_ml_model_artifact()
    if model_artifact is None:
        return MODEL_NAME, MODEL_VERSION

    return (
        str(model_artifact.get("model_name") or MODEL_NAME),
        str(model_artifact.get("model_version") or MODEL_VERSION),
    )


def _load_recent_telemetry(db: Session, aggregate_id: int) -> list[TelemetryRecord]:
    return list(
        db.scalars(
            select(TelemetryRecord)
            .where(TelemetryRecord.aggregate_id == aggregate_id)
            .order_by(TelemetryRecord.cycle_number.desc(), TelemetryRecord.telemetry_id.desc())
            .limit(RECENT_WINDOW_SIZE + 1)
        )
    )


def _build_rul_status(predicted_rul: int, anomaly_score: Decimal) -> str:
    if predicted_rul <= CRITICAL_RUL_THRESHOLD or anomaly_score >= CRITICAL_ANOMALY_THRESHOLD:
        return RUL_STATUS_CRITICAL
    if predicted_rul <= WARNING_RUL_THRESHOLD or anomaly_score >= WARNING_ANOMALY_THRESHOLD:
        return RUL_STATUS_WARNING
    return RUL_STATUS_NORMAL


def _calculate_anomaly_score(
    latest_record: TelemetryRecord,
    previous_records: list[TelemetryRecord],
) -> Decimal:
    cycle_pressure = Decimal(latest_record.cycle_number) / Decimal(EXPECTED_FAILURE_CYCLE)
    cycle_pressure = _clamp_decimal(cycle_pressure)

    if not previous_records:
        return _quantize_score(cycle_pressure)

    sensor_scores = []
    for sensor_name, degradation_direction in DEGRADATION_SENSOR_DIRECTIONS.items():
        latest_value = _to_decimal(getattr(latest_record, sensor_name))
        previous_values = [
            _to_decimal(getattr(record, sensor_name))
            for record in previous_records
            if getattr(record, sensor_name) is not None
        ]
        if latest_value is None or not previous_values:
            continue

        previous_average = sum(previous_values) / Decimal(len(previous_values))
        if previous_average == 0:
            continue

        relative_delta = (latest_value - previous_average) / abs(previous_average)
        directional_delta = relative_delta * Decimal(degradation_direction)
        sensor_scores.append(_clamp_decimal(directional_delta * Decimal("35")))

    if not sensor_scores:
        return _quantize_score(cycle_pressure)

    sensor_score = sum(sensor_scores) / Decimal(len(sensor_scores))
    combined_score = sensor_score * Decimal("0.65") + cycle_pressure * Decimal("0.35")
    return _quantize_score(_clamp_decimal(combined_score))


def _build_explanation(
    aggregate: Aggregate,
    latest_record: TelemetryRecord,
    predicted_rul: int,
    rul_status: str,
    anomaly_score: Decimal,
    previous_records_count: int,
    model_artifact: dict[str, Any] | None,
    model_name: str,
    model_version: str,
) -> str:
    if model_artifact is not None:
        metrics = model_artifact.get("metrics") or {}
        mae = metrics.get("mae")
        mae_text = f" MAE на тестовой выборке: {float(mae):.2f} циклов." if mae is not None else ""
        return (
            f"ML-модель {model_name} версии {model_version} оценивает агрегат "
            f"{aggregate.serial_number} по циклу {latest_record.cycle_number}, "
            "эксплуатационным настройкам и 21 FD001-сенсору. "
            f"Прогноз RUL: {predicted_rul} циклов, статус: {rul_status}, "
            f"anomaly_score: {anomaly_score}.{mae_text} "
            f"Для оценки аномальности дополнительно использовано предыдущих записей: {previous_records_count}."
        )

    return (
        f"Baseline {MODEL_NAME} \u043e\u0446\u0435\u043d\u0438\u0432\u0430\u0435\u0442 "
        f"\u0430\u0433\u0440\u0435\u0433\u0430\u0442 {aggregate.serial_number} "
        f"\u043f\u043e \u043f\u043e\u0441\u043b\u0435\u0434\u043d\u0435\u043c\u0443 "
        f"\u0446\u0438\u043a\u043b\u0443 {latest_record.cycle_number} \u0438 "
        "\u0442\u0440\u0435\u043d\u0434\u0443 \u043a\u043b\u044e\u0447\u0435\u0432\u044b\u0445 "
        "FD001-\u0441\u0435\u043d\u0441\u043e\u0440\u043e\u0432. "
        "\u041e\u0436\u0438\u0434\u0430\u0435\u043c\u0430\u044f \u0443\u0441\u043b\u043e\u0432\u043d\u0430\u044f "
        f"\u0433\u0440\u0430\u043d\u0438\u0446\u0430 \u0440\u0435\u0441\u0443\u0440\u0441\u0430: {EXPECTED_FAILURE_CYCLE} "
        "\u0446\u0438\u043a\u043b\u043e\u0432. "
        f"\u041f\u0440\u043e\u0433\u043d\u043e\u0437 RUL: {predicted_rul} "
        f"\u0446\u0438\u043a\u043b\u043e\u0432, \u0441\u0442\u0430\u0442\u0443\u0441: {rul_status}, "
        f"anomaly_score: {anomaly_score}. "
        "\u0414\u043b\u044f \u0442\u0440\u0435\u043d\u0434\u0430 \u0438\u0441\u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u043d\u043e "
        f"\u043f\u0440\u0435\u0434\u044b\u0434\u0443\u0449\u0438\u0445 \u0437\u0430\u043f\u0438\u0441\u0435\u0439: {previous_records_count}."
    )


def _load_ml_model_artifact() -> dict[str, Any] | None:
    global _MODEL_ARTIFACT_CACHE

    if not DEFAULT_MODEL_PATH.exists():
        _MODEL_ARTIFACT_CACHE = None
        return None

    model_mtime = DEFAULT_MODEL_PATH.stat().st_mtime
    if _MODEL_ARTIFACT_CACHE is not None and _MODEL_ARTIFACT_CACHE[0] == model_mtime:
        return _MODEL_ARTIFACT_CACHE[1]

    artifact = joblib.load(DEFAULT_MODEL_PATH)
    if not isinstance(artifact, dict):
        return None

    artifact_features = artifact.get("feature_columns")
    if artifact_features != FEATURE_COLUMNS:
        return None

    if artifact.get("model") is None:
        return None

    _MODEL_ARTIFACT_CACHE = (model_mtime, artifact)
    return artifact


def _predict_ml_rul(model_artifact: dict[str, Any], latest_record: TelemetryRecord) -> int:
    model = model_artifact["model"]
    features = [telemetry_record_to_feature_row(latest_record)]
    prediction = float(model.predict(features)[0])
    return max(0, int(round(prediction)))


def _to_decimal(value: Decimal | int | float | None) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _clamp_decimal(value: Decimal) -> Decimal:
    if value < 0:
        return Decimal("0")
    if value > 1:
        return Decimal("1")
    return value


def _quantize_score(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.0001"))
