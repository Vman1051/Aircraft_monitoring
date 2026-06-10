from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from src.database.models import TelemetryRecord
from src.services.context_builder import AggregateOverviewContext, FailureExplanationContext


def build_aggregate_explanation_prompt(
    context: AggregateOverviewContext,
    question: str | None = None,
) -> str:
    aggregate = context.aggregate
    aircraft = context.aircraft

    lines = [
        (
            "\u0422\u044b \u043f\u043e\u043c\u043e\u0433\u0430\u0435\u0448\u044c "
            "\u0438\u043d\u0436\u0435\u043d\u0435\u0440\u0443 \u0410\u0422\u0411 "
            "\u0438\u043d\u0442\u0435\u0440\u043f\u0440\u0435\u0442\u0438\u0440\u043e\u0432\u0430\u0442\u044c "
            "\u0441\u043e\u0441\u0442\u043e\u044f\u043d\u0438\u0435 "
            "\u0430\u0432\u0438\u0430\u0446\u0438\u043e\u043d\u043d\u043e\u0433\u043e "
            "\u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0430."
        ),
        (
            "\u0414\u0430\u0439 \u043a\u0440\u0430\u0442\u043a\u0438\u0439 "
            "\u0432\u044b\u0432\u043e\u0434, \u043f\u0440\u0438\u0447\u0438\u043d\u044b "
            "\u0440\u0438\u0441\u043a\u0430 \u0438 "
            "\u0440\u0435\u043a\u043e\u043c\u0435\u043d\u0434\u0430\u0446\u0438\u0438. "
            "\u041d\u0435 \u0432\u044b\u0434\u0443\u043c\u044b\u0432\u0430\u0439 "
            "\u0434\u0430\u043d\u043d\u044b\u0435, \u0435\u0441\u043b\u0438 "
            "\u0438\u0445 \u043d\u0435\u0442 \u0432 \u043a\u043e\u043d\u0442\u0435\u043a\u0441\u0442\u0435."
        ),
        "",
        "\u0421\u0430\u043c\u043e\u043b\u0435\u0442:",
        f"- ID: {aircraft.aircraft_id}",
        f"- \u0411\u043e\u0440\u0442\u043e\u0432\u043e\u0439 \u043d\u043e\u043c\u0435\u0440: {aircraft.tail_number}",
        f"- \u041c\u043e\u0434\u0435\u043b\u044c: {aircraft.model}",
        f"- \u0422\u0438\u043f: {aircraft.aircraft_type or '-'}",
        f"- \u0421\u0442\u0430\u0442\u0443\u0441: {aircraft.status or '-'}",
        "",
        "\u0410\u0433\u0440\u0435\u0433\u0430\u0442:",
        f"- ID: {aggregate.aggregate_id}",
        f"- \u0421\u0435\u0440\u0438\u0439\u043d\u044b\u0439 \u043d\u043e\u043c\u0435\u0440: {aggregate.serial_number}",
        f"- \u0422\u0438\u043f: {aggregate.aggregate_type}",
        f"- \u041f\u043e\u0437\u0438\u0446\u0438\u044f: {aggregate.position or '-'}",
        f"- \u041c\u043e\u0434\u0435\u043b\u044c: {aggregate.model or '-'}",
        f"- \u0421\u0442\u0430\u0442\u0443\u0441: {aggregate.status or '-'}",
        f"- \u041d\u0430\u0440\u0430\u0431\u043e\u0442\u043a\u0430/\u0446\u0438\u043a\u043b\u044b: {aggregate.total_cycles or '-'}",
        "",
        "\u041e\u0446\u0435\u043d\u043a\u0430 \u0440\u0438\u0441\u043a\u0430:",
        f"- \u0423\u0440\u043e\u0432\u0435\u043d\u044c: {context.risk.level}",
        f"- \u0421\u0432\u043e\u0434\u043a\u0430: {context.risk.summary}",
    ]

    lines.extend(f"- \u0424\u0430\u043a\u0442\u043e\u0440: {factor}" for factor in context.risk.factors)
    lines.extend(_build_analysis_lines(context))
    lines.extend(_build_telemetry_lines(context))
    lines.extend(_build_failure_lines(context))
    lines.extend(_build_maintenance_lines(context))

    if question:
        lines.extend(
            [
                "",
                "\u0412\u043e\u043f\u0440\u043e\u0441 \u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044f:",
                question,
            ]
        )

    lines.extend(
        [
            "",
            "\u0424\u043e\u0440\u043c\u0430\u0442 \u043e\u0442\u0432\u0435\u0442\u0430:",
            "1. \u041a\u0440\u0430\u0442\u043a\u0438\u0439 \u0432\u044b\u0432\u043e\u0434.",
            "2. \u0412\u0435\u0440\u043e\u044f\u0442\u043d\u044b\u0435 \u043f\u0440\u0438\u0447\u0438\u043d\u044b.",
            "3. \u0427\u0442\u043e \u043f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u0434\u0430\u043b\u044c\u0448\u0435.",
            "4. \u041a\u0430\u043a\u0438\u0435 \u0434\u0430\u043d\u043d\u044b\u0435 \u043d\u0443\u0436\u043d\u044b \u0434\u043b\u044f \u0443\u0442\u043e\u0447\u043d\u0435\u043d\u0438\u044f.",
        ]
    )
    return "\n".join(lines)


def build_failure_explanation_prompt(
    context: FailureExplanationContext,
    question: str | None = None,
) -> str:
    failure = context.failure
    aircraft = context.aircraft
    aggregate = context.aggregate
    flight = context.flight

    lines = [
        (
            "\u0422\u044b \u043f\u043e\u043c\u043e\u0433\u0430\u0435\u0448\u044c "
            "\u0438\u043d\u0436\u0435\u043d\u0435\u0440\u0443 \u0410\u0422\u0411 "
            "\u0440\u0430\u0437\u043e\u0431\u0440\u0430\u0442\u044c "
            "\u0441\u043e\u0431\u044b\u0442\u0438\u0435 \u043e\u0442\u043a\u0430\u0437\u0430 "
            "\u0430\u0432\u0438\u0430\u0446\u0438\u043e\u043d\u043d\u043e\u0433\u043e "
            "\u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0430."
        ),
        (
            "\u0414\u0430\u0439 \u0432\u044b\u0432\u043e\u0434 \u043f\u043e "
            "\u0441\u043e\u0431\u044b\u0442\u0438\u044e, \u0432\u0435\u0440\u043e\u044f\u0442\u043d\u044b\u0435 "
            "\u043f\u0440\u0438\u0447\u0438\u043d\u044b, \u0441\u0432\u044f\u0437\u044c "
            "\u0441 \u0444\u0430\u0437\u043e\u0439 \u043f\u043e\u043b\u0435\u0442\u0430/"
            "\u043f\u043e\u0433\u043e\u0434\u043e\u0439 \u0438 "
            "\u0447\u0442\u043e \u043d\u0443\u0436\u043d\u043e "
            "\u043f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c. "
            "\u041d\u0435 \u0432\u044b\u0434\u0443\u043c\u044b\u0432\u0430\u0439 "
            "\u0434\u0430\u043d\u043d\u044b\u0435."
        ),
        "",
        "\u041e\u0442\u043a\u0430\u0437:",
        f"- ID: {failure.failure_id}",
        f"- \u0414\u0430\u0442\u0430: {failure.failure_date}",
        f"- \u0422\u0438\u043f: {failure.failure_type}",
        f"- \u0421\u0435\u0440\u044c\u0435\u0437\u043d\u043e\u0441\u0442\u044c: {failure.severity or '-'}",
        f"- \u0421\u0442\u0430\u0442\u0443\u0441: {failure.status or '-'}",
        f"- \u0424\u0430\u0437\u0430: {failure.flight_phase or '-'}",
        f"- \u041e\u043f\u0438\u0441\u0430\u043d\u0438\u0435: {failure.description or '-'}",
        "",
        "\u0421\u0430\u043c\u043e\u043b\u0435\u0442:",
        f"- ID: {aircraft.aircraft_id}",
        f"- \u0411\u043e\u0440\u0442\u043e\u0432\u043e\u0439 \u043d\u043e\u043c\u0435\u0440: {aircraft.tail_number}",
        f"- \u041c\u043e\u0434\u0435\u043b\u044c: {aircraft.model}",
        f"- \u0422\u0438\u043f: {aircraft.aircraft_type or '-'}",
        f"- \u0421\u0442\u0430\u0442\u0443\u0441: {aircraft.status or '-'}",
    ]

    lines.extend(_build_failure_aggregate_lines(context, aggregate))
    lines.extend(_build_failure_flight_lines(flight))
    lines.extend(_build_failure_maintenance_lines(context))
    lines.extend(_build_failure_history_lines(context))
    lines.extend(_build_failure_telemetry_lines(context))

    if question:
        lines.extend(
            [
                "",
                "\u0412\u043e\u043f\u0440\u043e\u0441 \u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044f:",
                question,
            ]
        )

    lines.extend(
        [
            "",
            "\u0424\u043e\u0440\u043c\u0430\u0442 \u043e\u0442\u0432\u0435\u0442\u0430:",
            "1. \u0421\u0443\u0442\u044c \u0441\u043e\u0431\u044b\u0442\u0438\u044f.",
            "2. \u0412\u0435\u0440\u043e\u044f\u0442\u043d\u044b\u0435 \u0444\u0430\u043a\u0442\u043e\u0440\u044b.",
            "3. \u0420\u0438\u0441\u043a \u0434\u043b\u044f \u044d\u043a\u0441\u043f\u043b\u0443\u0430\u0442\u0430\u0446\u0438\u0438.",
            "4. \u0420\u0435\u043a\u043e\u043c\u0435\u043d\u0434\u0443\u0435\u043c\u044b\u0435 \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u044f.",
        ]
    )
    return "\n".join(lines)


def build_operation_alert_explanation_prompt(
    detail: Any,
    question: str | None = None,
) -> str:
    payload = _to_prompt_payload(detail)
    alert = payload.get("alert") or {}
    lines = [
        "\u0422\u044b \u043f\u043e\u043c\u043e\u0433\u0430\u0435\u0448\u044c \u0438\u043d\u0436\u0435\u043d\u0435\u0440\u0443 \u0410\u0422\u0411 \u0440\u0430\u0437\u043e\u0431\u0440\u0430\u0442\u044c \u043e\u043f\u0435\u0440\u0430\u0442\u0438\u0432\u043d\u044b\u0439 \u0430\u043b\u0435\u0440\u0442.",
        "\u041d\u0443\u0436\u043d\u043e \u0434\u0430\u0442\u044c \u043a\u0440\u0430\u0442\u043a\u0443\u044e, \u043e\u0431\u044a\u044f\u0441\u043d\u0438\u043c\u0443\u044e \u0438 \u043e\u0441\u0442\u043e\u0440\u043e\u0436\u043d\u0443\u044e \u0438\u043d\u0442\u0435\u0440\u043f\u0440\u0435\u0442\u0430\u0446\u0438\u044e.",
        "",
        "\u041f\u0440\u0430\u0432\u0438\u043b\u0430 \u0434\u043b\u044f LLM:",
        "1. \u0418\u0441\u043f\u043e\u043b\u044c\u0437\u0443\u0439 \u0442\u043e\u043b\u044c\u043a\u043e \u0434\u0430\u043d\u043d\u044b\u0435 \u0438\u0437 \u043a\u043e\u043d\u0442\u0435\u043a\u0441\u0442\u0430 \u043d\u0438\u0436\u0435.",
        "2. \u041d\u0435 \u0432\u044b\u0434\u0443\u043c\u044b\u0432\u0430\u0439 \u0444\u0430\u043a\u0442\u044b, \u0434\u0430\u0442\u044b, \u043d\u043e\u0440\u043c\u044b, \u043f\u0440\u0438\u0447\u0438\u043d\u044b \u0438\u043b\u0438 \u0437\u0430\u043f\u0440\u0435\u0442\u044b.",
        "3. \u0415\u0441\u043b\u0438 \u0434\u0435\u043b\u0430\u0435\u0448\u044c \u0432\u044b\u0432\u043e\u0434, \u043d\u0430\u0437\u044b\u0432\u0430\u0439 \u0435\u0433\u043e \u043f\u0440\u0435\u0434\u043f\u043e\u043b\u043e\u0436\u0435\u043d\u0438\u0435\u043c.",
        "4. \u041d\u0435 \u043f\u0438\u0448\u0438, \u0447\u0442\u043e \u0441\u0430\u043c\u043e\u043b\u0435\u0442 \u043c\u043e\u0436\u043d\u043e \u0438\u043b\u0438 \u043d\u0435\u043b\u044c\u0437\u044f \u0434\u043e\u043f\u0443\u0441\u043a\u0430\u0442\u044c \u043a \u043f\u043e\u043b\u0435\u0442\u0443; \u044d\u0442\u043e \u0440\u0435\u0448\u0430\u0435\u0442 \u043e\u0442\u0432\u0435\u0442\u0441\u0442\u0432\u0435\u043d\u043d\u044b\u0439 \u0438\u043d\u0436\u0435\u043d\u0435\u0440.",
        "5. \u041e\u0442\u0434\u0435\u043b\u044f\u0439 \u0444\u0430\u043a\u0442\u044b, \u0438\u043d\u0442\u0435\u0440\u043f\u0440\u0435\u0442\u0430\u0446\u0438\u044e, \u0440\u0438\u0441\u043a\u0438 \u0438 \u0440\u0435\u043a\u043e\u043c\u0435\u043d\u0434\u0430\u0446\u0438\u0438.",
        "6. \u0415\u0441\u043b\u0438 \u0434\u0430\u043d\u043d\u044b\u0445 \u043c\u0430\u043b\u043e, \u043f\u0440\u044f\u043c\u043e \u043d\u0430\u043f\u0438\u0448\u0438, \u0447\u0442\u043e \u043d\u0443\u0436\u043d\u043e \u0443\u0442\u043e\u0447\u043d\u0438\u0442\u044c.",
        "",
        "\u0410\u043b\u0435\u0440\u0442:",
        f"- \u0422\u0438\u043f: {alert.get('alert_type', '-')}",
        f"- \u041a\u0440\u0438\u0442\u0438\u0447\u043d\u043e\u0441\u0442\u044c: {alert.get('severity', '-')}",
        f"- \u0418\u043d\u0434\u0435\u043a\u0441 \u0440\u0438\u0441\u043a\u0430: {alert.get('risk_score', '-')}/100",
        f"- \u0424\u0430\u043a\u0442\u043e\u0440\u044b \u0440\u0438\u0441\u043a\u0430: {', '.join(alert.get('risk_factors') or []) or '-'}",
        f"- \u0418\u0441\u0442\u043e\u0447\u043d\u0438\u043a: {alert.get('source_table', '-')}/{alert.get('source_id', '-')}",
        f"- \u041e\u043f\u0438\u0441\u0430\u043d\u0438\u0435: {alert.get('description', '-')}",
    ]

    lines.extend(_build_json_context_section("\u0418\u0441\u0445\u043e\u0434\u043d\u0430\u044f \u0437\u0430\u043f\u0438\u0441\u044c", payload.get("source")))
    lines.extend(_build_json_context_section("\u0421\u0430\u043c\u043e\u043b\u0435\u0442", payload.get("aircraft")))
    lines.extend(_build_json_context_section("\u0410\u0433\u0440\u0435\u0433\u0430\u0442", payload.get("aggregate")))
    lines.extend(_build_json_context_section("\u0420\u0435\u0439\u0441", payload.get("flight")))
    lines.extend(_build_json_context_section("\u041e\u0442\u043a\u0430\u0437", payload.get("failure")))
    lines.extend(_build_json_context_section("\u0422\u041e", payload.get("maintenance")))
    lines.extend(_build_json_context_section("\u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0439 RUL-\u0430\u043d\u0430\u043b\u0438\u0437", payload.get("latest_analysis_result")))
    lines.extend(_build_json_context_section("\u0421\u0432\u044f\u0437\u0430\u043d\u043d\u044b\u0435 \u043e\u0442\u043a\u0430\u0437\u044b", payload.get("related_failures")))
    lines.extend(_build_json_context_section("\u0421\u0432\u044f\u0437\u0430\u043d\u043d\u043e\u0435 \u0422\u041e", payload.get("related_maintenance")))
    lines.extend(_build_json_context_section("\u0421\u0432\u044f\u0437\u0430\u043d\u043d\u044b\u0435 \u0437\u0430\u0434\u0430\u0447\u0438", payload.get("related_tasks")))
    lines.extend(_build_json_context_section("\u041b\u0435\u043d\u0442\u0430 \u0441\u043e\u0431\u044b\u0442\u0438\u0439", payload.get("timeline")))
    lines.extend(_build_json_context_section("\u0411\u0430\u0437\u043e\u0432\u044b\u0435 \u0440\u0435\u043a\u043e\u043c\u0435\u043d\u0434\u0430\u0446\u0438\u0438 \u0441\u0438\u0441\u0442\u0435\u043c\u044b", payload.get("recommended_actions")))

    if question:
        lines.extend(
            [
                "",
                "\u0412\u043e\u043f\u0440\u043e\u0441 \u043f\u043e\u043b\u044c\u0437\u043e\u0432\u0430\u0442\u0435\u043b\u044f:",
                question,
            ]
        )

    lines.extend(
        [
            "",
            "\u0424\u043e\u0440\u043c\u0430\u0442 \u043e\u0442\u0432\u0435\u0442\u0430:",
            "1. \u0421\u0443\u0442\u044c \u0430\u043b\u0435\u0440\u0442\u0430 \u0432 1-2 \u043f\u0440\u0435\u0434\u043b\u043e\u0436\u0435\u043d\u0438\u044f\u0445.",
            "2. \u0424\u0430\u043a\u0442\u044b \u0438\u0437 \u0434\u0430\u043d\u043d\u044b\u0445.",
            "3. \u041e\u0441\u0442\u043e\u0440\u043e\u0436\u043d\u0430\u044f \u0438\u043d\u0442\u0435\u0440\u043f\u0440\u0435\u0442\u0430\u0446\u0438\u044f.",
            "4. \u0420\u0438\u0441\u043a \u0434\u043b\u044f \u044d\u043a\u0441\u043f\u043b\u0443\u0430\u0442\u0430\u0446\u0438\u0438.",
            "5. \u0427\u0442\u043e \u043f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u0434\u0430\u043b\u044c\u0448\u0435.",
            "6. \u041a\u0430\u043a\u0438\u0445 \u0434\u0430\u043d\u043d\u044b\u0445 \u043d\u0435 \u0445\u0432\u0430\u0442\u0430\u0435\u0442.",
        ]
    )
    return "\n".join(lines)


def _to_prompt_payload(value: Any) -> dict[str, Any]:
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, dict):
        return value
    raise TypeError("Unsupported prompt payload type")


def _build_json_context_section(title: str, value: Any) -> list[str]:
    if value is None or value == []:
        return ["", f"{title}:", "- \u041d\u0435\u0442 \u0434\u0430\u043d\u043d\u044b\u0445."]
    return [
        "",
        f"{title}:",
        "```json",
        json.dumps(value, ensure_ascii=False, indent=2, default=str),
        "```",
    ]


def _build_telemetry_lines(context: AggregateOverviewContext) -> list[str]:
    lines = [
        "",
        "\u0422\u0435\u043b\u0435\u043c\u0435\u0442\u0440\u0438\u044f:",
        f"- \u0417\u0430\u043f\u0438\u0441\u0435\u0439: {context.telemetry_count}",
        f"- \u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0439 \u0446\u0438\u043a\u043b: {context.latest_cycle_number or '-'}",
    ]

    if context.latest_telemetry is None:
        lines.append("- \u041f\u043e\u0441\u043b\u0435\u0434\u043d\u044f\u044f \u0442\u0435\u043b\u0435\u043c\u0435\u0442\u0440\u0438\u044f: \u043d\u0435\u0442")
        return lines

    lines.append(
        "- \u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0435 \u043a\u043b\u044e\u0447\u0435\u0432\u044b\u0435 "
        f"\u0441\u0435\u043d\u0441\u043e\u0440\u044b: {_format_sensor_snapshot(context.latest_telemetry)}"
    )
    recent_cycles = ", ".join(str(record.cycle_number) for record in context.recent_telemetry_records)
    lines.append(f"- \u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0435 \u0446\u0438\u043a\u043b\u044b \u0432 \u0432\u044b\u0431\u043e\u0440\u043a\u0435: {recent_cycles}")
    return lines


def _build_failure_lines(context: AggregateOverviewContext) -> list[str]:
    lines = [
        "",
        "\u041e\u0442\u043a\u0430\u0437\u044b:",
        f"- \u0412\u0441\u0435\u0433\u043e: {context.failures_count}",
    ]
    if not context.recent_failures:
        lines.append("- \u041f\u043e \u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0443 \u043e\u0442\u043a\u0430\u0437\u044b \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d\u044b.")
        return lines

    for item in context.recent_failures:
        failure = item.failure
        lines.append(
            f"- {failure.failure_date}: {failure.failure_type}; "
            f"\u0441\u0435\u0440\u044c\u0435\u0437\u043d\u043e\u0441\u0442\u044c: {failure.severity or '-'}; "
            f"\u0441\u0442\u0430\u0442\u0443\u0441: {failure.status or '-'}; "
            f"\u0440\u0435\u0439\u0441: {item.flight_number or '-'}; "
            f"\u0444\u0430\u0437\u0430: {failure.flight_phase or '-'}."
        )
    return lines


def _build_maintenance_lines(context: AggregateOverviewContext) -> list[str]:
    lines = [
        "",
        "\u0422\u0435\u0445\u043d\u0438\u0447\u0435\u0441\u043a\u043e\u0435 \u043e\u0431\u0441\u043b\u0443\u0436\u0438\u0432\u0430\u043d\u0438\u0435:",
        f"- \u0412\u0441\u0435\u0433\u043e: {context.maintenance_count}",
    ]
    if not context.maintenance_events:
        lines.append("- \u041c\u0435\u0440\u043e\u043f\u0440\u0438\u044f\u0442\u0438\u044f \u0422\u041e \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d\u044b.")
        return lines

    for maintenance in context.maintenance_events:
        lines.append(
            f"- {maintenance.planned_date or '-'}: {maintenance.maintenance_type}; "
            f"\u043f\u0440\u0438\u0447\u0438\u043d\u0430: {maintenance.maintenance_reason or '-'}; "
            f"\u0441\u0442\u0430\u0442\u0443\u0441: {maintenance.status or '-'}; "
            f"\u0440\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442: {maintenance.result or '-'}."
        )
    return lines


def _format_sensor_snapshot(record: TelemetryRecord) -> str:
    sensor_names = (
        "sensor_2",
        "sensor_3",
        "sensor_4",
        "sensor_7",
        "sensor_11",
        "sensor_12",
        "sensor_15",
        "sensor_20",
        "sensor_21",
    )
    parts = []
    for sensor_name in sensor_names:
        value = getattr(record, sensor_name)
        if value is not None:
            parts.append(f"{sensor_name}={_format_decimal(value)}")
    return ", ".join(parts) if parts else "-"


def _format_decimal(value: Decimal) -> str:
    return format(value.normalize(), "f")


def _build_analysis_lines(context: AggregateOverviewContext) -> list[str]:
    lines = [
        "",
        "\u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0439 RUL-\u0430\u043d\u0430\u043b\u0438\u0437:",
    ]
    analysis = context.latest_analysis_result
    if analysis is None:
        lines.append(
            "- \u0421\u043e\u0445\u0440\u0430\u043d\u0435\u043d\u043d\u044b\u0445 "
            "\u0440\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442\u043e\u0432 "
            "\u0430\u043d\u0430\u043b\u0438\u0437\u0430 \u043f\u043e\u043a\u0430 \u043d\u0435\u0442."
        )
        return lines

    lines.extend(
        [
            f"- ID: {analysis.analysis_id}",
            f"- \u0426\u0438\u043a\u043b: {analysis.cycle_number}",
            f"- \u041f\u0440\u043e\u0433\u043d\u043e\u0437 RUL: {analysis.predicted_rul}",
            f"- \u0421\u0442\u0430\u0442\u0443\u0441 RUL: {analysis.rul_status or '-'}",
            f"- \u0410\u043d\u043e\u043c\u0430\u043b\u0438\u044f: {analysis.anomaly_detected}",
            f"- anomaly_score: {analysis.anomaly_score or '-'}",
            f"- \u041c\u043e\u0434\u0435\u043b\u044c: {analysis.model_name or '-'} {analysis.model_version or ''}".strip(),
            f"- \u0414\u0430\u0442\u0430 \u0430\u043d\u0430\u043b\u0438\u0437\u0430: {analysis.created_at}",
        ]
    )
    return lines


def _build_failure_aggregate_lines(
    context: FailureExplanationContext,
    aggregate,
) -> list[str]:
    lines = [
        "",
        "\u0410\u0433\u0440\u0435\u0433\u0430\u0442:",
    ]
    if aggregate is None:
        lines.append("- \u0410\u0433\u0440\u0435\u0433\u0430\u0442 \u043d\u0435 \u0443\u043a\u0430\u0437\u0430\u043d.")
        return lines

    lines.extend(
        [
            f"- ID: {aggregate.aggregate_id}",
            f"- \u0421\u0435\u0440\u0438\u0439\u043d\u044b\u0439 \u043d\u043e\u043c\u0435\u0440: {aggregate.serial_number}",
            f"- \u0422\u0438\u043f: {aggregate.aggregate_type}",
            f"- \u041f\u043e\u0437\u0438\u0446\u0438\u044f: {aggregate.position or '-'}",
            f"- \u041c\u043e\u0434\u0435\u043b\u044c: {aggregate.model or '-'}",
            f"- \u0421\u0442\u0430\u0442\u0443\u0441: {aggregate.status or '-'}",
            f"- \u041d\u0430\u0440\u0430\u0431\u043e\u0442\u043a\u0430/\u0446\u0438\u043a\u043b\u044b: {aggregate.total_cycles or '-'}",
        ]
    )
    if context.aggregate_risk is not None:
        lines.extend(
            [
                f"- \u0420\u0438\u0441\u043a \u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0430: {context.aggregate_risk.level}",
                f"- \u0421\u0432\u043e\u0434\u043a\u0430 \u0440\u0438\u0441\u043a\u0430: {context.aggregate_risk.summary}",
            ]
        )
    if context.aggregate_latest_analysis_result is not None:
        analysis = context.aggregate_latest_analysis_result
        lines.append(
            f"- \u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0439 RUL-\u043f\u0440\u043e\u0433\u043d\u043e\u0437: "
            f"{analysis.predicted_rul} \u0446\u0438\u043a\u043b\u043e\u0432; "
            f"\u0441\u0442\u0430\u0442\u0443\u0441: {analysis.rul_status or '-'}; "
            f"anomaly_score: {analysis.anomaly_score or '-'}; "
            f"\u043c\u043e\u0434\u0435\u043b\u044c: {analysis.model_name or '-'}."
        )
    else:
        lines.append(
            "- \u0421\u043e\u0445\u0440\u0430\u043d\u0435\u043d\u043d\u044b\u0439 "
            "RUL-\u043f\u0440\u043e\u0433\u043d\u043e\u0437 \u043f\u043e "
            "\u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0443 \u043e\u0442\u0441\u0443\u0442\u0441\u0442\u0432\u0443\u0435\u0442."
        )
    return lines


def _build_failure_flight_lines(flight) -> list[str]:
    lines = [
        "",
        "\u0420\u0435\u0439\u0441 \u0438 \u043c\u0435\u0442\u0435\u043e\u0443\u0441\u043b\u043e\u0432\u0438\u044f:",
    ]
    if flight is None:
        lines.append("- \u041e\u0442\u043a\u0430\u0437 \u043d\u0435 \u043f\u0440\u0438\u0432\u044f\u0437\u0430\u043d \u043a \u043a\u043e\u043d\u043a\u0440\u0435\u0442\u043d\u043e\u043c\u0443 \u0440\u0435\u0439\u0441\u0443.")
        return lines

    lines.extend(
        [
            f"- ID: {flight.flight_id}",
            f"- \u041d\u043e\u043c\u0435\u0440: {flight.flight_number or '-'}",
            f"- \u041c\u0430\u0440\u0448\u0440\u0443\u0442: {flight.departure_airport or '-'} -> {flight.arrival_airport or '-'}",
            f"- \u0412\u044b\u043b\u0435\u0442: {flight.departure_time or '-'}",
            f"- \u041f\u0440\u0438\u0431\u044b\u0442\u0438\u0435: {flight.arrival_time or '-'}",
            f"- \u041d\u0430\u043b\u0435\u0442: {flight.flight_hours or '-'}",
            f"- \u041f\u043e\u0433\u043e\u0434\u0430: {flight.weather_conditions or '-'}",
            f"- \u0421\u0442\u0430\u0442\u0443\u0441 \u0440\u0435\u0439\u0441\u0430: {flight.status or '-'}",
        ]
    )
    return lines


def _build_failure_maintenance_lines(context: FailureExplanationContext) -> list[str]:
    lines = [
        "",
        "\u0421\u0432\u044f\u0437\u0430\u043d\u043d\u043e\u0435 \u0422\u041e:",
    ]
    if not context.maintenance_events:
        lines.append("- \u0421\u0432\u044f\u0437\u0430\u043d\u043d\u044b\u0435 \u043c\u0435\u0440\u043e\u043f\u0440\u0438\u044f\u0442\u0438\u044f \u0422\u041e \u043d\u0435 \u043d\u0430\u0439\u0434\u0435\u043d\u044b.")
        return lines

    for maintenance in context.maintenance_events:
        lines.append(
            f"- {maintenance.planned_date or '-'}: {maintenance.maintenance_type}; "
            f"\u0441\u0442\u0430\u0442\u0443\u0441: {maintenance.status or '-'}; "
            f"\u0440\u0435\u0437\u0443\u043b\u044c\u0442\u0430\u0442: {maintenance.result or '-'}."
        )
    return lines


def _build_failure_history_lines(context: FailureExplanationContext) -> list[str]:
    lines = [
        "",
        "\u0418\u0441\u0442\u043e\u0440\u0438\u044f \u043f\u043e \u044d\u0442\u043e\u043c\u0443 \u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0443:",
    ]
    if not context.aggregate_recent_failures:
        lines.append("- \u0414\u0440\u0443\u0433\u0438\u0445 \u043d\u0435\u0434\u0430\u0432\u043d\u0438\u0445 \u043e\u0442\u043a\u0430\u0437\u043e\u0432 \u043d\u0435\u0442.")
        return lines

    for item in context.aggregate_recent_failures:
        failure = item.failure
        lines.append(
            f"- {failure.failure_date}: {failure.failure_type}; "
            f"\u0441\u0435\u0440\u044c\u0435\u0437\u043d\u043e\u0441\u0442\u044c: {failure.severity or '-'}; "
            f"\u0440\u0435\u0439\u0441: {item.flight_number or '-'}; "
            f"\u0444\u0430\u0437\u0430: {failure.flight_phase or '-'}."
        )
    return lines


def _build_failure_telemetry_lines(context: FailureExplanationContext) -> list[str]:
    lines = [
        "",
        "\u0422\u0435\u043b\u0435\u043c\u0435\u0442\u0440\u0438\u044f \u0430\u0433\u0440\u0435\u0433\u0430\u0442\u0430:",
        f"- \u0417\u0430\u043f\u0438\u0441\u0435\u0439: {context.aggregate_telemetry_count}",
        f"- \u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0439 \u0446\u0438\u043a\u043b: {context.aggregate_latest_cycle_number or '-'}",
    ]
    if not context.aggregate_recent_telemetry_records:
        lines.append("- \u0414\u0430\u043d\u043d\u044b\u0435 \u0442\u0435\u043b\u0435\u043c\u0435\u0442\u0440\u0438\u0438 \u043e\u0442\u0441\u0443\u0442\u0441\u0442\u0432\u0443\u044e\u0442.")
        return lines

    latest_record = context.aggregate_recent_telemetry_records[0]
    lines.append(
        "- \u041a\u043b\u044e\u0447\u0435\u0432\u044b\u0435 \u0441\u0435\u043d\u0441\u043e\u0440\u044b: "
        f"{_format_sensor_snapshot(latest_record)}"
    )
    return lines
