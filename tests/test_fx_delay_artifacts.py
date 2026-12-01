"""Offline empirical checks independent of the experiment's metric/ledger helpers."""
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd
import pytest
import yaml

from fxhedge import model
from fxhedge.delay_study import asof_events, decision_ratios

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/fx_delay/computed"
INPUT = ROOT / "results/fx_delay/inputs"


def test_committed_artifact_hashes_and_full_fixed_grid():
    manifest = json.loads((OUT/"manifest.json").read_text())
    def sha(path):
        b = path.read_bytes()
        if path.suffix in {".py", ".md", ".json", ".yaml", ".csv", ".txt"}:
            b = b.replace(b"\r\n", b"\n")
        return hashlib.sha256(b).hexdigest()
    for group, base in [("source_config_sha256", ROOT), ("input_sha256", INPUT), ("output_sha256", OUT)]:
        for name, expected in manifest[group].items():
            assert sha(base/name) == expected, name
    summary = pd.read_csv(OUT/"summary.csv")
    assert len(summary) == 4*5*2
    assert set(summary.delay_bdays) == {0, 1, 5, 20}
    assert set(summary.n_months) == {124}
    assert len(pd.read_csv(OUT/"primary_intervals.csv")) == 8
    assert pd.read_csv(OUT/"sample_audit.csv").retained.all()


def test_independent_daily_accounting_monthly_compounding_and_paired_cost_grid():
    d = pd.read_csv(OUT/"daily_ledger.csv.gz", index_col="date", parse_dates=True)
    m = pd.read_csv(OUT/"monthly_returns.csv", index_col="month", parse_dates=True)
    e = pd.read_csv(INPUT/"equity.csv", index_col="date", parse_dates=True).EFA
    for delay in (0, 1, 5, 20):
        for rule in ("static0", "static50", "static100", "dynamic3", "maxcarry"):
            prefix = f"d{delay}_{rule}"
            cost = d[f"{prefix}_trade_cost"] + d[f"{prefix}_roll_cost"]
            # Fill only absent FX marks, known from absence of the hedge ledger.
            fxbar = d[f"{prefix}_hedge"].notna()
            equity = e.reindex(d.index).fillna(0.)
            expected = equity + d[f"{prefix}_gross"].where(fxbar, 0.) - cost.where(fxbar, 0.)
            np.testing.assert_allclose(d[f"{prefix}_c1"], expected, atol=1e-14)
            np.testing.assert_allclose(d[f"{prefix}_c1"]-d[f"{prefix}_c2"], cost.where(fxbar, 0.), atol=1e-14)
            compounded = d[f"{prefix}_c1"].groupby(d.index.to_period("M")).apply(lambda x: np.prod(1+x.to_numpy())-1)
            np.testing.assert_allclose(m[f"{prefix}_c1"], compounded, atol=1e-14)
    # Equity-only days must not disappear or become zero portfolio returns.
    spot = pd.read_csv(INPUT/"spot.csv", index_col="date", parse_dates=True)
    equity_only = e.dropna().index.difference(spot.index).intersection(d.index)
    assert len(equity_only) == 22
    np.testing.assert_allclose(d.loc[equity_only, "d0_static0_c1"], e.loc[equity_only])


def test_zero_delay_rule_matches_existing_model_on_same_observations():
    spot = pd.read_csv(INPUT/"spot.csv", index_col="date", parse_dates=True)
    def events(name):
        return pd.read_csv(INPUT/name, parse_dates=["observation", "base_available"])
    re, fe = events("rate_events.csv"), events("fair_events.csv")
    rates = asof_events(re, spot.index, 0).pivot(index="decision", columns="currency", values="value")
    fair = asof_events(fe, spot.index, 0).pivot(index="decision", columns="currency", values="value").reindex(columns=spot.columns)
    cfg = yaml.safe_load((ROOT/"configs/hedge.yaml").read_text())
    inp = {"cfg": cfg, "S": spot, "rates": rates, "ccys": list(spot.columns), "fair": fair,
           "etf": pd.DataFrame({"SPY": 0.}, index=spot.index)}
    old = model.hedge_ratios(model.votes(inp), model.DISCLOSED)
    h, _ = decision_ratios(spot, re, fe, model.month_ends(spot.index), 0, cfg)
    new = h["dynamic3"].reindex(spot.index).ffill().shift(1)
    pd.testing.assert_frame_equal(old, new, check_names=False)


def test_usd_missing_cannot_produce_a_false_rate_vote():
    idx = pd.bdate_range("2020-01-01", periods=250)
    spot = pd.DataFrame({"EUR": 1.1}, index=idx)
    rates = pd.DataFrame({"currency": ["EUR", "USD"], "observation": [idx[0], idx[-1]],
                          "base_available": [idx[0], idx[-1]], "value": [.02, .04]})
    fair = pd.DataFrame({"currency": ["EUR"], "observation": [idx[0]], "base_available": [idx[0]], "value": [1.]})
    cfg = {"momentum": {"fast": 10, "slow": 240}, "value_window": 20}
    h, audit = decision_ratios(spot, rates, fair, pd.DatetimeIndex([idx[245]]), 0, cfg)
    assert audit.vote_rate.isna().all()
    assert h["dynamic3"].iloc[0, 0] == h["maxcarry"].iloc[0, 0] == .5
