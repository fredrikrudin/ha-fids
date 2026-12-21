"""What changed on a watched flight, and the notification text for it.

Pure Python (no Home Assistant imports) so it can be tested on its own.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

# Events a watch can notify about
EVENTS = ["gate", "new_time", "boarding", "gate_closed", "cancelled", "done", "belt"]
DEPARTURE_EVENTS = ["gate", "new_time", "boarding", "gate_closed", "cancelled", "done"]
ARRIVAL_EVENTS = ["new_time", "cancelled", "done", "belt"]

_DONE = {"departed", "landed", "cancelled", "diverted"}

_TEXT = {
    "sv": {
        "to": "→",
        "from": "från",
        "watching": "Bevakar {flight} {route}, {time}{gate}. Du får notiser här.",
        "gate_new": "Gate {gate}",
        "gate_changed": "Ny gate: {gate} (var {old})",
        "new_time": "Ny tid {new} (ordinarie {time})",
        "boarding": "Boarding har börjat{at_gate}",
        "final_call": "Sista utrop{at_gate}",
        "gate_closed": "Gaten är stängd",
        "cancelled": "Flyget är inställt",
        "diverted": "Flyget är omdirigerat",
        "departed": "Har avgått{at}",
        "landed": "Har landat{at}",
        "belt": "Bagage på band {belt}",
        "at_gate": ", gate {gate}",
        "at": " {time}",
        "stopped": "Bevakningen av {flight} är avslutad.",
    },
    "en": {
        "to": "→",
        "from": "from",
        "watching": "Watching {flight} {route}, {time}{gate}. Notifications will arrive here.",
        "gate_new": "Gate {gate}",
        "gate_changed": "New gate: {gate} (was {old})",
        "new_time": "New time {new} (scheduled {time})",
        "boarding": "Boarding has started{at_gate}",
        "final_call": "Final call{at_gate}",
        "gate_closed": "The gate is closed",
        "cancelled": "The flight is cancelled",
        "diverted": "The flight is diverted",
        "departed": "Has departed{at}",
        "landed": "Has landed{at}",
        "belt": "Baggage on belt {belt}",
        "at_gate": ", gate {gate}",
        "at": " {time}",
        "stopped": "Stopped watching {flight}.",
    },
}


def lang_of(language: str | None) -> str:
    return "sv" if (language or "").lower().startswith("sv") else "en"


def place(row: dict[str, Any], lang: str) -> str:
    return (row.get("airport_sv") if lang == "sv" else row.get("airport_en")) or row.get("airport_en") or row.get("iata") or ""


def title(row: dict[str, Any], direction: str, lang: str) -> str:
    t = _TEXT[lang]
    where = place(row, lang)
    route = f"{t['to']} {where}" if direction == "departures" else f"{t['from']} {where}"
    return f"✈ {row.get('flight', '')} {route}".strip()


def detect(prev: dict[str, Any] | None, new: dict[str, Any], direction: str) -> list[str]:
    """Events between two snapshots of the same flight."""
    if not prev:
        return []
    events: list[str] = []
    cat, pcat = new.get("category"), prev.get("category")
    if direction == "departures" and new.get("gate") and new.get("gate") != prev.get("gate"):
        events.append("gate")
    if new.get("new_time") and new.get("new_time") != prev.get("new_time") and cat not in _DONE:
        events.append("new_time")
    if cat != pcat:
        if cat in ("boarding", "final_call"):
            events.append("boarding")
        elif cat == "gate_closed":
            events.append("gate_closed")
        elif cat in ("cancelled", "diverted"):
            events.append("cancelled")
        elif cat in ("departed", "landed"):
            events.append("done")
    if direction == "arrivals" and new.get("belt") and new.get("belt") != prev.get("belt"):
        events.append("belt")
    return events


def message(event: str, prev: dict[str, Any], new: dict[str, Any], lang: str) -> str:
    t = _TEXT[lang]
    gate = new.get("gate") or ""
    at_gate = t["at_gate"].format(gate=gate) if gate else ""
    shown = new.get("new_time") or new.get("time") or ""
    if event == "gate":
        old = prev.get("gate")
        return t["gate_changed"].format(gate=gate, old=old) if old else t["gate_new"].format(gate=gate)
    if event == "new_time":
        return t["new_time"].format(new=new.get("new_time"), time=new.get("time"))
    if event == "boarding":
        return t["final_call" if new.get("category") == "final_call" else "boarding"].format(at_gate=at_gate)
    if event == "gate_closed":
        return t["gate_closed"]
    if event == "cancelled":
        return t["diverted" if new.get("category") == "diverted" else "cancelled"]
    if event == "done":
        key = "landed" if new.get("category") == "landed" else "departed"
        return t[key].format(at=t["at"].format(time=shown) if shown else "")
    if event == "belt":
        return t["belt"].format(belt=new.get("belt"))
    return ""


def watching_message(row: dict[str, Any], direction: str, lang: str) -> str:
    t = _TEXT[lang]
    where = place(row, lang)
    route = f"{t['to']} {where}" if direction == "departures" else f"{t['from']} {where}"
    gate = row.get("gate") if direction == "departures" else ""
    return t["watching"].format(
        flight=row.get("flight", ""),
        route=route,
        time=row.get("new_time") or row.get("time") or "",
        gate=t["at_gate"].format(gate=gate) if gate else "",
    )


def stopped_message(flight: str, lang: str) -> str:
    return _TEXT[lang]["stopped"].format(flight=flight)


def finished(row: dict[str, Any] | None, direction: str, scheduled: datetime, now: datetime) -> bool:
    """True when the watch has nothing more to report."""
    if now - scheduled > timedelta(hours=12):
        return True  # gone from the data, or a very late flight: give up
    if not row:
        return False
    cat = row.get("category")
    if cat in ("cancelled", "diverted"):
        return True
    if direction == "departures":
        return cat == "departed"
    # Arrivals: wait for the baggage belt, at most an hour after landing
    if cat in ("landed", "baggage"):
        if row.get("belt"):
            return True
        landed = datetime.fromisoformat(row["expected"])
        return now - landed > timedelta(minutes=60)
    return False


def fast_poll(scheduled: datetime, expected: datetime | None, now: datetime) -> bool:
    """Poll faster from 3 hours before the flight until it is an hour past."""
    moment = expected or scheduled
    return moment - timedelta(hours=3) <= now <= moment + timedelta(hours=1)
