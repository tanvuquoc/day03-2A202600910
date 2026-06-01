"""
Central registry of tools exposed to the ReAct agent.

The agent only sees each tool through its `name`, `description`, and `parameters`,
so the description here IS the interface — keep it tight, unambiguous, and example-rich.
"""

from src.tools.check_weather import check_weather
from src.tools.search_hotels import search_hotels
from src.tools.search_activities import search_activities


def get_tools():
    return [
        {
            "name": "check_weather",
            "description": (
                "Check weather forecast for a city on a specific date. "
                "Arguments: location (city name in English, e.g. 'Da Lat', 'Hanoi') "
                "and date (YYYY-MM-DD, must be within the next 5 days). "
                "Returns condition (Clear/Clouds/Rain/Drizzle/Thunderstorm), "
                "temperature (°C), humidity (%), wind (m/s). "
                "Use the returned condition to decide outdoor vs indoor activities."
            ),
            "function": check_weather,
            "parameters": {
                "location": {"type": "string", "description": "City name in English"},
                "date":     {"type": "string", "description": "Date in YYYY-MM-DD"},
            },
        },
        {
            "name": "search_hotels",
            "description": (
                "Search hotels in a city under a max price per night (VND). "
                "Arguments: location (city, e.g. 'Da Lat') and max_price (number in VND, e.g. 500000). "
                "Returns top 5 hotels sorted cheapest first, each with name, price, rating. "
                "Currency conversion: 500k → 500000; 1 triệu / 1 million → 1000000."
            ),
            "function": search_hotels,
            "parameters": {
                "location":  {"type": "string", "description": "City name"},
                "max_price": {"type": "number", "description": "Max price/night in VND, e.g. 500000"},
            },
        },
        {
            "name": "search_activities",
            "description": (
                "Suggest activities in a city based on weather. "
                "Arguments: location (city) and weather_condition (one of: "
                "'Clear', 'Clouds', 'Rain', 'Drizzle', 'Thunderstorm'). "
                "Clear/Clouds → outdoor (hiking, parks, viewpoints). "
                "Rain/Drizzle/Thunderstorm → indoor (cafes, museums). "
                "Pass weather_condition straight from check_weather output."
            ),
            "function": search_activities,
            "parameters": {
                "location":          {"type": "string", "description": "City name"},
                "weather_condition": {"type": "string", "description": "From check_weather"},
            },
        },
    ]
