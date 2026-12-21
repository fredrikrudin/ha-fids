"""Constants for the Swedavia API FIDS integration."""

from __future__ import annotations

DOMAIN = "swedavia_fids"
NAME = "Swedavia API FIDS"
# Device name: kept from 1.0 so entity IDs stay sensor.swedavia_fids_<airport>_…
DEVICE_NAME = "Swedavia FIDS"
ATTRIBUTION = "Data: Swedavia FlightInfo and WaitTime API. Independent project, not endorsed by Swedavia AB."

FLIGHTINFO_URL = "https://api.swedavia.se/flightinfo/v2/{airport}/{direction}/{date}"
WAITTIME_URL = "https://api.swedavia.se/waittimepublic/v2/airports/{airport}"

# Swedavia's ten airports: IATA code -> display name
AIRPORTS: dict[str, str] = {
    "ARN": "Stockholm Arlanda",
    "GOT": "Göteborg Landvetter",
    "BMA": "Stockholm Bromma",
    "MMX": "Malmö",
    "LLA": "Luleå",
    "UME": "Umeå",
    "OSD": "Åre Östersund",
    "VBY": "Visby",
    "KRN": "Kiruna",
    "RNB": "Ronneby",
}
# Airports with security wait times in the WaitTime API
WAIT_TIME_AIRPORTS = {"ARN", "GOT", "BMA"}

CONF_AIRPORT = "airport"
CONF_WAIT_KEY = "wait_time_api_key"
CONF_SCAN_INTERVAL = "scan_interval_min"
CONF_MAX_FLIGHTS = "max_flights"
CONF_KEEP_DEPARTED = "keep_departed_min"
CONF_ARRIVALS = "fetch_arrivals"

DEFAULT_SCAN_INTERVAL_MIN = 15
MIN_SCAN_INTERVAL_MIN = 5
MAX_SCAN_INTERVAL_MIN = 120
DEFAULT_MAX_FLIGHTS = 20
DEFAULT_KEEP_DEPARTED_MIN = 20
DEFAULT_ARRIVALS = True

# From this local hour, tomorrow's flights are fetched too, so the board
# doesn't run empty around midnight.
TOMORROW_FROM_HOUR = 20

FREE_TIER_REQUESTS = 10_000

CARD_FILES = ["swedavia-fids-card.js"]
CARD_VERSION = "1.1.0-beta"


def estimated_requests_per_month(interval_min: int, arrivals: bool) -> tuple[int, int]:
    """Estimate (FlightInfo, WaitTime) requests per month for the settings."""
    per_day = 1440 / interval_min
    late = (24 - TOMORROW_FROM_HOUR) * 60 / interval_min
    directions = 2 if arrivals else 1
    flight = (per_day + late) * directions * 30.4
    wait = per_day * 30.4
    return round(flight), round(wait)
