"""CLI for the Hong Kong rent vs buy calculator."""

from __future__ import annotations

from rent_vs_buy_hk.formatting import format_hkd
from rent_vs_buy_hk.model import Params, simulate


def _money(label: str, value: float) -> None:
    print(f"{label}: {format_hkd(value)}")


def main() -> None:
    p = Params()
    result = simulate(p)
    snap = result.verdict_snapshot()
    adv = result.buy_advantage()

    print("--- Inputs ---")
    _money("house price", p.house_price)
    _money("starting monthly rent", p.monthly_rent)
    print(f"price-to-rent ratio: {p.price_to_rent_ratio:.1f}")
    print(f"down payment: {p.down_payment_pct:.0%}")
    print(f"mortgage: {p.mortgage_rate_annual:.2%} / {p.mortgage_years}y")
    print(f"horizon: {p.horizon_years}y")

    print("\n--- After horizon ---")
    _money("buy net worth", snap.buy_net_worth)
    _money("rent net worth", snap.rent_net_worth)
    if adv > 0:
        _money("buy better by", adv)
    else:
        _money("rent better by", -adv)

    print("\n--- Details ---")
    _money("monthly mortgage", result.monthly_mortgage_payment)
    _money("stamp duty", p.resolved_stamp_duty())
    _money("cash needed to buy", p.buy_upfront_cash())
    _money("property value", snap.property_value)
    _money("mortgage balance", snap.remaining_balance)
    _money("owner equity if sold", snap.owner_equity)


if __name__ == "__main__":
    main()
