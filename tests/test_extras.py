import asyncio

from jarvis import bus as busmod
from jarvis.tools import weather


def test_weather_opens_google_page(ctx, monkeypatch):
    opened = []

    async def fake(city, days):
        return {"city": city, "now": "açık"}

    monkeypatch.setattr(weather, "forecast", fake)
    monkeypatch.setattr(weather, "launch_url", opened.append)
    result = asyncio.run(weather.get_weather(ctx, "İstanbul"))
    assert opened and "google.com/search" in opened[0] and "hava+durumu" in opened[0]
    assert result["screen"]

    opened.clear()
    asyncio.run(weather.get_weather(ctx, "İstanbul", show=False))
    assert not opened

    ctx.cfg.update({"weather_page": False})
    asyncio.run(weather.get_weather(ctx, "İstanbul"))
    assert not opened


def test_bus_speaker_default():
    assert busmod.Bus().speaker == ""
