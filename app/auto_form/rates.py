"""Today's currency rates, for converting salaries the form asks for in another currency.

Rates come from the ECB's daily reference rates via frankfurter.app, cached for a day.
Only currency codes are sent there, nothing about the user. Any error gives no rates,
and the AI then leaves such fields for the person.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable

import httpx

RATES_URL = "https://api.frankfurter.app/latest"
CACHE_SECONDS = 24 * 60 * 60

_SYMBOLS = {"$": "USD", "€": "EUR", "£": "GBP", "₹": "INR", "¥": "JPY"}
_CODES = ("USD", "EUR", "GBP", "INR", "AED", "SGD", "CAD", "AUD", "JPY", "CHF")
_RUPEE_WORDS = re.compile(r"\b(inr|rupees?|rs\.?|lakhs?|lpa|crores?)\b", re.IGNORECASE)

RateFetcher = Callable[[set[str]], dict[str, float]]


def _fetch(codes: set[str]) -> dict[str, float]:
    response = httpx.get(RATES_URL, params={"from": "INR", "to": ",".join(sorted(codes))}, timeout=5)
    response.raise_for_status()
    data = response.json().get("rates") or {}
    return {code: float(value) for code, value in data.items() if code in codes}


_fetcher: RateFetcher = _fetch
_cache: dict[str, tuple[float, float]] = {}


def set_rate_fetcher(fetcher: RateFetcher | None) -> None:
    global _fetcher
    _fetcher = fetcher or _fetch


def clear_cache() -> None:
    _cache.clear()


def currencies_in(text: str) -> set[str]:
    found = {code for symbol, code in _SYMBOLS.items() if symbol in text}
    found |= {code for code in _CODES if re.search(rf"\b{code}\b", text, re.IGNORECASE)}
    if _RUPEE_WORDS.search(text):
        found.add("INR")
    return found


def rates_from_inr(codes: set[str]) -> dict[str, float]:
    """Units of each currency per 1 INR. Empty for codes that could not be fetched."""
    wanted = {code for code in codes if code != "INR"}
    now = time.monotonic()
    fresh = {code: value for code, (value, at) in _cache.items()
             if code in wanted and now - at < CACHE_SECONDS}
    missing = wanted - set(fresh)
    if missing:
        try:
            fetched = _fetcher(missing)
        except Exception:
            fetched = {}
        for code, value in fetched.items():
            _cache[code] = (value, now)
            fresh[code] = value
    return fresh
