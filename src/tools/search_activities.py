"""
Tool: search_activities
Suggests outdoor (Clear/Clouds) or indoor (Rain/Drizzle/Thunderstorm) activities.
Uses SerpAPI Google Local Results when configured, otherwise returns a curated list.
"""

import os
from typing import Dict, List

import requests
from dotenv import load_dotenv

load_dotenv()

SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY", "").strip()
SERPAPI_URL = "https://serpapi.com/search.json"

_RAINY_KEYS = {"rain", "drizzle", "thunderstorm", "mưa"}

_ACTIVITIES_DB: Dict[str, Dict[str, List[Dict]]] = {
    "da lat": {
        "outdoor": [
            {"name": "Đồi Chè Cầu Đất (Cau Dat Tea Hill)",     "rating": 4.6, "type": "Scenic viewpoint"},
            {"name": "Thung Lũng Tình Yêu (Valley of Love)",   "rating": 4.3, "type": "Park & Garden"},
            {"name": "Hồ Tuyền Lâm (Tuyen Lam Lake)",          "rating": 4.7, "type": "Lake & Nature"},
            {"name": "Núi Langbiang",                           "rating": 4.5, "type": "Hiking"},
            {"name": "Vườn Hoa Dalat",                          "rating": 4.2, "type": "Garden"},
        ],
        "indoor": [
            {"name": "Là Việt Coffee",                          "rating": 4.8, "type": "Specialty Cafe"},
            {"name": "The Married Beans Coffee",                "rating": 4.6, "type": "Cafe & Views"},
            {"name": "Cafe Túi Mơ To",                          "rating": 4.5, "type": "Vintage Cafe"},
            {"name": "Bảo tàng Lâm Đồng",                       "rating": 4.1, "type": "Museum"},
            {"name": "Crazy House (Biệt thự Hằng Nga)",         "rating": 4.4, "type": "Architecture"},
        ],
    },
    "hanoi": {
        "outdoor": [
            {"name": "Hồ Hoàn Kiếm",                             "rating": 4.7, "type": "Lake & Heritage"},
            {"name": "Hoàng Thành Thăng Long",                   "rating": 4.5, "type": "Heritage Site"},
            {"name": "Hồ Tây (West Lake)",                       "rating": 4.4, "type": "Lake & Walking"},
        ],
        "indoor": [
            {"name": "Cộng Cà Phê",                              "rating": 4.5, "type": "Themed Cafe"},
            {"name": "Bảo tàng Mỹ thuật",                        "rating": 4.3, "type": "Art Museum"},
            {"name": "Giảng Cafe (egg coffee origin)",           "rating": 4.7, "type": "Historic Cafe"},
        ],
    },
    "ho chi minh": {
        "outdoor": [
            {"name": "Bến Nhà Rồng",                             "rating": 4.3, "type": "Historic Site"},
            {"name": "Công viên Tao Đàn",                        "rating": 4.2, "type": "Park"},
        ],
        "indoor": [
            {"name": "The Workshop Coffee",                      "rating": 4.6, "type": "Specialty Cafe"},
            {"name": "Bảo tàng Chứng tích Chiến tranh",          "rating": 4.5, "type": "Museum"},
        ],
    },
    "nha trang": {
        "outdoor": [
            {"name": "Bãi biển Nha Trang",                       "rating": 4.6, "type": "Beach"},
            {"name": "VinWonders Nha Trang",                     "rating": 4.7, "type": "Theme Park"},
        ],
        "indoor": [
            {"name": "Iso Coffee",                               "rating": 4.5, "type": "Cafe"},
            {"name": "Bảo tàng Hải dương học",                   "rating": 4.4, "type": "Museum"},
        ],
    },
}


def search_activities(location: str, weather_condition: str) -> str:
    """
    Suggest activities depending on the weather. Pipe `condition` straight from check_weather.
    """
    is_rainy = (weather_condition or "").lower() in _RAINY_KEYS

    if not SERPAPI_API_KEY or SERPAPI_API_KEY.startswith("your_"):
        return _fallback(location, is_rainy)

    query = (
        "quán cafe đẹp, bảo tàng" if is_rainy
        else "địa điểm tham quan ngoài trời, hiking, công viên"
    )
    try:
        resp = requests.get(SERPAPI_URL, params={
            "engine": "google_local",
            "q": f"{query} {location}",
            "api_key": SERPAPI_API_KEY,
            "hl": "vi",
            "gl": "vn",
            "num": 5,
        }, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        return f"[API_ERROR] {exc}.\n" + _fallback(location, is_rainy)

    places = data.get("local_results", [])
    if not places:
        return _fallback(location, is_rainy)

    label = "indoor (rainy)" if is_rainy else "outdoor (good weather)"
    lines = [f"Recommended {label} activities in {location}:"]
    for i, place in enumerate(places[:5], 1):
        name = place.get("title", "Unknown")
        rating = place.get("rating", "N/A")
        ptype = place.get("type", "")
        line = f"  {i}. {name}"
        if rating != "N/A":
            line += f" — Rating: {rating}/5"
        if ptype:
            line += f" — {ptype}"
        lines.append(line)
    return "\n".join(lines)


def _fallback(location: str, is_rainy: bool) -> str:
    key = location.lower().strip()
    db = None
    for city, info in _ACTIVITIES_DB.items():
        if city in key or key in city or key.replace(" ", "") in city.replace(" ", ""):
            db = info
            break

    label = "indoor (rainy weather)" if is_rainy else "outdoor (good weather)"
    if db is None:
        if is_rainy:
            generic = [
                {"name": "Local specialty cafe",      "rating": 4.3, "type": "Cafe"},
                {"name": "City museum",                "rating": 4.0, "type": "Museum"},
                {"name": "Indoor shopping mall",       "rating": 4.1, "type": "Shopping"},
            ]
        else:
            generic = [
                {"name": "City walking tour",          "rating": 4.4, "type": "Tour"},
                {"name": "Local park",                 "rating": 4.2, "type": "Park"},
                {"name": "Scenic viewpoint",           "rating": 4.5, "type": "Viewpoint"},
            ]
        lines = [f"[SIMULATED] Recommended {label} activities in {location}:"]
        for i, a in enumerate(generic, 1):
            lines.append(f"  {i}. {a['name']} — Rating: {a['rating']}/5 — {a['type']}")
        return "\n".join(lines)

    activities = db["indoor" if is_rainy else "outdoor"]
    lines = [f"[SIMULATED] Recommended {label} activities in {location}:"]
    for i, a in enumerate(activities, 1):
        lines.append(f"  {i}. {a['name']} — Rating: {a['rating']}/5 — {a['type']}")
    return "\n".join(lines)
