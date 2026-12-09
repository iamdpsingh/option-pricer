# Proposed contracts - Option Pricer

Status: full product contract direction retained; the supported local v1 subset is adopted and documented in RUNTIME.md. Unsupported planned capabilities remain tracked gaps.

Inputs: Versioned contract terms (style, payoff, strike, expiry, multiplier, exercise/settlement); spot/forward, rates/dividends and currency/day-count/compounding conventions; volatility surface or declared stochastic model parameters; timestamped market/calibration snapshots.

Outputs: Model-labeled price, Greeks, implied volatility, scenario/sensitivity grids and calibration residuals, with units, conventions, convergence/error diagnostics, provenance and reproducible model artifacts.

Use explicit major versions and stable instrument/entity/source/run identifiers. Preserve source permissions/rights, snapshot and publication/capture/effective/revision cutoffs, units/currency and quality/freshness/coverage. Financial transport uses exact decimal strings; reject nonfinite/malformed/ambiguous values. Model/scientific estimates declare conventions, uncertainty, tolerances and input lineage. Unknown fields/versions and partial coverage have explicit behavior.

Record raw/input/config/code/model hashes and independently reproducible run outputs. A source hash proves consistency, not external truth. Distinguish observations, estimates, assumptions and simulation results. Retry/idempotency/ordering/checkpoint/rollback rules must be specified before stateful implementation. Do not share writable sibling databases or import developer absolute paths. Keep policy/identity and untrusted research data separate.

Reusable-component integration is opt-in: producer, consumer, tested release, schema/units/time/identity/rights mapping, allowed loss, failure behavior, migration and rollback must be explicit and tested with actual producer/consumer runs. Existing MDP/local-analysis/captured-fact contracts may inform a future adapter, but no automatic semantic equivalence or dependency is assumed. Outputs cannot grant execution permission.

## Simulation interval status

The European Monte Carlo output keeps the sample price and standard error. Check `interval_status` before using `approximate_95_interval`, which can now be null. `DETERMINISTIC` represents zero volatility or immediate expiry and returns a point interval. `APPROXIMATE` represents an asymptotic interval from independent antithetic pair means. `INSUFFICIENT_PAYOFF_VARIATION` means fewer than 30 nonzero pair means or zero sample standard error on a stochastic contract. A zero sample estimate in this state does not establish a zero theoretical value. Use the analytical method for a European benchmark and report the sample limitation. The 30-pair diagnostic is a heuristic rather than a coverage guarantee.

The binomial calculation uses `expm1` for the CRR probability so small positive volatility does not collapse the up/down difference during subtraction. Unsupported risk-neutral probabilities still fail. Run `uv run --locked pytest tests/test_engine.py` to verify the small-volatility boundary, rare payoffs, deterministic cases, and the existing analytical benchmarks. Independent market surface calibration remains open.
