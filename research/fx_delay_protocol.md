# Frozen exploratory FX delay protocol

Frozen before any scenario computation, 2026-12-01. The 2006-09–2016-12
window and all source history have already been seen. This is neither a new
preregistration nor an untouched test. Original preregistrations stay byte-exact.

Question: does delaying inputs change the risk ordering of a fixed three-vote
hedge against static 0/50/100% and max-carry? No model, threshold, lag, basket,
window or headline selection after computing the grid.

## Fixed design

- Config: `configs/fx_delay.json`; basket, costs and signal windows:
  `configs/hedge.yaml`. Nine approximate fixed currency weights, normalized.
- At the last FX observation bar of month t, compute 10/240-bar spot momentum,
  20-bar spot/PPP value and cash-rate-differential votes, equally weighted.
  Hold from the next FX observation bar through the next reset. Max-carry is
  the rate-only hedge: hedge when USD rate exceeds foreign rate, otherwise zero.
  It is not a fitted optimizer. Missing votes imply the existing neutral 50%
  fallback, counted separately. All rules share the same retained months.
- Extra input delays: exactly 0/1/5/20 Monday–Friday business days, ignoring
  national holidays. Delay source events before as-of selection, not portfolio
  returns. Spot rolling windows retain original observation-bar history.
  The same delay applies to all currencies and all three input families.
- Base assumed availability: spot observation date; monthly OECD rate on first
  calendar day of following month; year-Y revised World Bank PPP on Jan 1 Y+2.
  These are assumptions, **not publication timestamps or original vintages**.
  Weekend base dates stay unchanged at delay zero; positive delays use BDay.
  No actual release records exist in these caches. Known H.10 weekly publication
  contradicts same-day spot availability; zero delay is a hypothetical comparator.
  No release-time reconstruction is claimed at any delay.
- Proxy overlay per FX bar: `-h * (spot_pct_change + prior_bar_rate_diff/252)`.
  Realized spot/carry are identical across delays. Forward quotes, basis,
  collateral, financing beyond carry, fills and impact are unavailable.
  Do not delay realized carry to make stale decisions appear profitable.
- Preserve existing five-bar bounded spot filling for valuation; do not replace
  missing valuation returns with zero. Drop a calendar month for **every** rule
  if any required FX valuation, rate, equity return or initialized hedge is
  missing; output exclusion reasons and input missingness. Count signal fallbacks.
- EFA daily USD return plus overlay, compounded monthly. Use union of equity
  and FX dates: equity-only dates retain EFA return and have zero overlay mark;
  FX-only dates retain overlay with zero equity mark. This fixes calendar loss
  in old alignment without changing votes or proxy formula. Count both date types.
- Trade cost: weighted absolute hedge change times configured one-way bp;
  monthly roll cost: weighted outstanding hedge times configured roll bp on
  first FX bar each month. No arbitrary restart at sample start: include earlier
  history and actual boundary position. Show base and 2x both cost components;
  spreads proxy slippage, no separate slippage/impact/capacity evidence.

## Endpoints and uncertainty

- Primary: annualized monthly-return variance(dynamic3) minus variance(static50),
  all four delays. Also every pairwise rule comparison, arithmetic annualized
  mean return, annualized volatility, monthly 5% quantile, expected shortfall
  (mean loss among returns <= empirical 5% quantile), worst month and drawdown.
  Higher ES means worse loss. No Sharpe or new confirmatory p-values.
- Hedge diagnostics: changed currency-month decisions vs zero delay, weighted
  absolute ratio change, vote changes by family, fallback counts, turnover,
  months with any hedge change. Reversals: strict pairwise sign changes versus
  delay zero for variance, return and ES; report ties, every pair and cost case.
- Paired stationary bootstrap on the **same monthly indices for every rule,
  lag and cost case**; 10,000 draws, seed 20261201, mean block six months.
  A block restarts at any excluded-month gap (do not join separated months).
  Primary 95% simultaneous bands use the 95th percentile of maximum absolute
  standardized centered errors across 4 delays x 2 costs, fixed bootstrap SDs.
  Secondary pairwise percentile 95% intervals are descriptive and not adjusted;
  include delay-minus-zero changes and all baseline differences. Tail estimates
  have roughly seven observations in 124 months; dependence/stationarity and
  sparse tails limit inference. No search for the most favorable lag or metric.

## Deliverables and interpretation

1. Commit this protocol/config before scenario computation; record commit hash.
2. Code and synthetic tests for as-of timing, holiday/window behavior, next-bar
   execution, common sample, missing data, cost/carry identities and bootstrap.
3. Cached-input normalized CSV extract sufficient for offline rerun; raw cache,
   extract, source code, config and output SHA256 hashes, environment versions.
4. Full grid CSVs, monthly/daily ledgers, decision/input provenance, exclusions,
   paired intervals, ranks, standalone PNG/PDF figures, concise report and README.
5. Full tests, separate whole-change review, fixes, deterministic rerun, then push.

Nearest art: Faust–Rogers–Wright (2001) already studies real-time FX forecasts
with OECD vintages; Opie–Riddiough (2020) already studies dynamic currency hedging
with common risk factors. This experiment measures conditional *hedge ordering*
for one disclosed-rule reconstruction on cached revised inputs. It supplies no
forecast-accuracy test, certified timing bound, new model or world-first claim.
No reversals and few decision changes would weaken the timing explanation.
No résumé claim unless numerical evidence supports a useful bounded finding.

Sources checked: [SEC 497K, strategy section](https://www.sec.gov/Archives/edgar/data/1350487/000119312516421050/d106426d497k.htm),
[Federal Reserve H.10 release description](https://www.federalreserve.gov/releases/h10/about.htm),
[Faust et al., abstract](https://www.federalreserve.gov/pubs/ifdp/2001/714/default.htm),
[Opie–Riddiough publisher abstract](https://www.sciencedirect.com/science/article/abs/pii/S0304405X19302880).
SEC strategy section and H.10 page read; Faust abstract read, not full paper.
Opie publisher blocked (403); prior candidate assessment had indexed abstract
only. No stronger access or novelty claim. SEC mapping in institutional_methodology.md.
