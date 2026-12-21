"""Setup guide and settings for Swedavia API FIDS."""

from __future__ import annotations

from collections.abc import Mapping
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.util import dt as dt_util

from .api import SwedaviaAuthError, SwedaviaClient, SwedaviaError, SwedaviaNotAvailable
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
    FREE_TIER_REQUESTS,
    MAX_SCAN_INTERVAL_MIN,
    MIN_SCAN_INTERVAL_MIN,
    NAME,
    WAIT_TIME_AIRPORTS,
    estimated_requests_per_month,
)

_LOGGER = logging.getLogger(__name__)

_PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


def _airport_selector() -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=[SelectOptionDict(value=code, label=f"{name} ({code})") for code, name in AIRPORTS.items()],
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


def _number(minimum: int, maximum: int, unit: str | None = None) -> NumberSelector:
    config = NumberSelectorConfig(min=minimum, max=maximum, step=1, mode=NumberSelectorMode.BOX)
    if unit:
        config["unit_of_measurement"] = unit
    return NumberSelector(config)


async def _validate(hass: HomeAssistant, airport: str, key: str, wait_key: str | None) -> dict[str, str]:
    """Try the keys with one request each. Returns form errors."""
    errors: dict[str, str] = {}
    client = SwedaviaClient(async_get_clientsession(hass), key, wait_key)
    try:
        await client.async_flights(airport, "departures", dt_util.now().date())
    except SwedaviaAuthError:
        errors[CONF_API_KEY] = "invalid_auth"
    except SwedaviaError as err:
        _LOGGER.debug("FlightInfo test failed: %s", err)
        errors["base"] = "cannot_connect"
    if wait_key and not errors and airport in WAIT_TIME_AIRPORTS:
        try:
            await client.async_wait_times(airport)
        except SwedaviaAuthError:
            errors[CONF_WAIT_KEY] = "invalid_auth"
        except SwedaviaNotAvailable:
            pass
        except SwedaviaError as err:
            _LOGGER.debug("WaitTime test failed: %s", err)
            errors["base"] = "cannot_connect"
    return errors


def _usage(interval: int, arrivals: bool) -> dict[str, str]:
    flight, wait = estimated_requests_per_month(interval, arrivals)
    return {
        "flight_requests": f"{flight:,}".replace(",", " "),
        "wait_requests": f"{wait:,}".replace(",", " "),
        "free_tier": f"{FREE_TIER_REQUESTS:,}".replace(",", " "),
    }


class SwedaviaFidsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Setup guide: airport and API keys."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            airport = user_input[CONF_AIRPORT]
            await self.async_set_unique_id(airport)
            self._abort_if_unique_id_configured()
            wait_key = (user_input.get(CONF_WAIT_KEY) or "").strip() or None
            errors = await _validate(self.hass, airport, user_input[CONF_API_KEY], wait_key)
            if not errors:
                return self.async_create_entry(
                    title=f"{AIRPORTS[airport]} ({airport})",
                    data={CONF_AIRPORT: airport, CONF_API_KEY: user_input[CONF_API_KEY].strip()},
                    options={
                        CONF_WAIT_KEY: wait_key or "",
                        CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL_MIN,
                        CONF_MAX_FLIGHTS: DEFAULT_MAX_FLIGHTS,
                        CONF_KEEP_DEPARTED: DEFAULT_KEEP_DEPARTED_MIN,
                        CONF_ARRIVALS: DEFAULT_ARRIVALS,
                    },
                )
        schema = vol.Schema({
            vol.Required(CONF_AIRPORT, default="ARN"): _airport_selector(),
            vol.Required(CONF_API_KEY): _PASSWORD,
            vol.Optional(CONF_WAIT_KEY): _PASSWORD,
        })
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input or {}),
            errors=errors,
            description_placeholders={"portal": "https://apideveloper.swedavia.se/", "name": NAME},
        )

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            errors = await _validate(self.hass, entry.data[CONF_AIRPORT], user_input[CONF_API_KEY], None)
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_API_KEY: user_input[CONF_API_KEY].strip()}
                )
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_API_KEY): _PASSWORD}),
            errors=errors,
            description_placeholders={"airport": entry.title},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return SwedaviaFidsOptionsFlow()


class SwedaviaFidsOptionsFlow(OptionsFlow):
    """Settings: update interval, board size, arrivals, WaitTime key."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        cur = {**self.config_entry.options}
        errors: dict[str, str] = {}
        if user_input is not None:
            wait_key = (user_input.get(CONF_WAIT_KEY) or "").strip()
            airport = self.config_entry.data[CONF_AIRPORT]
            if wait_key and wait_key != cur.get(CONF_WAIT_KEY) and airport in WAIT_TIME_AIRPORTS:
                errors = await _validate(self.hass, airport, self.config_entry.data[CONF_API_KEY], wait_key)
            if not errors:
                return self.async_create_entry(data={
                    CONF_WAIT_KEY: wait_key,
                    CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL]),
                    CONF_MAX_FLIGHTS: int(user_input[CONF_MAX_FLIGHTS]),
                    CONF_KEEP_DEPARTED: int(user_input[CONF_KEEP_DEPARTED]),
                    CONF_ARRIVALS: bool(user_input[CONF_ARRIVALS]),
                })
        interval = int(cur.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MIN))
        arrivals = bool(cur.get(CONF_ARRIVALS, DEFAULT_ARRIVALS))
        schema = vol.Schema({
            vol.Required(CONF_SCAN_INTERVAL, default=interval): _number(MIN_SCAN_INTERVAL_MIN, MAX_SCAN_INTERVAL_MIN, "min"),
            vol.Required(CONF_MAX_FLIGHTS, default=int(cur.get(CONF_MAX_FLIGHTS, DEFAULT_MAX_FLIGHTS))): _number(5, 60),
            vol.Required(
                CONF_KEEP_DEPARTED, default=int(cur.get(CONF_KEEP_DEPARTED, DEFAULT_KEEP_DEPARTED_MIN))
            ): _number(0, 120, "min"),
            vol.Required(CONF_ARRIVALS, default=arrivals): BooleanSelector(),
            vol.Optional(CONF_WAIT_KEY, description={"suggested_value": cur.get(CONF_WAIT_KEY, "")}): _PASSWORD,
        })
        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            errors=errors,
            description_placeholders=_usage(interval, arrivals),
        )
