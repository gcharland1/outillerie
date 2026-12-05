import http.client
from decimal import Decimal
from io import BytesIO
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

import pytest

from app import geocoding


def locate(app):
    with app.app_context():
        return geocoding.locate("12", "rue des Érables", "Québec", "QC")


def test_found_address_has_rounded_coordinates(mock_app, nominatim):
    assert locate(mock_app) == geocoding.Location(Decimal("46.812"), Decimal("-71.208"))


def test_search_names_the_civic_number_in_canada_without_unit_nor_postal_code(mock_app, nominatim):
    locate(mock_app)

    request = nominatim.requests[0]
    query = parse_qs(urlsplit(request.full_url).query)
    assert query["street"] == ["12 rue des Érables"]
    assert query["city"] == ["Québec"]
    assert query["state"] == ["Québec"]
    assert query["countrycodes"] == ["ca"]
    assert "postalcode" not in query
    assert request.get_header("User-agent") == "L'Outillerie (https://outillerie.example.com)"


def test_no_result_is_not_found(mock_app, nominatim):
    nominatim.results = []

    assert locate(mock_app) == geocoding.NOT_FOUND


def test_street_without_civic_number_is_not_found(mock_app, nominatim):
    nominatim.results = [{"lat": "46.8", "lon": "-71.2", "address": {"road": "rue des Érables"}}]

    assert locate(mock_app) == geocoding.NOT_FOUND


def test_first_result_with_a_civic_number_is_kept(mock_app, nominatim):
    nominatim.results = [
        {"lat": "46.8", "lon": "-71.2", "address": {"road": "rue des Érables"}},
        {"lat": "46.7001", "lon": "-71.1009", "address": {"house_number": "12"}},
    ]

    assert locate(mock_app) == geocoding.Location(Decimal("46.700"), Decimal("-71.101"))


@pytest.mark.parametrize(
    "error",
    [
        TimeoutError("timed out"),
        http.client.IncompleteRead(b"[{"),
        http.client.BadStatusLine("garbage"),
        URLError("https://nominatim.openstreetmap.org/search?street=12+rue+des+%C3%89rables"),
        HTTPError("https://nominatim.openstreetmap.org/search", 429, "Too Many", {}, None),
    ],
)
def test_failure_is_unavailable(mock_app, nominatim, error):
    nominatim.error = error

    assert locate(mock_app) == geocoding.UNAVAILABLE


@pytest.mark.parametrize(
    "body",
    [
        b"<html>erreur</html>",
        b'{"error": "x"}',
        b'[{"address": {"house_number": "12"}}]',
        b'[{"lat": "NaN", "lon": "-71.2", "address": {"house_number": "12"}}]',
        b'[{"lat": "146.8", "lon": "-71.2", "address": {"house_number": "12"}}]',
        b'[{"lat": "46.8", "lon": "-271.2", "address": {"house_number": "12"}}]',
    ],
)
def test_unreadable_answer_is_unavailable(mock_app, nominatim, monkeypatch, body):
    monkeypatch.setattr(geocoding, "urlopen", lambda request, timeout: BytesIO(body))

    assert locate(mock_app) == geocoding.UNAVAILABLE


def test_failure_logs_its_type_without_the_address(mock_app, nominatim, caplog):
    nominatim.error = URLError(
        "https://nominatim.openstreetmap.org/search?street=12+rue+des+%C3%89rables"
    )

    locate(mock_app)

    assert "URLError" in caplog.text
    assert "rue" not in caplog.text and "%C3%89rables" not in caplog.text


def test_two_searches_are_a_second_apart(mock_app, nominatim, monkeypatch):
    clock = {"now": 100.0}
    waits = []
    monkeypatch.setattr(geocoding, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(geocoding, "sleep", waits.append)

    locate(mock_app)
    clock["now"] += 0.25
    locate(mock_app)

    assert waits == [0.75]
    assert len(nominatim.requests) == 2


def test_busy_lock_is_unavailable(mock_app, nominatim, monkeypatch):
    class BusyLock:
        def acquire(self, timeout):
            return False

    monkeypatch.setattr(geocoding, "_lock", BusyLock())

    assert locate(mock_app) == geocoding.UNAVAILABLE
    assert nominatim.requests == []


def test_distance_between_two_locations():
    quebec = geocoding.Location(Decimal("46.812"), Decimal("-71.208"))
    levis = geocoding.Location(Decimal("46.803"), Decimal("-71.177"))

    assert geocoding.distance_meters(quebec, quebec) == 0
    assert 2_400 < geocoding.distance_meters(quebec, levis) < 2_600
    assert geocoding.distance_meters(quebec, levis) == geocoding.distance_meters(levis, quebec)
