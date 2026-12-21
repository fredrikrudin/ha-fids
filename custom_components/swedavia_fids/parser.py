"""Turn Swedavia API responses into the compact rows the sensors and card use.

Pure Python (no Home Assistant imports) so it can be tested on its own.
The parser is defensive: the FlightInfo model has nested objects that may be
missing, empty or shaped slightly differently, and none of that may break the board.
"""

from __future__ import annotations

from datetime import datetime, timedelta, tzinfo
import re
from typing import Any

# IATA (SK1417, D82617) or ICAO (BLX375) airline code + number
_FLIGHT_RE = re.compile(r"^([A-Z]{3}|[A-Z0-9]{2})(\d{1,4}[A-Z]?)$")

# Status categories the card colours by, in order of precedence.
# Each: (category, codes, words in the English or Swedish status text)
_CATEGORIES: list[tuple[str, set[str], tuple[str, ...]]] = [
    # DEL is "Deleted" in Swedavia's data: the flight is off the board (not "delayed")
    ("deleted", {"DEL"}, ("deleted", "raderad", "borttagen")),
    ("cancelled", {"CAN", "CNL", "CX"}, ("cancel", "inställ")),
    ("diverted", {"DIV"}, ("divert", "omdirig")),
    ("departed", {"DEP", "AIR", "ABN"}, ("departed", "avgått", "airborne")),
    ("landed", {"LAN", "ARR", "ONB", "IBK"}, ("landed", "landat", "arrived", "ankommit")),
    ("baggage", {"BAG"}, ("baggage", "bagage")),
    ("final_call", {"FCL", "LCL"}, ("final call", "last call", "sista utrop")),
    ("boarding", {"BRD", "BOR", "BDG"}, ("boarding", "ombordstigning")),
    ("gate_closed", {"GCL", "GTC"}, ("gate closed", "gate stängd", "closed", "stängd")),
    ("go_to_gate", {"GTG", "GTD"}, ("go to gate", "gå till gate")),
    ("gate_open", {"GOP", "GTO"}, ("gate open", "gate öppen")),
    ("delayed", {"NXT"}, ("delay", "försen", "new time", "ny tid")),
]
# Categories that mean the flight is over for the board
_DONE = {"departed", "landed", "cancelled", "diverted"}


def _get(obj: Any, *path: str) -> Any:
    for key in path:
        if not isinstance(obj, dict):
            return None
        obj = obj.get(key)
    return obj


def _text(value: Any) -> str:
    """A text field, or the first text of a remarks list."""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        for item in value:
            text = _text(item.get("text") if isinstance(item, dict) else item)
            if text:
                return text
    return ""


def parse_time(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:  # the API uses UTC fields (…Utc)
        from datetime import timezone

        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def format_flight(flight_id: str) -> str:
    """'SK1417' -> 'SK 1417'."""
    flight_id = (flight_id or "").strip().upper().replace(" ", "")
    match = _FLIGHT_RE.match(flight_id)
    return f"{match.group(1)} {match.group(2)}" if match else flight_id


def _codeshares(value: Any, own: str) -> list[str]:
    """Collect codeshare flight numbers from whatever shape codeShareData has."""
    found: list[str] = []

    def walk(item: Any) -> None:
        if isinstance(item, str):
            code = format_flight(item)
            if _FLIGHT_RE.match(item.strip().upper().replace(" ", "")) and code != own and code not in found:
                found.append(code)
        elif isinstance(item, list):
            for sub in item:
                walk(sub)
        elif isinstance(item, dict):
            for sub in item.values():
                walk(sub)

    walk(value)
    return found


def categorize(code: str, text_en: str, text_sv: str, sched: datetime | None, est: datetime | None) -> str:
    code = (code or "").upper()
    words = f"{text_en} {text_sv}".lower()
    for category, codes, keys in _CATEGORIES:
        if code in codes or any(key in words for key in keys):
            return category
    if sched and est and est - sched >= timedelta(minutes=5):
        return "delayed"
    return "scheduled"


def parse_flight(raw: dict[str, Any], direction: str, tz: tzinfo) -> dict[str, Any] | None:
    """One FlightInfo flight -> a compact board row (None if unusable)."""
    if not isinstance(raw, dict):
        return None
    times = raw.get("departureTime" if direction == "departures" else "arrivalTime") or {}
    sched = parse_time(_get(times, "scheduledUtc"))
    if sched is None:
        return None
    est = parse_time(_get(times, "estimatedUtc"))
    actual = parse_time(_get(times, "actualUtc"))

    other = "arrival" if direction == "departures" else "departure"
    status = raw.get("locationAndStatus") or {}
    status_en = _text(status.get("flightLegStatusEnglish")) or _text(raw.get("remarksEnglish"))
    status_sv = _text(status.get("flightLegStatusSwedish")) or _text(raw.get("remarksSwedish"))
    code = _text(status.get("flightLegStatus"))
    flight = format_flight(_text(raw.get("flightId")))

    local_sched = sched.astimezone(tz)
    shown_new = actual or est
    new_time = None
    if shown_new and abs(shown_new - sched) >= timedelta(minutes=1):
        new_time = shown_new.astimezone(tz).strftime("%H:%M")

    baggage = raw.get("baggage") or {}
    return {
        "flight": flight,
        "codeshares": _codeshares(raw.get("codeShareData"), flight),
        "airline": _text(_get(raw, "airlineOperator", "name")),
        "scheduled": local_sched.isoformat(),
        "time": local_sched.strftime("%H:%M"),
        "new_time": new_time,
        "expected": (actual or est or sched).astimezone(tz).isoformat(),
        "airport_sv": _text(raw.get(f"{other}AirportSwedish")) or _text(raw.get(f"{other}AirportEnglish")),
        "airport_en": _text(raw.get(f"{other}AirportEnglish")) or _text(raw.get(f"{other}AirportSwedish")),
        "iata": _text(raw.get(f"{other}AirportIata")),
        "gate": _text(status.get("gate")),
        "terminal": _text(status.get("terminal")),
        "belt": _text(baggage.get("baggageClaimUnit")) if isinstance(baggage, dict) else "",
        "status_en": status_en,
        "status_sv": status_sv,
        "status_code": code,
        "category": categorize(code, status_en, status_sv, sched, est),
    }


def flights_from_response(payload: Any) -> list[dict[str, Any]]:
    """The flights list of a FlightInfo response (dict with 'flights' or a bare list)."""
    if isinstance(payload, dict):
        payload = payload.get("flights") or payload.get("Flights") or []
    return [f for f in payload if isinstance(f, dict)] if isinstance(payload, list) else []


def build_board(
    raw_flights: list[dict[str, Any]],
    direction: str,
    tz: tzinfo,
    now: datetime,
    keep_done_min: int,
    max_flights: int,
) -> list[dict[str, Any]]:
    """Rows for the board: upcoming flights plus recently finished ones, by time."""
    rows: dict[tuple[str, str], dict[str, Any]] = {}
    cutoff = now - timedelta(minutes=keep_done_min)
    for raw in raw_flights:
        row = parse_flight(raw, direction, tz)
        if row is None:
            continue
        if row["category"] == "deleted":
            continue
        expected = datetime.fromisoformat(row["expected"])
        if row["category"] in _DONE and expected < cutoff:
            continue
        if row["category"] not in _DONE and expected < now - timedelta(minutes=60):
            continue  # stale: over an hour past its time and never got a final status
        rows[(row["flight"], row["scheduled"])] = row  # same flight twice: last wins
    ordered = sorted(rows.values(), key=lambda r: (r["scheduled"], r["flight"]))
    return ordered[:max_flights]


def parse_wait_times(payload: Any) -> list[dict[str, Any]]:
    """WaitTime API response -> list of checkpoints."""
    if isinstance(payload, dict):
        for key in ("queues", "waitTimes", "checkpoints", "items"):
            if isinstance(payload.get(key), list):
                payload = payload[key]
                break
        else:
            payload = [payload] if "queueName" in payload else []
    if not isinstance(payload, list):
        return []
    result = []
    for item in payload:
        if not isinstance(item, dict):
            continue
        name = _text(item.get("queueName")) or _text(item.get("name"))
        if not name:
            continue
        minutes = None
        for key in ("currentProjectedWaitTime", "projectedWaitTime", "waitTime", "currentWaitTime"):
            value = item.get(key)
            if isinstance(value, (int, float)):
                minutes = int(round(value))
                break
        result.append({
            "id": str(item.get("id", name)),
            "name": name,
            "minutes": minutes,
            "overflow": bool(item.get("overflow", False)),
            "fast_track": bool(item.get("isFastTrack", False)),
            "terminal": _text(item.get("terminal")),
        })
    return result
