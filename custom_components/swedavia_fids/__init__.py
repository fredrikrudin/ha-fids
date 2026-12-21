"""Swedavia API FIDS – departures, arrivals and security wait times from Swedavia's API."""

from __future__ import annotations

from datetime import timedelta
import logging
from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .alerts import EVENTS
from .const import CARD_FILES, CARD_VERSION, DOMAIN
from .coordinator import FidsCoordinator
from .parser import format_flight

SERVICE_WATCH = "watch_flight"
SERVICE_UNWATCH = "unwatch_flight"
_DONE = {"departed", "landed", "cancelled", "diverted"}

WATCH_SCHEMA = vol.Schema({
    vol.Optional("airport"): cv.string,
    vol.Required("flight"): cv.string,
    vol.Optional("scheduled"): cv.string,
    vol.Optional("direction"): vol.In(["departures", "arrivals"]),
    vol.Optional("notify", default=[]): vol.All(cv.ensure_list, [cv.string]),
    vol.Optional("events"): vol.All(cv.ensure_list, [vol.In(EVENTS)]),
})
UNWATCH_SCHEMA = vol.Schema({
    vol.Optional("airport"): cv.string,
    vol.Required("flight"): cv.string,
    vol.Optional("scheduled"): cv.string,
})

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type FidsConfigEntry = ConfigEntry[FidsCoordinator]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the bundled Lovelace card."""
    www = Path(__file__).parent / "www"
    await hass.http.async_register_static_paths([
        StaticPathConfig(f"/{DOMAIN}/{name}", str(www / name), False) for name in CARD_FILES
    ])
    for name in CARD_FILES:
        add_extra_js_url(hass, f"/{DOMAIN}/{name}?v={CARD_VERSION}")

    hass.services.async_register(
        DOMAIN, SERVICE_WATCH, _make_watch_handler(hass), schema=WATCH_SCHEMA, supports_response=SupportsResponse.OPTIONAL
    )
    hass.services.async_register(DOMAIN, SERVICE_UNWATCH, _make_unwatch_handler(hass), schema=UNWATCH_SCHEMA)
    return True


def _coordinator(hass: HomeAssistant, airport: str | None) -> FidsCoordinator:
    """The loaded airport the call is for (the only one, if none is named)."""
    loaded = [e.runtime_data for e in hass.config_entries.async_entries(DOMAIN) if e.state is ConfigEntryState.LOADED]
    if airport:
        match = [c for c in loaded if c.airport == airport.strip().upper()]
        if not match:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="airport_not_set_up", translation_placeholders={"airport": airport}
            )
        return match[0]
    if len(loaded) != 1:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="airport_required")
    return loaded[0]


def _find_flight(coord: FidsCoordinator, flight: str, scheduled: str | None, direction: str | None):
    """(direction, row) for a flight number (codeshares count) in the latest data."""
    wanted = format_flight(flight)
    now = dt_util.now()
    hits = []
    for dirn in ([direction] if direction else ["departures", "arrivals"]):
        for row in (coord.data.all_rows.get(dirn, []) if coord.data else []):
            if (row["flight"] == wanted or wanted in row.get("codeshares", [])) and (not scheduled or row["scheduled"] == scheduled):
                hits.append((dirn, row))
    if not hits:
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="flight_not_found", translation_placeholders={"flight": wanted}
        )
    hits.sort(key=lambda h: h[1]["scheduled"])
    # The next one that hasn't left yet, else the latest
    upcoming = [h for h in hits if h[1]["category"] not in _DONE and dt_util.parse_datetime(h[1]["expected"]) >= now - timedelta(hours=1)]
    return (upcoming or hits)[0 if upcoming else -1]


def _make_watch_handler(hass: HomeAssistant):
    async def handle(call: ServiceCall) -> ServiceResponse:
        coord = _coordinator(hass, call.data.get("airport"))
        direction, row = _find_flight(coord, call.data["flight"], call.data.get("scheduled"), call.data.get("direction"))
        for target in call.data["notify"]:
            if not hass.services.has_service("notify", target.strip().removeprefix("notify.")):
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="notify_not_found", translation_placeholders={"service": target}
                )
        watch = await coord.watches.async_add(direction, row, call.data["notify"], call.data.get("events") or list(EVENTS))
        coord.async_update_listeners()
        coord.update_poll_interval(dt_util.now())
        if coord.update_interval and coord.update_interval < timedelta(minutes=coord.interval_min):
            await coord.async_request_refresh()  # start the faster checks now
        return {"watch": {k: v for k, v in watch.items() if k != "last"}}

    return handle


def _make_unwatch_handler(hass: HomeAssistant):
    async def handle(call: ServiceCall) -> None:
        coord = _coordinator(hass, call.data.get("airport"))
        removed = await coord.watches.async_remove(call.data["flight"], call.data.get("scheduled"), notify=True)
        if not removed:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="not_watched",
                translation_placeholders={"flight": format_flight(call.data["flight"])},
            )
        coord.update_poll_interval(dt_util.now())
        coord.async_update_listeners()

    return handle


async def async_setup_entry(hass: HomeAssistant, entry: FidsConfigEntry) -> bool:
    coordinator = FidsCoordinator(hass, entry)
    await coordinator.watches.async_load()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: FidsConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: FidsConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: FidsConfigEntry) -> None:
    """Airport removed: delete its watched flights too."""
    from homeassistant.helpers.storage import Store

    await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}.watches").async_remove()
