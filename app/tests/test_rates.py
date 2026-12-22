from __future__ import annotations

import pytest

from auto_form import rates


@pytest.fixture(autouse=True)
def clean_cache():
    rates.clear_cache()
    yield
    rates.clear_cache()
    rates.set_rate_fetcher(lambda codes: {})


def test_currencies_in_symbols_and_codes() -> None:
    assert rates.currencies_in("Expected salary ($/year) or AED") == {"USD", "AED"}


def test_currencies_in_rupee_words() -> None:
    assert rates.currencies_in("Expected CTC in LPA (₹)") == {"INR"}
    assert rates.currencies_in("Salary in EUR, £ or € please") == {"EUR", "GBP"}


def test_plain_words_are_not_currencies() -> None:
    assert rates.currencies_in("Tell us about your cadence and audit work") == set()


def test_inr_alone_needs_no_rates() -> None:
    calls = []
    rates.set_rate_fetcher(lambda codes: calls.append(codes) or {})

    assert rates.rates_from_inr({"INR"}) == {}
    assert calls == []


def test_rates_cached_for_a_day() -> None:
    calls = []
    rates.set_rate_fetcher(lambda codes: calls.append(set(codes)) or {"USD": 0.012})

    assert rates.rates_from_inr({"USD", "INR"}) == {"USD": 0.012}
    assert rates.rates_from_inr({"USD"}) == {"USD": 0.012}
    assert calls == [{"USD"}]


def test_fetch_error_returns_empty() -> None:
    def broken(codes):
        raise OSError("offline")

    rates.set_rate_fetcher(broken)

    assert rates.rates_from_inr({"USD"}) == {}
