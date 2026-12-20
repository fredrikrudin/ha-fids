"""Data update coordinator for Swedavia FIDS."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    SwedaviaAuthError,
    SwedaviaClient,
    SwedaviaError,
    SwedaviaNotAvailable,
)
from .const import (
    AIRPORTS,
    CONF_AIRPORT,
    CONF_ARRIVALS,
    CONF_KEEP_DEPARTED,
    CONF_MAX_FLIGHTS,
    CONF_SCAN_INTERVAL,
    CONF_WAIT_KEY,
    DEFAULT_ARRIVALS,
    DEFAULT_KEEP_DEPARTED_MIN,
    DEFAULT_MAX_FLIGHTS,
    DEFAULT_SCAN_INTERVAL_MIN,
    DOMAIN,
    TOMORROW_FROM_HOUR,
    WAIT_TIME_AIRPORTS,
)
from .parser import build_board

_LOGGER = logging.getLogger(__name__)


@dataclass
class FidsData:
    departures: list[dict[str, Any]] = field(default_factory=list)
    arrivals: list[dict[str, Any]] = field(default_factory=list)
    wait_times: list[dict[str, Any]] = field(default_factory=list)
    last_success: datetime | None = None
    last_error: str | None = None
    wait_error: str | None = None


class FidsCoordinator(DataUpdateCoordinator[FidsData]):
    """Fetches the board for one airport."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        opts = {**entry.data, **entry.options}
        self.airport: str = entry.data[CONF_AIRPORT]
        self.airport_name = AIRPORTS.get(self.airport, self.airport)
        self.interval_min = int(opts.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MIN))
        self.max_flights = int(opts.get(CONF_MAX_FLIGHTS, DEFAULT_MAX_FLIGHTS))
        self.keep_done_min = int(opts.get(CONF_KEEP_DEPARTED, DEFAULT_KEEP_DEPARTED_MIN))
        self.fetch_arrivals = bool(opts.get(CONF_ARRIVALS, DEFAULT_ARRIVALS))
        self.client = SwedaviaClient(
            async_get_clientsession(hass), entry.data[CONF_API_KEY], opts.get(CONF_WAIT_KEY)
        )
        self.wait_supported = self.client.has_wait_key and self.airport in WAIT_TIME_AIRPORTS
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{self.airport}",
            update_interval=timedelta(minutes=self.interval_min),
        )

    async def _fetch_direction(self, direction: str, now: datetime) -> list[dict[str, Any]]:
        today = now.date()
        raw = await self.client.async_flights(self.airport, direction, today)
        if now.hour >= TOMORROW_FROM_HOUR:
            raw += await self.client.async_flights(self.airport, direction, today + timedelta(days=1))
        return build_board(raw, direction, dt_util.get_default_time_zone(), now, self.keep_done_min, self.max_flights)

    async def _async_update_data(self) -> FidsData:
        now = dt_util.now()
        previous = self.data
        try:
            departures = await self._fetch_direction("departures", now)
            arrivals = await self._fetch_direction("arrivals", now) if self.fetch_arrivals else []
        except SwedaviaAuthError as err:
            raise ConfigEntryAuthFailed(f"FlightInfo key rejected: {err}") from err
        except SwedaviaError as err:
            # Keep the last board through short outages (three intervals, at least 30 min).
            grace = timedelta(minutes=max(30, 3 * self.interval_min))
            if previous and previous.last_success and now - previous.last_success < grace:
                _LOGGER.warning("Fetch failed, keeping the board from %s: %s", previous.last_success, err)
                previous.last_error = str(err)
                return previous
            raise UpdateFailed(str(err)) from err

        data = FidsData(departures=departures, arrivals=arrivals, last_success=now)

        if self.wait_supported:
            try:
                data.wait_times = await self.client.async_wait_times(self.airport)
            except SwedaviaNotAvailable:
                self.wait_supported = False
                data.wait_error = "No wait times for this airport"
            except SwedaviaAuthError as err:
                data.wait_error = f"WaitTime key rejected: {err}"
                _LOGGER.warning("WaitTime key rejected; check it in the integration's settings")
            except SwedaviaError as err:
                data.wait_error = str(err)
                if previous:
                    data.wait_times = previous.wait_times
        return data
