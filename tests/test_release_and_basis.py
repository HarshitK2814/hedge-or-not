import numpy as np
import pandas as pd
import pytest

from fxhedge.release_timing import available_at_decisions
from fxhedge.forward_accounting import forward_cashflows, synthetic_basis_cashflows


def test_release_time_holiday_revision_and_delay():
    # July 3 observation; Monday July 6 release delayed in this hypothetical
    # vendor feed until Tuesday. Eastern timestamps also exercise DST handling.
    rows = pd.DataFrame({
        "observation_time": pd.to_datetime(["2020-07-03 12:00", "2020-07-03 12:00", "2020-07-02 12:00"]).tz_localize("America/New_York"),
        "available_time": pd.to_datetime(["2020-07-07 16:15", "2020-07-09 16:15", "2020-07-10 16:15"]).tz_localize("America/New_York"),
        "value": [1., 2., 9.], "source": ["vendor"] * 3})
    decisions = pd.to_datetime(["2020-07-07 16:14", "2020-07-07 16:15", "2020-07-09 16:15", "2020-07-10 16:15"]).tz_localize("America/New_York")
    result = available_at_decisions(rows, decisions)
    assert np.isnan(result.value.iloc[0])
    assert list(result.value.iloc[1:]) == [1., 2., 2.]
    assert result.source.iloc[1] == "vendor"
    stressed = available_at_decisions(rows, decisions, "1D")
    assert np.isnan(stressed.value.iloc[1])
    assert stressed.value.iloc[2] == 1.


def test_releases_require_timestamps_and_validate():
    rows = pd.DataFrame({"observation_time": pd.to_datetime(["2020-01-01"]), "available_time": pd.to_datetime(["2020-01-02"]), "value": [1], "source": ["x"]})
    with pytest.raises(ValueError):
        available_at_decisions(rows, pd.DatetimeIndex(["2020-01-03"], tz="UTC"))
    for column in ["observation_time", "available_time"]:
        rows[column] = rows[column].dt.tz_localize("UTC")
    with pytest.raises(ValueError):
        available_at_decisions(rows, pd.DatetimeIndex(["2020-01-03"], tz="UTC"), "-1D")
    with pytest.raises(ValueError):
        available_at_decisions(pd.concat([rows, rows]), pd.DatetimeIndex(["2020-01-03"], tz="UTC"))


def test_basis_forward_cash_ledger_and_inverse_quotes():
    s0, s1, rd, rf, days, h, basis = 1.2, 1.1, .05, .02, 90, .5, 100
    a = synthetic_basis_cashflows(s0, s1, rd, rf, days, basis, h)
    strike = s0 * (1 + rd * days / 365) / (1 + rf * days / 365) * (1 + .01 * days / 365)
    assert a["strike"] == pytest.approx(strike)
    assert a["overlay"] == pytest.approx(h * (strike - s1) / s0)
    assert a["hedged"] == pytest.approx((s1-s0)/s0 + h*(strike-s1)/s0)
    inv = synthetic_basis_cashflows(1/s0, 1/s1, rd, rf, days, basis, h, "foreign_per_usd")
    assert inv["inverse_strike"] == pytest.approx(1/strike)
    assert inv["hedged"] == pytest.approx(a["hedged"])
    zero = synthetic_basis_cashflows(s0, s1, rd, rf, days, 0, h)
    assert zero["hedged"] == pytest.approx(forward_cashflows(s0, s1, rd, rf, days, h)["hedged"])
    assert synthetic_basis_cashflows(s0, s1, rd, rf, days, -100)["strike"] < zero["strike"] < a["strike"]


def test_basis_rejects_invalid():
    with pytest.raises(ValueError):
        synthetic_basis_cashflows(1, 1, .01, .01, 365, -10000)
    with pytest.raises(ValueError):
        synthetic_basis_cashflows(1, 1, .01, .01, 30, 0, quote="bad")


def test_lag_stress_preserves_provenance_and_changes_values():
    from fxhedge.release_timing import release_lag_stress
    rows = pd.DataFrame({"observation_time": pd.to_datetime(["2020-01-01", "2020-01-08"], utc=True),
                         "available_time": pd.to_datetime(["2020-01-06", "2020-01-13"], utc=True),
                         "value": [1., 2.], "source": ["archive-v1", "archive-v2"]})
    decisions = pd.DatetimeIndex(["2020-01-14"], tz="UTC")
    result = release_lag_stress(rows, decisions, ("0D", "2D"))
    assert result.loc[("0D", decisions[0]), "value"] == 2
    assert result.loc[("2D", decisions[0]), "source"] == "archive-v1"
