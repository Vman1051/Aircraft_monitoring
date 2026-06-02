from __future__ import annotations


FAILURE_STATUS_DETECTED = "\u041e\u0431\u043d\u0430\u0440\u0443\u0436\u0435\u043d"
FAILURE_STATUS_IN_PROGRESS = "\u0412 \u0440\u0430\u0431\u043e\u0442\u0435"
FAILURE_STATUS_CLOSED = "\u0417\u0430\u043a\u0440\u044b\u0442"

MAINTENANCE_STATUS_PLANNED = "\u0417\u0430\u043f\u043b\u0430\u043d\u0438\u0440\u043e\u0432\u0430\u043d\u043e"
MAINTENANCE_STATUS_IN_PROGRESS = "\u0412 \u043f\u0440\u043e\u0446\u0435\u0441\u0441\u0435"
MAINTENANCE_STATUS_COMPLETED = "\u0417\u0430\u0432\u0435\u0440\u0448\u0435\u043d\u043e"

FAILURE_STATUSES = (
    FAILURE_STATUS_DETECTED,
    FAILURE_STATUS_IN_PROGRESS,
    FAILURE_STATUS_CLOSED,
)
MAINTENANCE_STATUSES = (
    MAINTENANCE_STATUS_PLANNED,
    MAINTENANCE_STATUS_IN_PROGRESS,
    MAINTENANCE_STATUS_COMPLETED,
)

FAILURE_STATUS_TRANSITIONS = {
    None: set(FAILURE_STATUSES),
    FAILURE_STATUS_DETECTED: {FAILURE_STATUS_IN_PROGRESS, FAILURE_STATUS_CLOSED},
    FAILURE_STATUS_IN_PROGRESS: {FAILURE_STATUS_CLOSED},
    FAILURE_STATUS_CLOSED: set(),
}

MAINTENANCE_STATUS_TRANSITIONS = {
    None: set(MAINTENANCE_STATUSES),
    MAINTENANCE_STATUS_PLANNED: {MAINTENANCE_STATUS_IN_PROGRESS, MAINTENANCE_STATUS_COMPLETED},
    MAINTENANCE_STATUS_IN_PROGRESS: {MAINTENANCE_STATUS_COMPLETED},
    MAINTENANCE_STATUS_COMPLETED: set(),
}


def validate_failure_status(status: str) -> None:
    _validate_known_status(status, FAILURE_STATUSES, "failure")


def validate_maintenance_status(status: str) -> None:
    _validate_known_status(status, MAINTENANCE_STATUSES, "maintenance")


def validate_failure_transition(current_status: str | None, new_status: str) -> None:
    validate_failure_status(new_status)
    _validate_transition(current_status, new_status, FAILURE_STATUS_TRANSITIONS, "failure")


def validate_maintenance_transition(current_status: str | None, new_status: str) -> None:
    validate_maintenance_status(new_status)
    _validate_transition(current_status, new_status, MAINTENANCE_STATUS_TRANSITIONS, "maintenance")


def get_failure_next_statuses(current_status: str | None) -> list[str]:
    return _get_next_statuses(current_status, FAILURE_STATUS_TRANSITIONS, FAILURE_STATUSES)


def get_maintenance_next_statuses(current_status: str | None) -> list[str]:
    return _get_next_statuses(current_status, MAINTENANCE_STATUS_TRANSITIONS, MAINTENANCE_STATUSES)


def _validate_known_status(status: str, allowed_statuses: tuple[str, ...], entity_name: str) -> None:
    if status not in allowed_statuses:
        allowed = ", ".join(allowed_statuses)
        raise ValueError(f"Unknown {entity_name} status: {status}. Allowed: {allowed}")


def _validate_transition(
    current_status: str | None,
    new_status: str,
    transitions: dict[str | None, set[str]],
    entity_name: str,
) -> None:
    if current_status == new_status:
        return

    allowed_next_statuses = transitions.get(current_status)
    if allowed_next_statuses is None:
        raise ValueError(f"Unknown current {entity_name} status: {current_status}")
    if new_status not in allowed_next_statuses:
        allowed = ", ".join(sorted(allowed_next_statuses)) or "no transitions"
        raise ValueError(
            f"Invalid {entity_name} status transition: {current_status} -> {new_status}. "
            f"Allowed next statuses: {allowed}"
        )


def _get_next_statuses(
    current_status: str | None,
    transitions: dict[str | None, set[str]],
    ordered_statuses: tuple[str, ...],
) -> list[str]:
    allowed_next_statuses = transitions.get(current_status, set())
    return [status for status in ordered_statuses if status in allowed_next_statuses]
