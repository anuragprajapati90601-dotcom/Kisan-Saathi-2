"""Mandi (market) price lookup and a simple 'where to sell' suggestion.

Uses the Agmarknet dataset on data.gov.in when DATA_GOV_API_KEY is set,
otherwise falls back to small demo data so the app always works.
"""
import logging
from dataclasses import dataclass

import httpx

from app.config import DATA_GOV_API_KEY

logger = logging.getLogger(__name__)

_API_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"

_DEMO_DATA = {
    "wheat": [("Karnal", 2450), ("Indore", 2380), ("Kota", 2310)],
    "rice": [("Raipur", 2900), ("Guntur", 3050), ("Burdwan", 2800)],
    "tomato": [("Nashik", 1800), ("Kolar", 2200), ("Azadpur", 2000)],
    "potato": [("Agra", 1500), ("Farrukhabad", 1420), ("Hooghly", 1600)],
}


@dataclass(frozen=True)
class MandiPrice:
    market: str
    modal_price: int  # Rs per quintal


def _demo_prices(crop: str) -> list[MandiPrice]:
    return [MandiPrice(m, p) for m, p in _DEMO_DATA.get(crop.lower(), [])]


def _live_prices(crop: str, state: str) -> list[MandiPrice]:
    params = {"api-key": DATA_GOV_API_KEY, "format": "json", "limit": 50,
              "filters[commodity]": crop.title()}
    if state:
        params["filters[state]"] = state.title()
    try:
        response = httpx.get(_API_URL, params=params, timeout=10.0)
        response.raise_for_status()
        records = response.json().get("records", [])
    except (httpx.HTTPError, ValueError):
        logger.warning("Mandi API unavailable, using demo data")
        return []
    prices = []
    for record in records:
        try:
            prices.append(MandiPrice(record["market"], int(float(record["modal_price"]))))
        except (KeyError, ValueError, TypeError):
            continue
    return prices


def get_prices(crop: str, state: str = "") -> tuple[list[MandiPrice], str]:
    """Return (prices, source) where source is 'live' or 'demo'."""
    if DATA_GOV_API_KEY:
        live = _live_prices(crop, state)
        if live:
            return live, "live"
    return _demo_prices(crop), "demo"


def build_sell_advice(prices: list[MandiPrice]) -> dict | None:
    """Pick the best market and compare it with the average price."""
    if not prices:
        return None
    best = max(prices, key=lambda p: p.modal_price)
    average = sum(p.modal_price for p in prices) / len(prices)
    extra_pct = round((best.modal_price - average) / average * 100, 1)
    return {
        "best_market": best.market,
        "best_price": best.modal_price,
        "average_price": round(average),
        "extra_percent": extra_pct,
        "markets_checked": len(prices),
    }
