# Option Pricer

Build a standalone derivatives pricing and risk-analysis product with explicitly scoped model assumptions and reusable pricing interfaces.

**Independent standalone product** `QSP-02`. Repository: [option-pricer](https://github.com/iamdpsingh/option-pricer). Implementation status: **IN PROGRESS**. An independently runnable offline domain engine, strict library/CLI contracts, original financial reference tests and private research workspace are implemented. Full standalone acceptance remains open.

## Scope and independent use

Start with independently verified European vanilla analytical pricing and bracketed implied-volatility inversion. Expand through an explicitly tested tree/PDE/Monte Carlo path for supported exercise/payoff types, then calibrated surfaces and scenario comparison. Model scope must be explicit; unsupported American/path-dependent products cannot silently use European assumptions.

The product owns its source, data/model/run manifests, configuration, tests, releases and private state. It must be usable without ArthaVenture or another platform checkout. Other applications may consume explicitly versioned outputs or opt-in interfaces. Reuse targets do not own the product name or define its scope.

## Inputs and outputs

Inputs: Versioned contract terms (style, payoff, strike, expiry, multiplier, exercise/settlement); spot/forward, rates/dividends and currency/day-count/compounding conventions; volatility surface or declared stochastic model parameters; timestamped market/calibration snapshots.

Outputs: Model-labeled price, Greeks, implied volatility, scenario/sensitivity grids and calibration residuals, with units, conventions, convergence/error diagnostics, provenance and reproducible model artifacts.

## Engineering and implementation plan

Read [project plan](docs/PROJECT_PLAN.md), [proposed contracts](docs/CONTRACTS.md), [roadmap](docs/ROADMAP.md), [agent instructions](AGENTS.md), [contribution protocol](CONTRIBUTING.md) and [security boundaries](SECURITY.md). Shared details and component mappings live in [financial-platform-context](https://github.com/iamdpsingh/financial-platform-context).

The Python library, CLI, JSON schemas and locked environment are adopted for local offline research. Live provider, empirical production/model qualification and deployment remain open. The full advanced scope remains required; a thin demo or wrapper does not close standalone acceptance.

## Documentation checks

```sh
python3 tools/validate_docs.py
git diff --check
```

## Next implementation task

Calibrated volatility surfaces, PDE solver, path-dependent payoffs, full contract settlement/multiplier conventions, broader empirical calibration and licensed market snapshots.

## Owner and license

Maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/). [MIT License](LICENSE) covers original code/documentation; third-party data/models/libraries retain their own terms.

## Run independently

```sh
uv sync --locked --python 3.12
uv run --locked option-pricer run --file examples/request.json --policy examples/policy.json --principal researcher --format markdown
```

European Black–Scholes–Merton prices/Greeks and bracketed implied volatility; European/American CRR trees; seeded antithetic European Monte Carlo with independent-pair sampling error. ACT/365 and continuous rates/dividends are explicit. Scientific model estimates declare limitations; passing mechanics is not evidence of investment returns. Examples are original synthetic software fixtures. See [runtime contracts](docs/RUNTIME.md).

## Durable private runs

Formal platform component **93**; alias QSP-02. [Workspace guide](docs/WORKSPACE.md) covers private run history, actor-bound idempotency, integrity verification, retention/purge and signed backup/restore. [Current acceptance and remaining work](docs/FINTECH_ACCEPTANCE.md) distinguishes passing local checks from full-product qualification.
