from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.api.main import app


@dataclass(frozen=True)
class SmokeCheck:
    name: str
    method: str
    path: str
    expected_status: int = 200
    json_body: dict[str, Any] | None = None
    auth_role: str | None = None


BASE_READ_ONLY_CHECKS = (
    SmokeCheck("health", "GET", "/health"),
    SmokeCheck("system status", "GET", "/api/system/status"),
    SmokeCheck("aircraft list", "GET", "/api/aircraft?limit=1"),
    SmokeCheck("aggregates list", "GET", "/api/aggregates?limit=1"),
    SmokeCheck("failures list", "GET", "/api/failures?limit=1"),
    SmokeCheck("maintenance list", "GET", "/api/maintenance?limit=1"),
    SmokeCheck("analytics summary", "GET", "/api/analytics/summary"),
    SmokeCheck("prediction quality", "GET", "/api/analytics/predictions/quality"),
    SmokeCheck("operations dashboard", "GET", "/api/operations/dashboard?alerts_limit=5"),
    SmokeCheck("operations alerts", "GET", "/api/operations/alerts?limit=5"),
    SmokeCheck("operations timeline", "GET", "/api/operations/timeline?limit=5"),
    SmokeCheck("auth login", "POST", "/api/auth/login", json_body={"username": "admin", "password": "admin123"}),
    SmokeCheck("prediction batch dry-run", "POST", "/api/predictions/run-batch?limit=1", auth_role="admin"),
    SmokeCheck(
        "prediction history backfill dry-run",
        "POST",
        "/api/predictions/backfill-history?dry_run=true&limit=1",
        auth_role="admin",
    ),
    SmokeCheck(
        "prediction error backfill dry-run",
        "POST",
        "/api/predictions/backfill-errors?dry_run=true&limit=1",
        auth_role="admin",
    ),
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run API smoke checks through FastAPI TestClient.")
    parser.add_argument(
        "--show-body",
        action="store_true",
        help="Print response body preview for successful checks.",
    )
    args = parser.parse_args()

    client = TestClient(app)
    tokens = _login_default_users(client)
    checks = [*BASE_READ_ONLY_CHECKS, *_build_dynamic_checks(client)]
    failures = 0

    for check in checks:
        response = _send_request(client, check, tokens)
        ok = response.status_code == check.expected_status
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {check.name}: {check.method} {check.path} -> {response.status_code}")
        if args.show_body or not ok:
            print(_preview(response.text))
        if not ok:
            failures += 1

    if failures:
        print(f"\nSmoke test failed: {failures} check(s) failed.")
        return 1

    print("\nSmoke test passed.")
    return 0


def _build_dynamic_checks(client: TestClient) -> list[SmokeCheck]:
    checks: list[SmokeCheck] = []

    failure_id = _first_id(client, "/api/failures?limit=1", "failure_id")
    if failure_id is None:
        print("[SKIP] failure status actions: no failure_events rows found")
    else:
        checks.append(
            SmokeCheck(
                "failure status actions",
                "GET",
                f"/api/failures/{failure_id}/status-actions",
            )
        )

    maintenance_id = _first_id(client, "/api/maintenance?limit=1", "maintenance_id")
    if maintenance_id is None:
        print("[SKIP] maintenance status actions: no maintenance_events rows found")
    else:
        checks.append(
            SmokeCheck(
                "maintenance status actions",
                "GET",
                f"/api/maintenance/{maintenance_id}/status-actions",
            )
        )

    prediction_aggregate_id = _find_prediction_aggregate_id(client)
    if prediction_aggregate_id is None:
        print("[SKIP] aggregate prediction preview: no telemetry-enabled aggregate found")
    else:
        checks.append(
            SmokeCheck(
                "aggregate prediction preview",
                "GET",
                f"/api/aggregates/{prediction_aggregate_id}/prediction",
            )
        )

    operation_source = _find_operation_source(client)
    if operation_source is None:
        print("[SKIP] LLM alert checks: no operation alerts or timeline events found")
    else:
        source_table, source_id = operation_source
        checks.extend(
            [
                SmokeCheck(
                    "operation alert detail",
                    "GET",
                    f"/api/operations/alerts/{source_table}/{source_id}",
                ),
                SmokeCheck(
                    "llm alert prompt",
                    "GET",
                    f"/api/llm/operations/alerts/{source_table}/{source_id}/prompt",
                ),
                SmokeCheck(
                    "llm alert explain dry-run",
                    "POST",
                    f"/api/llm/operations/alerts/{source_table}/{source_id}/explain",
                    json_body={"dry_run": True, "include_prompt": False},
                    auth_role="operator",
                ),
            ]
        )

    return checks


def _send_request(client: TestClient, check: SmokeCheck, tokens: dict[str, str]):
    headers = {}
    if check.auth_role:
        token = tokens.get(check.auth_role)
        if token:
            headers["Authorization"] = f"Bearer {token}"

    if check.method == "GET":
        return client.get(check.path, headers=headers)
    if check.method == "POST":
        return client.post(check.path, json=check.json_body, headers=headers)
    raise ValueError(f"Unsupported method: {check.method}")


def _login_default_users(client: TestClient) -> dict[str, str]:
    credentials = {
        "viewer": ("viewer", "viewer123"),
        "operator": ("engineer", "engineer123"),
        "admin": ("admin", "admin123"),
    }
    tokens: dict[str, str] = {}
    for role, (username, password) in credentials.items():
        response = client.post("/api/auth/login", json={"username": username, "password": password})
        if response.status_code == 200:
            tokens[role] = response.json()["access_token"]
    return tokens


def _find_prediction_aggregate_id(client: TestClient) -> int | None:
    alerts = _get_json_list(client, "/api/operations/alerts?limit=50")
    alert = _prefer_source(alerts, preferred_tables=("analysis_results",))
    if alert is not None and alert.get("aggregate_id") is not None:
        return int(alert["aggregate_id"])

    aggregates = _get_json_list(client, "/api/aggregates?limit=500")
    for aggregate in aggregates:
        if aggregate.get("source_unit_number") is not None:
            return int(aggregate["aggregate_id"])
    return None


def _first_id(client: TestClient, path: str, id_key: str) -> int | None:
    response = client.get(path)
    if response.status_code != 200:
        return None

    payload = response.json()
    if not isinstance(payload, list) or not payload:
        return None

    value = payload[0].get(id_key)
    return int(value) if value is not None else None


def _find_operation_source(client: TestClient) -> tuple[str, int] | None:
    alerts = _get_json_list(client, "/api/operations/alerts?limit=50")
    alert = _prefer_source(alerts, preferred_tables=("analysis_results",))
    if alert is None:
        alert = _prefer_source(
            alerts,
            preferred_tables=("failure_events", "maintenance_events", "flights"),
        )
    if alert is not None:
        return alert["source_table"], int(alert["source_id"])

    timeline = _get_json_list(client, "/api/operations/timeline?limit=50")
    event = _prefer_source(
        timeline,
        preferred_tables=("analysis_results", "failure_events", "maintenance_events", "flights"),
    )
    if event is None:
        return None
    return event["source_table"], int(event["source_id"])


def _get_json_list(client: TestClient, path: str) -> list[dict[str, Any]]:
    response = client.get(path)
    if response.status_code != 200:
        return []

    payload = response.json()
    if not isinstance(payload, list):
        return []
    return [item for item in payload if isinstance(item, dict)]


def _prefer_source(
    rows: list[dict[str, Any]],
    *,
    preferred_tables: tuple[str, ...],
) -> dict[str, Any] | None:
    for table_name in preferred_tables:
        for row in rows:
            if row.get("source_table") == table_name and row.get("source_id") is not None:
                return row
    return None


def _preview(text: str, limit: int = 1000) -> str:
    if len(text) <= limit:
        return text
    return f"{text[:limit]}..."


if __name__ == "__main__":
    sys.exit(main())
