# Option Pricer

Build a standalone derivatives pricing and risk-analysis product with explicitly scoped model assumptions and reusable pricing interfaces.

**Independent standalone product** `QSP-02`. Repository: [option-pricer](https://github.com/iamdpsingh/option-pricer). Implementation status: **NOT STARTED**; this initial repository contains the project specification and documentation checks, not a runnable finance engine or a passing financial/model evaluation.

## Scope and independent use

Start with independently verified European vanilla analytical pricing and bracketed implied-volatility inversion. Expand through an explicitly tested tree/PDE/Monte Carlo path for supported exercise/payoff types, then calibrated surfaces and scenario comparison. Model scope must be explicit; unsupported American/path-dependent products cannot silently use European assumptions.

The product owns its source, data/model/run manifests, configuration, tests, releases and private state. It must be usable without ArthaVenture or another platform checkout. Other applications may consume explicitly versioned outputs or opt-in interfaces. Reuse targets do not own the product name or define its scope.

## Inputs and outputs

Inputs: Versioned contract terms (style, payoff, strike, expiry, multiplier, exercise/settlement); spot/forward, rates/dividends and currency/day-count/compounding conventions; volatility surface or declared stochastic model parameters; timestamped market/calibration snapshots.

Outputs: Model-labeled price, Greeks, implied volatility, scenario/sensitivity grids and calibration residuals, with units, conventions, convergence/error diagnostics, provenance and reproducible model artifacts.

## Engineering and implementation plan

Read [project plan](docs/PROJECT_PLAN.md), [proposed contracts](docs/CONTRACTS.md), [roadmap](docs/ROADMAP.md), [agent instructions](AGENTS.md), [contribution protocol](CONTRIBUTING.md) and [security boundaries](SECURITY.md). Shared details and component mappings live in [financial-platform-context](https://github.com/iamdpsingh/financial-platform-context).

No runtime SDK/API, dependency lock, provider, model artifact, benchmark, live trade or production deployment is claimed. Choose and test implementation technology in a bounded implementation task. The full advanced scope remains required; a thin demo or wrapper does not close standalone acceptance.

## Documentation checks

```sh
python3 tools/validate_docs.py
git diff --check
```

## Next implementation task

Define a versioned European vanilla contract and implement analytical prices plus an independent parity/boundary/finite-difference reference suite.

## Owner and license

Maintained by **Dhruv Pratap Singh**. [GitHub](https://github.com/iamdpsingh) · [LinkedIn](https://in.linkedin.com/in/dhruvpratapsingh30) · [Portfolio](https://iamdpsingh.vercel.app/). [MIT License](LICENSE) covers original code/documentation; third-party data/models/libraries retain their own terms.
