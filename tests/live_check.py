"""Real API check for five cities (uses your .env keys and quota).

Run:  python tests/live_check.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from services import ai_context_service, forecast_service, weather_service  # noqa: E402
from services.nvidia_service import AIError  # noqa: E402
from services.weather_service import WeatherError  # noqa: E402

QUESTIONS = ["Explain today's weather.", "What should I wear?",
             "Is it good for outdoor activities?"]


def main() -> int:
    failures, last = 0, None
    for city in ("Delhi", "Mumbai", "London", "Tokyo", "New York"):
        try:
            w = weather_service.get_current(city)
            days = forecast_service.get_forecast(city)
            last = (w, days)
            print(f"PASS {w.place}: {w.temp}°C, humidity {w.humidity}%, wind {w.wind_speed} m/s, "
                  f"{w.description}, {len(days)} forecast days")
        except WeatherError as exc:
            failures += 1
            print(f"FAIL {city}: {exc}")
    try:
        weather_service.get_current("Zzzzqqq")
        failures += 1
        print("FAIL invalid city was accepted")
    except WeatherError as exc:
        print(f"INFO invalid city message: {exc}")
    if not last:
        print("SKIP AI checks: no real weather data.")
    else:
        for question in QUESTIONS:
            try:
                print(f"PASS AI · {question}\n{ai_context_service.ask(question, [], *last)}\n")
            except AIError as exc:
                failures += 1
                print(f"FAIL AI · {question}: {exc}")
    print(f"{failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
