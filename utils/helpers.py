from datetime import datetime, timedelta, timezone

DASH = "—"


def local_dt(ts, offset: int) -> datetime | None:
    """Unix time -> the city's local time using OpenWeather's UTC offset (seconds)."""
    if ts is None:
        return None
    return datetime.fromtimestamp(ts, timezone(timedelta(seconds=offset or 0)))


def convert_temp(celsius: float, unit: str) -> float:
    return celsius * 9 / 5 + 32 if unit == "F" else celsius


def fmt_temp(celsius, unit: str) -> str:
    return DASH if celsius is None else f"{round(convert_temp(celsius, unit))}°{unit}"


def fmt_wind(ms, unit: str) -> str:
    if ms is None:
        return DASH
    factor = {"m/s": 1.0, "km/h": 3.6, "mph": 2.23694}.get(unit, 1.0)
    return f"{ms * factor:.1f} {unit}"


def fmt_value(value, suffix: str) -> str:
    return DASH if value is None else f"{value}{suffix}"


def fmt_clock(ts, offset: int) -> str:
    dt = local_dt(ts, offset)
    return fmt_local_time(dt) if dt else DASH


def fmt_local_time(dt: datetime) -> str:
    """Format a local datetime as an unpadded 12-hour time with AM/PM."""
    return dt.strftime("%I:%M %p").lstrip("0")


def condition_group(condition_id: int | None, icon: str = "") -> str:
    """Map an OpenWeather condition id to a visual theme."""
    cid = condition_id or 800
    if 200 <= cid < 300:
        return "thunder"
    if 300 <= cid < 600:
        return "rain"
    if 600 <= cid < 700:
        return "snow"
    if icon.endswith("n"):
        return "night"
    if 700 <= cid < 800 or cid > 800:
        return "cloudy"
    return "sunny"
