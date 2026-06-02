from __future__ import annotations

from decimal import Decimal

from src.database.models import TelemetryRecord


OPERATIONAL_SETTING_COLUMNS = [
    "operational_setting_1",
    "operational_setting_2",
    "operational_setting_3",
]

SENSOR_COLUMNS = [f"sensor_{index}" for index in range(1, 22)]

FEATURE_COLUMNS = [
    "cycle_number",
    *OPERATIONAL_SETTING_COLUMNS,
    *SENSOR_COLUMNS,
]


def telemetry_record_to_feature_row(record: TelemetryRecord) -> list[float]:
    return [_to_float(getattr(record, column_name)) for column_name in FEATURE_COLUMNS]


def _to_float(value: Decimal | int | float | None) -> float:
    if value is None:
        return float("nan")
    return float(value)
