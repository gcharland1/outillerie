"""Locating a civic number with Nominatim, OpenStreetMap's geocoder, and distances between two
locations (ADR 0038)."""

import http.client
import json
import math
import threading
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from time import monotonic, sleep
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import current_app

SEARCH_URL = "https://nominatim.openstreetmap.org/search"
GEOCODING_TIMEOUT_SECONDS = 5
# Nominatim's usage policy: at most one request per second.
MIN_INTERVAL_SECONDS = 1
COORDINATE_STEP = Decimal("0.001")
EARTH_RADIUS_METERS = 6_371_008.8

# Codes and French names, in the order of the names.
PROVINCES = {
    "AB": "Alberta",
    "BC": "Colombie-Britannique",
    "PE": "Île-du-Prince-Édouard",
    "MB": "Manitoba",
    "NB": "Nouveau-Brunswick",
    "NS": "Nouvelle-Écosse",
    "NU": "Nunavut",
    "ON": "Ontario",
    "QC": "Québec",
    "SK": "Saskatchewan",
    "NL": "Terre-Neuve-et-Labrador",
    "NT": "Territoires du Nord-Ouest",
    "YT": "Yukon",
}

NOT_FOUND = "not_found"
UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class Location:
    latitude: Decimal
    longitude: Decimal


# The app runs in one process (main.py): a lock of the module spaces every request.
_lock = threading.Lock()
_last_request_at = None


def locate(civic_number, street, municipality, province):
    """The coordinates, rounded to ~100 m, of a civic number in Canada, or NOT_FOUND, or
    UNAVAILABLE when Nominatim fails; never raises (ADR 0031)"""
    query = urlencode(
        {
            "street": f"{civic_number} {street}",
            "city": municipality,
            "state": PROVINCES[province],
            "countrycodes": "ca",
            "format": "jsonv2",
            "addressdetails": 1,
            "limit": 5,
        }
    )
    site_url = current_app.config.get("SITE_URL", "")
    request = Request(f"{SEARCH_URL}?{query}", headers={"User-Agent": f"L'Outillerie ({site_url})"})
    if not _lock.acquire(timeout=GEOCODING_TIMEOUT_SECONDS):
        return UNAVAILABLE
    try:
        _wait_for_turn()
        return _search(request)
    finally:
        _lock.release()


def _wait_for_turn():
    global _last_request_at
    if _last_request_at is not None:
        delay = _last_request_at + MIN_INTERVAL_SECONDS - monotonic()
        if delay > 0:
            sleep(delay)
    _last_request_at = monotonic()


def _search(request):
    try:
        with urlopen(request, timeout=GEOCODING_TIMEOUT_SECONDS) as response:
            results = json.load(response)
        for result in results:
            if result.get("address", {}).get("house_number"):
                return Location(_rounded(result["lat"], 90), _rounded(result["lon"], 180))
    # An urllib error's message holds the URL, so the address: only its type is logged.
    except (
        OSError,
        http.client.HTTPException,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        ArithmeticError,
    ) as error:
        current_app.logger.error("Géocodage impossible : %s", type(error).__name__)
        return UNAVAILABLE
    return NOT_FOUND


def _rounded(coordinate, limit):
    rounded = Decimal(str(coordinate)).quantize(COORDINATE_STEP, rounding=ROUND_HALF_UP)
    # Comparing NaN raises InvalidOperation, an ArithmeticError the caller catches too.
    if not -limit <= rounded <= limit:
        raise ValueError("coordinate out of range")
    return rounded


def distance_meters(first, second):
    """The straight-line distance between two locations, in whole meters (haversine)"""
    lat1, lon1 = math.radians(first.latitude), math.radians(first.longitude)
    lat2, lon2 = math.radians(second.latitude), math.radians(second.longitude)
    a = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return round(2 * EARTH_RADIUS_METERS * math.asin(math.sqrt(a)))
