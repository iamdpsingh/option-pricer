# QSP-02 - Option Pricer

Status: CONFIRMED project direction, 2026-12-05. Implementation: IN_PROGRESS; see RUNTIME.md and FINTECH_ACCEPTANCE.md for the adopted scope. Detailed algorithms, deployment and interfaces below are requirements/proposals to adopt through authorized implementation, not evidence that they exist.

## Purpose and full standalone behavior

Build a standalone derivatives pricing and risk-analysis product with explicitly scoped model assumptions and reusable pricing interfaces.

Start with independently verified European vanilla analytical pricing and bracketed implied-volatility inversion. Expand through an explicitly tested tree/PDE/Monte Carlo path for supported exercise/payoff types, then calibrated surfaces and scenario comparison. Model scope must be explicit; unsupported American/path-dependent products cannot silently use European assumptions.

## Inputs

Versioned contract terms (style, payoff, strike, expiry, multiplier, exercise/settlement); spot/forward, rates/dividends and currency/day-count/compounding conventions; volatility surface or declared stochastic model parameters; timestamped market/calibration snapshots.

## Outputs and ownership

Model-labeled price, Greeks, implied volatility, scenario/sensitivity grids and calibration residuals, with units, conventions, convergence/error diagnostics, provenance and reproducible model artifacts.

Own the project's state and release lifecycle here. Related original component responsibilities: 28, 27, 25, 80. These mappings are reuse opportunities and traceability, not verified runtime dependencies. Inspect actual source pins/exports/tests before choosing reuse/adapt/extend/refactor/replace. New independent capability must satisfy this project's scope; existing upstream limitations are tracked gaps. Maintain neutral identities and optional consumer adapters; do not duplicate or mutate another project's canonical ledger/model registry without an adopted ownership/migration decision.

## Failure and control behavior

Reject inconsistent units/dates/currencies, negative time-to-expiry, invalid quotes, arbitrage-bound violations, unbracketed implied volatility and failed calibration/convergence. Handle zero-expiry/zero-volatility limits explicitly; unstable Greeks and stale source inputs must remain visible.

Money uses exact decimal strings across boundaries or explicitly contracted integer ticks/minor units internally. Scientific calculations declare independent reference tolerances and rounding/error behavior. Preserve aware UTC event/publication/capture/effective/revision times and explicit exchange/display zones. Apply authorization, data rights and cutoff filtering before retrieval, calculations, caches and model context. No unknown permission/integrity/stale-risk state grants action authority. Default to offline research/simulation; actual live activity requires separate operator authorization and qualification.

## Observable acceptance

1. Analytical reference values, put-call parity, monotonicity/convexity and no-arbitrage bounds pass predeclared tolerances over normal and boundary cases.
2. Finite-difference Greeks independently agree where differentiable; tree/Monte Carlo convergence and error estimates are reported rather than hidden.
3. Price-to-implied-volatility round trips use independent brackets and reject impossible prices; initial/final calibration data and residuals are preserved.
4. A contract style/model/convention mismatch or future/stale quote cannot produce an unlabeled valid price.

Also require independent installation/use, an appropriate usable research/report surface, versioned schemas and compatibility/migration fixtures, reproducible environment/data/code/model manifests, original offline fixtures and deterministic clocks, functional/failure/permission/temporal/recovery tests, predeclared empirical qualification where applicable, and measured workload-specific performance/cost limits. Security, privacy, rights, retention, observability, backup/restore and release/rollback procedures require real evidence before production readiness.

## First bounded task

Define a versioned European vanilla contract and implement analytical prices plus an independent parity/boundary/finite-difference reference suite.

Read the relevant central source/card/contracts and inspect actual examples/tests. Write inputs, outputs, files, assumptions, failure semantics, independent acceptance cases, source SHA and exact check commands before implementing. Record evidence, preserve failed candidates/checks and leave one next actionable task. Do not invent test counts or reduce full scope to this first task.
