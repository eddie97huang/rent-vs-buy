"""Display helpers for money amounts."""

from __future__ import annotations


def format_hkd(value: float) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}HK${abs(value):,.0f}"


def format_millions(value: float) -> str:
    return f"{value / 1_000_000:.2f}M"


def format_thousands(value: float) -> str:
    return f"{value / 1_000:.1f}K"


def apply_shorthand(value: float, zeros: int, threshold: int) -> int:
    """Expand a short amount (e.g. 100 → 1,000,000 or 29 → 29,000).

    Only values strictly below *threshold* are scaled (1M for price, 1K
    for rent).
    """
    amount = int(value)
    if 0 < amount < threshold:
        return amount * (10 ** zeros)
    return amount


PRICE_SHORTHAND_ZEROS = 4
PRICE_SHORTHAND_THRESHOLD = 1_000_000
RENT_SHORTHAND_ZEROS = 3
RENT_SHORTHAND_THRESHOLD = 1_000
