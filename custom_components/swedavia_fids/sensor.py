"""Sensors: the departures and arrivals boards, and security wait times."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, DEVICE_NAME, DOMAIN
from .coordinator import FidsCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: FidsCoordinator = entry.runtime_data
    entities: list[SensorEntity] = [BoardSensor(coordinator, "departures"), WatchedSensor(coordinator)]
    if coordinator.fetch_arrivals:
        entities.append(BoardSensor(coordinator, "arrivals"))
    async_add_entities(entities)

    # Wait-time checkpoints are only known after a fetch, and can appear later.
    known: set[str] = set()

    @callback
    def _add_checkpoints() -> None:
        data = coordinator.data
        new = [q for q in (data.wait_times if data else []) if q["id"] not in known]
        if new:
            known.update(q["id"] for q in new)
            async_add_entities(WaitTimeSensor(coordinator, q["id"], q["name"]) for q in new)

    _add_checkpoints()
    entry.async_on_unload(coordinator.async_add_listener(_add_checkpoints))


class _FidsEntity(CoordinatorEntity[FidsCoordinator]):
    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(self, coordinator: FidsCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.airport)},
            name=f"{DEVICE_NAME} {coordinator.airport}",
            manufacturer="Swedavia API (unofficial)",
            model=coordinator.airport_name,
            entry_type=DeviceEntryType.SERVICE,
            configuration_url="https://apideveloper.swedavia.se/",
        )


class BoardSensor(_FidsEntity, SensorEntity):
    """Number of flights on the board; the rows are in the 'flights' attribute."""

    # The rows change every fetch: keep them out of the database.
    _unrecorded_attributes = frozenset({"flights", "last_error", "wait_error"})
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: FidsCoordinator, direction: str) -> None:
        super().__init__(coordinator)
        self._direction = direction
        self._attr_translation_key = direction
        self._attr_unique_id = f"{coordinator.airport}_{direction}"
        self._attr_icon = "mdi:airplane-takeoff" if direction == "departures" else "mdi:airplane-landing"
        self._attr_native_unit_of_measurement = "flights"

    @property
    def native_value(self) -> int | None:
        data = self.coordinator.data
        return len(getattr(data, self._direction)) if data else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        return {
            "fids_type": self._direction,
            "airport": self.coordinator.airport,
            "airport_name": self.coordinator.airport_name,
            "flights": getattr(data, self._direction) if data else [],
            "last_success": data.last_success.isoformat() if data and data.last_success else None,
            "last_error": data.last_error if data else None,
            "wait_error": data.wait_error if data else None,
            "update_interval_min": self.coordinator.interval_min,
        }


class WaitTimeSensor(_FidsEntity, SensorEntity):
    """Projected security wait time at one checkpoint."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:account-clock"

    def __init__(self, coordinator: FidsCoordinator, queue_id: str, name: str) -> None:
        super().__init__(coordinator)
        self._queue_id = queue_id
        self._attr_name = f"Security {name}"
        self._attr_unique_id = f"{coordinator.airport}_wait_{queue_id}"

    def _queue(self) -> dict[str, Any] | None:
        data = self.coordinator.data
        return next((q for q in (data.wait_times if data else []) if q["id"] == self._queue_id), None)

    @property
    def available(self) -> bool:
        return super().available and self._queue() is not None

    @property
    def native_value(self) -> int | None:
        queue = self._queue()
        # On overflow the projection isn't reliable: Swedavia says not to show it.
        return None if not queue or queue["overflow"] else queue["minutes"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        queue = self._queue() or {}
        return {
            "fids_type": "wait_time",
            "airport": self.coordinator.airport,
            "queue_name": queue.get("name"),
            "terminal": queue.get("terminal"),
            "fast_track": queue.get("fast_track"),
            "overflow": queue.get("overflow"),
        }


class WatchedSensor(_FidsEntity, SensorEntity):
    """Watched flights: number, with the list for the card and automations."""

    _attr_translation_key = "watched"
    _attr_icon = "mdi:airplane-alert"
    _unrecorded_attributes = frozenset({"watches"})

    def __init__(self, coordinator: FidsCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.airport}_watched"

    @property
    def available(self) -> bool:
        return True  # the list is local, also when a fetch fails

    @property
    def native_value(self) -> int:
        return len(self.coordinator.watches.watches)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        watches = []
        for w in self.coordinator.watches.watches:
            last = w.get("last") or {}
            watches.append({
                "key": w["key"],
                "flight": w["flight"],
                "direction": w["direction"],
                "scheduled": w["scheduled"],
                "time": last.get("time"),
                "new_time": last.get("new_time"),
                "airport_sv": last.get("airport_sv"),
                "airport_en": last.get("airport_en"),
                "gate": last.get("gate"),
                "belt": last.get("belt"),
                "category": last.get("category"),
                "notify": w["targets"],
                "events": w["events"],
            })
        return {"fids_type": "watched", "airport": self.coordinator.airport, "watches": watches}
