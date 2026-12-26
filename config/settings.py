"""Central configuration. Keys are read from .env and never printed."""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

APP_NAME = "Aurora Weather"
TAGLINE = "Weather Intelligence, Beautifully Designed."
VERSION = "1.0.0"
DB_PATH = BASE_DIR / "aurora.db"
SECRET_PATH = BASE_DIR / ".secrets.dat"

from utils.secure_storage import load_secret, restrict_file_permissions, save_secret


def _migrate_secret(name: str) -> None:
    value = os.getenv(name, "").strip()
    if not value:
        return
    save_secret(SECRET_PATH, name, value)
    os.environ.pop(name, None)
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    lines = env_path.read_text(encoding="utf-8").splitlines()
    env_path.write_text(
        "\n".join(line for line in lines if not line.startswith(f"{name}=")).strip() + "\n",
        encoding="utf-8",
    )
    restrict_file_permissions(env_path)


for _secret_name in ("OPENWEATHER_KEY", "NVIDIA_API_KEY"):
    _migrate_secret(_secret_name)
if SECRET_PATH.exists():
    restrict_file_permissions(SECRET_PATH)

WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
GEOCODING_URL = "https://api.openweathermap.org/geo/1.0/direct"
NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
# Listed in NVIDIA's catalog in Dec 2026. Models are retired often, so the
# service tries each in turn; NVIDIA_MODEL in .env takes priority.
NVIDIA_MODELS = (
    "nvidia/nemotron-3.5-lightning-30b-a3b",
    "nvidia/nemotron-3-super-120b-a12b",
    "nvidia/nemotron-3-ultra-550b-a55b",
)
WEATHER_TIMEOUT = 10
AI_TIMEOUT = 45
CACHE_SECONDS = 600


def openweather_key() -> str:
    environment_value = os.getenv("OPENWEATHER_KEY")
    if environment_value is not None:
        return environment_value.strip()
    return load_secret(SECRET_PATH, "OPENWEATHER_KEY")


def nvidia_key() -> str:
    environment_value = os.getenv("NVIDIA_API_KEY")
    if environment_value is not None:
        return environment_value.strip()
    return load_secret(SECRET_PATH, "NVIDIA_API_KEY")


def nvidia_models() -> list[str]:
    custom = os.getenv("NVIDIA_MODEL", "").strip()
    return ([custom] if custom else []) + [m for m in NVIDIA_MODELS if m != custom]
