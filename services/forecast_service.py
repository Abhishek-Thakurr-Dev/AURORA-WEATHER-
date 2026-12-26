"""Three-hour forecast entries grouped by the city's local calendar date."""
from collections import Counter

from config import settings
from models.forecast_model import ForecastDay, ForecastSlot
from services.weather_service import WeatherError, request_json
from utils.cache import TTLCache
from utils.helpers import local_dt

_cache = TTLCache(settings.CACHE_SECONDS)


def parse_forecast(data: dict, days: int = 5) -> list[ForecastDay]:
    offset = (data.get("city") or {}).get("timezone", 0)
    groups: dict = {}
    for entry in data.get("list") or []:
        main = entry.get("main") or {}
        if entry.get("dt") is None or main.get("temp") is None:
            continue
        when = local_dt(entry["dt"], offset)
        groups.setdefault(when.date(), []).append((when, entry))
    if not groups:
        raise WeatherError("No forecast data is available for this city.")

    result = []
    for day in sorted(groups)[:days]:
        items = groups[day]
        mains = [e["main"] for _, e in items]
        conds = [(w, (e.get("weather") or [{}])[0]) for w, e in items]
        # Most common condition; ties go to the entry closest to midday.
        counts = Counter(c.get("id") for _, c in conds)
        top = max(counts.values())
        _, cond = min((x for x in conds if counts[x[1].get("id")] == top),
                      key=lambda x: abs(x[0].hour - 13))
        pops = [e["pop"] for _, e in items if e.get("pop") is not None]
        winds = [s for _, e in items if (s := (e.get("wind") or {}).get("speed")) is not None]
        hums = [m["humidity"] for m in mains if m.get("humidity") is not None]
        result.append(ForecastDay(
            date=day,
            temp_min=min(m.get("temp_min", m["temp"]) for m in mains),
            temp_max=max(m.get("temp_max", m["temp"]) for m in mains),
            description=cond.get("description", "Unavailable").capitalize(),
            icon=cond.get("icon", "").replace("n", "d"),
            condition_id=cond.get("id"), slots=len(items),
            rain_chance=round(max(pops) * 100) if pops else None,
            wind_max=max(winds) if winds else None,
            humidity_avg=round(sum(hums) / len(hums)) if hums else None,
            entries=tuple(
                ForecastSlot(
                    time=when,
                    temp=(entry.get("main") or {}).get("temp"),
                    description=((entry.get("weather") or [{}])[0].get(
                        "description", "Unavailable").capitalize()),
                    icon=(entry.get("weather") or [{}])[0].get("icon", ""),
                    condition_id=((entry.get("weather") or [{}])[0].get("id")),
                    rain_chance=(round(entry["pop"] * 100)
                                 if entry.get("pop") is not None else None),
                )
                for when, entry in items
            ),
        ))
    return result


def get_forecast(city: str, force: bool = False,
                 coordinates: tuple[float, float] | None = None) -> list[ForecastDay]:
    key = (city.casefold(), coordinates)
    if not force and (hit := _cache.get(key)):
        return hit
    data = request_json(settings.FORECAST_URL, city, coordinates)
    days = parse_forecast(data)
    _cache.set(key, days)
    return days
