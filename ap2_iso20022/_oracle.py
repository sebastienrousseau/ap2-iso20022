# Copyright (C) 2023-2026 Sebastien Rousseau.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
# implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Spot token-to-fiat price oracle (CoinGecko).

The one open-world read in the package: it reaches an external service,
so it sits apart from the pure bridge and guardrail code.
"""

from __future__ import annotations

from typing import Any

# CoinGecko public simple-price endpoint (no API key). Token symbols map to
# CoinGecko coin ids; the vs_currency is the lower-cased fiat code.
_COINGECKO_URL = "https://api.coingecko.com/api/v3/simple/price"
_TOKEN_IDS = {
    "USDC": "usd-coin",
    "USDT": "tether",
    "EURC": "euro-coin",
    "ETH": "ethereum",
    "SOL": "solana",
    "XNO": "nano",
}


def get_token_fiat_rate(
    token_symbol: str, fiat_currency: str = "USD"
) -> dict[str, Any]:
    """Fetch a spot token->fiat rate from the CoinGecko public API.

    Unlike the rest of this module this reaches an external service, so it is
    an *open-world* read: the returned rate is a live spot price, not a
    guarantee, and repeated calls may differ.

    ``httpx`` is an optional dependency behind the ``oracle`` extra and is
    imported lazily, so importing this module never requires it.

    Args:
        token_symbol: One of the supported symbols (USDC, USDT, EURC, ETH,
            SOL, XNO); matched case-insensitively.
        fiat_currency: Fiat currency code to price in (default ``USD``).

    Returns:
        On success ``{"token", "fiat_currency", "rate", "source"}`` where
        ``rate`` is a Decimal-safe string. Mirrors the module's error
        convention with ``{"error": ...}`` for an unsupported symbol, a
        missing ``oracle`` extra, or a failed fetch.
    """
    symbol = str(token_symbol or "").upper()
    coin_id = _TOKEN_IDS.get(symbol)
    if coin_id is None:
        return {
            "error": (
                f"unsupported token symbol {token_symbol!r}; supported: "
                f"{', '.join(sorted(_TOKEN_IDS))}"
            )
        }

    try:
        import httpx
    except ImportError:
        return {
            "error": (
                "the price oracle requires the optional 'oracle' extra; "
                "install it with: pip install ap2-iso20022[oracle]"
            )
        }

    vs = str(fiat_currency or "USD").lower()
    return _fetch_rate(httpx, symbol, coin_id, vs)


def _fetch_rate(
    httpx: Any, symbol: str, coin_id: str, vs: str
) -> dict[str, Any]:
    """Fetch one CoinGecko simple-price quote through ``httpx``."""
    try:
        response = httpx.get(
            _COINGECKO_URL,
            params={"ids": coin_id, "vs_currencies": vs},
            timeout=10.0,
        )
        response.raise_for_status()
        rate = response.json()[coin_id][vs]
    except (httpx.HTTPError, KeyError, ValueError, TypeError):
        # Transport failure, non-2xx status, or an unexpected payload shape.
        return {"error": "oracle fetch failed"}

    return {
        "token": symbol,
        "fiat_currency": vs.upper(),
        "rate": str(rate),
        "source": "coingecko",
    }
