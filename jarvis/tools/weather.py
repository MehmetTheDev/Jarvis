from urllib.parse import quote_plus

from . import flag, integer, text, tool
from .apps import launch_url
from .common import web

CODES = {
    0: "açık", 1: "çoğunlukla açık", 2: "parçalı bulutlu", 3: "kapalı", 45: "sisli", 48: "kırağılı sis",
    51: "hafif çisenti", 53: "çisenti", 55: "yoğun çisenti", 56: "dondurucu çisenti", 57: "yoğun dondurucu çisenti",
    61: "hafif yağmur", 63: "yağmur", 65: "şiddetli yağmur", 66: "dondurucu yağmur", 67: "şiddetli dondurucu yağmur",
    71: "hafif kar", 73: "kar", 75: "yoğun kar", 77: "kar taneleri", 80: "hafif sağanak", 81: "sağanak",
    82: "şiddetli sağanak", 85: "hafif kar sağanağı", 86: "yoğun kar sağanağı", 95: "gök gürültülü fırtına",
    96: "dolulu fırtına", 99: "şiddetli dolulu fırtına",
}


async def forecast(city: str, days: int) -> dict:
    async with web() as client:
        geo = (await client.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city, "count": 1, "language": "tr"},
        )).json()
        places = geo.get("results") or []
        if not places:
            return {"error": f"Şehir bulunamadı: {city}"}
        place = places[0]
        data = (await client.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m,precipitation",
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code,sunrise,sunset",
                "timezone": "auto",
                "forecast_days": days,
            },
        )).json()
    now = data.get("current", {})
    daily = data.get("daily", {})
    outlook = [
        {
            "date": day,
            "low": daily["temperature_2m_min"][i],
            "high": daily["temperature_2m_max"][i],
            "rain_chance": daily["precipitation_probability_max"][i],
            "sky": CODES.get(daily["weather_code"][i], "?"),
            "sunrise": daily["sunrise"][i][-5:],
            "sunset": daily["sunset"][i][-5:],
        }
        for i, day in enumerate(daily.get("time", []))
    ]
    return {
        "place": ", ".join(part for part in (place.get("name"), place.get("admin1"), place.get("country")) if part),
        "now": {
            "temperature": now.get("temperature_2m"),
            "feels_like": now.get("apparent_temperature"),
            "sky": CODES.get(now.get("weather_code"), "?"),
            "wind_kmh": now.get("wind_speed_10m"),
            "humidity": now.get("relative_humidity_2m"),
        },
        "outlook": outlook,
    }


@tool(
    "get_weather",
    "Bir şehrin anlık hava durumu ve günlük tahmini. Şehir verilmezse ayarlardaki şehir kullanılır.",
    summary=lambda a: a.get("city") or "",
    city=text("Şehir"),
    days=integer("Gün sayısı 1-7"),
    show=flag("Ekranda Google hava durumu sayfasını da aç (varsayılan: açık)"),
)
async def get_weather(ctx, city=None, days=3, show=True):
    target = city or ctx.cfg.get("city")
    if not target:
        return {"error": "Şehir bilinmiyor; kullanıcıya hangi şehirde olduğunu sor"}
    result = await forecast(target, max(1, min(int(days or 3), 7)))
    if show is not False and ctx.cfg.get("weather_page") is not False and not (isinstance(result, dict) and result.get("error")):
        word = "weather" if ctx.cfg.get("language") == "en" else "hava durumu"
        try:
            launch_url(f"https://www.google.com/search?q={quote_plus(f'{target} {word}')}")
            if isinstance(result, dict):
                result["screen"] = "Google hava durumu sayfası açıldı"
        except Exception:
            pass
    return result
