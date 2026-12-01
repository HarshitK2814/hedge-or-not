"""Frozen-rule exploratory input delays. Dates here are hypothetical availability.

No inferred releases, fitting, lag selection, downloaded data, or global RNG state.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def asof_events(events, decisions, delay):
    """Latest eligible cached observation per currency, with assumed-date audit."""
    if not isinstance(delay, (int, np.integer)) or delay < 0:
        raise ValueError("delay must be a nonnegative integer business-day count")
    d = pd.DatetimeIndex(decisions)
    e = events.copy()
    if e.duplicated(["currency", "observation"]).any():
        raise ValueError("this cache adapter accepts one revised value per observation")
    if (e.base_available < e.observation).any():
        raise ValueError("availability before observation")
    e["effective_available"] = e.base_available.map(
        lambda t: t + pd.offsets.BDay(delay) if delay else t)
    out = []
    for currency, g in e.groupby("currency", sort=True):
        # Assumed schedules must preserve observation order; actual revision
        # streams require release_timing.available_at_decisions instead.
        g = g.sort_values("observation")
        if not g.effective_available.is_monotonic_increasing:
            raise ValueError("nonmonotone assumed event schedule")
        merged = pd.merge_asof(pd.DataFrame({"decision": d}).sort_values("decision"),
                               g.drop(columns="currency"), left_on="decision",
                               right_on="effective_available", direction="backward")
        merged["currency"] = currency
        out.append(merged)
    if not out:
        raise ValueError("empty events")
    return pd.concat(out, ignore_index=True).sort_values(["decision", "currency"]).reset_index(drop=True)


def decision_ratios(spot, rate_events, fair_events, decisions, delay, cfg):
    """Keep rolling observation windows intact; take eligible snapshots at reset."""
    ccys = list(spot.columns)
    filled = spot.ffill()  # existing signal convention; valuation fill is bounded
    fast = filled.rolling(cfg["momentum"]["fast"]).mean()
    slow = filled.rolling(cfg["momentum"]["slow"]).mean()
    avg = filled.rolling(cfg["value_window"]).mean()
    records = []
    # Every FX bar is a window endpoint; missing constituent quotes are carried
    # in signals as in model.votes, with last actual quote dates recorded.
    for c in ccys:
        obs = pd.Series(spot.index, index=spot.index).where(spot[c].notna()).ffill()
        records.append(pd.DataFrame({"currency": c, "observation": spot.index,
                                     "base_available": spot.index, "value": filled[c],
                                     "spot_fast": fast[c], "spot_slow": slow[c],
                                     "spot_avg": avg[c], "last_spot_observation": obs}))
    snap = asof_events(pd.concat(records, ignore_index=True), decisions, delay)
    snap = snap.rename(columns={"observation": "spot_window_end", "base_available": "spot_base_available",
                                "effective_available": "spot_effective_available", "value": "spot"})
    def add_family(a, events, family):
        s = asof_events(events, decisions, delay)
        s = s.rename(columns={k: family + "_" + k for k in
                              ["observation", "base_available", "effective_available", "value"]})
        return a.merge(s, on=["decision", "currency"], how="left", validate="one_to_one")
    snap = add_family(snap, rate_events[rate_events.currency.isin(ccys)], "rate")
    usd = asof_events(rate_events[rate_events.currency == "USD"], decisions, delay)
    usd = usd.drop(columns="currency").rename(columns={k: "usd_" + k for k in
                             ["observation", "base_available", "effective_available", "value"]})
    snap = snap.merge(usd, on="decision", how="left", validate="many_to_one")
    snap = add_family(snap, fair_events, "fair")
    snap["vote_rate"] = (snap.usd_value > snap.rate_value).astype(float).where(snap.usd_value.notna() & snap.rate_value.notna())
    snap["vote_momentum"] = (snap.spot_fast < snap.spot_slow).astype(float).where(snap.spot_fast.notna() & snap.spot_slow.notna())
    snap["vote_value"] = (snap.spot_avg > snap.fair_value).astype(float).where(snap.spot_avg.notna() & snap.fair_value.notna())
    votes = snap[["vote_rate", "vote_momentum", "vote_value"]]
    snap["dynamic_fallback"] = votes.isna().any(axis=1)
    snap["maxcarry_fallback"] = snap.vote_rate.isna()
    snap["dynamic3"] = votes.mean(axis=1).where(~snap.dynamic_fallback, .5)
    snap["maxcarry"] = snap.vote_rate.fillna(.5)
    h = {k: snap.pivot(index="decision", columns="currency", values=k).reindex(columns=ccys)
         for k in ("dynamic3", "maxcarry")}
    return h, snap


def hold_next_bar(targets, index):
    """Month-end targets take effect strictly after the decision bar."""
    return targets.reindex(index).ffill().shift(1)


def proxy_ledger(spot, rates, hedge, cfg):
    """Daily original linear FX proxy and separately auditable costs.

    Rates are realized accounting inputs, shared across delay scenarios. Hedge
    fractions implicitly reset to daily NAV; notional-resizing trades/costs are
    omitted. This synthetic overlay is not self-financing contract accounting,
    the maturity ledger in forward_accounting.py, or an executable forward.
    """
    w = pd.Series(cfg["basket"], dtype=float).reindex(spot.columns)
    w /= w.sum()
    mark = spot.ffill(limit=5).pct_change(fill_method=None)
    carry = rates[spot.columns].sub(rates.USD, axis=0).shift(1) / 252
    x = mark + carry
    gross = -(hedge * x).mul(w, axis=1).sum(axis=1, min_count=len(w))
    change = hedge.diff().abs()
    # An initial position is opened once; unknown later values are not free fills.
    first_known = hedge.notna() & hedge.shift(1).isna()
    change = change.where(~first_known, hedge.abs())
    trade = change.mul(w * pd.Series(cfg["cost_bp"]) / 10000, axis=1).sum(axis=1, min_count=len(w))
    first_month_bar = ~spot.index.to_period("M").duplicated()
    roll = hedge.abs().mul(w * pd.Series(cfg["roll_bp"]) / 10000, axis=1).sum(axis=1, min_count=len(w))
    roll = roll.where(first_month_bar, 0.)
    return pd.DataFrame({"gross": gross, "trade_cost": trade, "roll_cost": roll,
                         "cost": trade + roll,
                         "hedge": hedge.mul(w, axis=1).sum(axis=1, min_count=len(w)),
                         "turnover": change.mul(w, axis=1).sum(axis=1, min_count=len(w))})


def common_months(daily, start, end):
    """Reject entire months with any unknown daily return across the whole grid."""
    p = daily.loc[start:end]
    months = pd.period_range(pd.Timestamp(start), pd.Timestamp(end), freq="M")
    rows, good = [], []
    for m in months:
        g = p.loc[p.index.to_period("M") == m]
        bad = g.isna().sum()
        retained = len(g) > 0 and not bad.any()
        rows.append({"month": str(m), "retained": retained, "n_valuation_days": len(g),
                     "missing_cells": int(bad.sum()),
                     "missing_books": ";".join(map(str, bad[bad > 0].index))})
        if retained:
            good.append(pd.DataFrame([(1 + g).prod() - 1], index=[m.to_timestamp("M")]))
    if not good:
        raise ValueError("no complete common months")
    return pd.concat(good), pd.DataFrame(rows)


def statistics(x):
    """Monthly return endpoints; ES is a positive loss, lower is better."""
    x = np.asarray(x, dtype=float)
    if len(x) < 2 or not np.isfinite(x).all():
        raise ValueError("finite paired sample of at least two months required")
    q = np.quantile(x, .05)
    wealth = np.r_[1., np.cumprod(1 + x)]
    return {"variance_ann": float(np.var(x, ddof=1)*12),
            "mean_ann": float(np.mean(x)*12), "vol_ann": float(np.std(x, ddof=1)*np.sqrt(12)),
            "q05": float(q), "es95_loss": float(-np.mean(x[x <= q])),
            "worst_month": float(x.min()), "max_drawdown": float((wealth/np.maximum.accumulate(wealth)-1).min())}


def stationary_indices(months, draws, mean_block, seed):
    """Circular stationary bootstrap; restart only at genuine internal gaps.

    The sample-end/start join is the standard artificial circular boundary, not
    an observed calendar gap. Gap-free samples have uniform marginal sampling.
    Internal missing-month restarts are a separate conservative gap policy;
    they need not retain uniform marginals. The empirical sample has no gaps.
    """
    months = pd.DatetimeIndex(months)
    if draws < 1 or mean_block < 1 or len(months) < 2:
        raise ValueError("invalid bootstrap dimensions")
    if not months.is_monotonic_increasing or months.has_duplicates:
        raise ValueError("monthly dates must be ordered and unique")
    n = len(months)
    ordinal = months.to_period("M").asi8
    adjacent = np.r_[np.diff(ordinal) == 1, True]
    rng = np.random.default_rng(seed)
    out = np.empty((draws, n), dtype=int)
    out[:, 0] = rng.integers(n, size=draws)
    for t in range(1, n):
        prev = out[:, t-1]
        restart = (rng.random(draws) < 1/mean_block) | ~adjacent[prev]
        out[:, t] = np.where(restart, rng.integers(n, size=draws), (prev+1) % n)
    return out


def paired_intervals(values, pairs, indices):
    """Paired percentile intervals and one max-standardized variance family.

    The caller selects the primary pair family in a separate call. No multiple
    testing adjustment is claimed for the descriptive secondary pair intervals.
    """
    values = np.asarray(values)
    if values.ndim != 2 or not np.isfinite(values).all():
        raise ValueError("complete common return matrix required")
    metrics = ("variance_ann", "mean_ann", "es95_loss", "q05")
    points = {m: np.array([statistics(values[:, a])[m] - statistics(values[:, b])[m]
                           for a, b in pairs]) for m in metrics}
    # Compute one rule at a time to keep 10,000 x months x grid memory bounded.
    used = sorted({v for pair in pairs for v in pair})
    boot = {}
    for j in used:
        x = values[:, j][indices]
        q = np.quantile(x, .05, axis=1)
        tail = x <= q[:, None]
        boot[j] = {"variance_ann": np.var(x, axis=1, ddof=1)*12,
                   "mean_ann": x.mean(axis=1)*12,
                   "q05": q, "es95_loss": -(np.where(tail, x, 0).sum(axis=1)/tail.sum(axis=1))}
    rows = []
    for m in metrics:
        draws = np.column_stack([boot[a][m] - boot[b][m] for a, b in pairs])
        lo, hi = np.quantile(draws, [.025, .975], axis=0)
        sd = draws.std(axis=0, ddof=1)
        z = np.divide(draws-points[m], sd, out=np.zeros_like(draws), where=sd > 0)
        critical = np.quantile(np.max(np.abs(z), axis=1), .95)
        for k, (a, b) in enumerate(pairs):
            rows.append({"left": a, "right": b, "metric": m, "estimate": points[m][k],
                         "lo95": lo[k], "hi95": hi[k],
                         "sim_lo95": points[m][k]-critical*sd[k],
                         "sim_hi95": points[m][k]+critical*sd[k]})
    return pd.DataFrame(rows)
