"""
Tool: check_weather
Fetches a short-range forecast (max 5 days) from OpenWeatherMap.
Falls back to a small simulated dataset for Vietnamese cities when no API key is set.
"""

import os
from datetime import datetime
from typing import Optional

import requests
from dotenv import load_dotenv

load_dotenv()

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "").strip()
OPENWEATHER_URL = "https://api.openweathermap.org/data/2.5/forecast"

_SIMULATED_CITIES = {
    "da lat":      {"condition": "Clear",  "desc": "clear sky",      "temp": 22, "humidity": 65, "wind": 3.2},
    "dalat":       {"condition": "Clear",  "desc": "clear sky",      "temp": 22, "humidity": 65, "wind": 3.2},
    "hanoi":       {"condition": "Clouds", "desc": "overcast",       "temp": 28, "humidity": 75, "wind": 4.1},
    "ha noi":      {"condition": "Clouds", "desc": "overcast",       "temp": 28, "humidity": 75, "wind": 4.1},
    "ho chi minh": {"condition": "Rain",   "desc": "light rain",     "temp": 32, "humidity": 85, "wind": 5.0},
    "saigon":      {"condition": "Rain",   "desc": "light rain",     "temp": 32, "humidity": 85, "wind": 5.0},
    "nha trang":   {"condition": "Clear",  "desc": "sunny",          "temp": 30, "humidity": 70, "wind": 6.0},
    "phu quoc":    {"condition": "Clear",  "desc": "sunny",          "temp": 31, "humidity": 72, "wind": 5.5},
    "hue":         {"condition": "Rain",   "desc": "moderate rain",  "temp": 26, "humidity": 88, "wind": 7.0},
    "sapa":        {"condition": "Clouds", "desc": "misty",          "temp": 15, "humidity": 90, "wind": 2.5},
    "da nang":     {"condition": "Clear",  "desc": "partly sunny",   "temp": 29, "humidity": 73, "wind": 4.5},
}

_RAINY_CONDITIONS = {"rain", "drizzle", "thunderstorm"}


def check_weather(location: str, date: str) -> str:
    """
    Get the weather forecast for a city on a given date (YYYY-MM-DD, within 5 days).

    Returns a human-readable string the agent can feed into its next Thought.
    """
    if not OPENWEATHER_API_KEY or OPENWEATHER_API_KEY.startswith("your_"):
        return _simulated(location, date)

    try:
        params = {
            "q": location,
            "appid": OPENWEATHER_API_KEY,
            "units": "metric",
            "cnt": 40,  # 5 days x 8 (3-hour buckets)
        }
        resp = requests.get(OPENWEATHER_URL, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        return f"[API_ERROR] {exc}. Falling back to simulated data.\n" + _simulated(location, date)

    try:
        target_noon = datetime.strptime(date, "%Y-%m-%d").replace(hour=12)
    except ValueError:
        return f"Error: date '{date}' is not in YYYY-MM-DD format."

    best, smallest_diff = None, float("inf")
    for entry in data.get("list", []):
        forecast_time = datetime.fromtimestamp(entry["dt"])
        diff = abs((forecast_time - target_noon).total_seconds())
        if diff < smallest_diff:
            best, smallest_diff = entry, diff

    if best is None:
        return f"No forecast data for {location} on {date} (OpenWeatherMap covers ~5 days only)."

    weather = best["weather"][0]
    condition = weather["main"]
    description = weather["description"]
    temp = best["main"]["temp"]
    humidity = best["main"]["humidity"]
    wind = best["wind"]["speed"]

    msg = (
        f"Weather in {location} on {date}: {condition} ({description}), "
        f"Temperature: {temp}°C, Humidity: {humidity}%, Wind: {wind} m/s"
    )
    if condition.lower() in _RAINY_CONDITIONS:
        rain_mm = best.get("rain", {}).get("3h", 0)
        msg += f", Rainfall ~{rain_mm}mm/3h. Rain expected — prefer indoor activities."
    else:
        msg += ". No rain expected — outdoor activities are fine."
    return msg


def _simulated(location: str, date: str) -> str:
    key = location.lower().strip()
    match: Optional[dict] = None
    for city, info in _SIMULATED_CITIES.items():
        if city in key or key in city:
            match = info
            break
    if match is None:
        match = {"condition": "Clear", "desc": "partly cloudy", "temp": 27, "humidity": 70, "wind": 3.0}

    msg = (
        f"[SIMULATED] Weather in {location} on {date}: {match['condition']} ({match['desc']}), "
        f"Temperature: {match['temp']}°C, Humidity: {match['humidity']}%, Wind: {match['wind']} m/s"
    )
    if match["condition"].lower() in _RAINY_CONDITIONS:
        msg += ". Rain expected — prefer indoor activities."
    else:
        msg += ". No rain expected — outdoor activities are fine."
    return msg
