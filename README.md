# Aurora Weather

**Weather Intelligence, Beautifully Designed.** A Python desktop weather app (InternCircle Project 05) that combines live OpenWeather data with NVIDIA NIM explanations.

## Objectives
Consume two real REST APIs, parse JSON safely, keep credentials secure, handle failures gracefully and present the result in a polished desktop UI.

## Features
- City search, current conditions, 7 statistic cards, local time of the city
- Place search for India and worldwide locations, including neighbourhoods and districts
- Six-digit India PIN-code lookup with post office, district and state details
- 3-hour forecast slots for upcoming local times, with temperature and rain chance
- Five-day daily forecast with OpenWeather forecast entries every three hours
- AI assistant, suggested questions, insights (summary, clothing, outdoor, rain, conditions, travel)
- Favorites, default city, recently viewed, search history
- °C/°F, wind in m/s, km/h or mph, dark and light themes
- Animated weather backgrounds and icons; animations can be turned off

## Screenshots
Add your own capture with real results: save it as `docs/screenshots/dashboard.png`, then add `![Dashboard](docs/screenshots/dashboard.png)` here. Make sure no `.env` file or key is visible.

## Technologies
Python 3.11+, PySide6 (UI, animations, custom QPainter chart), requests, python-dotenv, SQLite, pytest.

## Architecture
`ui` calls `services` through background workers; services return `models`; `database` stores preferences.

```
OpenWeather ─> weather_service / forecast_service ─> models ─> UI
                                                        └─> ai_context_service ─> nvidia_service ─> NVIDIA NIM
```

## Folders
```
config/    settings and endpoints      services/  API logic
models/    dataclasses                 ui/        pages and components
database/  SQLite storage              utils/     cache, helpers, validation
tests/     pytest and live check       assets/    reserved (graphics are drawn in code)
```

## Setup (Windows 11)
1. Install Python 3.11 or newer from python.org (tick "Add to PATH").
2. In the project folder:
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```
3. **OpenWeather:** register at https://openweathermap.org/ and copy your key from "API keys". A new key can take a while to activate.
4. **NVIDIA:** sign in at https://build.nvidia.com/, join the free developer program and generate an API key (starts with `nvapi-`).
5. Put both in `.env`:
```
OPENWEATHER_KEY=...
NVIDIA_API_KEY=...
```
6. Run:
```
python main.py
```
Both keys are needed for all features. Without the NVIDIA key the weather dashboard still works.

## API usage
| API | Request |
|---|---|
| Current | `GET api.openweathermap.org/data/2.5/weather?q=&appid=&units=metric` |
| Forecast | `GET api.openweathermap.org/data/2.5/forecast?q=&appid=&units=metric` |
| AI | `POST integrate.api.nvidia.com/v1/chat/completions` with a Bearer token |

OpenWeather calls use a 10 s timeout and are cached for 10 minutes. Refresh bypasses the cache.

**AI model:** NVIDIA retires models often. The app tries Nemotron 3.5 Lightning, then Nemotron 3 Super, then Nemotron 3 Ultra. To use another, set `NVIDIA_MODEL` in `.env`.

## JSON processing
Optional fields are read with `.get()`; a missing value shows as "—". The 3-hour forecast entries are converted to the city's local time using its UTC offset, grouped by date, and reduced to min, max, most common condition and highest rain probability. Days with fewer than 8 entries are marked partial.

## AI integration
Only measured OpenWeather values are sent as context, with instructions not to invent data. AI text is labelled as a recommendation and never overwrites a displayed number. The AI is paused if there is no data, a refresh failed or the reading is over 30 minutes old.

## Error handling
401, 404, 429, timeouts, network loss, invalid JSON and missing fields show readable messages. NVIDIA failures (credentials, model unavailable, limits, server, empty reply) leave the dashboard working. HTTP 403 from NVIDIA may mean your account lacks "Public API Endpoints" access.

## Security
See [API_KEY_PROTECTION.md](API_KEY_PROTECTION.md).

## Testing
```
python -m pytest -q          # mocked, no keys or internet needed
python tests/live_check.py   # real calls for five cities
```

## Future improvements
Hourly view, air quality, location detection, installer (.exe), more languages.
