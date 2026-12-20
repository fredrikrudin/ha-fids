"""Diagnostics download (keys redacted)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant

from .const import CONF_WAIT_KEY, estimated_requests_per_month


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    coordinator = entry.runtime_data
    data = coordinator.data
    flight, wait = estimated_requests_per_month(coordinator.interval_min, coordinator.fetch_arrivals)
    return {
        "entry": async_redact_data({"data": dict(entry.data), "options": dict(entry.options)}, {CONF_API_KEY, CONF_WAIT_KEY}),
        "requests_since_start": coordinator.client.requests,
        "estimated_requests_per_month": {"flightinfo": flight, "waittime": wait if coordinator.wait_supported else 0},
        "wait_times_supported": coordinator.wait_supported,
        "last_success": data.last_success.isoformat() if data and data.last_success else None,
        "last_error": data.last_error if data else None,
        "wait_error": data.wait_error if data else None,
        "departures": data.departures[:5] if data else [],
        "arrivals": data.arrivals[:5] if data else [],
        "wait_times": data.wait_times if data else [],
    }
