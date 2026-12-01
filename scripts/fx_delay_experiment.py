"""Offline frozen FX-delay grid. First --extract from existing caches, then run.

Run with PYTHONPATH=src. No network calls. Inputs and outputs are separate so a
clean clone can reproduce the analysis without untracked raw data or purchases.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import platform
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from fxhedge import data, macro, model
from fxhedge.delay_study import (asof_events, decision_ratios, hold_next_bar,
                                proxy_ledger, common_months, statistics,
                                stationary_indices, paired_intervals)

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "results/fx_delay"
FROZEN_COMMIT = "a41e013952d7cdeadc34fa7fe8a16ee4802a04ba"


def digest(p):
    """Canonical LF for text; byte hash for binary caches/figures."""
    b = p.read_bytes()
    if p.suffix in {".py", ".md", ".json", ".yaml", ".csv", ".txt"}:
        b = b.replace(b"\r\n", b"\n")
    return hashlib.sha256(b).hexdigest()


def write_json(p, x):
    p.write_text(json.dumps(x, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def extract(dest):
    """Export revised observations, not invented historical release records."""
    dest.mkdir(parents=True, exist_ok=True)
    c = data.cfg()
    f = macro._fred()
    spot = macro.fx_spot()[list(c["basket"])].loc["1999-01-01":"2016-12-31"]
    spot.to_csv(dest / "spot.csv", index_label="date", float_format="%.17g")
    efa = data.etf_returns()[["EFA"]].loc["1999-01-01":"2016-12-31"]
    efa.to_csv(dest / "equity.csv", index_label="date", float_format="%.17g")
    rate_rows = []
    for ccy in ["USD"] + list(c["basket"]):
        if ccy == "USD":
            sid, back = macro.US_RATE, None
        else:
            _, _, sid, back = macro.FX[ccy]
        r = f[sid].dropna()
        if back:
            b = f[back].dropna()
            r = pd.concat([b[b.index < r.index.min()], r])
        for date, value in r.loc["1997-01-01":"2016-12-31"].items():
            base = date + pd.offsets.MonthBegin(1)
            if base <= pd.Timestamp("2016-12-31"):
                rate_rows.append({"currency": ccy, "observation": date,
                                  "base_available": base, "value": value/100,
                                  "source": sid if back is None or date >= f[sid].first_valid_index() else back})
    pd.DataFrame(rate_rows).to_csv(dest / "rate_events.csv", index=False, float_format="%.17g")
    p = pd.read_parquet(data.RAW / "ppp.parquet")
    ew = pd.Series(c["euro_ppp_weights"])
    p["EUROAREA"] = np.exp(np.log(p[ew.index]).mul(ew).sum(axis=1, min_count=len(ew))/ew.sum())
    rows = []
    for ccy, iso in c["ppp_country"].items():
        for year, value in (1/p[iso]).dropna().items():
            base = pd.Timestamp(f"{year+c['ppp_lag_years']}-01-01")
            if pd.Timestamp("1997-01-01") <= base <= pd.Timestamp("2016-12-31"):
                rows.append({"currency": ccy, "observation": pd.Timestamp(f"{year}-12-31"),
                             "base_available": base, "value": value, "source": "WB_PA.NUS.PPP_"+iso})
    pd.DataFrame(rows).to_csv(dest / "fair_events.csv", index=False, float_format="%.17g")
    meta = {"label": "Revised cached inputs; assumed availability dates, no historical vintages",
            "scope": "1999-2016 spot/equity; preceding rates and PPP for warmup",
            "raw_cache_sha256": {n: digest(data.RAW/n) for n in
                                  ["fred_macro.parquet", "ppp.parquet", "etf_close.parquet"]},
            "extract_sha256": {p.name: digest(p) for p in sorted(dest.glob("*.csv"))},
            "acquisition": "Existing cache; exact original download timestamp unrecorded. data.download() can refresh from public sources but revised responses need not match these hashes.",
            "sources": {"spot": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=<series in fxhedge.macro.FX>",
                        "rates": "FRED OECD monthly 3-month rates (IDs in rate_events.csv)",
                        "PPP": "https://api.worldbank.org/v2/country/<ISO>/indicator/PA.NUS.PPP?format=json&per_page=5000",
                        "equity": "Yahoo adjusted EFA closes, pct_change(fill_method=None)"}}
    write_json(dest / "manifest.json", meta)
    print("Extracted normalized inputs; no delay scenarios computed.")


def load_inputs(src):
    manifest = json.loads((src/"manifest.json").read_text())
    for name, sha in manifest["extract_sha256"].items():
        if digest(src/name) != sha:
            raise ValueError(f"input hash mismatch: {name}")
    spot = pd.read_csv(src/"spot.csv", index_col="date", parse_dates=True, float_precision="round_trip")
    efa = pd.read_csv(src/"equity.csv", index_col="date", parse_dates=True, float_precision="round_trip")["EFA"]
    rates = pd.read_csv(src/"rate_events.csv", parse_dates=["observation", "base_available"], float_precision="round_trip")
    fair = pd.read_csv(src/"fair_events.csv", parse_dates=["observation", "base_available"], float_precision="round_trip")
    return spot, efa, rates, fair


def figures(summary, primary, decisions, out):
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(8, 4.6), layout="constrained")
    for cost, offset, color in [(1, -.13, "#116466"), (2, .13, "#b35c1e")]:
        p = primary[(primary.metric == "variance_ann") & (primary.cost_mult == cost)]
        x = np.arange(4) + offset
        ax.errorbar(x, p.estimate*10000,
                    yerr=[(p.estimate-p.sim_lo95)*10000, (p.sim_hi95-p.estimate)*10000],
                    fmt="o", capsize=4, color=color, label=f"{cost}x modeled costs")
    ax.axhline(0, color="grey", lw=1)
    ax.set(xticks=np.arange(4), xticklabels=[0, 1, 5, 20], xlabel="Extra hypothetical input delay (business days)",
           ylabel="Dynamic3 minus static50 annual variance (percentage-point²)",
           title="Primary contrast: simultaneous 95% bands over all 8 cases")
    ax.legend()
    save_figure(fig, out/"primary_variance")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained")
    for rule, g in summary[summary.cost_mult == 1].groupby("rule", sort=False):
        for ax, metric, label in [(axes[0], "vol_ann", "Annualized volatility (%)"),
                                  (axes[1], "es95_loss", "Monthly expected shortfall, 95% loss (%)")]:
            ax.plot(range(4), g[metric]*100, "o-", label=rule)
            ax.set(xticks=range(4), xticklabels=g.delay_bdays, xlabel="Hypothetical input delay (business days)", ylabel=label)
    axes[1].legend(fontsize=8)
    fig.suptitle("Exploratory common sample, base modeled costs; sparse monthly tails")
    save_figure(fig, out/"risk_grid")
    d = decisions[(decisions.rule == "dynamic3")]
    fig, ax = plt.subplots(figsize=(7, 4.2), layout="constrained")
    ax.bar(range(4), d.changed_vs_zero_pct, color="#116466")
    ax.set(xticks=range(4), xticklabels=d.delay_bdays, xlabel="Hypothetical input delay (business days)",
           ylabel="Changed currency-month hedge targets (%)", title="Fixed dynamic3 decisions versus zero delay")
    save_figure(fig, out/"decision_changes")


def save_figure(fig, stem):
    fig.text(.5, -.035, "Daily-reset synthetic overlay; resizing trades/costs omitted. Hindsight fixed ~2015 weights, 2006–2016.",
             ha="center", fontsize=8)
    fig.savefig(stem.with_suffix(".png"), dpi=180, bbox_inches="tight", metadata={"Software": "fx-delay-v1"})
    fig.savefig(stem.with_suffix(".pdf"), bbox_inches="tight", metadata={"CreationDate": None, "ModDate": None, "Creator": "fx-delay-v1"})
    plt.close(fig)


def run(src, out):
    out.mkdir(parents=True, exist_ok=True)
    protocol = json.loads((ROOT/"configs/fx_delay.json").read_text())
    cfg = yaml.safe_load((ROOT/"configs/hedge.yaml").read_text())
    spot, efa, rate_events, fair_events = load_inputs(src)
    # Source observation calendar, not a business-day row shift.
    fxidx = spot.index
    ends = model.month_ends(fxidx)
    rate_snap = asof_events(rate_events, fxidx, 0)
    accounting_rates = rate_snap.pivot(index="decision", columns="currency", values="value").reindex(fxidx)
    calendar = fxidx.union(efa.index[efa.notna()]).sort_values()
    e = efa.reindex(calendar)
    e.loc[~calendar.isin(efa.index)] = 0.  # non-equity marks, not missing observed rows
    columns, daily, ledgers, ratios, logs = [], {}, {}, {}, []
    for delay in protocol["delays_bdays"]:
        h, log = decision_ratios(spot, rate_events, fair_events, ends, delay, cfg)
        log["delay_bdays"] = delay
        log["effective_bar"] = log.decision.map(pd.Series(fxidx[1:], index=fxidx[:-1]))
        logs.append(log)
        targets = {"static0": pd.DataFrame(0., index=ends, columns=spot.columns),
                   "static50": pd.DataFrame(.5, index=ends, columns=spot.columns),
                   "static100": pd.DataFrame(1., index=ends, columns=spot.columns), **h}
        for rule in protocol["rules"]:
            H = hold_next_bar(targets[rule], fxidx)
            ratios[(delay, rule)] = H
            ledger = proxy_ledger(spot, accounting_rates, H, cfg)
            ledgers[(delay, rule)] = ledger
            for cost in protocol["cost_multipliers"]:
                label = f"d{delay}_{rule}_c{cost}"
                ov = (ledger.gross-cost*ledger.cost).reindex(calendar)
                ov.loc[~calendar.isin(fxidx)] = 0.
                daily[label] = e + ov
                columns.append({"column": label, "delay_bdays": delay, "rule": rule, "cost_mult": cost})
    daily = pd.DataFrame(daily)
    monthly, audit = common_months(daily, protocol["start"], protocol["end"])
    monthly.to_csv(out/"monthly_returns.csv", index_label="month", float_format="%.17g")
    audit.to_csv(out/"sample_audit.csv", index=False)
    selected_periods = monthly.index.to_period("M")
    eval_dates = calendar[(calendar >= protocol["start"]) & (calendar <= protocol["end"])]
    # Full requested-window daily ledger retains excluded observations for audit.
    extra_ledger = {}
    for (delay, rule), ledger in ledgers.items():
        for field in ("gross", "trade_cost", "roll_cost", "hedge", "turnover"):
            extra_ledger[f"d{delay}_{rule}_{field}"] = ledger[field].reindex(eval_dates)
    daily_export = pd.concat([daily.loc[eval_dates], pd.DataFrame(extra_ledger, index=eval_dates)], axis=1)
    daily_export.to_csv(out/"daily_ledger.csv.gz", index_label="date", float_format="%.17g",
                        compression={"method": "gzip", "mtime": 0})
    log = pd.concat(logs, ignore_index=True)
    log = log[log.effective_bar.dt.to_period("M").isin(selected_periods)].copy()
    log.to_csv(out/"decisions.csv", index=False, float_format="%.17g")
    weights = pd.Series(cfg["basket"])
    weights /= weights.sum()
    decision_rows = []
    for delay in protocol["delays_bdays"]:
        a = log[log.delay_bdays == delay].set_index(["decision", "currency"])
        z = log[log.delay_bdays == 0].set_index(["decision", "currency"])
        for rule in ("dynamic3", "maxcarry"):
            diff = (a[rule] - z[rule]).abs()
            row = {"delay_bdays": delay, "rule": rule, "currency_months": len(a),
                   "changed_vs_zero": int((diff > 1e-12).sum()),
                   "changed_vs_zero_pct": float((diff > 1e-12).mean()*100),
                   "weighted_mean_abs_change": float(diff.mul(a.index.get_level_values("currency").map(weights)).sum()/len(monthly)),
                   "fallback_currency_months": int(a["dynamic_fallback" if rule == "dynamic3" else "maxcarry_fallback"].sum())}
            for vote in ("rate", "momentum", "value"):
                row[f"changed_vote_{vote}"] = int((a[f"vote_{vote}"].fillna(-1) != z[f"vote_{vote}"].fillna(-1)).sum())
            decision_rows.append(row)
    diagnostics = pd.DataFrame(decision_rows)
    diagnostics.to_csv(out/"decision_summary.csv", index=False)
    summary = []
    for col in columns:
        h = ratios[(col["delay_bdays"], col["rule"])]
        ledger = ledgers[(col["delay_bdays"], col["rule"])].loc[lambda x: x.index.to_period("M").isin(selected_periods)]
        changed = h.diff().abs().loc[ledger.index] > 1e-12
        summary.append({**col, "n_months": len(monthly), **statistics(monthly[col["column"]]),
                        "tail_months": int((monthly[col["column"]] <= monthly[col["column"]].quantile(.05)).sum()),
                        "cost_bp_year": float(ledger.cost.sum()*col["cost_mult"]*10000*12/len(monthly)),
                        "annual_turnover": float(ledger.turnover.sum()*12/len(monthly)),
                        "mean_hedge": float(ledger.hedge.mean()),
                        "currency_rebalance_count": int(changed.to_numpy().sum()),
                        "rebalance_months": int(changed.any(axis=1).sum()),
                        "roll_currency_count": int((h.loc[ledger.index][~ledger.index.to_period('M').duplicated()] > 0).to_numpy().sum())})
    summary = pd.DataFrame(summary)
    for metric, asc in [("variance_ann", True), ("mean_ann", False), ("es95_loss", True)]:
        summary[f"rank_{metric}"] = summary.groupby(["delay_bdays", "cost_mult"])[metric].rank(method="min", ascending=asc)
    summary.to_csv(out/"summary.csv", index=False)
    idx = stationary_indices(monthly.index, protocol["bootstrap_draws"], protocol["bootstrap_mean_block_months"], protocol["bootstrap_seed"])
    names = list(monthly.columns)
    index = {n: i for i, n in enumerate(names)}
    pairs, pair_meta = [], []
    primary_pairs, primary_meta = [], []
    for delay, cost in itertools.product(protocol["delays_bdays"], protocol["cost_multipliers"]):
        for left, right in itertools.combinations(protocol["rules"], 2):
            # Orient dynamic3 comparisons as dynamic-minus-baseline.
            if right == "dynamic3":
                left, right = right, left
            pair = (index[f"d{delay}_{left}_c{cost}"], index[f"d{delay}_{right}_c{cost}"])
            meta = {"delay_bdays": delay, "cost_mult": cost, "left_rule": left, "right_rule": right, "comparison": "rule_pair"}
            pairs.append(pair)
            pair_meta.append(meta)
            if left == "dynamic3" and right == "static50":
                primary_pairs.append(pair)
                primary_meta.append(meta)
        if delay:
            for rule in protocol["rules"]:
                pairs.append((index[f"d{delay}_{rule}_c{cost}"], index[f"d0_{rule}_c{cost}"]))
                pair_meta.append({"delay_bdays": delay, "cost_mult": cost, "left_rule": rule, "right_rule": rule, "comparison": "delay_minus_zero"})
    def annotate(result, meta, pp):
        mapping = {pair: m for pair, m in zip(pp, meta)}
        # No duplicate pairs in each family.
        return pd.concat([result.reset_index(drop=True), pd.DataFrame([mapping[(r.left, r.right)] for r in result.itertuples()])], axis=1).drop(columns=["left", "right"])
    contrasts = annotate(paired_intervals(monthly.to_numpy(), pairs, idx), pair_meta, pairs)
    primary = annotate(paired_intervals(monthly.to_numpy(), primary_pairs, idx), primary_meta, primary_pairs)
    # Only primary-family simultaneous bands have the declared interpretation.
    contrasts.drop(columns=["sim_lo95", "sim_hi95"]).to_csv(out/"paired_contrasts.csv", index=False)
    primary = primary[primary.metric == "variance_ann"]
    primary.to_csv(out/"primary_intervals.csv", index=False)
    pairrows = contrasts[contrasts.comparison == "rule_pair"].copy()
    base = pairrows[pairrows.delay_bdays == 0].set_index(["cost_mult", "left_rule", "right_rule", "metric"]).estimate
    pairrows["zero_delay_difference"] = [base.loc[(r.cost_mult, r.left_rule, r.right_rule, r.metric)] for r in pairrows.itertuples()]
    pairrows["strict_reversal_vs_zero"] = pairrows.estimate * pairrows.zero_delay_difference < 0
    pairrows["tie"] = (pairrows.estimate.abs() <= 1e-14) | (pairrows.zero_delay_difference.abs() <= 1e-14)
    pairrows.loc[pairrows.tie, "strict_reversal_vs_zero"] = False
    pairrows.to_csv(out/"rank_reversals.csv", index=False)
    missing = []
    for family, frame in [("spot", spot), ("accounting_rates", accounting_rates), ("equity", efa.to_frame())]:
        window = frame.loc[protocol["start"]:protocol["end"]]
        for name in window:
            missing.append({"family": family, "currency": name, "rows": len(window), "missing": int(window[name].isna().sum())})
    pd.DataFrame(missing).to_csv(out/"input_missingness.csv", index=False)
    figures(summary, primary, diagnostics, out)
    evalfx = fxidx[(fxidx >= protocol["start"]) & (fxidx <= protocol["end"])]
    evaleq = efa.loc[protocol["start"]:protocol["end"]].dropna().index
    files = [ROOT/"src/fxhedge/delay_study.py", Path(__file__), ROOT/"configs/fx_delay.json",
             ROOT/"configs/hedge.yaml", ROOT/"research/fx_delay_protocol.md", ROOT/"src/fxhedge/data.py",
             ROOT/"src/fxhedge/macro.py", ROOT/"src/fxhedge/model.py", ROOT/"tests/test_fx_delay.py", ROOT/"tests/test_fx_delay_artifacts.py",
             ROOT/"research/sources/ddwm_497k_2016.htm", ROOT/"research/preregistration.md", ROOT/"research/preregistration_v2.md"]
    meta = {"experiment": protocol, "protocol_freeze_commit": FROZEN_COMMIT,
            "overlay_scope": "Daily-reset synthetic NAV-fraction overlay; notional-resizing trades/costs omitted, not a self-financing executable strategy",
            "exposure_scope": "Approximate 2015 weights held fixed over 2006-2016: hindsight static exposure scenario, not historical EFA hedge replication",
            "bootstrap_boundary": "Standard circular continuation at sample ends; genuine internal missing-month gaps force restarts (none in this empirical sample)",
            "n_common_months": len(monthly), "first_month": str(monthly.index[0].date()), "last_month": str(monthly.index[-1].date()),
            "excluded_months": audit.loc[~audit.retained, "month"].tolist(),
            "equity_only_dates": [str(t.date()) for t in evaleq.difference(evalfx)],
            "fx_only_dates": [str(t.date()) for t in evalfx.difference(evaleq)],
            "versions": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "matplotlib": matplotlib.__version__, "pyyaml": yaml.__version__},
            "hash_convention": "SHA256 of LF-normalized text; binary exact bytes; output manifest excludes itself",
            "source_config_sha256": {str(p.relative_to(ROOT)).replace('\\', '/'): digest(p) for p in files},
            "input_sha256": {p.name: digest(p) for p in sorted(src.iterdir()) if p.is_file()},
            "output_sha256": {p.name: digest(p) for p in sorted(out.iterdir()) if p.is_file() and p.name != "manifest.json"}}
    write_json(out/"manifest.json", meta)
    print(f"Computed fixed grid: {len(monthly)} common months; {len(summary)} rule/delay/cost rows; excluded {meta['excluded_months']}")
    print(primary[["delay_bdays", "cost_mult", "estimate", "sim_lo95", "sim_hi95"]].to_string(index=False))
    print(diagnostics[["delay_bdays", "rule", "changed_vs_zero", "currency_months", "fallback_currency_months"]].to_string(index=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--extract", action="store_true")
    p.add_argument("--inputs", type=Path, default=DEFAULT_OUT/"inputs")
    p.add_argument("--output", type=Path, default=DEFAULT_OUT/"computed")
    args = p.parse_args()
    extract(args.inputs) if args.extract else run(args.inputs, args.output)
