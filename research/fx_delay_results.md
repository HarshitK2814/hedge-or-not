# FX input delays: completed exploratory experiment

**Finding:** input delays change hedge decisions, but do not reverse variance or
expected-shortfall rankings in this fixed grid. Mean-return order reverses by
small amounts. This does not establish a dynamic hedge advantage or new method.

Protocol frozen at `a41e013` before computation; [protocol](fx_delay_protocol.md),
[full numerical grid](../results/fx_delay/computed/summary.csv),
[all paired intervals](../results/fx_delay/computed/paired_contrasts.csv).
All history was already seen; no out-of-sample or confirmatory claim.

## Exact alignment and assumptions

- September 2006–December 2016: **124 complete common months**, 2,617 union
  valuation dates: 2,595 FX bars and 2,601 EFA marks. Retained **22 equity-only**
  dates and **16 FX-only** dates. Neither calendar is silently discarded.
  No excluded months, missing source cells on these calendars, or neutral
  signal fallbacks. Absence of an FX bar is not evidence a quote was unavailable
  in the market. Exact dates: [manifest](../results/fx_delay/computed/manifest.json).
- Nine approximate **2015** EAFE currency weights applied to **2006–2016**:
  a **hindsight static exposure scenario**, not historical EFA hedge replication.
  Unhedged EFA USD returns plus
  the overlay, compounded daily to calendar months. Warmup: cached spot from
  1999, preceding rate/PPP events; positions established before sample start.
- At the last FX bar of each month, equal rate/momentum/value votes set the
  next FX bar's hedge. Every input family receives the same 0/1/5/20 weekday
  delay **before** selection. Spot windows stay 10/240 and 20 original bars.
  Max-carry is the fixed rate-only hedge, not optimized ex post.
- Cached spot observation dates, next-month rate dates and year-Y+2 PPP dates
  are **hypothetical availability**, with revised values and no release records.
  H.10 is weekly published; zero delay cannot represent actual FRED receipt.
  This is not historical publication reconstruction, nor a bound over all
  possible schedules. National holidays are not added to the weekday delays.
- Realized overlay is unchanged across delays: short spot return plus the
  prior-FX-bar cash-rate differential/252, weighted by the held hedge. No quotes,
  forward maturity accounting, basis, collateral or executable fills are claimed.
  No overlay mark on equity-only dates; no equity mark on FX-only dates.
- Constant daily hedge fractions imply **daily NAV notional resetting**. This
  is a daily-reset **synthetic overlay**, not self-financing forward holdings.
  Notional-resizing trades and their costs are omitted; no executable profit
  claims follow from the simulated return figures.
- Configured trade and monthly-roll spreads proxy transaction costs/slippage;
  both are also doubled. No additional slippage, impact, capacity or financing
  beyond proxy carry. Base dynamic costs are 5.67–5.74 bp/year, doubled costs
  11.34–11.47 bp/year. This is a notional simulation, with no trades.

## Fixed-grid results

Annual volatility and monthly expected-shortfall loss are percentages; returns
are arithmetic annualized means, **not CAGR**. Base modeled costs included.

| Rule / extra delay | Vol % | ES95 loss % | Mean return % | Changed targets vs 0 |
|---|---:|---:|---:|---:|
| Static 0%, all delays | 18.850 | 12.791 | 3.357 | — |
| Static 50%, all delays | 16.672 | 11.065 | 3.476 | — |
| Static 100%, all delays | 15.192 | 10.218 | 3.588 | — |
| Max-carry, 0/1/5 days | 18.575 | 12.590 | 2.593 | 0/0/0 |
| Max-carry, 20 days | 18.575 | 12.590 | 2.591 | 2/1,116 |
| Dynamic3, 0 days | 16.352 | 10.725 | 3.550 | 0/1,116 |
| Dynamic3, 1 day | 16.330 | 10.691 | 3.602 | 14/1,116 (1.25%) |
| Dynamic3, 5 days | 16.334 | 10.686 | 3.639 | 50/1,116 (4.48%) |
| Dynamic3, 20 days | 16.403 | 10.837 | 3.548 | 176/1,116 (15.77%) |

At 20 days, 154 momentum, 22 value and 2 rate votes change; net targets can
cancel opposing votes. Weighted mean absolute dynamic target change is 4.91
percentage points. Dynamic rebalances change 188–197 currency positions over
78–84 months; zero-delay count is 195 positions over 84 months. Monthly rolls
are additional and separately counted in the full grid.

**Primary endpoint:** dynamic3 minus static50 annualized monthly variance,
in units of 0.001 return²/year. Negative favors dynamic3. Paired stationary
blocks, mean six months, 10,000 draws, fixed seed; simultaneous 95% bands cover
all **four delays × two cost cases**. Standard circular continuation at sample
ends; genuine internal calendar gaps force restarts (none here). Review found
and corrected an initial endpoint-restart bias; all intervals below are rerun.

| Delay | Base: difference [simultaneous 95% band] | 2x costs: difference [band] |
|---|---:|---:|
| 0 | -1.057 [-2.623, 0.510] | -1.057 [-2.623, 0.508] |
| 1 | -1.127 [-2.770, 0.517] | -1.128 [-2.771, 0.516] |
| 5 | -1.114 [-2.743, 0.515] | -1.116 [-2.744, 0.513] |
| 20 | -0.888 [-2.261, 0.485] | -0.887 [-2.260, 0.485] |

All bands cross zero. Risk point order in **every** lag/cost case is static100,
dynamic3, static50, max-carry, static0, from lowest to highest variance/ES.
There are **zero variance or ES pairwise reversals**. Dynamic3 versus static100
mean-return differences change from -3.81 bp/year at zero delay to +1.41 and
+5.13 bp at 1/5 days, then -3.98 bp at 20 days (base costs). At 2x costs the
same two reversals occur. These four pair/case flips are not independent
discoveries: their individual paired 95% intervals span roughly ±2 percentage
points/year. No other pair changes return order.

All 110 pair/delay comparisons × four endpoints, including delay-minus-zero
changes, are exported. Secondary intervals are **unadjusted descriptive**
intervals; there are no new confirmatory p-values. ES uses only **seven** tail
months, and stationary-block assumptions cannot resolve regime instability.

![Primary intervals](../results/fx_delay/computed/primary_variance.png)

Figure: daily-reset synthetic overlay, resizing trades/costs omitted; hindsight
fixed approximate 2015 weights applied to 2006–2016, not historical replication.

## What this adds, and how to reproduce

The bounded contribution is a computed counterexample to treating decision
instability as evidence of risk-ranking instability: 15.8% of targets change
while the risk ordering remains fixed. Tiny return-order flips are sensitive
to specification and uncertain. This weakens the proposed timing explanation
for risk differences in this reconstruction. It supplies no new hedge model,
forecast-accuracy result, faithful fund replication or demonstrated novelty.
Real-time FX forecasting and dynamic hedging are established prior art; access
depth and references are recorded in the protocol. No résumé upgrade is justified.

Offline from repo root (PowerShell; Python 3.12):

```powershell
$env:PYTHONPATH="$PWD/src;$PWD/qcore/src;$PWD/qengine/src"
python scripts/fx_delay_experiment.py
python -m pytest -q tests qcore/tests
```

Use a compatible environment with numpy, pandas, matplotlib, pyyaml, requests
and pytest; precise numerical-run versions are in the manifest. The committed
normalized input extract reproduces this run without raw caches or networking.
`--extract` is optional and reads existing raw caches; it does not download.
`data.download()` can acquire public inputs, but later revisions need not
match the recorded original cache hashes. Exact acquisition times are unknown.
Text hashes normalize line endings; binary hashes are byte-exact.

Review evidence and final verification: [execution ledger](fx_delay_execution.md).
Original preregistrations, archived outputs and `forward_proxy_gap.csv` remain
untouched. This is a research artifact, not investment advice or live instructions.
