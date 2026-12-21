"""Setup guide, settings and sensors against a mocked Swedavia API."""

import json
from pathlib import Path

import pytest
from homeassistant import config_entries, data_entry_flow
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

pytest.importorskip("homeassistant")

from custom_components.swedavia_fids.const import (  # noqa: E402
    CONF_AIRPORT, CONF_ARRIVALS, CONF_KEEP_DEPARTED, CONF_MAX_FLIGHTS, CONF_SCAN_INTERVAL, CONF_WAIT_KEY, DOMAIN,
)

FIXTURE = json.loads((Path(__file__).parent / "fixtures/departures_arn.json").read_text())
DEP = "https://api.swedavia.se/flightinfo/v2/ARN/departures/2026-12-21"
ARR = "https://api.swedavia.se/flightinfo/v2/ARN/arrivals/2026-12-21"
WAIT = "https://api.swedavia.se/waittimepublic/v2/airports/ARN"
QUEUES = [
    {"id": 15, "queueName": "Terminal 5F", "currentProjectedWaitTime": 4, "isFastTrack": False, "terminal": "T5"},
    {"id": 16, "queueName": "Terminal 4", "currentProjectedWaitTime": 18, "isFastTrack": False, "overflow": True},
]


@pytest.fixture(autouse=True)
def _now(freezer):
    freezer.move_to("2026-12-21T05:40:00+00:00")


@pytest.fixture(autouse=True)
async def _tz(hass: HomeAssistant):
    await hass.config.async_set_time_zone("Europe/Stockholm")


async def test_setup_guide_creates_entry(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(DEP, json=FIXTURE)
    aioclient_mock.get(ARR, json={"flights": []})
    aioclient_mock.get(WAIT, json=QUEUES)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is data_entry_flow.FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_AIRPORT: "ARN", CONF_API_KEY: " key1 ", CONF_WAIT_KEY: "key2"}
    )
    assert result["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY
    assert result["title"] == "Stockholm Arlanda (ARN)"
    assert result["data"] == {CONF_AIRPORT: "ARN", CONF_API_KEY: "key1"}
    assert result["options"][CONF_SCAN_INTERVAL] == 15
    await hass.async_block_till_done()

    dep = hass.states.get("sensor.swedavia_fids_arn_departures")
    assert dep is not None and dep.state == "5"
    assert dep.attributes["fids_type"] == "departures"
    assert dep.attributes["flights"][1]["flight"] == "KL 1110"
    assert hass.states.get("sensor.swedavia_fids_arn_arrivals").state == "0"
    queue = hass.states.get("sensor.swedavia_fids_arn_security_terminal_5f")
    assert queue.state == "4" and queue.attributes["fids_type"] == "wait_time"
    assert hass.states.get("sensor.swedavia_fids_arn_security_terminal_4").state == "unknown"  # overflow


async def test_setup_guide_bad_key(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(DEP, status=401)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_AIRPORT: "ARN", CONF_API_KEY: "bad"})
    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert result["errors"] == {CONF_API_KEY: "invalid_auth"}


async def test_same_airport_twice(hass: HomeAssistant, aioclient_mock):
    MockConfigEntry(domain=DOMAIN, unique_id="ARN", data={CONF_AIRPORT: "ARN", CONF_API_KEY: "k"}).add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_AIRPORT: "ARN", CONF_API_KEY: "k"})
    assert result["type"] is data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_settings(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(DEP, json=FIXTURE)
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="ARN", data={CONF_AIRPORT: "ARN", CONF_API_KEY: "k"},
        options={CONF_WAIT_KEY: "", CONF_SCAN_INTERVAL: 15, CONF_MAX_FLIGHTS: 20, CONF_KEEP_DEPARTED: 20, CONF_ARRIVALS: False},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.swedavia_fids_arn_arrivals") is None

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is data_entry_flow.FlowResultType.FORM
    assert "flight_requests" in result["description_placeholders"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {CONF_SCAN_INTERVAL: 30, CONF_MAX_FLIGHTS: 5, CONF_KEEP_DEPARTED: 0, CONF_ARRIVALS: False},
    )
    assert result["type"] is data_entry_flow.FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_SCAN_INTERVAL] == 30
    assert hass.states.get("sensor.swedavia_fids_arn_departures").state == "4"


async def test_rejected_key_starts_reauth(hass: HomeAssistant, aioclient_mock):
    aioclient_mock.get(DEP, status=403)
    entry = MockConfigEntry(domain=DOMAIN, unique_id="ARN", data={CONF_AIRPORT: "ARN", CONF_API_KEY: "old"}, options={CONF_ARRIVALS: False})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress()
    assert any(f["context"]["source"] == "reauth" for f in flows)


async def _setup_arn(hass, aioclient_mock, fixture=FIXTURE):
    aioclient_mock.get(DEP, json=fixture)
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id="ARN", data={CONF_AIRPORT: "ARN", CONF_API_KEY: "k"},
        options={CONF_WAIT_KEY: "", CONF_SCAN_INTERVAL: 15, CONF_MAX_FLIGHTS: 20, CONF_KEEP_DEPARTED: 20, CONF_ARRIVALS: False},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_watch_flight_notifies_on_gate_change(hass: HomeAssistant, aioclient_mock):
    from datetime import timedelta
    import copy

    from homeassistant.util import dt as dt_util
    from pytest_homeassistant_custom_component.common import async_fire_time_changed, async_mock_service

    calls = async_mock_service(hass, "notify", "mobile_app_ipad")
    entry = await _setup_arn(hass, aioclient_mock)
    coordinator = entry.runtime_data

    # Watch the codeshare number: finds KL 1110
    resp = await hass.services.async_call(
        DOMAIN, "watch_flight", {"flight": "dl9461", "notify": ["notify.mobile_app_ipad"]}, blocking=True, return_response=True
    )
    assert resp["watch"]["flight"] == "KL 1110"
    await hass.async_block_till_done()
    assert len(calls) == 1 and "Bevakar" not in calls[0].data["message"]  # confirmation (English HA)
    assert calls[0].data["title"] == "✈ KL 1110 → Amsterdam"
    assert calls[0].data["data"]["tag"] == "fids-KL1110"
    watched = hass.states.get("sensor.swedavia_fids_arn_watched_flights")
    assert watched.state == "1" and watched.attributes["watches"][0]["flight"] == "KL 1110"
    assert coordinator.update_interval == timedelta(minutes=5)  # flight within 3 h

    # Gate changes on the next fetch
    changed = copy.deepcopy(FIXTURE)
    changed["flights"][1]["locationAndStatus"]["gate"] = "F40"
    aioclient_mock.clear_requests()
    aioclient_mock.get(DEP, json=changed)
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(minutes=6))
    await hass.async_block_till_done()
    assert calls[-1].data["message"] == "New gate: F40 (was F35)"

    # Stop watching
    await hass.services.async_call(DOMAIN, "unwatch_flight", {"flight": "KL 1110"}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.swedavia_fids_arn_watched_flights").state == "0"
    assert coordinator.update_interval == timedelta(minutes=15)


async def test_watch_unknown_flight_or_service(hass: HomeAssistant, aioclient_mock):
    from homeassistant.exceptions import ServiceValidationError

    await _setup_arn(hass, aioclient_mock)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "watch_flight", {"flight": "XX 999"}, blocking=True)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "watch_flight", {"flight": "KL 1110", "notify": ["nope"]}, blocking=True)
