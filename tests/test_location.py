from services import location_service
from config import settings


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_extract_pincode_from_input_and_suggestion():
    assert location_service.extract_pincode("110070") == "110070"
    assert location_service.extract_pincode(
        "Vasant Kunj, South West Delhi, Delhi, India (110070)") == "110070"
    assert location_service.extract_pincode("Vasant Kunj") is None


def test_resolve_pincode_to_locality_and_coordinates(monkeypatch):
    monkeypatch.setattr(settings, "openweather_key", lambda: "test-key")
    calls = []

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        if url.endswith("/110070"):
            return FakeResponse([{
                "Status": "Success",
                "PostOffice": [{
                    "Name": "Vasant Kunj",
                    "District": "South West Delhi",
                    "State": "Delhi",
                }],
            }])
        return FakeResponse([{"lat": 28.5207, "lon": 77.1588}])

    monkeypatch.setattr(location_service.requests, "get", fake_get)
    place = location_service.resolve_pincode("110070")
    assert place.label == "Vasant Kunj, South West Delhi, Delhi, India (110070)"
    assert (place.latitude, place.longitude) == (28.5207, 77.1588)
    assert calls[1][1]["params"]["q"] == "Vasant Kunj, South West Delhi, Delhi, IN"
