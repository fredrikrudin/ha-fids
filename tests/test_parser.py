"""Tests for the parser (no Home Assistant needed)."""

from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).parent.parent
_spec = importlib.util.spec_from_file_location("parser", ROOT / "custom_components/swedavia_fids/parser.py")
parser = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(parser)

TZ = ZoneInfo("Europe/Stockholm")
RAW = parser.flights_from_response(json.loads((ROOT / "tests/fixtures/departures_arn.json").read_text()))


def board(now_utc: str, keep: int = 20, limit: int = 20):
    now = datetime.fromisoformat(now_utc).replace(tzinfo=timezone.utc).astimezone(TZ)
    return parser.build_board(RAW, "departures", TZ, now, keep, limit)


def test_flight_formatting():
    assert parser.format_flight("SK1417") == "SK 1417"
    assert parser.format_flight("d82341") == "D8 2341"
    assert parser.format_flight("BLX375") == "BLX 375"
    assert parser.format_flight("WEIRD") == "WEIRD"


def test_rows_sorted_local_time_and_fields():
    rows = board("2026-12-21T05:40:00")
    assert [r["flight"] for r in rows] == ["SK 1006", "KL 1110", "BA 771", "SK 151", "LH 2417"]
    kl = rows[1]
    assert kl["time"] == "06:45"  # UTC+1
    assert kl["codeshares"] == ["DL 9461"]  # own number left out
    assert kl["category"] == "boarding"
    assert kl["gate"] == "F35"


def test_delay_from_remarks_and_new_time():
    ba = next(r for r in board("2026-12-21T05:40:00") if r["flight"] == "BA 771")
    assert ba["new_time"] == "07:40"
    assert ba["category"] == "delayed"
    assert ba["status_sv"] == "Ny tid 07:40"
    assert ba["airport_en"] == "London Heathrow"


def test_status_categories():
    rows = {r["flight"]: r for r in board("2026-12-21T05:40:00")}
    assert rows["SK 1006"]["category"] == "departed"
    assert rows["LH 2417"]["category"] == "cancelled"
    assert rows["SK 151"]["category"] == "scheduled"


def test_departed_flights_drop_off():
    rows = board("2026-12-21T06:30:00", keep=20)  # SK1006 left 05:27 UTC
    assert "SK 1006" not in [r["flight"] for r in rows]


def test_limit():
    assert len(board("2026-12-21T05:40:00", limit=2)) == 2


def test_wait_times_shapes():
    v1 = [{"id": 15, "queueName": "Security Terminal 5F", "currentProjectedWaitTime": 7, "isFastTrack": False, "terminal": "T5"}]
    parsed = parser.parse_wait_times(v1)
    assert parsed == [{"id": "15", "name": "Security Terminal 5F", "minutes": 7, "overflow": False, "fast_track": False, "terminal": "T5"}]
    wrapped = parser.parse_wait_times({"queues": [{"queueName": "T4", "currentProjectedWaitTime": 3.4, "overflow": True}]})
    assert wrapped[0]["minutes"] == 3 and wrapped[0]["overflow"] is True
    assert parser.parse_wait_times("nonsense") == []


def test_deleted_flights_are_dropped():
    raw = [{"flightId": "FR2433", "departureTime": {"scheduledUtc": "2026-12-21T05:50:00Z"},
            "locationAndStatus": {"flightLegStatus": "DEL", "flightLegStatusEnglish": "Deleted"}}]
    now = datetime(2026, 12, 21, 5, 0, tzinfo=timezone.utc)
    assert parser.build_board(raw, "departures", TZ, now, 20, 20) == []
