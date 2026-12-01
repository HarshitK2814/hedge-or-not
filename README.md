# Hedge or Not?

> **Latest empirical experiment (2026-12-01):** [completed FX input-delay study](research/fx_delay_results.md),
> 124 already-seen months, all 0/1/5/20-business-day delays and 1x/2x modeled costs.
> A 20-day delay changes 15.8% of dynamic hedge decisions, with **no variance or tail-risk ranking reversals**.
> Tiny mean-return order flips have wide uncertainty; every primary simultaneous variance band crosses zero.
> Cached revised observations and hypothetical availability, not reconstructed historical releases.
> Daily-reset synthetic overlay omits notional-resizing trades/costs; approximate 2015 weights
> applied to 2006–2016 are a hindsight exposure scenario, not historical EFA replication.
> [Protocol](research/fx_delay_protocol.md) · [full grid](results/fx_delay/computed/summary.csv) ·
> [paired intervals](results/fx_delay/computed/paired_contrasts.csv) · [offline rerun](research/fx_delay_results.md#what-this-adds-and-how-to-reproduce).
> Older results below are preserved historical analyses; they do not establish current novelty or untouched evaluation.

### Can a currency-hedging rule be rebuilt from three sentences of an ETF prospectus, and does it beat a simple static hedge?

![Python](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Data](https://img.shields.io/badge/data-100%25%20free-2ea44f)
![Pre-registered](https://img.shields.io/badge/hypotheses-pre--registered-8250df)
![Test](https://img.shields.io/badge/test%20period-locked%20in%20code-cf222e)
![Replication](https://img.shields.io/badge/match%20to%20live%20fund-0.92%20corr-0969da)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

> **Rigor note (post hoc):** The published results below use a daily carry proxy, assumed data availability, and fixed currency weights. They are not an execution-quality forward backtest. See [accounting, timing and data audit](#rigor-audit-post-hoc).

> **TL;DR.** A dynamic-currency-hedged equity ETF discloses in its summary prospectus that it sets a 0-100% hedge
> ratio every month from three equally weighted signals: interest-rate differentials, 10/240-day momentum and PPP
> value. We rebuilt the rule from that text alone with free FRED, OECD and World Bank data. **It tracks the live
> fund's hedge effect at a 0.92 monthly correlation (1.6% tracking error).** In a locked 2017-24 test it beat staying
> unhedged (+0.13 Sharpe, one-sided p = 0.048; 6.6 pp smaller drawdown), but it did **not** beat a plain 50% hedge
> (+0.01), and our two extra signals added nothing.

![Hedge ratio](results/figures/hedge_ratio.png)

---

## 1. The research: what the prospectus says

Source: Form 497K summary prospectus of a dynamic-currency-hedged international equity ETF (January 2016). Verbatim:

> *"The Index determines and adjusts the hedge ratios on such foreign currencies on a monthly basis using three
> equally-weighted, quantitative signals: interest rate differentials, momentum, and value."*
>
> *"Momentum ... comparing two moving average signals on the historically observed U.S. dollar spot rates over 10 and
> 240 business day periods. Value ... the foreign currency spot rate over 20 business days as compared to the latest
> purchasing power parity (PPP) numbers as published by the ... OECD."*
>
> *"This approach is designed to limit losses related to foreign currencies as such currencies depreciate against the
> U.S. dollar while participating in gains ... when such currencies appreciate."*

All seven quotes and what we take from each: [`research/institutional_methodology.md`](research/institutional_methodology.md).

## 2. The gap

| What is missing | Why it matters |
|---|---|
| **An open test of the disclosed rule.** The index provider's methodology document is not free, and published evidence is mostly marketing. | "Best of both worlds" is a testable claim: does the rule beat a static hedge? |
| **Proof that a disclosure is enough to rebuild a product.** | If three sentences reproduce a live fund, the rule is the product; if not, the disclosure hides the important part. |
| **Academic hedging theory is static.** Optimal-hedge papers (Campbell, Serfaty-de Medeiros & Viceira 2010) give fixed ratios, not monthly signal rules. | A dynamic rule must beat the static benchmark investors would otherwise use. |
| **Do more signals help?** Volatility and cross-asset signals are common add-ons in practice. | Every extra signal costs turnover. |

## 3. Our solution

```mermaid
flowchart LR
    A["SEC 497K<br/>3 signals, monthly, 0-100%"] --> B["Free data<br/>FRED spot FX, OECD 3m rates,<br/>World Bank PPP, Yahoo ETFs"]
    B --> C["Votes on month-end close<br/>rate diff, 10/240 momentum, PPP value<br/>+ volatility, cross-asset (ours)"]
    C --> D["Hedge ratio = share of 'hedge' votes<br/>0 / 33 / 67 / 100%"]
    D --> E["Overlay P&L<br/>-h x (spot return + carry)<br/>costs on changes + monthly rolls"]
    E --> F["Check vs live fund<br/>and two hedged ETFs"]
    F --> G["Pre-register + freeze<br/>hash 251c14117a04"]
    G --> H["Locked test 2017-24"]
```

| Design choice | What we did |
|---|---|
| Nine currencies | EUR, JPY, GBP, CHF, AUD, SEK, DKK, NOK, NZD at MSCI EAFE weights (95% of the basket) |
| Carry | OECD 3-month interbank differentials stand in for 1-month forward points (covered interest parity), lagged one month |
| PPP | World Bank PPP (OECD-Eurostat figures), lagged two years; the euro uses a GDP-weighted five-country composite |
| Timing | Votes on the last business day of month m; ratio applied for all of month m+1 (unit-tested) |
| Equity leg | EFA, the unhedged USD MSCI EAFE ETF, total return |

## 4. Results (locked test 2017-24, 96 months, net of 4-10 bp/yr hedging costs)

**The reconstruction is correlated with the fund; this does not establish a faithful replication.**

| Our overlay vs a real fund's hedge effect (monthly) | Correlation | Tracking error |
|---|---|---|
| Our 100% hedge vs iShares hedged EAFE minus EFA | 0.990 | 1.0%/yr |
| Our 100% hedge vs Xtrackers hedged EAFE minus EFA | 0.989 | 1.1%/yr |
| **Our 3-signal rule vs the dynamic fund minus its unhedged twin** | **0.919** | **1.6%/yr** |
| Time-varying part only (both minus a 50% hedge; post hoc) | 0.55 | - |

The fund's implied average hedge ratio was 53%; ours was 57%.

| ![Replication](results/figures/replication.png) | ![Sharpe by rule](results/figures/sharpe_by_rule.png) |
|---|---|

**But the signals did not add value over a static hedge.**

| | Pre-registered claim | Result | Verdict |
|---|---|---|---|
| **H1** | Dynamic 3-signal beats static 50% | Sharpe +0.008 [-0.04, 0.05], p = 0.36 | Not supported |
| **H2** | Volatility + cross-asset signals help | -0.005, p = 0.60 | Not supported |
| **H3** | Any disclosed signal alone beats static 50% (Holm) | best: rate +1.1%/yr, p_holm = 0.40 | Not supported |
| secondary | Dynamic 3-signal vs unhedged | +0.13 Sharpe [-0.01, 0.28], one-sided p = 0.048 | Better than unhedged |

| Rule (test) | Return/yr | Vol | Sharpe | Max DD | Avg hedge |
|---|---|---|---|---|---|
| Unhedged | 5.4% | 15.8% | 0.34 | -28.4% | 0% |
| Static 50% | 6.3% | 13.8% | 0.46 | -22.0% | 50% |
| Static 100% | 7.3% | 12.4% | 0.59 | -20.8% | 100% |
| **Dynamic 3-signal** | 6.3% | 13.5% | 0.47 | -21.8% | 57% |

![Overlay P&L](results/figures/overlay_pnl.png)

The real ETFs agree with the model: over the same 96 months the dynamic fund's Sharpe was 0.44 against 0.28 for its
unhedged twin, and the fully hedged EAFE ETF beat both (0.63).

## 5. What we learned

1. **The reconstruction resembles the fund overlay**, but correlation alone does not establish an exact replication.
2. **The dynamic rule lands on the static 50% line.** Its real benefit is risk reduction versus unhedged (2.3 pp
   less volatility, 6.6 pp smaller drawdown), not alpha.
3. **2017-24 rewarded hedging everything.** US rates were above every foreign rate, so hedging earned carry while the
   dollar rose; no rule can beat the best static hedge in a one-regime sample. In 2025-26, when the dollar fell,
   unhedged won.
4. **More signals, more cost, no gain.** Our volatility and cross-asset votes did not help.

## 6. How we kept it honest

Pre-registration frozen (hash `251c14117a04`) before 2017+ data could load; every run logged in
[`research/experiment_log.md`](research/experiment_log.md); a look-ahead test checks that hedge ratios never change
when later observation-dated data change (it does not verify releases or vintages); the replication check on the time-varying part was added after the test and is labelled
post hoc.

## 7. Reproduce

```bash
pip install -e ./qcore -e .
python scripts/run.py download                     # FRED, World Bank, Yahoo (free)
python scripts/run.py dev
PREREG_HASH=251c14117a04 python scripts/run.py test
PREREG_HASH=251c14117a04 python scripts/figures.py
pytest
```

## 8. Repository map

```
configs/         hedge.yaml (basket, signals, costs), splits.yaml
src/fxhedge/     data.py (FRED, World Bank, Yahoo), macro.py (spot, rates, carry), model.py (votes, ratios, overlay)
scripts/         run.py (dev / test, replication, regret, hypothesis tests), figures.py
research/        institutional_methodology, preregistration, experiment_log, results, limitations, sources/
results/         figures/, tables/ (summaries, replication, regret)
qcore/           period splits with the test lock, metrics, stationary bootstrap
tests/           look-ahead and hedge-ratio tests
```

**Limitations** ([full list](research/limitations.md)): interbank rates proxy forward points; PPP is today's vintage;
EFA stands in for the fund's dividend-weighted index; vote rules are our reading of the prospectus; one carry regime.

**References:** Campbell, Serfaty-de Medeiros & Viceira (2010) *Global Currency Hedging*, JF · Menkhoff, Sarno, Schmeling
& Schrimpf (2012) *Currency Momentum Strategies*, JFE · Lustig, Roussanov & Verdelhan (2011) *Common Risk Factors in
Currency Markets*, RFS · Politis & Romano (1994).

*Research artifact, not investment advice.*

## v2 (expanded research benchmarks)

v1 asked whether a prospectus-style vote rule beats static hedging. v2 benchmarks it against what currency-overlay desks use
(minimum-variance and vol-capped hedge ratios), adds stress-aware costs, a tail-risk lens (CVaR, VaR backtests) and an overfitting audit.
Every number is generated from files: [`research/results_v2.md`](research/results_v2.md). v1 above is unchanged.
Pre-registration v2 hash `b2e9a0e506a9` ([`research/preregistration_v2.md`](research/preregistration_v2.md), never edited).

**Timing.** Ratios are computed at the last business day of month m from data up to that day and held from the next business day (monthly).
Costs are v1 costs, tripled after a VIX close above 30. No capacity model: this is an overlay on notional exposure.

### Research -> gap -> solution

| Research | Gap in v1 | v2 solution |
|---|---|---|
| Campbell, Serfaty-de Medeiros and Viceira (2010) on minimum-variance currency hedging; vol-targeting overlays; Bailey and Lopez de Prado on backtest overfitting | v1 compared only with static hedges, ignored tail risk and stress costs, never audited its own selection, and its test period is now seen | MV and vol-capped benchmarks (H1, H2), PBO + deflated Sharpe (H3), descriptive D1-D9, conformal and PySR (exploratory), forward tracker |

```mermaid
flowchart LR
    A["v1 vote rule<br/>(rate, momentum, value)"] --> B["MV 60-month hedge<br/>H1"]
    A --> C["Vol-capped hedge<br/>GJR-GARCH, H2"]
    A --> D["34-config family<br/>PBO + DSR, H3"]
    B & C --> E["Stress costs, CVaR,<br/>VaR backtest (D1-D9)"]
    E --> F["E1 conformal, E2 PySR<br/>(exploratory)"]
    D & E --> G["Verdicts (prereg v2)"]
    G --> H["Seen period 2017-2026<br/>labelled, descriptive"]
    G --> I["Forward tracker<br/>monthly from 2026-11"]
```

### Results (read the honest version)

| Question | Verdict |
|---|---|
| H1: minimum-variance hedge has lower volatility than static 50% | SUPPORTED, from 2006-09 (not 2006-01); static 100% still had the lowest volatility |
| H2: vol-capped hedge has lower CVaR(95%) than static 50% | NOT SUPPORTED; the literal GARCH forecast explodes for CHF, the guarded sensitivity gives the same verdict |
| H3: v1 is not an overfit pick (PBO < 0.5 and deflated Sharpe > 0.90) | NOT SUPPORTED (PBO passes, deflated Sharpe fails) |
| E1 conformal hedge, E2 PySR formula | no value (exploratory) |
| Replication check against the live hedged fund | v1 rule tracks it best; MV tracks worse; vol-capped about like static 50% (numbers in results_v2.md) |
| Forward test | 0 months tracked until data exists on or after 2026-11; first read 2027-11, tracking only |

### ManifoldBT cross-check

The shared engine was checked against ManifoldBT 0.31.0: [`qengine/PARITY.md`](../qengine/PARITY.md). No P6-specific ManifoldBT run was made
(a monthly currency overlay does not map onto its price-and-position model).

### Lessons

* A hedge benchmark can win on one lens (volatility) and still not matter: the MV gain is under one percentage point.
* A literal model can blow up on one input (GARCH on CHF); report it literally and the guarded fix beside it.
* A low PBO is not evidence of an edge; the deflated Sharpe is the stricter test and v1 fails it.
* Fund replication correlation measures imitation, not quality.

### Honesty

Prereg v2 frozen before any v2 result and never edited. Choices used data up to 2016-12. All 2017-2026 numbers are labelled
`seen period (v1 reported it)` and are descriptive. E1 and E2 are exploratory. The H1 window deviation (2006-09 start) is stated.
Research artifact, not investment advice.

### Reproduce v2

```bash
export PREREG_HASH=b2e9a0e506a9
"$PY" scripts/v2/h1_h2.py && "$PY" scripts/v2/overfit_audit.py && "$PY" scripts/v2/descriptive.py \
  && "$PY" scripts/v2/e1_conformal.py && "$PY" scripts/v2/e2_pysr.py && "$PY" scripts/v2/seen_period.py \
  && "$PY" scripts/v2/forward.py && "$PY" scripts/v2/make_results_v2.py
```


## Rigor audit (post hoc)

This audit adds checks without changing the frozen preregistrations, historical results or backtest code. Those results are simulated research, not live trading, and the 2017 onward period was already seen. The reference is [forward_accounting.py](src/fxhedge/forward_accounting.py); [diagnostics](scripts/rigor_diagnostics.py) produce the compact [summary](results/rigor/forward_proxy_summary.json).

### Contract and timing

Spot is USD per foreign unit. For a short forward selling a fixed foreign notional, zero-basis simple-rate parity gives `F = S0 * (1 + rUSD*T)/(1 + rFX*T)`, with `T = calendar_days/365`; its maturity overlay per initial USD exposure is `h*(F-S1)/S0`. A full hedge cancels the spot return at maturity, leaving forward points. This is a simplified maturity calculation, not an observed forward price or a daily mark-to-market. It ignores basis, bid/ask, collateral, margin and changes in exposure; [BIS explains why observed forwards can diverge from covered interest parity](https://www.bis.org/publications/qr-201609/covered-interest-parity-lost-understanding-cross-currency-basis).

The historical backtest instead adds `-h * (spot_return + (rFX-rUSD)/252)` each observed bar. Signals use month-end closes and are applied on the next observed bar; rates in daily carry are shifted one bar. A test checks both and the overlay sign. Month-end close-to-next-close application assumes the month-end close is executable, which is optimistic unless a later execution price is used. The month-end sampler treats the last available observation as month-end, including a partial final month; the diagnostic conservatively excludes the final observed month.

Using the local cached data as available, the post-hoc reference comparison covers 4,691 currency-months through September 2026 and excludes 1,321 with missing daily spot or rates. For full hedges, the median absolute gap is 3.11 bp and the 95th percentile is 17.32 bp per currency-month; the maximum is 152.26 bp. In the 2006–2016 choice period the corresponding values are 3.02 and 17.96 bp (1,188 currency-months); 2017 onward is already seen. These are **gross accounting differences**, not portfolio P&L, statistical significance, transaction costs, or evidence of an edge. The comparison also mixes daily rebalancing and monthly fixed-notional exposure, simple versus compounded spot changes, changing rates and day counts, so it does not isolate a single carry error. Costs, slippage, capacity and market impact are omitted from this diagnostic.

### Benchmarks and limits

- Static 0%, 50% and 100% are transparent reference portfolios; the rate-only vote is a simple carry baseline. [CIBC's currency-management discussion](https://www.cibcassetmanagement.com/email/assets/documents/pdfs/StratActCurrMan_En.pdf) discusses unhedged and 50% benchmarks; none is universally optimal.
- MV60 uses a 60-month regression of EFA returns on currency excess returns, converts coefficients to hedge ratios and clips each to 0–100%. It is a portfolio-risk benchmark in the spirit of [Campbell, Serfaty-de Medeiros and Viceira](https://www.nber.org/system/files/working_papers/w13088/revisions/w13088.rev0.pdf), not a guaranteed constrained minimum: clipping an unconstrained multivariate solution need not solve the jointly constrained problem. It is sensitive to covariance estimates, correlated currencies and fixed weights. The vol cap targets each currency's residual FX volatility, not total portfolio volatility. Its GARCH instability is recorded in the v2 results.
- Rates are monthly 3-month interbank proxies, not observed one-month forwards. Shifting a monthly average to the first day of the next month does **not** establish that the value was actually released then; revisions and publication lags can introduce look-ahead. PPP uses revised, not point-in-time, data despite a two-year lag. Release calendars and real-time vintages are needed before claiming a point-in-time backtest.
- Currency spots can be stale or absent; the historical model forward-fills up to five bars and converts missing FX returns to zero. ETF and FX calendars may differ. The basket uses fixed, normalized weights and an EFA proxy rather than the fund's actual holdings; return aggregation and exposure drift are approximate. The diagnostic excludes observed gaps, but cannot detect stale vendor quotes or validate historical revisions.
- Historical transaction and roll costs are assumptions, not measured fills; stress multipliers are scenarios. No bid/ask forward series, basis, collateral, liquidity or capacity model is available, so no execution or capacity claim follows. The reference diagnostic does not rerun strategy performance or change preregistered verdicts.

To reproduce the audit with the local Windows environment:

```powershell
$env:PYTHONPATH='src;qcore/src;../qengine/src'
../.venv-rigor/Scripts/python.exe scripts/rigor_diagnostics.py
../.venv-rigor/Scripts/python.exe -m pytest -q
```

The diagnostic requires the project's cached FRED, ETF and PPP inputs; those raw data are not committed. Results depend on the cache vintage and coverage.

## SEC methodology and point-in-time boundary (post hoc)

The [January 2016 DDWM 497K](https://www.sec.gov/Archives/edgar/data/1350487/000119312516421050/d106426d497k.htm) is a historical disclosure, not proof of the current mandate or an exact recipe. The full mapping and local copy are in [institutional methodology](research/institutional_methodology.md).

| 2016 disclosure | Implementation and limitation |
|---|---|
| Monthly 0–100% hedge, equally weighted rate, momentum and value signals | Our 0/1 votes, thresholds, month-end schedule and next-bar application are assumptions; not the disclosed full index formula. |
| One-month forward-implied interest differences | Three-month monthly cash-rate proxies; no observed forward bid/ask or calibrated basis. |
| 10/240-business-day spot momentum; spot over 20 days versus latest OECD PPP | Our averages and comparison rules are assumptions; World Bank PPP is revised and its two-year lag does not recover the historical vintage. |
| Index applies published forward rates; fund expects forwards or futures | The historical daily linear carry overlay is not a contract ledger, and fixed exposures ignore holdings drift. |

The [2026 N-CSR accession directory](https://www.sec.gov/Archives/edgar/data/1350487/000121465926007194/) was accessible, but its large report was not independently parsed here. No claim about DDWM positions, current mandate, or trade timing is based on it. A position snapshot alone would not establish executions or the signal rule.

### Availability, provenance, and scenarios

The [Federal Reserve H.10 page](https://www.federalreserve.gov/releases/h10/) states that the prior business week's daily rates are typically released Monday at 4:15 p.m. Eastern, or the next business day after a Monday federal holiday; weekly H.10 publication ceased May 22, 2006 to January 2009. This is the Federal Reserve schedule, not proof of when FRED or another vendor ingested each value. FRED observation dates and the downloaded current CSV do not establish historical release times or revisions. Do not backdate those values to their observations. After the relevant source release and ingestion, calculate the signal at the decision timestamp and use a later independently available execution price. The frozen month-end-close to next-close backtest does not establish this causality.

[release_timing.py](src/fxhedge/release_timing.py) aligns one series of explicitly timestamped historical observations and revisions to timezone-aware decisions. It returns the observation, original release time, effective time, value and source; `release_lag_stress` compares user-selected extra delays (default 0, 1 and 7 calendar days). Missing history remains missing. Inputs must include genuine source/vintage release timestamps and values, including unusual closures; the code does not infer H.10 dates, validate vendor ingestion, or turn a present-day revised download into a historical vintage. Historical rates and World Bank PPP also need their own source-specific release timestamps and real-time values. [OECD](https://www.oecd.org/en/data/insights/data-explainers/2024/06/purchasing-power-parities---frequently-asked-questions-faqs.html) documents multiple PPP estimates and revisions; this does not establish World Bank dissemination dates. No point-in-time strategy rerun or lag-sensitivity performance is claimed without those inputs.

[forward_accounting.py](src/fxhedge/forward_accounting.py) also provides a synthetic maturity stress: `F_basis = F_CIP * (1 + basis_bps/10000 * days/365)`, where positive basis is an annualized premium on USD per foreign-unit forward, not a universal market quote convention. Inverse quotes are converted to USD per foreign unit before applying the same economic shock; the inverse strike is `1/F_basis`. A short forward overlay on initial USD exposure is `h*(F_basis-S_end)/S_start`, added to the spot return. [BIS](https://www.bis.org/publications/qr-201609/covered-interest-parity-lost-understanding-cross-currency-basis) discusses deviations from CIP and balance-sheet constraints; this stress convention and size are ours. The fixture uses fixed notional and maturity settlement; no intraperiod mark, actual forwards, collateral, funding, counterparty, slippage, market impact or capacity. Zero costs are assumed for the fixture, not as an execution estimate. It does not change frozen performance or establish tradability.
