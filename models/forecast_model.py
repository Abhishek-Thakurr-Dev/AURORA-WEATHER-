from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class ForecastSlot:
    time: datetime
    temp: float
    description: str
    icon: str
    condition_id: int | None
    rain_chance: int | None


@dataclass(frozen=True)
class ForecastDay:
    date: date
    temp_min: float
    temp_max: float
    description: str
    icon: str
    condition_id: int | None
    slots: int                  # number of source entries behind this day
    rain_chance: int | None     # highest probability of precipitation, percent
    wind_max: float | None
    humidity_avg: int | None
    entries: tuple[ForecastSlot, ...] = ()

    @property
    def partial(self) -> bool:
        return self.slots < 8
