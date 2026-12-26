"""Turns measured OpenWeather data into the context the AI is allowed to use."""
import json

from services import nvidia_service
from services.nvidia_service import AIError
from utils.helpers import fmt_clock, fmt_local_time, fmt_temp, fmt_value, fmt_wind, local_dt

NO_WEATHER = ("I can't give a reliable weather-based answer because current weather data is "
              "unavailable. Search for a city or refresh first.")

SYSTEM = """You are Aurora, a weather assistant inside a desktop app.
Rules:
- Use ONLY the OpenWeather data below for any weather fact or number. Never invent or estimate
  values. Forecast entries are spaced three hours apart; never imply data exists for the
  unreported hours. If something is not in the data (UV index, air quality, or dates beyond the forecast),
  say it is not available.
- Forecast days marked partial cover only part of that day.
- Your advice is a recommendation, not an official weather alert. For severe conditions, tell
  the user to check official local warnings.
- Answer in plain text, concisely, without markdown tables or headings markup.
OPENWEATHER DATA (JSON):
"""

INSIGHTS_REQUEST = """Give weather insights with these six short labelled sections:
Summary:
What to wear:
Outdoor activities:
Rain preparation:
Conditions explained:
Travel preparation:
Two sentences at most per section."""


def build_context(weather, forecast, unit: str, wind_unit: str) -> str:
    local = local_dt(weather.observed, weather.offset)
    data = {
        "location": weather.place,
        "observed_local_time": (
            f"{local:%A %d %B %Y} {fmt_local_time(local)}" if local else None),
        "current": {
            "description": weather.description,
            "temperature": fmt_temp(weather.temp, unit),
            "feels_like": fmt_temp(weather.feels_like, unit),
            "humidity": fmt_value(weather.humidity, "%"),
            "wind": fmt_wind(weather.wind_speed, wind_unit),
            "pressure": fmt_value(weather.pressure, " hPa"),
            "visibility": fmt_value(weather.visibility, " m"),
            "cloud_cover": fmt_value(weather.clouds, "%"),
            "sunrise": fmt_clock(weather.sunrise, weather.offset),
            "sunset": fmt_clock(weather.sunset, weather.offset),
        },
        "forecast": [{
            "date": d.date.strftime("%A %d %B"), "description": d.description,
            "min": fmt_temp(d.temp_min, unit), "max": fmt_temp(d.temp_max, unit),
            "chance_of_precipitation": fmt_value(d.rain_chance, "%"),
            "max_wind": fmt_wind(d.wind_max, wind_unit), "partial": d.partial,
            "three_hour_intervals": [{
                "local_time": fmt_local_time(entry.time),
                "temperature": fmt_temp(entry.temp, unit),
                "conditions": entry.description,
                "rain_chance": fmt_value(entry.rain_chance, "%"),
            } for entry in d.entries],
        } for d in forecast or []] or "unavailable",
    }
    return json.dumps(data, ensure_ascii=False)


def ask(question: str, history: list[tuple[str, str]], weather, forecast,
        unit: str = "C", wind_unit: str = "m/s") -> str:
    if weather is None:
        raise AIError(NO_WEATHER)
    messages = [{"role": "system",
                 "content": SYSTEM + build_context(weather, forecast, unit, wind_unit)}]
    messages += [{"role": r, "content": c} for r, c in history[-8:]]
    messages.append({"role": "user", "content": question})
    return nvidia_service.chat(messages)
