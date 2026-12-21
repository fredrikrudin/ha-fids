"""Tests for change detection and notification texts (no Home Assistant needed)."""

from datetime import datetime, timedelta, timezone
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "alerts", Path(__file__).parent.parent / "custom_components/swedavia_fids/alerts.py"
)
alerts = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(alerts)

BASE = {"flight": "SK 1417", "time": "06:35", "new_time": None, "gate": "F36", "belt": "",
        "category": "scheduled", "airport_sv": "Köpenhamn", "airport_en": "Copenhagen",
        "expected": "2026-12-21T06:35:00+01:00"}


def changed(**kw):
    return {**BASE, **kw}


def test_no_events_without_history_or_change():
    assert alerts.detect(None, BASE, "departures") == []
    assert alerts.detect(BASE, dict(BASE), "departures") == []


def test_gate_time_and_status_events():
    assert alerts.detect(BASE, changed(gate="F38"), "departures") == ["gate"]
    assert alerts.detect(BASE, changed(new_time="07:10", category="delayed"), "departures") == ["new_time"]
    assert alerts.detect(BASE, changed(category="boarding"), "departures") == ["boarding"]
    assert alerts.detect(changed(category="boarding"), changed(category="final_call"), "departures") == ["boarding"]
    assert alerts.detect(BASE, changed(category="gate_closed"), "departures") == ["gate_closed"]
    assert alerts.detect(BASE, changed(category="cancelled"), "departures") == ["cancelled"]
    assert alerts.detect(BASE, changed(category="departed", new_time="06:41"), "departures") == ["done"]


def test_arrival_belt_and_no_gate_events():
    assert alerts.detect(BASE, changed(gate="F2"), "arrivals") == []
    assert alerts.detect(changed(category="landed"), changed(category="landed", belt="4"), "arrivals") == ["belt"]


def test_messages_sv_and_en():
    assert alerts.message("gate", BASE, changed(gate="F38"), "sv") == "Ny gate: F38 (var F36)"
    assert alerts.message("gate", changed(gate=""), changed(gate="F38"), "en") == "Gate F38"
    assert alerts.message("new_time", BASE, changed(new_time="07:10"), "sv") == "Ny tid 07:10 (ordinarie 06:35)"
    assert alerts.message("boarding", BASE, changed(category="boarding"), "en") == "Boarding has started, gate F36"
    assert alerts.message("boarding", BASE, changed(category="final_call"), "sv") == "Sista utrop, gate F36"
    assert alerts.message("done", BASE, changed(category="departed", new_time="06:41"), "sv") == "Har avgått 06:41"
    assert alerts.title(BASE, "departures", "sv") == "✈ SK 1417 → Köpenhamn"
    assert alerts.title(BASE, "arrivals", "en") == "✈ SK 1417 from Copenhagen"


def test_finished_and_fast_poll():
    sched = datetime(2026, 12, 21, 5, 35, tzinfo=timezone.utc)
    now = sched - timedelta(hours=1)
    assert not alerts.finished(BASE, "departures", sched, now)
    assert alerts.finished(changed(category="departed"), "departures", sched, now)
    assert alerts.finished(changed(category="cancelled"), "arrivals", sched, now)
    assert not alerts.finished(changed(category="landed"), "arrivals", sched, sched + timedelta(minutes=10))
    assert alerts.finished(changed(category="landed", belt="3"), "arrivals", sched, sched + timedelta(minutes=10))
    assert alerts.finished(None, "departures", sched, sched + timedelta(hours=13))
    assert alerts.fast_poll(sched, None, sched - timedelta(hours=2))
    assert not alerts.fast_poll(sched, None, sched - timedelta(hours=4))
