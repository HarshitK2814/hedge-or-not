# Execution ledger

Plan: ../.plans/2026-12-01-fx-contribution-plan.md; matching programme spec and
candidate assessment read. Base ec984ea. Branch research/fx-delay-contribution.

- Setup: existing preregistrations/archives preserved; untracked forward_proxy_gap.csv
  SHA256 9416088b3b435e2998612abf18d248016ce04f3a79df87f2a50c06634e3674be.
- Baseline: default Python cannot collect qengine.lookahead; established
  ../.venv-rigor with PYTHONPATH=src;qcore/src;qengine/src passes 42 tests.
- Ruling: execute inline because no subagent dispatch tool exists; use a separate
  read-only CLI review at finish. No claim of subagent implementation.
- Ruling: use named branch in requested checkout; preserve cached inputs and
  untracked artifact in place. No destructive workspace operation.
- Ruling: preserve both equity-only and FX-only valuation dates in union calendar;
  original equity alignment dropped marks. Exact changes documented in protocol.
- Task 1: protocol/config frozen before grid computation at a41e013.
- Tasks 2–4: computed all 40 cases on 124 common months; first offline rerun
  matched every output hash. 58 tests passed (P6 and vendored qcore).
- Independent read-only review supplied by user: important endpoint-bootstrap
  bias, omitted daily-notional resizing trades/costs, and hindsight 2015 weights.
  Accepted all three. Frozen protocol/config unchanged; implementation corrected
  to standard circular bootstrap, internal-gap policy kept separate; captions,
  report and manifest clarify synthetic daily resets and hindsight exposures.
- Regression: circular-continuation test failed before fix (276/800 mismatches),
  then passed after fix; 100,000-draw uniform-marginal check added.
- Corrected full rerun: 124 common months, 40 cases, no missing months or
  fallbacks. All primary bands still cross zero; zero risk-order reversals.
  Every output hash and manifest matched a second corrected offline run.
- Final suite: 59 passed in tests + vendored qcore/tests; no vendored qengine
  test directory exists. git diff --check clean; all three PNG figures inspected.
- Review scope: user's independent review supplied the three material findings
  above; all addressed and tested. Additional read-only CLI review was attempted
  but could not read local files under its sandbox; it supplied no review verdict
  and is not counted as successful independent review. Local post-fix self-review
  checked each supplied finding, counts, provenance and protocol compliance.
- Preserved: original preregistrations and archived results have no diff;
  forward_proxy_gap.csv still has the original SHA256 above and remains untracked.
- Tasks 1–5 complete, subject to final commit/push verification recorded in Git.
