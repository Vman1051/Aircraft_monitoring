from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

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
from src.database.models import Aggregate, TelemetryRecord
from src.ml.artifact import DEFAULT_MODEL_PATH, ML_MODEL_NAME, ML_MODEL_VERSION
from src.ml.features import FEATURE_COLUMNS, telemetry_record_to_feature_row


@dataclass(frozen=True)
class TrainingResult:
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


def train_fd001_model(
    db: Session,
    *,
    artifact_path: Path = DEFAULT_MODEL_PATH,
    random_state: int = 42,
) -> TrainingResult:
    rows = _load_training_rows(db)
    if len(rows) < 100:
        raise ValueError("Not enough FD001 telemetry rows to train the model")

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
        train_rows, test_rows = train_test_split(
            rows,
            test_size=0.2,
            random_state=random_state,
        )
        train_ids = sorted({row.aggregate_id for row in train_rows})
        test_ids = sorted({row.aggregate_id for row in test_rows})

    if not train_rows or not test_rows:
        raise ValueError("Cannot build train/test split for FD001 telemetry")

    x_train, y_train = _build_xy(train_rows)
    x_test, y_test = _build_xy(test_rows)

    model = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            (
                "regressor",
                GradientBoostingRegressor(
                    n_estimators=180,
                    learning_rate=0.05,
                    max_depth=3,
                    random_state=random_state,
                ),
            ),
        ]
    )
    model.fit(x_train, y_train)

    predictions = np.maximum(model.predict(x_test), 0)
    trained_at = datetime.now(UTC)
    mae = float(mean_absolute_error(y_test, predictions))
    rmse = float(mean_squared_error(y_test, predictions) ** 0.5)
    r2 = float(r2_score(y_test, predictions))

    artifact = {
        "model": model,
        "model_name": ML_MODEL_NAME,
        "model_version": ML_MODEL_VERSION,
        "feature_columns": FEATURE_COLUMNS,
        "target": "target_rul=max_cycle_per_aggregate-cycle_number",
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

    return TrainingResult(
        model_name=ML_MODEL_NAME,
        model_version=ML_MODEL_VERSION,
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


@dataclass(frozen=True)
class TrainingRow:
    aggregate_id: int
    record: TelemetryRecord
    target_rul: int


def _load_training_rows(db: Session) -> list[TrainingRow]:
    telemetry_records = list(
        db.scalars(
            select(TelemetryRecord)
            .join(Aggregate, Aggregate.aggregate_id == TelemetryRecord.aggregate_id)
            .where(Aggregate.source_unit_number.is_not(None))
            .order_by(TelemetryRecord.aggregate_id, TelemetryRecord.cycle_number, TelemetryRecord.telemetry_id)
        )
    )
    max_cycle_by_aggregate: dict[int, int] = {}
    for record in telemetry_records:
        max_cycle_by_aggregate[record.aggregate_id] = max(
            max_cycle_by_aggregate.get(record.aggregate_id, 0),
            record.cycle_number,
        )

    return [
        TrainingRow(
            aggregate_id=record.aggregate_id,
            record=record,
            target_rul=max_cycle_by_aggregate[record.aggregate_id] - record.cycle_number,
        )
        for record in telemetry_records
        if record.aggregate_id in max_cycle_by_aggregate
    ]


def _build_xy(rows: list[TrainingRow]) -> tuple[np.ndarray, np.ndarray]:
    x = np.asarray(
        [telemetry_record_to_feature_row(row.record) for row in rows],
        dtype=float,
    )
    y = np.asarray([row.target_rul for row in rows], dtype=float)
    return x, y


def main() -> int:
    parser = argparse.ArgumentParser(description="Train FD001 RUL model from PostgreSQL telemetry.")
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_MODEL_PATH,
        help=f"Path to output joblib artifact. Default: {DEFAULT_MODEL_PATH}",
    )
    args = parser.parse_args()

    db = SessionLocal()
    try:
        result = train_fd001_model(db, artifact_path=args.output)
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
