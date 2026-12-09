"""Convention-explicit European/CRR/Monte Carlo pricing and bracketed implied volatility."""

from __future__ import annotations

import math
import random
import statistics
from typing import Annotated, Literal

from pydantic import Field

from .boundary import Currency, Identifier, Model, Money, Nonnegative, Positive, Timestamp

PROJECT_ID = "QSP-02"


class Contract(Model):
    contract: Identifier
    style: Literal["european", "american"]
    side: Literal["call", "put"]
    currency: Currency
    valuation_at: Timestamp
    expiry_at: Timestamp
    market_at: Timestamp
    day_count: Literal["ACT_365"]
    spot: Positive
    strike: Positive
    rate: Annotated[Money, Field(ge=-1, le=1)]
    dividend_yield: Annotated[Money, Field(ge=-1, le=1)]
    volatility: Annotated[Nonnegative, Field(le=5)]
    market_price: Nonnegative | None = None


class Options(Model):
    method: Literal["analytical", "binomial", "monte_carlo"] = "analytical"
    tree_steps: Annotated[int, Field(ge=1, le=1500)] = 400
    mc_paths: Annotated[int, Field(ge=100, le=200000)] = 20000
    seed: Annotated[int, Field(ge=0, le=2**31 - 1)] = 7
    max_market_age_seconds: Annotated[int, Field(ge=0, le=86400 * 31)] = 3600
    implied_volatility: bool = True


def payload_schema():
    return Contract.model_json_schema()


def normal(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def analytical(spot, strike, rate, dividend, volatility, years, side):
    """Price estimate and derivatives per unit parameter; no hidden percentage scaling."""
    if years < 0 or years > 50 or min(spot, strike) <= 0 or not 0 <= volatility <= 5:
        raise ValueError("Unsupported contract/model domain")
    ds, dq = math.exp(-rate * years), math.exp(-dividend * years)
    if years == 0 or volatility == 0:
        forward_intrinsic = (spot * dq - strike * ds) * (1 if side == "call" else -1)
        return {
            "price": max(0.0, forward_intrinsic),
            "delta": None,
            "gamma": None,
            "vega": None,
            "theta_per_year": None,
            "rho": None,
            "boundary_greeks_unavailable": True,
        }
    root = math.sqrt(years)
    d1 = (math.log(spot / strike) + (rate - dividend + volatility * volatility / 2) * years) / (
        volatility * root
    )
    d2 = d1 - volatility * root
    density = math.exp(-d1 * d1 / 2) / math.sqrt(2 * math.pi)
    if side == "call":
        price = spot * dq * normal(d1) - strike * ds * normal(d2)
        delta = dq * normal(d1)
        theta = (
            -spot * dq * density * volatility / (2 * root)
            - rate * strike * ds * normal(d2)
            + dividend * spot * dq * normal(d1)
        )
        rho = strike * years * ds * normal(d2)
    else:
        price = strike * ds * normal(-d2) - spot * dq * normal(-d1)
        delta = dq * (normal(d1) - 1)
        theta = (
            -spot * dq * density * volatility / (2 * root)
            + rate * strike * ds * normal(-d2)
            - dividend * spot * dq * normal(-d1)
        )
        rho = -strike * years * ds * normal(-d2)
    return {
        "price": max(0.0, price),
        "delta": delta,
        "gamma": dq * density / (spot * volatility * root),
        "vega": spot * dq * density * root,
        "theta_per_year": theta,
        "rho": rho,
        "boundary_greeks_unavailable": False,
    }


def implied_vol(spot, strike, rate, dividend, years, side, market):
    if years <= 0:
        raise ValueError("Implied volatility requires positive time")
    low_price = analytical(spot, strike, rate, dividend, 0, years, side)["price"]
    upper = (
        spot * math.exp(-dividend * years) if side == "call" else strike * math.exp(-rate * years)
    )
    tolerance = 1e-10 * max(1.0, spot, strike)
    if market < low_price - tolerance or market >= upper:
        raise ValueError("Market price violates European no-arbitrage bounds")
    if abs(market - low_price) <= tolerance:
        return {"value": 0.0, "iterations": 0, "price_residual": market - low_price}
    low, high = 0.0, 5.0
    if analytical(spot, strike, rate, dividend, high, years, side)["price"] < market:
        raise ValueError("Implied volatility not bracketed in supported 0-5 range")
    for iteration in range(1, 161):
        mid = (low + high) / 2
        residual = analytical(spot, strike, rate, dividend, mid, years, side)["price"] - market
        if abs(residual) <= tolerance:
            return {"value": mid, "iterations": iteration, "price_residual": residual}
        if residual < 0:
            low = mid
        else:
            high = mid
    raise ValueError("Implied volatility did not converge")


def binomial(spot, strike, rate, dividend, volatility, years, side, style, steps):
    if years == 0 or volatility == 0:
        if style == "american" and years > 0 and volatility == 0:
            # Evaluate exercise at every declared grid time for a deterministic path.
            return max(
                math.exp(-rate * years * j / steps)
                * max(
                    (spot * math.exp((rate - dividend) * years * j / steps) - strike)
                    * (1 if side == "call" else -1),
                    0.0,
                )
                for j in range(steps + 1)
            )
        return analytical(spot, strike, rate, dividend, volatility, years, side)["price"]
    dt = years / steps
    log_up = volatility * math.sqrt(dt)
    # Algebraically equivalent CRR formula, without subtracting numbers near one.
    probability = math.expm1((rate - dividend) * dt + log_up) / math.expm1(2 * log_up)
    if not 0 <= probability <= 1:
        raise ValueError("CRR probability outside [0,1]; refine grid or change model")
    sign = 1 if side == "call" else -1
    values = [
        max(sign * (spot * math.exp(log_up * (2 * j - steps)) - strike), 0.0)
        for j in range(steps + 1)
    ]
    discount = math.exp(-rate * dt)
    for n in range(steps - 1, -1, -1):
        for j in range(n + 1):
            continuation = discount * ((1 - probability) * values[j] + probability * values[j + 1])
            exercise = max(sign * (spot * math.exp(log_up * (2 * j - n)) - strike), 0.0)
            values[j] = max(continuation, exercise) if style == "american" else continuation
    return values[0]


def monte_carlo(spot, strike, rate, dividend, volatility, years, side, paths, seed):
    if paths % 2:
        raise ValueError("Antithetic Monte Carlo needs an even path count")
    rng = random.Random(seed)
    pair_means = []
    sign = 1 if side == "call" else -1
    drift = (rate - dividend - volatility * volatility / 2) * years
    scale = volatility * math.sqrt(years)
    discount = math.exp(-rate * years)
    for _ in range(paths // 2):
        z = rng.gauss(0, 1)
        a = max(sign * (spot * math.exp(drift + scale * z) - strike), 0.0)
        b = max(sign * (spot * math.exp(drift - scale * z) - strike), 0.0)
        pair_means.append((a + b) * discount / 2)
    mean = statistics.mean(pair_means)
    stderr = statistics.stdev(pair_means) / math.sqrt(len(pair_means))
    nonzero = sum(value > 0 for value in pair_means)
    deterministic = years == 0 or volatility == 0
    interval_available = deterministic or (nonzero >= 30 and stderr > 0)
    return {
        "price": mean,
        "standard_error": stderr,
        "nonzero_antithetic_pairs": nonzero,
        "interval_status": (
            "DETERMINISTIC"
            if deterministic
            else "APPROXIMATE"
            if interval_available
            else "INSUFFICIENT_PAYOFF_VARIATION"
        ),
        "approximate_95_interval": (
            [max(0.0, mean - 1.96 * stderr), mean + 1.96 * stderr] if interval_available else None
        ),
        "independent_antithetic_pairs": len(pair_means),
        "paths": paths,
        "seed": seed,
    }


def analyze(records, raw_options, as_of, *, knowledge_mode="SYSTEM_KNOWN"):
    options = Options.model_validate(raw_options)
    work = (
        options.tree_steps**2
        if options.method == "binomial"
        else options.mc_paths
        if options.method == "monte_carlo"
        else 1
    )
    if len(records) > 40 or len(records) * work > 2_500_000:
        raise ValueError("Pricing work budget exceeded")
    results = []
    seen = set()
    for record in records:
        c = Contract.model_validate(record.payload)
        if c.contract in seen:
            raise ValueError("Duplicate contract in valuation snapshot")
        seen.add(c.contract)
        if (
            c.expiry_at < c.valuation_at
            or c.market_at > c.valuation_at
            or c.valuation_at > as_of
            or record.published_at > c.valuation_at
            or c.market_at > record.published_at
        ):
            raise ValueError("Contract/market/availability clock conflict")
        if record.captured_at > c.valuation_at and (
            knowledge_mode != "PUBLIC_HISTORY" or not record.archived_publication_proven
        ):
            raise ValueError("Late capture requires explicit reconstructed public-history evidence")
        if (c.valuation_at - c.market_at).total_seconds() > options.max_market_age_seconds:
            raise ValueError("Stale pricing snapshot")
        years = (c.expiry_at - c.valuation_at).total_seconds() / (365 * 86400)
        if years > 50:
            raise ValueError("Expiry exceeds declared model horizon")
        args = [
            float(c.spot),
            float(c.strike),
            float(c.rate),
            float(c.dividend_yield),
            float(c.volatility),
            years,
            c.side,
        ]
        details = {}
        if options.method == "analytical":
            if c.style != "european":
                raise ValueError("Analytical implementation supports European vanilla only")
            details = analytical(*args)
            price = details.pop("price")
        elif options.method == "binomial":
            price = binomial(*args, c.style, options.tree_steps)
            details = {"tree_steps": options.tree_steps, "exercise_style": c.style}
        else:
            if c.style != "european":
                raise ValueError("Terminal Monte Carlo does not model American exercise")
            details = monte_carlo(*args, options.mc_paths, options.seed)
            price = details.pop("price")
        if not math.isfinite(price) or price < 0:
            raise ValueError("Invalid model output")
        iv = None
        if c.market_price is not None and options.implied_volatility:
            if c.style != "european":
                raise ValueError("European implied volatility cannot invert an American quote")
            iv = implied_vol(
                args[0], args[1], args[2], args[3], years, c.side, float(c.market_price)
            )
        results.append(
            {
                "contract": c.contract,
                "valuation_at": c.valuation_at,
                "market_at": c.market_at,
                "currency": c.currency,
                "model": options.method,
                "style": c.style,
                "year_fraction": years,
                "day_count": c.day_count,
                "price": format(price, ".17g"),
                "greeks_or_convergence": details,
                "implied_volatility": iv,
                "source_id": record.source_id,
            }
        )
    return {
        "valuations": results,
        "numeric_convention": "binary64 model estimates; monetary estimates serialized decimal strings",
        "reference_absolute_tolerance": "0.00000001",
        "valuation_scope": "vanilla single-asset contracts under declared continuous rates/yield",
    }, [
        "Model estimates are not executable quotes; calibration and market-quality qualification are separate.",
        "Monte Carlo intervals are approximate and use independent pair means; binomial convergence must be assessed at multiple grids.",
    ]
