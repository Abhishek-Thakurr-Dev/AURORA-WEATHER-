"""OpenWeather current conditions. Error messages never include URLs or keys."""
import requests

from config import settings
from models.weather_model import Weather
from utils.cache import TTLCache

_cache = TTLCache(settings.CACHE_SECONDS)


class WeatherError(Exception):
    pass


def request_json(url: str, city: str, coordinates: tuple[float, float] | None = None) -> dict:
    """Shared OpenWeather GET with every failure mapped to a readable message."""
    key = settings.openweather_key()
    if not key:
        raise WeatherError("OpenWeather key is missing. Add OPENWEATHER_KEY to your .env file.")
    params = ({"lat": coordinates[0], "lon": coordinates[1]} if coordinates
              else {"q": city})
    params.update(appid=key, units="metric")
    try:
        response = requests.get(url, params=params, timeout=settings.WEATHER_TIMEOUT)
    except requests.Timeout:
        raise WeatherError("OpenWeather took too long to respond. Please try again.") from None
    except requests.ConnectionError:
        raise WeatherError("Network problem. Check your internet connection.") from None
    except requests.RequestException:
        raise WeatherError("The weather request failed. Please try again.") from None
    messages = {
        401: "OpenWeather rejected the API key. It may be invalid or not yet active "
             "(new keys can take a while).",
        404: f"City “{city}” was not found.",
        429: "OpenWeather rate limit reached. Wait a minute and try again.",
    }
    if response.status_code != 200:
        raise WeatherError(messages.get(
            response.status_code, f"OpenWeather error (HTTP {response.status_code})."))
    try:
        data = response.json()
    except ValueError:
        raise WeatherError("OpenWeather returned an unreadable response.") from None
    if not isinstance(data, dict):
        raise WeatherError("OpenWeather returned an unexpected response.")
    return data


def parse_weather(data: dict) -> Weather:
    main = data.get("main") or {}
    sys_ = data.get("sys") or {}
    cond = (data.get("weather") or [{}])[0]
    if main.get("temp") is None or not data.get("name"):
        raise WeatherError("OpenWeather response is missing essential fields.")
    return Weather(
        city=data["name"], country=sys_.get("country", ""), temp=main["temp"],
        feels_like=main.get("feels_like"), temp_min=main.get("temp_min"),
        temp_max=main.get("temp_max"), humidity=main.get("humidity"),
        pressure=main.get("pressure"), wind_speed=(data.get("wind") or {}).get("speed"),
        visibility=data.get("visibility"), clouds=(data.get("clouds") or {}).get("all"),
        description=cond.get("description", "Unavailable").capitalize(),
        icon=cond.get("icon", ""), condition_id=cond.get("id"),
        sunrise=sys_.get("sunrise"), sunset=sys_.get("sunset"),
        observed=data.get("dt"), offset=data.get("timezone", 0),
        latitude=(data.get("coord") or {}).get("lat"),
        longitude=(data.get("coord") or {}).get("lon"),
    )


def get_current(city: str, force: bool = False,
                coordinates: tuple[float, float] | None = None) -> Weather:
    key = (city.casefold(), coordinates)
    if not force and (hit := _cache.get(key)):
        return hit
    weather = parse_weather(request_json(settings.WEATHER_URL, city, coordinates))
    _cache.set(key, weather)
    return weather
