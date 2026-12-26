import pytest
import requests

from conftest import FakeResponse, current_payload, forecast_payload
from services import ai_context_service as ctx
from services import nvidia_service as ai
from services.forecast_service import parse_forecast
from services.weather_service import parse_weather


def reply(text):
    return FakeResponse(payload={"choices": [{"message": {"content": text}}]})


def test_context_contains_measured_data(monkeypatch):
    sent = {}
    monkeypatch.setattr(ai.requests, "post",
                        lambda _url, **k: sent.update(k) or reply("<think>x</think>Wear layers."))
    answer = ctx.ask("What should I wear?", [], parse_weather(current_payload()),
                     parse_forecast(forecast_payload()), "C", "m/s")
    assert answer == "Wear layers."
    system = sent["json"]["messages"][0]["content"]
    assert "20°C" in system and "Delhi,IN" in system and "secret" not in system


def test_no_weather_means_no_request(monkeypatch):
    monkeypatch.setattr(ai.requests, "post", lambda *_args, **_kwargs: pytest.fail("requested"))
    with pytest.raises(ai.AIError, match="unavailable"):
        ctx.ask("Umbrella?", [], None, None)


@pytest.mark.parametrize("status,text", [(401, "key"), (429, "limit"), (500, "server"),
                                         (404, "No NVIDIA model")])
def test_http_errors(monkeypatch, status, text):
    monkeypatch.setattr(ai.requests, "post", lambda *_args, **_kwargs: FakeResponse(status))
    with pytest.raises(ai.AIError, match=text):
        ai.chat([])


def test_falls_back_when_model_retired(monkeypatch):
    responses = iter([FakeResponse(410), reply("ok")])
    monkeypatch.setattr(ai.requests, "post", lambda *_args, **_kwargs: next(responses))
    assert ai.chat([]) == "ok"


@pytest.mark.parametrize("response", [reply(""), reply("<think>only"), FakeResponse(bad_json=True)])
def test_empty_or_bad_reply(monkeypatch, response):
    monkeypatch.setattr(ai.requests, "post", lambda *_args, **_kwargs: response)
    with pytest.raises(ai.AIError):
        ai.chat([])


@pytest.mark.parametrize("exc", [requests.Timeout, requests.ConnectionError])
def test_network(monkeypatch, exc):
    def fail(*_args, **_kwargs):
        raise exc("test-nvidia-secret")
    monkeypatch.setattr(ai.requests, "post", fail)
    with pytest.raises(ai.AIError) as info:
        ai.chat([])
    assert "secret" not in str(info.value)
