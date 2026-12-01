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
- Task 1: protocol/config frozen before grid computation. Tasks 2–5 pending.
