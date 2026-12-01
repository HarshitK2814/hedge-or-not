# Limitations

* **L1 Rates are a proxy.** OECD monthly 3-month interbank rates (lagged one month) stand in for the 1-month
  forward-implied rates the index uses. Fine for G10 carry; wrong by a few bp around rate moves and quarter-ends.
* **L2 PPP vintage.** World Bank PPP is today's vintage, not as first published; we only lag it two years. The
  euro fair value is a GDP-weighted composite of five members, because no aggregate is available for free.
* **L3 Equity leg.** EFA (cap-weighted EAFE) rather than the fund's dividend-weighted index; nine currencies
  (HKD, SGD and ILS, about 5% of the basket, are dropped).
* **L4 Vote rules are our reading** of three sentences. The index provider's full methodology may weight signals
  by conviction or differ in timing; the 0.55 correlation on the time-varying part says we capture about half.
* **L5 Costs** are typical institutional G10 spreads, not measured.
* **L6 One regime.** The test is dominated by a positive USD carry, which makes static 100% hard to beat; the
  result may not generalise to a falling-dollar decade.
* **L7 Post-hoc analysis** (the time-varying replication check, fund-level Sharpes) is labelled as such and was
  not part of the pre-registration. After the test, a mislabelled row in the replication table
  ("unhedged(=0)" was the static-50% book) was renamed; no numbers changed.

## Release and forward stress boundary (post hoc)

H.10 observation dates are not vendor availability timestamps; the weekly release was suspended in 2006–2009. The monthly-rate first-day shift and PPP two-year shift are assumptions, not verified release schedules or vintages. The cached World Bank/FRED values can include revisions. See the README SEC mapping and source links. The release-timing helper requires explicit timezone-aware per-vintage timestamps and does not repair old outputs. Its additional delays are scenarios, not vendor history. A timestamped execution price and actual point-in-time data are still needed for a causal performance rerun.

The basis helper is a synthetic fixed-notional maturity calculation in USD per foreign unit, with inverse-quote checks. It omits measured spreads, costs, collateral, funding, liquidity and capacity, and does not validate the historical linear proxy as a tradable forward.
