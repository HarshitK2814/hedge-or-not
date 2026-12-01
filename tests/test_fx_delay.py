"""Independent fixtures for the frozen exploratory delay experiment."""
import numpy as np
import pandas as pd
import pytest

from fxhedge.delay_study import (
    asof_events, decision_ratios, hold_next_bar, proxy_ledger,
    common_months, stationary_indices, paired_intervals, statistics,
)


def test_business_day_availability_not_row_shift_and_no_future_values():
    events = pd.DataFrame({"currency": ["EUR"] * 3,
                           "observation": pd.to_datetime(["2020-01-01", "2020-02-01", "2020-03-01"]),
                           "base_available": pd.to_datetime(["2020-02-01", "2020-03-01", "2020-04-01"]),
                           "value": [1., 2., 900.]})
    d = pd.DatetimeIndex(["2020-02-03", "2020-03-02", "2020-03-03"])
    r = asof_events(events, d, 1)
    # Saturday + one BDay = Monday, not Tuesday or one source row later.
    assert list(r.value) == [1, 2, 2]
    assert (r.effective_available <= r.decision).all()
    assert list(asof_events(events, pd.DatetimeIndex(["2020-02-01"]), 0).value) == [1]
    assert asof_events(events, pd.DatetimeIndex(["2020-02-01"]), 1).value.isna().all()
    for bad in (-1, 1.5):
        with pytest.raises(ValueError):
            asof_events(events, d, bad)


def test_rolling_history_before_cutoff_and_neutral_fallback():
    idx = pd.bdate_range("2020-01-01", periods=12)
    spot = pd.DataFrame({"EUR": np.arange(12, 0, -1.)}, index=idx)
    def ev(currency, value):
        return {"currency": currency, "observation": idx[0], "base_available": idx[0], "value": value}
    rates = pd.DataFrame([ev("EUR", .01), ev("USD", .05)])
    fair = pd.DataFrame([ev("EUR", 20.)])
    cfg = {"momentum": {"fast": 2, "slow": 4}, "value_window": 2}
    h, log = decision_ratios(spot, rates, fair, pd.DatetimeIndex([idx[8]]), 1, cfg)
    assert h["dynamic3"].iloc[0, 0] == pytest.approx(2/3)  # rate+momentum yes, value no
    assert h["maxcarry"].iloc[0, 0] == 1
    assert log.iloc[0].spot_window_end == idx[7]
    assert log.iloc[0].spot_fast == pytest.approx((6+5)/2)
    mutated = spot.copy()
    mutated.loc[idx[8]:] = 9999
    h2, _ = decision_ratios(mutated, rates, fair, pd.DatetimeIndex([idx[8]]), 1, cfg)
    pd.testing.assert_frame_equal(h["dynamic3"], h2["dynamic3"])
    early, audit = decision_ratios(spot, rates, fair, pd.DatetimeIndex([idx[1]]), 0, cfg)
    assert early["dynamic3"].iloc[0, 0] == .5
    assert audit.dynamic_fallback.all()


def test_hedge_executes_only_next_bar():
    idx = pd.bdate_range("2020-01-29", periods=5)
    targets = pd.DataFrame({"EUR": [1.]}, index=[pd.Timestamp("2020-01-31")])
    held = hold_next_bar(targets, idx)
    assert held.loc["2020-01-31"].isna().all()
    assert held.loc["2020-02-03", "EUR"] == 1


def test_independent_proxy_cash_cost_and_unchanged_realized_carry():
    idx = pd.bdate_range("2020-01-30", periods=4)
    s = pd.DataFrame({"EUR": [1., 1.1, 1.21, 1.089]}, index=idx)
    r = pd.DataFrame({"USD": [.05, .06, .07, .08], "EUR": [.02]*4}, index=idx)
    h = pd.DataFrame({"EUR": [.5, .5, 1., 1.]}, index=idx)
    cfg = {"basket": {"EUR": 1}, "cost_bp": {"EUR": 2}, "roll_bp": {"EUR": 1}}
    a = proxy_ledger(s, r, h, cfg)
    assert a.gross.iloc[1] == pytest.approx(-.5*(.1+(.02-.05)/252))
    assert a.gross.iloc[2] == pytest.approx(-(.1+(.02-.06)/252))
    assert a.trade_cost.iloc[0] == pytest.approx(.5*2/10000)
    assert a.trade_cost.iloc[2] == pytest.approx(.5*2/10000)
    assert a.roll_cost.iloc[2] == pytest.approx(1/10000)
    assert a.roll_cost.iloc[1] == 0
    assert a.gross.iloc[3] == pytest.approx(-(-.1+(.02-.07)/252))
    broken = s.copy()
    broken.iloc[1:] = np.nan
    # Bounded valuation fill expires; unknown FX is not a zero return.
    longidx = pd.bdate_range("2020-01-01", periods=10)
    broken = broken.reindex(longidx)
    broken.iloc[0] = 1
    x = proxy_ledger(broken, r.reindex(longidx).ffill().bfill(), h.reindex(longidx).ffill().bfill(), cfg)
    assert x.gross.iloc[-1:].isna().all()


def test_common_month_exclusion_not_return_drop_or_zero_fill():
    idx = pd.bdate_range("2020-01-01", "2020-03-31")
    daily = pd.DataFrame({"a": .001, "b": .002}, index=idx)
    daily.loc["2020-02-10", "b"] = np.nan
    monthly, audit = common_months(daily, "2020-01-01", "2020-03-31")
    assert list(monthly.index.month) == [1, 3]
    assert monthly.a.iloc[0] == pytest.approx(1.001**23 - 1)
    assert audit.loc[audit.month == "2020-02", "retained"].item() == False


def test_paired_bootstrap_identity_gap_boundary_and_family_band():
    months = pd.to_datetime(["2020-01-31", "2020-02-29", "2020-04-30", "2020-05-31"])
    i = stationary_indices(months, draws=500, mean_block=6, seed=7)
    # A deterministic continuation from Feb to April would bridge a missing month.
    # mean_block infinity approximated by huge value makes restarts gap-only.
    j = stationary_indices(months, draws=100, mean_block=1e15, seed=7)
    after_feb = j[:, :-1] == 1
    assert (j[:, 1:][after_feb] == 2).mean() < .4  # random restart, not forced continuation
    x = np.array([.01, -.02, .04, -.03])
    values = np.stack([x, x, x*.5], axis=1)
    rows = paired_intervals(values, [(0, 1), (2, 1)], i)
    identical = rows[(rows.left == 0) & (rows.metric == "variance_ann")].iloc[0]
    assert identical.estimate == identical.lo95 == identical.hi95 == 0
    # Family max band is symmetric and covers each point estimate.
    family = rows[(rows.metric == "variance_ann")]
    assert (family.sim_lo95 <= family.estimate).all()
    assert (family.sim_hi95 >= family.estimate).all()
    assert statistics(x)["es95_loss"] == pytest.approx(.03)


def test_stationary_bootstrap_circular_continuation_and_uniform_marginals():
    months = pd.date_range("2020-01-31", periods=8, freq="ME")
    pure = stationary_indices(months, draws=100, mean_block=1e15, seed=8)
    expected = (pure[:, :1] + np.arange(8)) % 8
    np.testing.assert_array_equal(pure, expected)
    sample = stationary_indices(months, draws=100000, mean_block=6, seed=20261201)
    # Each resample position must have a uniform marginal, including early months.
    for t in range(8):
        counts = np.bincount(sample[:, t], minlength=8)
        np.testing.assert_allclose(counts / len(sample), np.full(8, 1/8), atol=.004)
