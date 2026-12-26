"""NVIDIA NIM chat completions (OpenAI-compatible). Independent of the weather service."""
import re

import requests

from config import settings


class AIError(Exception):
    pass


_GONE = {403, 404, 410}  # model not available to this account: try the next one


def chat(messages: list[dict], max_tokens: int = 2048) -> str:
    key = settings.nvidia_key()
    if not key:
        raise AIError("NVIDIA key is missing. Add NVIDIA_API_KEY to your .env file.")
    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json"}
    status = None
    for model in settings.nvidia_models():
        body = {"model": model, "messages": messages, "temperature": 0.3,
                "max_tokens": max_tokens, "stream": False}
        try:
            response = requests.post(settings.NVIDIA_URL, headers=headers, json=body,
                                     timeout=settings.AI_TIMEOUT)
        except requests.Timeout:
            raise AIError("The AI service timed out. Please try again.") from None
        except requests.ConnectionError:
            raise AIError("Network problem: the AI service cannot be reached.") from None
        except requests.RequestException:
            raise AIError("The AI request failed.") from None
        status = response.status_code
        if status in _GONE:
            continue
        if status == 401:
            raise AIError("NVIDIA rejected the API key. Check NVIDIA_API_KEY.")
        if status == 429:
            raise AIError("NVIDIA usage limit reached. Wait a minute and try again.")
        if status >= 500:
            raise AIError(f"NVIDIA server error (HTTP {status}). Please try later.")
        if status != 200:
            raise AIError(f"The AI request was not accepted (HTTP {status}).")
        try:
            text = response.json()["choices"][0]["message"].get("content") or ""
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            raise AIError("The AI service returned an unreadable response.") from None
        # Some reasoning models inline their thinking; never show it.
        text = re.sub(r"<think>.*?(</think>|$)", "", text, flags=re.S)
        text = text.replace("**", "").strip()
        if not text:
            raise AIError("The AI service returned an empty response. Please try again.")
        return text
    raise AIError(
        f"No NVIDIA model is available (HTTP {status}). Set NVIDIA_MODEL in .env to a current "
        "model from build.nvidia.com. For HTTP 403, also check that your NVIDIA account has "
        "Public API Endpoints enabled.")
