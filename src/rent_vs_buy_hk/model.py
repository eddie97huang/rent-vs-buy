"""Hong Kong rent vs buy model.

Compares two people with the same starting cash (the amount needed to buy).
The buyer puts that cash into the flat; the renter invests it. Each month both
pay their housing costs from income, and whoever spends less invests the gap.
Hong Kong has no capital-gains tax and no mortgage-interest deduction for an
owner-occupier, so this is a pre-tax comparison.

The verdict uses net worth after a hypothetical sale. Net cost is the same
number with the sign flipped, so the chart and the verdict always agree.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

MAX_YEARS = 50

# IRD Scale 2 / Scale 1 Part 1 for residential AVD, from 26 Feb 2026.
# (threshold_exclusive_upper, calc)
_STAMP_BRACKETS: list[tuple[float, object]] = [
    (4_000_000, lambda p: 100.0),
    (4_323_780, lambda p: 100.0 + 0.20 * (p - 4_000_000)),
    (4_500_000, lambda p: 0.015 * p),
    (4_935_480, lambda p: 67_500.0 + 0.10 * (p - 4_500_000)),
    (6_000_000, lambda p: 0.0225 * p),
    (6_642_860, lambda p: 135_000.0 + 0.10 * (p - 6_000_000)),
    (9_000_000, lambda p: 0.03 * p),
    (10_080_000, lambda p: 270_000.0 + 0.10 * (p - 9_000_000)),
    (20_000_000, lambda p: 0.0375 * p),
    (21_739_120, lambda p: 750_000.0 + 0.10 * (p - 20_000_000)),
    (100_000_000, lambda p: 0.0425 * p),
    (109_574_470, lambda p: 4_250_000.0 + 0.30 * (p - 100_000_000)),
]


def hk_residential_stamp_duty(price: float) -> float:
    """Ad valorem stamp duty on a residential purchase (HKD)."""
    if price <= 0:
        return 0.0
    for upper, calc in _STAMP_BRACKETS:
        if price <= upper:
            return float(calc(price))
    return 0.065 * price


def monthly_mortgage_payment(principal: float, annual_rate: float, years: int) -> float:
    """HK-style instalment: monthly rate = quoted APR / 12."""
    if principal <= 0 or years <= 0:
        return 0.0
    n = years * 12
    r = annual_rate / 12.0
    if abs(r) < 1e-12:
        return principal / n
    growth = (1.0 + r) ** n
    return principal * r * growth / (growth - 1.0)


@dataclass
class Params:
    house_price: float = 10_000_000
    monthly_rent: float = 30_000
    down_payment_pct: float = 0.20
    mortgage_rate_annual: float = 0.035
    mortgage_years: int = 30
    investment_return_annual: float = 0.07
    house_appreciation_annual: float = 0.02
    rent_increase_annual: float = 0.02
    # Rates: 5% of rateable value for most domestic flats (RV ≈ annual rent).
    rates_pct: float = 0.05
    # Government rent: 3% of RV on most post-1985 / NT extended leases.
    government_rent_pct: float = 0.03
    mgmt_fee_monthly: float = 2_000
    maintenance_pct_of_value_annual: float = 0.002
    buy_agent_pct: float = 0.01
    sell_agent_pct: float = 0.01
    buy_other_costs: float = 20_000
    sell_other_costs: float = 15_000
    renovation_cost: float = 0.0
    stamp_duty: float | None = None  # None = official residential schedule
    rent_includes_rates_and_mgmt: bool = False
    lease_years: int = 2
    lease_agency_months: float = 0.5
    deposit_months: float = 2.0
    horizon_years: int = 30
    invest_monthly_diffs: bool = True

    @property
    def price_to_rent_ratio(self) -> float:
        annual_rent = self.monthly_rent * 12.0
        if annual_rent <= 0:
            return float("inf")
        return self.house_price / annual_rent

    def resolved_stamp_duty(self) -> float:
        if self.stamp_duty is not None:
            return self.stamp_duty
        return hk_residential_stamp_duty(self.house_price)

    def buy_closing_costs(self) -> float:
        return (
            self.resolved_stamp_duty()
            + self.house_price * self.buy_agent_pct
            + self.buy_other_costs
            + self.renovation_cost
        )

    def down_payment(self) -> float:
        return self.house_price * self.down_payment_pct

    def buy_upfront_cash(self) -> float:
        return self.down_payment() + self.buy_closing_costs()

    def sell_costs(self, property_value: float) -> float:
        return property_value * self.sell_agent_pct + self.sell_other_costs


@dataclass
class Snapshot:
    year: int
    buy_net_worth: float
    rent_net_worth: float
    buy_net_cost: float
    rent_net_cost: float
    buy_cash_out: float
    rent_cash_out: float
    property_value: float
    remaining_balance: float
    owner_equity: float
    monthly_rent: float
    owner_monthly_cost: float
    renter_monthly_cost: float


@dataclass
class SimulationResult:
    params: Params
    monthly_mortgage_payment: float
    years: np.ndarray
    buy_net_worth: np.ndarray
    rent_net_worth: np.ndarray
    buy_net_cost: np.ndarray
    rent_net_cost: np.ndarray
    buy_cash_out: np.ndarray
    rent_cash_out: np.ndarray
    property_value: np.ndarray
    remaining_balance: np.ndarray
    owner_equity: np.ndarray
    market_rent: np.ndarray
    owner_monthly_cost: np.ndarray
    renter_monthly_cost: np.ndarray

    def at_year(self, year: int) -> Snapshot:
        year = min(max(int(year), 0), MAX_YEARS)
        i = year
        return Snapshot(
            year=year,
            buy_net_worth=float(self.buy_net_worth[i]),
            rent_net_worth=float(self.rent_net_worth[i]),
            buy_net_cost=float(self.buy_net_cost[i]),
            rent_net_cost=float(self.rent_net_cost[i]),
            buy_cash_out=float(self.buy_cash_out[i]),
            rent_cash_out=float(self.rent_cash_out[i]),
            property_value=float(self.property_value[i]),
            remaining_balance=float(self.remaining_balance[i]),
            owner_equity=float(self.owner_equity[i]),
            monthly_rent=float(self.market_rent[i]),
            owner_monthly_cost=float(self.owner_monthly_cost[i]),
            renter_monthly_cost=float(self.renter_monthly_cost[i]),
        )

    def verdict_snapshot(self) -> Snapshot:
        return self.at_year(self.params.horizon_years)

    def buy_advantage(self) -> float:
        snap = self.verdict_snapshot()
        return snap.buy_net_worth - snap.rent_net_worth

    def years_buy_ahead(self) -> tuple[int, int] | None:
        """First and last year buy net worth is ahead, or None if it never is."""
        ahead = self.buy_net_worth > self.rent_net_worth
        if not np.any(ahead):
            return None
        idx = np.flatnonzero(ahead)
        return int(idx[0]), int(idx[-1])

    def yearly_frame(self) -> pd.DataFrame:
        return pd.DataFrame(
            {
                "Year": self.years,
                "Buy net worth": self.buy_net_worth,
                "Rent net worth": self.rent_net_worth,
                "Buy net cost": self.buy_net_cost,
                "Rent net cost": self.rent_net_cost,
                "Buy cash spent": self.buy_cash_out,
                "Rent cash spent": self.rent_cash_out,
                "Property value": self.property_value,
                "Mortgage balance": self.remaining_balance,
                "Owner equity if sold": self.owner_equity,
            }
        )


def simulate(p: Params) -> SimulationResult:
    months = MAX_YEARS * 12
    n_points = MAX_YEARS + 1

    down = p.down_payment()
    loan = p.house_price - down
    r_m = p.mortgage_rate_annual / 12.0
    mort_payment = monthly_mortgage_payment(loan, p.mortgage_rate_annual, p.mortgage_years)

    f_house = (1.0 + p.house_appreciation_annual) ** (1.0 / 12.0)
    f_rent = (1.0 + p.rent_increase_annual) ** (1.0 / 12.0)
    f_inv = (1.0 + p.investment_return_annual) ** (1.0 / 12.0) - 1.0

    property_value = p.house_price
    market_rent = p.monthly_rent
    remaining = loan
    mgmt_monthly = p.mgmt_fee_monthly

    buy_upfront = p.buy_upfront_cash()
    deposit = p.deposit_months * p.monthly_rent

    owner_side = 0.0
    renter_invest = buy_upfront - deposit
    owner_cash = buy_upfront
    renter_cash = 0.0

    def housing_costs(mort_this_month: float, month_index: int) -> tuple[float, float]:
        rates = market_rent * p.rates_pct
        gov_rent = market_rent * p.government_rent_pct
        maintenance = property_value * p.maintenance_pct_of_value_annual / 12.0
        owner = mort_this_month + rates + gov_rent + mgmt_monthly + maintenance
        renter = market_rent
        if not p.rent_includes_rates_and_mgmt:
            renter += rates + mgmt_monthly
        if (
            p.lease_agency_months > 0
            and p.lease_years > 0
            and month_index % (p.lease_years * 12) == 0
        ):
            renter += p.lease_agency_months * market_rent
        return owner, renter

    first_mort = mort_payment if remaining > 1e-6 else 0.0
    owner_month_now, renter_month_now = housing_costs(first_mort, 0)

    buy_nw = np.zeros(n_points)
    rent_nw = np.zeros(n_points)
    buy_cash = np.zeros(n_points)
    rent_cash = np.zeros(n_points)
    prop = np.zeros(n_points)
    bal = np.zeros(n_points)
    equity = np.zeros(n_points)
    rent = np.zeros(n_points)
    owner_m = np.zeros(n_points)
    renter_m = np.zeros(n_points)

    def record(year_index: int) -> None:
        sell_cost = p.sell_costs(property_value)
        owner_eq = property_value - sell_cost - remaining
        buy_nw[year_index] = owner_eq + owner_side
        rent_nw[year_index] = renter_invest + deposit
        buy_cash[year_index] = owner_cash
        rent_cash[year_index] = renter_cash
        prop[year_index] = property_value
        bal[year_index] = remaining
        equity[year_index] = owner_eq
        rent[year_index] = market_rent
        owner_m[year_index] = owner_month_now
        renter_m[year_index] = renter_month_now

    record(0)

    for m in range(months):
        if remaining > 1e-6:
            interest = remaining * r_m
            principal = min(max(mort_payment - interest, 0.0), remaining)
            mort_this_month = interest + principal
            remaining = max(remaining - principal, 0.0)
        else:
            mort_this_month = 0.0
            remaining = 0.0

        owner_month_now, renter_month_now = housing_costs(mort_this_month, m)

        owner_side *= 1.0 + f_inv
        renter_invest *= 1.0 + f_inv

        if p.invest_monthly_diffs:
            diff = owner_month_now - renter_month_now
            if diff > 0:
                renter_invest += diff
            else:
                owner_side += -diff

        owner_cash += owner_month_now
        renter_cash += renter_month_now

        property_value *= f_house
        market_rent *= f_rent
        mgmt_monthly *= f_rent

        if (m + 1) % 12 == 0:
            record((m + 1) // 12)

    return SimulationResult(
        params=p,
        monthly_mortgage_payment=mort_payment,
        years=np.arange(n_points),
        buy_net_worth=buy_nw,
        rent_net_worth=rent_nw,
        buy_net_cost=-buy_nw,
        rent_net_cost=-rent_nw,
        buy_cash_out=buy_cash,
        rent_cash_out=rent_cash,
        property_value=prop,
        remaining_balance=bal,
        owner_equity=equity,
        market_rent=rent,
        owner_monthly_cost=owner_m,
        renter_monthly_cost=renter_m,
    )
