import json
from typing import Any

from app.analytics.event_manager import ManagedRiskEvent

_VALID_STATES = {"detected", "active", "resolved"}
_VALID_RISK_LEVELS = {"unknown", "low", "medium", "high"}
_REQUIRED_FIELDS = (
    "event_id",
    "track_id_a",
    "track_id_b",
    "state",
    "risk_level",
    "first_frame",
    "last_frame",
    "prototype_disclaimer",
)


def validate_event_data(event: ManagedRiskEvent | dict[str, Any]) -> dict[str, Any]:
    """Validate a ManagedRiskEvent or dict before JSON serialization."""
    if isinstance(event, ManagedRiskEvent):
        data = event.to_dict()
    elif isinstance(event, dict):
        data = dict(event)
    else:
        raise TypeError("event must be a ManagedRiskEvent or a dictionary")

    for field_name in _REQUIRED_FIELDS:
        if field_name not in data or data[field_name] is None:
            raise ValueError(f"Missing required event field: {field_name}")

    if not isinstance(data["event_id"], str) or not data["event_id"].strip():
        raise ValueError("event_id must be a non-empty string")
    if data["state"] not in _VALID_STATES:
        raise ValueError(f"Invalid event state: {data['state']}")
    if data["risk_level"] not in _VALID_RISK_LEVELS:
        raise ValueError(f"Invalid risk_level: {data['risk_level']}")
    if int(data["last_frame"]) < int(data["first_frame"]):
        raise ValueError("last_frame must be >= first_frame")

    return data


def serialize_event(event: ManagedRiskEvent | dict[str, Any]) -> str:
    """Validate and serialize a single risk event to a JSON string."""
    validated = validate_event_data(event)
    return json.dumps(validated, indent=2)


def serialize_events(events: list[ManagedRiskEvent | dict[str, Any]]) -> str:
    """Validate and serialize a list of risk events to a JSON array string."""
    validated = [validate_event_data(ev) for ev in events]
    return json.dumps(validated, indent=2)
