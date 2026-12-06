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

"""Numeric coercion shared by the mandate bridge and the guardrails.

Every amount, cap and timestamp passes through :func:`_to_decimal`, so
binary floats, NaN and the infinities are refused in one place.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any


def _to_decimal(value: Any) -> Decimal | None:
    """Coerce a value to Decimal via str (no binary-float noise); None if bad.

    NaN and the infinities are not amounts, caps or timestamps, and NaN
    raises on comparison, so they come back as None too.
    """
    if value in (None, ""):
        return None
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return None
    return number if number.is_finite() else None


def _decimal_or_raise(value: Any, name: str) -> Decimal:
    """Coerce ``value`` to Decimal or raise ``ValueError`` naming the field."""
    number = _to_decimal(value)
    if number is None:
        raise ValueError(f"{name} must be a number")
    return number
