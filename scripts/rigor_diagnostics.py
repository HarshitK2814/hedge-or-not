"""Post-hoc accounting comparison on available complete, fully observed months.

Run with the project PYTHONPATH. No costs, basis, collateral or changing notional.
"""
from pathlib import Path
import json
import numpy as np
import pandas as pd
from fxhedge import model
from fxhedge.forward_accounting import forward_cashflows


def compare(inp):
    S, rates, X = inp["S"], inp["rates"], inp["X"]
    ends = model.month_ends(S.index)
    # The last observed month can be incomplete, so never use it as an end.
    rows = []
    skipped = 0
    for start, end in zip(ends[:-2], ends[1:-1]):
        interval = S.loc[start:end]
        for c in inp["ccys"]:
            # Exclude missing daily observations and unavailable rates rather
            # than comparing the model's zero-filled return with a contract.
            r = rates.loc[interval.index, ["USD", c]]
            if interval[c].isna().any() or r.isna().any().any():
                skipped += 1
                continue
            a = forward_cashflows(S.loc[start, c], S.loc[end, c],
                                  rates.loc[start, "USD"], rates.loc[start, c],
                                  (end - start).days)
            proxy = -X.loc[(X.index > start) & (X.index <= end), c].sum()
            rows.append({"end": end, "currency": c,
                         "gap_bp": float((a["overlay"] - proxy) * 10000)})
    return pd.DataFrame(rows, columns=["end", "currency", "gap_bp"]), skipped


def main():
    rows, skipped = compare(model.inputs())
    summary = {"description": "Post-hoc gross full-hedge maturity overlay minus sum of daily proxy returns, bp of initial currency exposure",
               "excluded_currency_months": skipped, "currency_months": len(rows)}
    for name, data in [("all", rows), ("choice_2006_2016", rows[rows.end.between("2006-01-01", "2016-12-31")]),
                       ("seen_2017_onward", rows[rows.end >= "2017-01-01"])]:
        if len(data):
            summary[name] = {"n": len(data), "first_end": str(data.end.min().date()),
                             "last_end": str(data.end.max().date()),
                             "mean_gap_bp": round(float(data.gap_bp.mean()), 3),
                             "median_abs_gap_bp": round(float(data.gap_bp.abs().median()), 3),
                             "p95_abs_gap_bp": round(float(data.gap_bp.abs().quantile(.95)), 3),
                             "max_abs_gap_bp": round(float(data.gap_bp.abs().max()), 3)}
    out = Path(__file__).resolve().parents[1] / "results/rigor"
    out.mkdir(parents=True, exist_ok=True)
    (out / "forward_proxy_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
