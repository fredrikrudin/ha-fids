"""Async client for Swedavia's FlightInfo and WaitTime APIs."""

from __future__ import annotations

import asyncio
from datetime import date
import logging
from typing import Any

import aiohttp

from .const import FLIGHTINFO_URL, WAITTIME_URL
from .parser import flights_from_response, parse_wait_times

_LOGGER = logging.getLogger(__name__)
_TIMEOUT = aiohttp.ClientTimeout(total=20)


class SwedaviaError(Exception):
    """Generic API error."""


class SwedaviaAuthError(SwedaviaError):
    """The subscription key was rejected."""


class SwedaviaRateLimitError(SwedaviaError):
    """The monthly or per-second quota is used up."""


class SwedaviaNotAvailable(SwedaviaError):
    """The airport has no data in this API (e.g. no wait times)."""


class SwedaviaClient:
    """Fetches departures, arrivals and security wait times."""

    def __init__(self, session: aiohttp.ClientSession, flight_key: str, wait_key: str | None = None) -> None:
        self._session = session
        self._flight_key = flight_key.strip()
        self._wait_key = (wait_key or "").strip() or None
        self.requests = 0  # since start, for diagnostics

    @property
    def has_wait_key(self) -> bool:
        return self._wait_key is not None

    async def _get(self, url: str, key: str) -> Any:
        headers = {
            "Ocp-Apim-Subscription-Key": key,
            "Accept": "application/json",
            "Cache-Control": "no-cache",
        }
        self.requests += 1
        try:
            async with self._session.get(url, headers=headers, timeout=_TIMEOUT) as resp:
                if resp.status in (401, 403):
                    raise SwedaviaAuthError(f"Key rejected ({resp.status})")
                if resp.status == 429:
                    raise SwedaviaRateLimitError("Request quota used up (429)")
                if resp.status == 404:
                    raise SwedaviaNotAvailable("Not found (404)")
                if resp.status >= 400:
                    body = (await resp.text())[:200]
                    raise SwedaviaError(f"HTTP {resp.status}: {body}")
                return await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise SwedaviaError(f"Could not reach api.swedavia.se: {err}") from err

    async def async_flights(self, airport: str, direction: str, day: date) -> list[dict[str, Any]]:
        """Raw flights for one airport, direction ('departures'/'arrivals') and day."""
        url = FLIGHTINFO_URL.format(airport=airport, direction=direction, date=day.isoformat())
        try:
            payload = await self._get(url, self._flight_key)
        except SwedaviaNotAvailable:
            return []  # no flights that day
        return flights_from_response(payload)

    async def async_wait_times(self, airport: str) -> list[dict[str, Any]]:
        """Security checkpoints with projected wait time."""
        if not self._wait_key:
            return []
        payload = await self._get(WAITTIME_URL.format(airport=airport), self._wait_key)
        return parse_wait_times(payload)
