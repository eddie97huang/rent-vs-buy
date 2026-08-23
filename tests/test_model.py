from __future__ import annotations

import math

import pytest

from rent_vs_buy_hk.model import (
    MAX_YEARS,
    Params,
    hk_residential_stamp_duty,
    monthly_mortgage_payment,
    simulate,
)


@pytest.mark.parametrize(
    ("price", "expected"),
    [
        (0, 0),
        (3_000_000, 100),
        (4_000_000, 100),
        (4_400_000, 0.015 * 4_400_000),
        (10_000_000, 370_000),
        (20_000_000, 750_000),
        (50_000_000, 0.0425 * 50_000_000),
    ],
)
def test_stamp_duty_schedule(price: float, expected: float) -> None:
    assert hk_residential_stamp_duty(price) == pytest.approx(expected)


def test_mortgage_payment_typical_30_year() -> None:
    payment = monthly_mortgage_payment(8_000_000, 0.035, 30)
    assert 35_000 < payment < 37_000


def test_mortgage_payment_zero_principal_or_term() -> None:
    assert monthly_mortgage_payment(0, 0.035, 30) == 0
    assert monthly_mortgage_payment(1_000_000, 0.035, 0) == 0


def test_mortgage_payment_zero_rate_is_straight_line() -> None:
    assert monthly_mortgage_payment(1_200_000, 0.0, 10) == pytest.approx(10_000)


def test_price_to_rent_ratio() -> None:
    p = Params(house_price=10_000_000, monthly_rent=30_000)
    assert p.price_to_rent_ratio == pytest.approx(10_000_000 / 360_000)


def test_custom_stamp_duty_overrides_schedule() -> None:
    p = Params(house_price=10_000_000, stamp_duty=1)
    assert p.resolved_stamp_duty() == 1
    assert p.buy_closing_costs() == pytest.approx(1 + 100_000 + 20_000)


def test_simulate_default_shape_and_payoff() -> None:
    result = simulate(Params())
    assert list(result.years) == list(range(MAX_YEARS + 1))
    assert result.remaining_balance[30] == pytest.approx(0.0, abs=1.0)
    assert result.remaining_balance[50] == pytest.approx(0.0, abs=1.0)
    assert result.owner_monthly_cost[31] < result.monthly_mortgage_payment
    assert result.owner_monthly_cost[0] > 0
    assert result.renter_monthly_cost[0] > Params().monthly_rent


def test_day_one_buy_is_behind_because_of_round_trip_costs() -> None:
    result = simulate(Params())
    assert result.buy_net_worth[0] < result.rent_net_worth[0]
    assert result.buy_net_cost[10] == pytest.approx(-result.buy_net_worth[10])


def test_default_verdict_prefers_rent_at_year_30() -> None:
    result = simulate(Params())
    assert result.buy_advantage() < 0
    ahead = result.years_buy_ahead()
    assert ahead is not None
    start, end = ahead
    assert 5 <= start <= 12
    assert start < end < 30


def test_cash_spent_starts_with_upfront_only_for_buyer() -> None:
    p = Params()
    result = simulate(p)
    assert result.buy_cash_out[0] == pytest.approx(p.buy_upfront_cash())
    assert result.rent_cash_out[0] == pytest.approx(0.0)
    assert result.buy_cash_out[-1] > result.buy_cash_out[0]
    assert result.rent_cash_out[-1] > result.rent_cash_out[0]


def test_full_cash_purchase_has_no_mortgage() -> None:
    result = simulate(Params(down_payment_pct=1.0))
    assert result.monthly_mortgage_payment == 0
    assert result.remaining_balance[0] == pytest.approx(0.0)
    assert result.remaining_balance[30] == pytest.approx(0.0)


def test_inclusive_rent_lowers_first_month_renter_cost() -> None:
    exclusive = simulate(Params(rent_includes_rates_and_mgmt=False))
    inclusive = simulate(Params(rent_includes_rates_and_mgmt=True))
    assert inclusive.renter_monthly_cost[0] < exclusive.renter_monthly_cost[0]


def test_disabling_monthly_investing_changes_net_worth() -> None:
    on = simulate(Params(invest_monthly_diffs=True))
    off = simulate(Params(invest_monthly_diffs=False))
    assert on.rent_net_worth[30] != pytest.approx(off.rent_net_worth[30])


def test_house_price_and_rent_are_raw_inputs() -> None:
    result = simulate(Params(house_price=8_000_000, monthly_rent=25_000))
    assert result.params.house_price == 8_000_000
    assert result.params.monthly_rent == 25_000
    assert result.property_value[0] == pytest.approx(8_000_000)
    assert result.market_rent[0] == pytest.approx(25_000)


def test_appreciated_value_matches_annual_compounding() -> None:
    p = Params(house_price=10_000_000, house_appreciation_annual=0.02)
    result = simulate(p)
    expected = 10_000_000 * ((1.02) ** 30)
    assert result.property_value[30] == pytest.approx(expected, rel=1e-9)


def test_yearly_frame_has_expected_columns() -> None:
    frame = simulate(Params()).yearly_frame()
    assert len(frame) == MAX_YEARS + 1
    assert "Buy net worth" in frame.columns
    assert "Rent cash spent" in frame.columns
    assert math.isclose(frame.loc[0, "Year"], 0)
