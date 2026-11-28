"""Look up sensors and export their recorded Home Assistant states."""

import csv
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, tzinfo
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import quote

from . import HomeAssistantError
from .client import HomeAssistantClient

# The history endpoint needs a start time. The Unix epoch predates Home Assistant.
EARLIEST_HISTORY = datetime(1970, 1, 1, tzinfo=UTC)

# For modern dates, this epoch accounts for Excel's fictitious February 29, 1900.
EXCEL_EPOCH = datetime(1899, 12, 30)


@dataclass(frozen=True)
class HistoryRow:
    timestamp: datetime
    entity_id: str
    state: str
    unit: str


def find_sensors(client: HomeAssistantClient, terms: list[str]) -> list[tuple[str, str]]:
    states = client.get("/api/states")
    if not isinstance(states, list):
        raise HomeAssistantError(f"Home {client.home!r} returned an invalid state list.")

    fragments = [_search_text(term) for term in terms]
    matches = []
    try:
        for entry in states:
            entity_id = entry["entity_id"]
            if not entity_id.startswith(("sensor.", "binary_sensor.")):
                continue
            name = entry["attributes"].get("friendly_name") or ""
            search_id, search_name = _search_text(entity_id), _search_text(name)
            if all(fragment in search_id or fragment in search_name for fragment in fragments):
                matches.append((entity_id, name))
    except (AttributeError, KeyError, TypeError):
        raise HomeAssistantError(f"Home {client.home!r} returned an invalid state entry.") from None
    return sorted(matches)


def _search_text(value: str) -> str:
    return " ".join(value.casefold().replace("_", " ").split())


def sensor_ids(values: list[str]) -> list[str]:
    entities = dict.fromkeys(item.strip().lower() for value in values for item in value.split(","))
    for entity in entities:
        if re.fullmatch(r"\w+\.\w+", entity) is None:
            raise HomeAssistantError(f"Invalid entity ID {entity!r}. Use a full ID such as sensor.pool_temperature.")
    return list(entities)


def history_window(
    start: str | None, end: str | None, duration: str | None = None
) -> tuple[datetime, datetime]:
    if start is not None and end is not None and duration is not None:
        raise HomeAssistantError("Use --duration with at most one of --start and --end.")

    try:
        until = _parse_boundary(end) if end is not None else datetime.now(UTC)
        since = _parse_boundary(start) if start is not None else None
    except (ValueError, OverflowError):
        raise HomeAssistantError(
            "Use YYYY-MM-DD or an ISO timestamp with a UTC offset for --start and --end."
        ) from None

    if duration is not None:
        try:
            length = _parse_duration(duration)
            if since is None:
                since = until - length
            else:
                until = since + length
        except ValueError:
            raise HomeAssistantError("--duration must be a positive length such as 30m, 2h, or 1d12h.") from None
        except OverflowError:
            raise HomeAssistantError("--duration puts the time window outside the supported date range.") from None

    since = since if since is not None else EARLIEST_HISTORY
    if since >= until:
        raise HomeAssistantError("--start must be earlier than --end.")
    return since, until


def _parse_duration(value: str) -> timedelta:
    units = {"s": 1, "m": 60, "h": 3600, "d": 86400, "w": 604800}
    component = r"([0-9]+)([smhdw])"
    if re.fullmatch(f"(?:{component})+", value) is None:
        raise ValueError("Expected amounts with time units.")
    seconds = sum(int(amount) * units[unit] for amount, unit in re.findall(component, value))
    if seconds == 0:
        raise ValueError("Expected a positive duration.")
    return timedelta(seconds=seconds)


def _parse_boundary(value: str) -> datetime:
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return datetime.fromisoformat(value).replace(tzinfo=UTC)
    return _utc_timestamp(value)


def _utc_timestamp(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("Expected a timestamp with an offset.")
    return parsed.astimezone(UTC)


def read_history(
    client: HomeAssistantClient, entities: list[str], start: datetime, end: datetime
) -> list[HistoryRow]:
    path = f"/api/history/period/{quote(start.isoformat(), safe='')}"
    groups = client.get(path, {
        "filter_entity_id": ",".join(entities),
        "end_time": end.isoformat(),
        "significant_changes_only": "0",
        "skip_initial_state": "1",
    })
    if not isinstance(groups, list):
        raise HomeAssistantError(f"Home {client.home!r} returned an invalid history response.")

    rows = []
    try:
        for group in groups:
            for entry in group:
                rows.append(HistoryRow(
                    _utc_timestamp(entry.get("last_updated") or entry["last_changed"]),
                    entry["entity_id"],
                    entry["state"],
                    entry["attributes"].get("unit_of_measurement") or "",
                ))
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        raise HomeAssistantError(f"Home {client.home!r} returned an invalid history row.") from None
    return sorted(rows, key=lambda row: (row.timestamp, row.entity_id))


def _excel_serial(timestamp: datetime) -> float:
    wall_time = timestamp.replace(tzinfo=None)
    return (wall_time - EXCEL_EPOCH) / timedelta(days=1)


def write_history_csv(
    path: Path, rows: list[HistoryRow], time_zone: tzinfo, *, excel_dates: bool = False
) -> None:
    # Replace the destination only after a complete export has been written.
    output = NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False)
    temporary = Path(output.name)
    try:
        with output:
            writer = csv.writer(output)
            writer.writerow(("timestamp", "entity_id", "state", "unit_of_measurement"))
            for row in rows:
                timestamp = row.timestamp.astimezone(time_zone)
                value = _excel_serial(timestamp) if excel_dates else timestamp.isoformat()
                writer.writerow((value, row.entity_id, row.state, row.unit))
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
