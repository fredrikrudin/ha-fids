"""Watched flights: stored per airport, checked on every fetch, notified on change."""

from __future__ import annotations

from datetime import datetime
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from .alerts import (
    ARRIVAL_EVENTS,
    DEPARTURE_EVENTS,
    detect,
    fast_poll,
    finished,
    lang_of,
    message,
    stopped_message,
    title,
    watching_message,
)
from .const import DOMAIN
from .parser import format_flight

_LOGGER = logging.getLogger(__name__)

EVENT_FLIGHT_UPDATE = f"{DOMAIN}_flight_update"


def watch_key(direction: str, flight: str, scheduled: str) -> str:
    return f"{direction}|{flight}|{scheduled}"


def notify_service(target: str) -> str:
    """'notify.mobile_app_ipad' or 'mobile_app_ipad' -> 'mobile_app_ipad'."""
    return target.strip().removeprefix("notify.")


class WatchManager:
    """Keeps the watched flights of one airport, across restarts."""

    def __init__(self, hass: HomeAssistant, entry_id: str, airport: str) -> None:
        self.hass = hass
        self.airport = airport
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.{entry_id}.watches")
        self._watches: dict[str, dict[str, Any]] = {}

    async def async_load(self) -> None:
        data = await self._store.async_load() or {}
        self._watches = data.get("watches", {})

    async def _async_save(self) -> None:
        await self._store.async_save({"watches": self._watches})

    async def async_remove_store(self) -> None:
        await self._store.async_remove()

    @property
    def watches(self) -> list[dict[str, Any]]:
        return sorted(self._watches.values(), key=lambda w: w["scheduled"])

    def is_watched(self, key: str) -> bool:
        return key in self._watches

    @property
    def _lang(self) -> str:
        return lang_of(self.hass.config.language)

    async def async_add(
        self, direction: str, row: dict[str, Any], targets: list[str], events: list[str], confirm: bool = True
    ) -> dict[str, Any]:
        allowed = DEPARTURE_EVENTS if direction == "departures" else ARRIVAL_EVENTS
        key = watch_key(direction, row["flight"], row["scheduled"])
        watch = {
            "key": key,
            "direction": direction,
            "flight": row["flight"],
            "scheduled": row["scheduled"],
            "targets": [notify_service(t) for t in targets if t and t.strip()],
            "events": [e for e in events if e in allowed] or list(allowed),
            "last": row,
        }
        self._watches[key] = watch
        await self._async_save()
        if confirm:
            await self._async_notify(watch, watching_message(row, direction, self._lang))
        return watch

    async def async_remove(self, flight: str, scheduled: str | None = None, notify: bool = False) -> int:
        flight = format_flight(flight)
        keys = [k for k, w in self._watches.items() if w["flight"] == flight and (not scheduled or w["scheduled"] == scheduled)]
        for key in keys:
            watch = self._watches.pop(key)
            if notify:
                await self._async_notify(watch, stopped_message(watch["flight"], self._lang))
        if keys:
            await self._async_save()
        return len(keys)

    def needs_fast_poll(self, now: datetime) -> bool:
        for watch in self._watches.values():
            last = watch.get("last") or {}
            expected = datetime.fromisoformat(last["expected"]) if last.get("expected") else None
            if fast_poll(datetime.fromisoformat(watch["scheduled"]), expected, now):
                return True
        return False

    async def async_process(self, rows: dict[str, list[dict[str, Any]]], now: datetime) -> None:
        """Compare each watched flight with the new data and notify on changes."""
        if not self._watches:
            return
        changed = False
        for key, watch in list(self._watches.items()):
            direction = watch["direction"]
            row = next(
                (r for r in rows.get(direction, []) if r["flight"] == watch["flight"] and r["scheduled"] == watch["scheduled"]),
                None,
            )
            if row is not None:
                events = detect(watch.get("last"), row, direction)
                for event in events:
                    self.hass.bus.async_fire(
                        EVENT_FLIGHT_UPDATE,
                        {"airport": self.airport, "flight": row["flight"], "direction": direction, "event": event, "row": row},
                    )
                    if event in watch["events"]:
                        await self._async_notify(watch, message(event, watch.get("last") or {}, row, self._lang), row)
                if row != watch.get("last"):
                    watch["last"] = row
                    changed = True
            if finished(row, direction, datetime.fromisoformat(watch["scheduled"]), now):
                self._watches.pop(key)
                changed = True
        if changed:
            await self._async_save()

    async def _async_notify(self, watch: dict[str, Any], text: str, row: dict[str, Any] | None = None) -> None:
        if not text:
            return
        head = title(row or watch.get("last") or {"flight": watch["flight"]}, watch["direction"], self._lang)
        for service in watch["targets"]:
            if not self.hass.services.has_service("notify", service):
                _LOGGER.warning("Notify service notify.%s not found for %s", service, watch["flight"])
                continue
            data: dict[str, Any] = {"title": head, "message": text}
            if service.startswith("mobile_app_"):
                # Same tag: a newer notification about the flight replaces the older one
                data["data"] = {"tag": f"fids-{watch['flight'].replace(' ', '')}", "group": "swedavia-fids"}
            try:
                await self.hass.services.async_call("notify", service, data, blocking=True)
            except Exception as err:  # noqa: BLE001 - one bad target must not stop the others
                _LOGGER.warning("Could not notify notify.%s: %s", service, err)
