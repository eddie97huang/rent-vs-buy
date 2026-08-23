from __future__ import annotations

from importlib import reload

import plotly.graph_objects as go
import streamlit as st

import rent_vs_buy_hk.formatting as formatting
import rent_vs_buy_hk.model as model

reload(formatting)
reload(model)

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
from rent_vs_buy_hk.model import MAX_YEARS, Params, hk_residential_stamp_duty, simulate

st.set_page_config(
    page_title="HK Rent vs Buy",
    page_icon=":house:",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _money(value: float) -> str:
    return format_hkd(value)


def _pct(value: float) -> str:
    return f"{value:.1%}"


def _scale_number(key: str, zeros: int, threshold: int) -> None:
    st.session_state[key] = apply_shorthand(st.session_state[key], zeros, threshold)


def _collect_params() -> Params:
    st.sidebar.header("Your numbers")

    horizon = st.sidebar.slider("Compare after how many years?", 1, MAX_YEARS, 30)

    st.sidebar.subheader("The flat")
    if "house_price" not in st.session_state:
        st.session_state.house_price = 10_000_000
    if "monthly_rent" not in st.session_state:
        st.session_state.monthly_rent = 30_000
    price_now = float(st.session_state.house_price)
    house_price = st.sidebar.number_input(
        f"Purchase price (HK$) · {format_millions(price_now)}",
        min_value=0,
        max_value=500_000_000,
        step=100_000,
        format="%d",
        key="house_price",
        on_change=_scale_number,
        args=("house_price", PRICE_SHORTHAND_ZEROS, PRICE_SHORTHAND_THRESHOLD),
        help="Type a number under 1,000,000 (e.g. 100 → 1,000,000). Amounts of 1M or more stay as-is.",
    )
    rent_now = float(st.session_state.monthly_rent)
    monthly_rent = st.sidebar.number_input(
        f"Monthly rent (HK$) · {format_thousands(rent_now)}",
        min_value=0,
        max_value=1_000_000,
        step=1_000,
        format="%d",
        key="monthly_rent",
        on_change=_scale_number,
        args=("monthly_rent", RENT_SHORTHAND_ZEROS, RENT_SHORTHAND_THRESHOLD),
        help="Type a number under 1,000 (e.g. 29 → 29,000). Amounts of 1K or more stay as-is.",
    )

    st.sidebar.subheader("Mortgage")
    down_pct = st.sidebar.slider("Down payment", 0, 100, 20, format="%d%%") / 100.0
    mortgage_rate = st.sidebar.number_input(
        "Mortgage rate (% per year)", min_value=0.0, max_value=15.0, value=3.5, step=0.1
    ) / 100.0
    mortgage_years = st.sidebar.slider("Mortgage term (years)", 1, MAX_YEARS, 30)

    st.sidebar.subheader("Growth assumptions")
    appreciation = st.sidebar.number_input(
        "House price growth (% per year)", min_value=-10.0, max_value=15.0, value=2.0, step=0.1
    ) / 100.0
    rent_growth = st.sidebar.number_input(
        "Rent growth (% per year)", min_value=-10.0, max_value=15.0, value=2.0, step=0.1
    ) / 100.0
    invest_return = st.sidebar.number_input(
        "Investment return if you rent (% per year)",
        min_value=-10.0,
        max_value=20.0,
        value=7.0,
        step=0.1,
        help="What the down payment and closing costs earn if you do not buy.",
    ) / 100.0

    with st.sidebar.expander("Hong Kong ownership costs", expanded=False):
        rates_pct = st.number_input(
            "Rates (% of rent per year)",
            min_value=0.0,
            max_value=20.0,
            value=5.0,
            step=0.5,
            help="Charged on rateable value. 5% covers most domestic flats; higher-RV flats are progressive.",
        ) / 100.0
        gov_rent_pct = st.number_input(
            "Government rent (% of rent per year)",
            min_value=0.0,
            max_value=10.0,
            value=3.0,
            step=0.5,
            help="3% of rateable value on most NT / post-1985 leases. Set to 0 if your lease is exempt.",
        ) / 100.0
        mgmt_fee = st.number_input(
            "Management fee (HK$ / month)",
            min_value=0,
            max_value=100_000,
            value=2_000,
            step=100,
            format="%d",
            key="mgmt_fee",
        )
        maintenance_pct = st.number_input(
            "Repairs & upkeep (% of value per year)", min_value=0.0, max_value=3.0, value=0.2, step=0.05
        ) / 100.0
        auto_stamp = st.checkbox("Use official HK stamp duty (Scale 2)", value=True)
        default_stamp = hk_residential_stamp_duty(house_price)
        if auto_stamp:
            stamp_duty: float | None = None
            st.caption(f"Stamp duty on this price: {_money(default_stamp)}")
        else:
            stamp_duty = st.number_input(
                "Stamp duty (HK$)",
                min_value=0,
                max_value=20_000_000,
                value=int(default_stamp),
                step=10_000,
                format="%d",
                key="stamp_duty",
            )
        buy_agent = st.number_input("Buyer agent fee (%)", min_value=0.0, max_value=5.0, value=1.0, step=0.1) / 100.0
        sell_agent = st.number_input("Seller agent fee (%)", min_value=0.0, max_value=5.0, value=1.0, step=0.1) / 100.0
        buy_other = st.number_input(
            "Buyer legal / other (HK$)",
            min_value=0,
            max_value=500_000,
            value=20_000,
            step=1_000,
            format="%d",
            key="buy_other",
        )
        sell_other = st.number_input(
            "Seller legal / other (HK$)",
            min_value=0,
            max_value=500_000,
            value=15_000,
            step=1_000,
            format="%d",
            key="sell_other",
        )
        renovation = st.number_input(
            "Renovation on purchase (HK$)",
            min_value=0,
            max_value=5_000_000,
            value=0,
            step=10_000,
            format="%d",
            key="renovation",
        )

    with st.sidebar.expander("Renting extras", expanded=False):
        rent_inclusive = st.checkbox(
            "Advertised rent already includes rates and management",
            value=False,
            help="Leave off if the tenant pays rates and management on top of rent.",
        )
        lease_years = st.number_input("Lease length (years)", min_value=1, max_value=5, value=2)
        agency_months = st.number_input(
            "Agency fee each signing (months of rent)",
            min_value=0.0,
            max_value=2.0,
            value=0.5,
            step=0.1,
        )
        deposit_months = st.number_input("Rental deposit (months of rent)", min_value=0.0, max_value=6.0, value=2.0, step=0.5)
        invest_diffs = st.checkbox(
            "Invest the monthly cost difference",
            value=True,
            help="Whichever path is cheaper that month invests the savings. Turn off to ignore monthly leftover cash.",
        )

    return Params(
        house_price=float(house_price),
        monthly_rent=float(monthly_rent),
        down_payment_pct=down_pct,
        mortgage_rate_annual=mortgage_rate,
        mortgage_years=int(mortgage_years),
        investment_return_annual=invest_return,
        house_appreciation_annual=appreciation,
        rent_increase_annual=rent_growth,
        rates_pct=rates_pct,
        government_rent_pct=gov_rent_pct,
        mgmt_fee_monthly=float(mgmt_fee),
        maintenance_pct_of_value_annual=maintenance_pct,
        buy_agent_pct=buy_agent,
        sell_agent_pct=sell_agent,
        buy_other_costs=float(buy_other),
        sell_other_costs=float(sell_other),
        renovation_cost=float(renovation),
        stamp_duty=stamp_duty,
        rent_includes_rates_and_mgmt=rent_inclusive,
        lease_years=int(lease_years),
        lease_agency_months=float(agency_months),
        deposit_months=float(deposit_months),
        horizon_years=int(horizon),
        invest_monthly_diffs=invest_diffs,
    )


def _verdict_banner(advantage: float, horizon: int) -> None:
    gap = abs(advantage)
    if gap < 50_000:
        st.warning(f"Toss-up after {horizon} years — the two paths are within {_money(gap)}.")
        return
    if advantage > 0:
        st.success(f"Buy is better after {horizon} years, by {_money(gap)}.")
    else:
        st.info(f"Rent is better after {horizon} years, by {_money(gap)}.")


def _cost_chart(result, horizon: int, show_wealth: bool) -> go.Figure:
    if show_wealth:
        buy_y = result.buy_net_worth
        rent_y = result.rent_net_worth
        ylabel = "Net worth (HK$)"
        title = "Net worth if you rent vs buy"
        buy_hover = "Year %{x}<br>Buy: HK$%{y:,.0f}<extra></extra>"
        rent_hover = "Year %{x}<br>Rent: HK$%{y:,.0f}<extra></extra>"
    else:
        buy_y = result.buy_cash_out
        rent_y = result.rent_cash_out
        ylabel = "Total cash spent (HK$)"
        title = "Total cost: cash spent on rent vs buy"
        buy_hover = "Year %{x}<br>Buy spent: HK$%{y:,.0f}<extra></extra>"
        rent_hover = "Year %{x}<br>Rent spent: HK$%{y:,.0f}<extra></extra>"

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=result.years,
            y=buy_y,
            name="Buy",
            mode="lines",
            line=dict(color="#1f4e5f", width=2.5),
            hovertemplate=buy_hover,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=result.years,
            y=rent_y,
            name="Rent",
            mode="lines",
            line=dict(color="#c46d5e", width=2.5),
            hovertemplate=rent_hover,
        )
    )
    fig.add_vline(
        x=horizon,
        line_dash="dot",
        line_color="#666666",
        annotation_text=f"Year {horizon}",
        annotation_position="top",
    )
    fig.update_layout(
        title=title,
        xaxis_title="Years from today",
        yaxis_title=ylabel,
        yaxis_tickformat=",.0f",
        xaxis=dict(range=[0, MAX_YEARS], dtick=5),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        margin=dict(l=10, r=10, t=60, b=10),
        hovermode="x unified",
        height=460,
        plot_bgcolor="#f7f5f2",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    fig.update_xaxes(gridcolor="#e4e0d8")
    fig.update_yaxes(gridcolor="#e4e0d8", zeroline=True, zerolinecolor="#bbb")
    return fig


def main() -> None:
    p = _collect_params()
    result = simulate(p)
    snap = result.verdict_snapshot()
    advantage = result.buy_advantage()

    st.title("Hong Kong rent vs buy")
    st.caption(
        "Same starting cash, two paths. The renter invests the down payment and purchase costs; "
        "the buyer puts that money into the flat. The verdict is which path leaves you richer."
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Purchase price", _money(p.house_price))
    c2.metric("Starting rent", f"{_money(p.monthly_rent)}/mo")
    c3.metric("Price-to-rent", f"{p.price_to_rent_ratio:.1f}×")
    c4.metric("Cash needed to buy", _money(p.buy_upfront_cash()))

    _verdict_banner(advantage, p.horizon_years)

    m1, m2, m3 = st.columns(3)
    m1.metric("Buy net worth", _money(snap.buy_net_worth))
    m2.metric("Rent net worth", _money(snap.rent_net_worth))
    m3.metric(
        "Buy minus rent",
        _money(advantage),
        delta="buy ahead" if advantage > 0 else "rent ahead",
        delta_color="off",
    )

    s1, s2, s3 = st.columns(3)
    s1.metric("Monthly mortgage", _money(result.monthly_mortgage_payment))
    s2.metric("Owner cost, first month", f"{_money(result.owner_monthly_cost[0])}/mo")
    s3.metric(
        "Renter cost, first month",
        f"{_money(result.renter_monthly_cost[0])}/mo",
        help="Includes the agency fee charged when the lease is signed.",
    )

    ahead = result.years_buy_ahead()
    if ahead is None:
        st.caption("Buying does not overtake renting on net worth at any year in this 50-year window.")
    else:
        start, end = ahead
        if advantage > 0:
            st.caption(f"Buying pulls ahead on net worth from year {start}.")
        elif start == end:
            st.caption(f"Buying is briefly ahead in year {start}, but renting wins by year {p.horizon_years}.")
        else:
            st.caption(
                f"Buying is ahead on net worth from year {start} to {end}, "
                f"but renting wins by year {p.horizon_years}."
            )

    show_wealth = st.toggle(
        "Show net worth instead of cash spent",
        value=False,
        help="Cash spent is money out the door. Net worth is what you have left after selling the flat and counting investments.",
    )
    if show_wealth:
        st.caption("Higher is better. Each year assumes the owner sells and pays selling costs.")
    else:
        st.caption(
            "Higher means more cash spent. The buy line includes the down payment, stamp duty, "
            "and every mortgage instalment — including principal, which comes back as equity."
        )
        cash_buy_cheaper = snap.buy_cash_out < snap.rent_cash_out
        wealth_buy_better = advantage > 0
        if cash_buy_cheaper != wealth_buy_better:
            st.caption(
                "Cash spent and the verdict disagree because buying builds equity. "
                "Spending more can still leave you richer."
            )

    st.plotly_chart(_cost_chart(result, p.horizon_years, show_wealth), width="stretch")

    with st.expander("Year-by-year numbers"):
        frame = result.yearly_frame()
        money_cols = [c for c in frame.columns if c != "Year"]
        st.dataframe(
            frame.style.format({col: "HK${:,.0f}" for col in money_cols}),
            width="stretch",
            hide_index=True,
        )

    with st.expander("What this includes"):
        st.markdown(
            f"""
- **Buyer** pays stamp duty ({_money(p.resolved_stamp_duty())}), agent, legal, renovation,
  down payment ({_pct(p.down_payment_pct)}), then monthly mortgage, rates, government rent,
  management, and repairs. Mortgage payments stop when the loan is paid off.
- **Renter** invests the cash that buying would have required, pays rent
  {"(already including rates and management)" if p.rent_includes_rates_and_mgmt else "plus rates and management"},
  a {p.lease_agency_months:g}-month agency fee every {p.lease_years} year(s),
  and a {p.deposit_months:g}-month deposit that earns nothing until it is returned.
- Each month, whoever has the lower housing bill invests the difference at {_pct(p.investment_return_annual)}.
- Sale costs are deducted whenever we “mark” the flat to net worth.
- No salaries tax relief on mortgage interest, and no capital-gains tax — that matches current HK rules
  for an owner-occupier.
"""
        )


if __name__ == "__main__":
    main()
