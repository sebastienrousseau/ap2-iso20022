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

"""Unit tests for the bridge's price oracle, ``get_token_fiat_rate``."""

import builtins

import httpx
import respx

from ap2_iso20022 import bridge

_ORACLE_URL = "https://api.coingecko.com/api/v3/simple/price"


# --- get_token_fiat_rate (price oracle) -------------------------------------
#
# The HTTP boundary is mocked with a canned, CoinGecko-shaped payload. The
# `1.00` / `2500.50` figures below are TEST FIXTURES, not verified market
# rates; assertions are about how the tool PARSES the response into its return
# dict, never about a real-world price.


@respx.mock
def test_get_token_fiat_rate_parses_canned_response():
    route = respx.get(_ORACLE_URL).mock(
        return_value=httpx.Response(200, json={"usd-coin": {"usd": 1.00}})
    )
    result = bridge.get_token_fiat_rate("usdc", "usd")
    assert route.called
    assert result == {
        "token": "USDC",
        "fiat_currency": "USD",
        "rate": "1.0",
        "source": "coingecko",
    }


@respx.mock
def test_get_token_fiat_rate_maps_symbol_and_fiat():
    # ETH -> ethereum id, EUR -> lower-cased vs_currency in the request.
    route = respx.get(_ORACLE_URL).mock(
        return_value=httpx.Response(200, json={"ethereum": {"eur": 2500.50}})
    )
    result = bridge.get_token_fiat_rate("ETH", "EUR")
    sent = route.calls.last.request
    assert sent.url.params["ids"] == "ethereum"
    assert sent.url.params["vs_currencies"] == "eur"
    assert result["token"] == "ETH"
    assert result["fiat_currency"] == "EUR"
    assert result["rate"] == "2500.5"


@respx.mock
def test_get_token_fiat_rate_prices_xno_via_nano_id():
    # Nano (XNO) is priced through CoinGecko's "nano" coin id (issue #28).
    route = respx.get(_ORACLE_URL).mock(
        return_value=httpx.Response(200, json={"nano": {"usd": 0.85}})
    )
    result = bridge.get_token_fiat_rate("xno", "usd")
    assert route.calls.last.request.url.params["ids"] == "nano"
    assert result["token"] == "XNO"
    assert result["rate"] == "0.85"


def test_get_token_fiat_rate_unknown_symbol_errors():
    result = bridge.get_token_fiat_rate("DOGE")
    assert "error" in result
    assert "unsupported token symbol" in result["error"]


def test_get_token_fiat_rate_empty_symbol_errors():
    result = bridge.get_token_fiat_rate("")
    assert "error" in result


@respx.mock
def test_get_token_fiat_rate_non_200_errors():
    respx.get(_ORACLE_URL).mock(return_value=httpx.Response(500))
    result = bridge.get_token_fiat_rate("USDC")
    assert result == {"error": "oracle fetch failed"}


@respx.mock
def test_get_token_fiat_rate_transport_error_errors():
    respx.get(_ORACLE_URL).mock(side_effect=httpx.ConnectError("boom"))
    result = bridge.get_token_fiat_rate("USDT")
    assert result == {"error": "oracle fetch failed"}


@respx.mock
def test_get_token_fiat_rate_malformed_payload_errors():
    # 200 OK but the expected coin/currency keys are absent -> KeyError path.
    respx.get(_ORACLE_URL).mock(
        return_value=httpx.Response(200, json={"unexpected": {}})
    )
    result = bridge.get_token_fiat_rate("SOL", "usd")
    assert result == {"error": "oracle fetch failed"}


def test_get_token_fiat_rate_missing_extra_errors(monkeypatch):
    # Simulate httpx not installed (the optional `oracle` extra is absent).
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "httpx":
            raise ImportError("No module named 'httpx'")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    result = bridge.get_token_fiat_rate("USDC")
    assert "error" in result
    assert "pip install ap2-iso20022[oracle]" in result["error"]
