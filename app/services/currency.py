"""
Currency conversion service.

This module provides a concrete, *non-database* example of an
I/O-bound async task (as required by the brief): converting a
product's price from Sierra Leonean Leone (SLE) into another
currency by calling a live exchange-rate API with `httpx.AsyncClient`.

If the external API is unreachable (e.g. no internet access during a
demo), the function falls back to a small static rate table so the
endpoint remains usable.
"""

import httpx

# Approximate fallback rates, expressed as "1 USD = X <currency>".
# Used only if the live exchange-rate API cannot be reached.
FALLBACK_RATES_PER_USD: dict[str, float] = {
    "USD": 1.0,
    "EUR": 0.92,
    "GBP": 0.79,
    "SLE": 22.7,  # Sierra Leonean Leone (post-2022 redenomination)
}

EXCHANGE_API_URL = "https://open.er-api.com/v6/latest/USD"
REQUEST_TIMEOUT_SECONDS = 5.0


async def _get_usd_rates() -> tuple[dict[str, float], str]:
    """Fetch current USD-based exchange rates.

    Returns a tuple of (rates, source) where `source` is either
    "live" (fetched from the API) or "fallback" (static table used
    because the request failed or timed out).
    """
    try:
        async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
            response = await client.get(EXCHANGE_API_URL)
            response.raise_for_status()
            payload = response.json()
            rates: dict[str, float] = dict(payload["rates"])
            rates["USD"] = 1.0
            if "SLE" not in rates and "SLL" in rates:
                rates["SLE"] = rates["SLL"]
            return rates, "live"
    except (httpx.HTTPError, KeyError, ValueError):
        return FALLBACK_RATES_PER_USD, "fallback"


async def convert_price(amount: float, from_currency: str, to_currency: str) -> dict:
    """Convert `amount` from `from_currency` to `to_currency`.

    Both currencies are matched against a USD-based rate table fetched
    asynchronously. Returns a dict with the converted amount (rounded
    to 2 dp) and which rate source was used.
    """
    from_currency = from_currency.upper()
    to_currency = to_currency.upper()

    rates, source = await _get_usd_rates()

    from_rate = rates.get(from_currency, FALLBACK_RATES_PER_USD.get(from_currency, 1.0))
    to_rate = rates.get(to_currency, FALLBACK_RATES_PER_USD.get(to_currency, 1.0))

    amount_in_usd = amount / from_rate
    converted = amount_in_usd * to_rate

    return {"amount": round(converted, 2), "source": source}
