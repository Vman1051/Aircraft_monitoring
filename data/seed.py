from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from src.database.connection import SessionLocal
from src.database.models import Aggregate, TelemetryRecord
from src.ml.processing.import_nasa_fd001 import columns, load_fd001_file, train_path


TELEMETRY_COLUMNS = (
    ["aggregate_id", "cycle_number"]
    + [f"operational_setting_{i}" for i in range(1, 4)]
    + [f"sensor_{i}" for i in range(1, 22)]
)


def get_engine_unit_map(session: Session) -> dict[int, int]:
    rows = session.execute(
        select(Aggregate.source_unit_number, Aggregate.aggregate_id)
        .where(Aggregate.source_unit_number.is_not(None))
        .order_by(Aggregate.source_unit_number)
    ).all()
    return {int(source_unit_number): int(aggregate_id) for source_unit_number, aggregate_id in rows}


def build_telemetry_dataframe(unit_map: dict[int, int]) -> pd.DataFrame:
    train_df = load_fd001_file(train_path)
    telemetry_df = train_df[train_df["unit_number"].isin(unit_map)].copy()
    telemetry_df["aggregate_id"] = telemetry_df["unit_number"].map(unit_map)
    telemetry_df = telemetry_df.drop(columns=["unit_number"])
    return telemetry_df[TELEMETRY_COLUMNS]


def dataframe_to_records(telemetry_df: pd.DataFrame) -> list[dict]:
    return telemetry_df.where(pd.notna(telemetry_df), None).to_dict(orient="records")


def insert_telemetry(session: Session, telemetry_df: pd.DataFrame) -> None:
    records = dataframe_to_records(telemetry_df)
    if records:
        session.execute(insert(TelemetryRecord), records)


def preview_telemetry(unit_map: dict[int, int], telemetry_df: pd.DataFrame, limit: int = 5) -> None:
    print(f"Engine aggregates linked to NASA units: {len(unit_map)}")
    print(f"Prepared telemetry records: {len(telemetry_df)}")
    print(f"NASA unit range: {min(unit_map)}..{max(unit_map)}")

    print("\nSample aggregate mapping:")
    for source_unit_number, aggregate_id in list(unit_map.items())[:limit]:
        print(f"unit_number={source_unit_number} -> aggregate_id={aggregate_id}")

    print("\nSample telemetry rows:")
    preview_columns = ["aggregate_id", "cycle_number", "operational_setting_1", "sensor_1", "sensor_2"]
    print(telemetry_df[preview_columns].head(limit).to_string(index=False))


def main() -> None:
    parser = argparse.ArgumentParser(description="Import NASA FD001 train telemetry into telemetry_records.")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Insert prepared telemetry records into the database.",
    )
    args = parser.parse_args()

    with SessionLocal() as session:
        existing_count = session.scalar(select(func.count()).select_from(TelemetryRecord))
        unit_map = get_engine_unit_map(session)
        if not unit_map:
            raise RuntimeError("No engine aggregates with source_unit_number were found.")

        telemetry_df = build_telemetry_dataframe(unit_map)
        if telemetry_df.empty:
            raise RuntimeError("No NASA telemetry rows matched the configured engine aggregates.")

        preview_telemetry(unit_map, telemetry_df)

        if not args.apply:
            print("\nPreview mode only. No database changes were made.")
            return

        if existing_count:
            raise RuntimeError("telemetry_records is not empty. Refusing to insert duplicate telemetry.")

        insert_telemetry(session, telemetry_df)
        session.commit()
        print(f"\nInserted telemetry records: {len(telemetry_df)}")


if __name__ == "__main__":
    main()
