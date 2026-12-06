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

"""Unit tests for the bridge's tier-2 guardrails."""

import pytest

from ap2_iso20022 import bridge

# --- tier-2: agent spend limits ---------------------------------------------


def test_spend_limits_allowed_within_all_caps():
    res = bridge.check_agent_spend_limits("agent-1", "50.00")
    assert res["is_allowed"] is True
    assert res["violations"] == []
    assert res["remaining_daily_cap"] == "5000"


def test_spend_limits_daily_cap_exceeded():
    # $6000 proposed with daily_cap $5000 -> not allowed (per_tx raised so the
    # only breach is the daily cap).
    res = bridge.check_agent_spend_limits(
        "agent-1", "6000", per_tx_cap="10000", daily_cap="5000"
    )
    assert res["is_allowed"] is False
    assert any("daily cap" in v for v in res["violations"])
    assert not any("per-transaction" in v for v in res["violations"])


def test_spend_limits_per_tx_cap_exceeded():
    res = bridge.check_agent_spend_limits(
        "agent-1", "200", per_tx_cap="100", daily_cap="5000"
    )
    assert res["is_allowed"] is False
    assert any("per-transaction cap" in v for v in res["violations"])


def test_spend_limits_monthly_cap_exceeded():
    res = bridge.check_agent_spend_limits(
        "agent-1",
        "1000",
        per_tx_cap="1000",
        daily_cap="100000",
        monthly_cap="20000",
        spent_month="19500",
    )
    assert res["is_allowed"] is False
    assert any("monthly cap" in v for v in res["violations"])


def test_spend_limits_rejects_non_positive_amount():
    with pytest.raises(ValueError, match="positive number"):
        bridge.check_agent_spend_limits("agent-1", "0")


def test_spend_limits_rejects_non_numeric_cap():
    with pytest.raises(ValueError, match="must be a number"):
        bridge.check_agent_spend_limits("agent-1", "10", per_tx_cap="nope")


# --- tier-2: mandate expiry -------------------------------------------------


def test_validate_mandate_expiry_future_valid():
    assert bridge.validate_mandate_expiry(2_000, 1_000)["is_valid"] is True


def test_validate_mandate_expiry_past_invalid():
    # past expiration vs a later now -> expired.
    assert bridge.validate_mandate_expiry(1_000, 2_000)["is_valid"] is False


def test_validate_mandate_expiry_rejects_non_numeric():
    with pytest.raises(ValueError, match="must be a number"):
        bridge.validate_mandate_expiry("soon", 1_000)


# --- tier-2: token amount ---------------------------------------------------


def test_normalize_token_amount_usdc():
    res = bridge.normalize_token_amount(1_000_000, "USDC")
    assert res["amount"] == "1"
    assert res["decimals"] == 6


def test_normalize_token_amount_eth():
    res = bridge.normalize_token_amount(10**18, "eth")
    assert res["amount"] == "1"
    assert res["decimals"] == 18


def test_normalize_token_amount_fractional():
    res = bridge.normalize_token_amount(1_500_000, "USDC")
    assert res["amount"] == "1.5"


def test_normalize_token_amount_xno_whole():
    # Nano has 30 decimal places: 1 XNO is 10**30 raw (issue #28).
    res = bridge.normalize_token_amount(10**30, "XNO")
    assert res == {"amount": "1", "decimals": 30}


def test_normalize_token_amount_xno_keeps_every_digit():
    # 133,248,297 XNO plus 1 raw is 39 significant digits, past the
    # default 28-digit Decimal context; no digit may be rounded away.
    raw = 133_248_297 * 10**30 + 1
    res = bridge.normalize_token_amount(raw, "xno")
    assert res["amount"] == "133248297." + "0" * 29 + "1"


def test_normalize_token_amount_unsupported_token():
    with pytest.raises(ValueError, match="unsupported token"):
        bridge.normalize_token_amount(1, "DOGE")


def test_normalize_token_amount_negative_rejected():
    with pytest.raises(ValueError, match="non-negative"):
        bridge.normalize_token_amount(-1, "USDC")


# --- tier-2: x402 signature (self-contained round-trip) ---------------------

pytest.importorskip("eth_account")

from eth_account import Account  # noqa: E402
from eth_account.messages import encode_defunct  # noqa: E402

# Publicly-known throwaway test key (Hardhat account #0). NEVER a real key.
_TEST_PRIVKEY = (
    "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
)


def test_verify_x402_signature_round_trip_and_tamper():
    acct = Account.from_key(_TEST_PRIVKEY)
    mandate_json = '{"payer":"Alice","payee":"Bob","amount":"100.00"}'
    signed = acct.sign_message(encode_defunct(text=mandate_json))
    sig_hex = signed.signature.hex()

    ok = bridge.verify_x402_signature(mandate_json, sig_hex, acct.address)
    assert ok["is_valid"] is True
    assert ok["recovered_address"].lower() == acct.address.lower()

    # Verifying against a different expected address -> recovers, but mismatch.
    wrong = "0x" + "0" * 40
    mismatch = bridge.verify_x402_signature(mandate_json, sig_hex, wrong)
    assert mismatch["is_valid"] is False


def test_verify_x402_signature_malformed_raises():
    with pytest.raises(ValueError, match="malformed signature"):
        bridge.verify_x402_signature("{}", "0xdeadbeef", "0x" + "0" * 40)


# --- tier-2: EIP-2612 permit ------------------------------------------------


def _permit(**over):
    base = {
        "owner": "0x" + "a" * 40,
        "spender": "0x" + "b" * 40,
        "value": "1000000",
        "nonce": "0",
        "deadline": "2000",
    }
    base.update(over)
    return base


def test_validate_permit_well_formed_future_deadline():
    res = bridge.validate_eip712_permit(_permit(), now_timestamp=1_000)
    assert res["is_valid"] is True
    assert res["violations"] == []


def test_validate_permit_missing_field():
    permit = {"owner": "0x" + "a" * 40}
    res = bridge.validate_eip712_permit(permit, now_timestamp=1_000)
    assert res["is_valid"] is False
    assert any("missing permit field" in v for v in res["violations"])


def test_validate_permit_malformed_and_past_deadline():
    permit = _permit(owner="not-an-address", value="xyz", deadline="500")
    res = bridge.validate_eip712_permit(permit, now_timestamp=1_000)
    assert res["is_valid"] is False
    assert any("not a valid address" in v for v in res["violations"])
    assert any("not a valid number" in v for v in res["violations"])
    assert any("in the past" in v for v in res["violations"])


def test_validate_permit_rejects_non_numeric_now():
    with pytest.raises(ValueError, match="must be a number"):
        bridge.validate_eip712_permit(_permit(), now_timestamp="soon")
