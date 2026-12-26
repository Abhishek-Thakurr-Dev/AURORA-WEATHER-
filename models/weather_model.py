from dataclasses import dataclass


@dataclass(frozen=True)
class Weather:
    city: str
    country: str
    temp: float
    feels_like: float | None
    temp_min: float | None
    temp_max: float | None
    humidity: int | None
    pressure: int | None
    wind_speed: float | None   # m/s
    visibility: int | None     # metres
    clouds: int | None         # percent
    description: str
    icon: str
    condition_id: int | None
    sunrise: int | None
    sunset: int | None
    observed: int | None
    offset: int                # seconds from UTC
    location_detail: str = ""
    latitude: float | None = None
    longitude: float | None = None

    @property
    def place(self) -> str:
        if self.location_detail:
            return self.location_detail
        return f"{self.city},{self.country}" if self.country else self.city
