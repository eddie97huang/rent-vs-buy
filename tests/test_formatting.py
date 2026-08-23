from __future__ import annotations

from rent_vs_buy_hk.formatting import (
    PRICE_SHORTHAND_THRESHOLD,
    PRICE_SHORTHAND_ZEROS,
    RENT_SHORTHAND_THRESHOLD,
    RENT_SHORTHAND_ZEROS,
    apply_shorthand,
    format_hkd,
    format_millions,
    format_thousands,
)


def test_format_hkd() -> None:
    assert format_hkd(10_000_000) == "HK$10,000,000"
    assert format_hkd(-1_500) == "-HK$1,500"


def test_format_millions() -> None:
    assert format_millions(10_000_000) == "10.00M"
    assert format_millions(8_000_000) == "8.00M"
    assert format_millions(10_500_000) == "10.50M"


def test_format_thousands() -> None:
    assert format_thousands(30_000) == "30.0K"
    assert format_thousands(45_000) == "45.0K"
    assert format_thousands(30_500) == "30.5K"


def test_price_shorthand_only_scales_below_one_million() -> None:
    zeros, limit = PRICE_SHORTHAND_ZEROS, PRICE_SHORTHAND_THRESHOLD
    assert apply_shorthand(100, zeros, limit) == 1_000_000
    assert apply_shorthand(1188, zeros, limit) == 11_880_000
    assert apply_shorthand(200_000, zeros, limit) == 2_000_000_000
    assert apply_shorthand(999_999, zeros, limit) == 9_999_990_000
    assert apply_shorthand(1_000_000, zeros, limit) == 1_000_000
    assert apply_shorthand(10_400_000, zeros, limit) == 10_400_000
    assert apply_shorthand(8_000_000, zeros, limit) == 8_000_000
    assert apply_shorthand(0, zeros, limit) == 0


def test_rent_shorthand_only_scales_below_one_thousand() -> None:
    zeros, limit = RENT_SHORTHAND_ZEROS, RENT_SHORTHAND_THRESHOLD
    assert apply_shorthand(29, zeros, limit) == 29_000
    assert apply_shorthand(999, zeros, limit) == 999_000
    assert apply_shorthand(1_000, zeros, limit) == 1_000
    assert apply_shorthand(45_000, zeros, limit) == 45_000
    assert apply_shorthand(500, zeros, limit) == 500_000


