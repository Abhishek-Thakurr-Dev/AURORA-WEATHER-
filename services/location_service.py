"""Place search using OpenWeather geocoding."""

from dataclasses import dataclass
import re

import requests

from config import settings
from services.weather_service import WeatherError

POSTAL_PINCODE_URL = "https://api.postalpincode.in/pincode"


@dataclass(frozen=True)
class ResolvedLocation:
    name: str
    district: str
    state: str
    pincode: str
    latitude: float
    longitude: float

    @property
    def label(self) -> str:
        parts = [self.name, self.district, self.state, "India"]
        return ", ".join(dict.fromkeys(part for part in parts if part)) + f" ({self.pincode})"


def extract_pincode(query: str) -> str | None:
    match = re.fullmatch(r"\s*(?:.*\()?\s*(\d{6})\s*\)?\s*", query)
    return match.group(1) if match else None


def _postal_offices(pincode: str) -> list[dict]:
    try:
        response = requests.get(f"{POSTAL_PINCODE_URL}/{pincode}", timeout=10)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError):
        raise WeatherError("Could not look up that India PIN code. Check your connection.") from None
    if (not isinstance(payload, list) or not payload or
            not isinstance(payload[0], dict) or payload[0].get("Status") != "Success"):
        raise WeatherError(f"No India postal location was found for PIN code {pincode}.")
    offices = payload[0].get("PostOffice") or []
    if not offices:
        raise WeatherError(f"No India postal location was found for PIN code {pincode}.")
    return [office for office in offices if isinstance(office, dict)]


def resolve_pincode(pincode: str) -> ResolvedLocation:
    if not re.fullmatch(r"\d{6}", pincode):
        raise WeatherError("Enter a valid six-digit India PIN code.")
    offices = _postal_offices(pincode)
    key = settings.openweather_key()
    if not key:
        raise WeatherError("OpenWeather key is missing.")
    for office in offices:
        name = office.get("Name") or ""
        district = office.get("District") or ""
        state = office.get("State") or ""
        query = ", ".join(part for part in (name, district, state, "IN") if part)
        try:
            response = requests.get(
                settings.GEOCODING_URL,
                params={"q": query, "limit": 1, "appid": key},
                timeout=settings.WEATHER_TIMEOUT,
            )
            response.raise_for_status()
            results = response.json()
        except (requests.RequestException, ValueError):
            continue
        if not isinstance(results, list) or not results:
            continue
        result = results[0]
        try:
            latitude, longitude = float(result["lat"]), float(result["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        return ResolvedLocation(name, district, state, pincode, latitude, longitude)
    raise WeatherError(
        f"PIN code {pincode} was found, but its weather coordinates could not be resolved.")


def search_places(query: str, limit: int = 8) -> list[str]:
    key = settings.openweather_key()
    query = " ".join((query or "").split()).strip()
    if not key or len(query) < 2:
        return []
    pincode = extract_pincode(query)
    if pincode:
        offices = _postal_offices(pincode)
        suggestions = []
        for office in offices[:limit]:
            name = office.get("Name") or ""
            district = office.get("District") or ""
            state = office.get("State") or ""
            label = ", ".join(dict.fromkeys(
                part for part in (name, district, state, "India") if part))
            label += f" ({pincode})"
            if label not in suggestions:
                suggestions.append(label)
        return suggestions
    try:
        response = requests.get(
            settings.GEOCODING_URL,
            params={"q": query, "limit": limit, "appid": key},
            timeout=settings.WEATHER_TIMEOUT,
        )
    except requests.RequestException:
        return []
    if response.status_code != 200:
        return []
    try:
        places = response.json()
    except ValueError:
        return []
    if not isinstance(places, list):
        return []

    suggestions = []
    for place in places:
        if not isinstance(place, dict):
            continue
        name = place.get("name", "")
        state = place.get("state", "")
        country = place.get("country", "")
        parts = [name]
        if state and state not in parts:
            parts.append(state)
        if country:
            parts.append(country)
        label = ", ".join(part for part in parts if part)
        if label not in suggestions:
            suggestions.append(label)
    return suggestions
