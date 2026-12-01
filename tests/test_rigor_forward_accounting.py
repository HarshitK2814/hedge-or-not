import numpy as np
import pytest
from fxhedge.forward_accounting import forward_cashflows


@pytest.mark.parametrize('end', [.8, 1.1, 1.5])
def test_full_hedge_cancels_spot_at_maturity(end):
    a = forward_cashflows(1.1, end, .05, .02, 30)
    assert a['hedged'] == pytest.approx(a['forward_points'])
    assert a['strike'] == pytest.approx(1.1 * (1 + .05 * 30 / 365) / (1 + .02 * 30 / 365))


def test_partial_and_zero_hedge_and_equal_rates():
    a = forward_cashflows(1, 1.1, .02, .02, 90, hedge=np.array([0, .5, 1]))
    np.testing.assert_allclose(a['hedged'], [.1, .05, 0], atol=1e-15)


def test_carry_sign_and_calendar_time():
    a = forward_cashflows(1, 1, .05, .01, np.array([1, 3]))
    assert a['overlay'][1] > a['overlay'][0] > 0


@pytest.mark.parametrize('kwargs', [dict(spot_start=0), dict(days=-1), dict(hedge=1.1), dict(foreign_rate=-20), dict(usd_rate=np.nan)])
def test_invalid_contract_rejected(kwargs):
    params = dict(spot_start=1, spot_end=1, usd_rate=.01, foreign_rate=.02, days=30)
    params.update(kwargs)
    with pytest.raises(ValueError):
        forward_cashflows(**params)


def test_next_bar_ratio_drives_overlay_and_lagged_carry(monkeypatch):
    import pandas as pd
    from fxhedge import model

    idx = pd.to_datetime(["2020-01-30", "2020-01-31", "2020-02-03", "2020-02-04"])
    spot = pd.DataFrame({"EUR": [1., 1., 1.1, 1.1]}, index=idx)
    rates = pd.DataFrame({"USD": [.04, .04, .08, .08], "EUR": [.02, .02, .01, .01]}, index=idx)
    cfg = {"basket": {"EUR": 1.}, "cost_bp": {"EUR": 0.}, "roll_bp": {"EUR": 0.}}
    monkeypatch.setattr(model.data, "cfg", lambda: cfg)
    monkeypatch.setattr(model, "fx_spot", lambda: spot)
    monkeypatch.setattr(model, "fx_rates", lambda index: rates)
    monkeypatch.setattr(model.data, "etf_returns", lambda: pd.DataFrame(index=idx))
    monkeypatch.setattr(model.data, "ppp_daily", lambda index: spot)
    inp = model.inputs()
    votes = {"rate": pd.DataFrame({"EUR": [0., 1., 1., 1.]}, index=idx)}
    H = model.hedge_ratios(votes, ("rate",))
    assert np.isnan(H.loc[idx[1], "EUR"])
    assert H.loc[idx[2], "EUR"] == 1.
    assert inp["X"].loc[idx[2], "EUR"] == pytest.approx(.1 + (.02 - .04) / 252)
    assert inp["X"].loc[idx[3], "EUR"] == pytest.approx((.01 - .08) / 252)
    ov = model.overlay(H, inp)
    assert ov["gross"].loc[idx[1]] == 0.
    assert ov["gross"].loc[idx[2]] == pytest.approx(-inp["X"].loc[idx[2], "EUR"])


def test_reference_zero_tenor_and_negative_rates():
    a = forward_cashflows(1.2, 1.3, -.01, -.02, 30)
    assert a["forward_points"] > 0
    b = forward_cashflows(1.2, 1.3, -.01, -.02, 0)
    assert b["hedged"] == pytest.approx(0.)


def test_diagnostic_skips_missing_spot_and_last_observed_month():
    import importlib.util
    from pathlib import Path
    import pandas as pd

    path = Path(__file__).resolve().parents[1] / "scripts" / "rigor_diagnostics.py"
    spec = importlib.util.spec_from_file_location("rigor_diagnostics", path)
    diagnostic = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(diagnostic)
    idx = pd.to_datetime(["2020-01-31", "2020-02-03", "2020-02-28",
                          "2020-03-02", "2020-03-31", "2020-04-01"])
    spot = pd.DataFrame({"EUR": [1, 1, 1, 1, 1, 1],
                         "JPY": [1, np.nan, 1, 1, 1, 1]}, index=idx)
    rates = pd.DataFrame({"USD": .03, "EUR": .02, "JPY": .01}, index=idx)
    X = spot.ffill().pct_change(fill_method=None).fillna(0)
    rows, skipped = diagnostic.compare({"S": spot, "rates": rates, "X": X, "ccys": ["EUR", "JPY"]})
    assert skipped == 1
    assert len(rows) == 3
    assert rows.end.max() == pd.Timestamp("2020-03-31")
    assert not ((rows.end == pd.Timestamp("2020-02-28")) & (rows.currency == "JPY")).any()
