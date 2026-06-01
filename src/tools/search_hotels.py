"""
Tool: search_hotels
Looks up hotels under a max price using SerpAPI Google Hotels.
Falls back to a curated Vietnamese hotel list when no API key is set.
"""

import os
from datetime import datetime, timedelta
from typing import List, Dict

import requests
from dotenv import load_dotenv

load_dotenv()

SERPAPI_API_KEY = os.getenv("SERPAPI_API_KEY", "").strip()
SERPAPI_URL = "https://serpapi.com/search.json"

_FALLBACK_HOTELS: Dict[str, List[Dict]] = {
    "da lat": [
        {"name": "Dreams Hotel Dalat",         "price": 350000,  "rating": 4.5},
        {"name": "Dalat Cozy Nook Homestay",   "price": 280000,  "rating": 4.3},
        {"name": "Villa Vista Dalat",          "price": 480000,  "rating": 4.7},
        {"name": "Tulip Hotel Dalat",          "price": 300000,  "rating": 4.2},
        {"name": "Dalat De Charme Hotel",      "price": 420000,  "rating": 4.4},
        {"name": "Zen Valley Dalat Resort",    "price": 650000,  "rating": 4.8},
        {"name": "Dalat Palace Heritage",      "price": 900000,  "rating": 4.6},
        {"name": "Ana Mandara Villas Dalat",   "price": 1200000, "rating": 4.9},
    ],
    "hanoi": [
        {"name": "Hanoi La Siesta Hotel",      "price": 550000,  "rating": 4.6},
        {"name": "Old Quarter View Hotel",     "price": 380000,  "rating": 4.2},
        {"name": "Hanoi Backpacker Hostel",    "price": 150000,  "rating": 4.0},
        {"name": "Silk Path Hotel Hanoi",      "price": 750000,  "rating": 4.5},
    ],
    "ho chi minh": [
        {"name": "Liberty Central Saigon",     "price": 600000,  "rating": 4.4},
        {"name": "Saigon Budget Inn",          "price": 250000,  "rating": 3.9},
        {"name": "A25 Hotel Saigon",           "price": 350000,  "rating": 4.1},
    ],
    "nha trang": [
        {"name": "Nha Trang Beach Hotel",      "price": 450000,  "rating": 4.3},
        {"name": "Seaside Homestay",           "price": 300000,  "rating": 4.1},
        {"name": "Galina Hotel Nha Trang",     "price": 500000,  "rating": 4.5},
        {"name": "Vinpearl Resort Nha Trang",  "price": 1800000, "rating": 4.8},
    ],
    "da nang": [
        {"name": "Sun Riverside Da Nang",      "price": 420000,  "rating": 4.4},
        {"name": "My Khe Beach Hostel",        "price": 180000,  "rating": 4.1},
        {"name": "Furama Resort Da Nang",      "price": 2100000, "rating": 4.7},
    ],
}


def search_hotels(location: str, max_price: float) -> str:
    """
    Find hotels in `location` priced under `max_price` VND per night.
    Returns a top-5 formatted list (sorted cheapest first) or an empty-result note.
    """
    try:
        max_price = float(max_price)
    except (TypeError, ValueError):
        return f"Error: max_price must be a number (VND). Received: {max_price!r}"

    if not SERPAPI_API_KEY or SERPAPI_API_KEY.startswith("your_"):
        return _fallback(location, max_price)

    try:
        params = {
            "engine": "google_hotels",
            "q": f"hotels in {location}",
            "check_in_date": _next_weekday(5),
            "check_out_date": _next_weekday(6),
            "currency": "VND",
            "api_key": SERPAPI_API_KEY,
            "hl": "vi",
            "gl": "vn",
        }
        resp = requests.get(SERPAPI_URL, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        return f"[API_ERROR] {exc}. Falling back to simulated data.\n" + _fallback(location, max_price)

    parsed: List[Dict] = []
    for hotel in data.get("properties", []):
        price_raw = (hotel.get("total_rate") or {}).get("lowest") \
                    or (hotel.get("rate_per_night") or {}).get("lowest")
        if not price_raw:
            continue
        price_clean = str(price_raw).replace(",", "").replace("₫", "").replace("VND", "").strip()
        try:
            price_num = float(price_clean)
        except ValueError:
            continue
        if price_num <= max_price:
            parsed.append({
                "name": hotel.get("name", "Unknown Hotel"),
                "price": price_num,
                "rating": hotel.get("overall_rating", "N/A"),
            })

    if not parsed:
        return f"No hotels found in {location} under {max_price:,.0f} VND. Try a higher budget."

    parsed.sort(key=lambda h: h["price"])
    lines = [f"Found {len(parsed)} hotel(s) in {location} under {max_price:,.0f} VND/night:"]
    for i, h in enumerate(parsed[:5], 1):
        lines.append(f"  {i}. {h['name']} — {h['price']:,.0f} VND/night — Rating: {h['rating']}/5")
    return "\n".join(lines)


def _fallback(location: str, max_price: float) -> str:
    key = location.lower().strip()
    matched: List[Dict] = []
    for city, hotels in _FALLBACK_HOTELS.items():
        if city in key or key in city or key.replace(" ", "") in city.replace(" ", ""):
            matched = hotels
            break
    if not matched:
        matched = [
            {"name": f"{location} Central Hotel", "price": 400000, "rating": 4.2},
            {"name": f"{location} Budget Stay",   "price": 250000, "rating": 3.8},
        ]

    filtered = sorted([h for h in matched if h["price"] <= max_price], key=lambda h: h["price"])
    if not filtered:
        return f"[SIMULATED] No hotels in {location} under {max_price:,.0f} VND/night. Try a higher budget."

    lines = [f"[SIMULATED] Found {len(filtered)} hotel(s) in {location} under {max_price:,.0f} VND/night:"]
    for i, h in enumerate(filtered[:5], 1):
        lines.append(f"  {i}. {h['name']} — {h['price']:,.0f} VND/night — Rating: {h['rating']}/5")
    return "\n".join(lines)


def _next_weekday(weekday: int) -> str:
    """0=Mon..6=Sun — returns next occurrence as YYYY-MM-DD."""
    today = datetime.now()
    delta = (weekday - today.weekday()) % 7 or 7
    return (today + timedelta(days=delta)).strftime("%Y-%m-%d")
