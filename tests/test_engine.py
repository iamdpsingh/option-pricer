from datetime import UTC, datetime

import pytest

from option_pricer.boundary import digest, execute


def calculate(sample, policy):
    for record in sample["records"]:
        record["payload_sha256"] = digest(record["payload"])
    return execute(sample, policy, "researcher", now=datetime(2026, 12, 5, 12, tzinfo=UTC))["data"]


def append_record(sample, policy, payload, source_id=None):
    identity = source_id or "extra-" + str(len(sample["records"]))
    at = payload.get("at", "2026-12-01T12:00:00Z")
    record = {
        "source_id": identity,
        "published_at": at,
        "captured_at": at,
        "rights": "synthetic",
        "archived_publication_proven": False,
        "payload_sha256": digest(payload),
        "payload": payload,
    }
    sample["records"].append(record)
    policy["permitted_sources"].append(identity)
    return record


def test_independent_reference_price_greeks_and_parity(sample, policy):
    d = calculate(sample, policy)["valuations"][0]
    assert float(d["price"]) == pytest.approx(10.450583572185565, abs=1e-8)
    assert d["greeks_or_convergence"]["delta"] == pytest.approx(0.6368306511756191, abs=1e-12)
    assert d["greeks_or_convergence"]["gamma"] == pytest.approx(0.0187620173458469, abs=1e-12)
    assert d["implied_volatility"]["value"] == pytest.approx(0.2, abs=1e-8)
    sample["records"][0]["payload"].update(side="put", market_price=None)
    put = float(calculate(sample, policy)["valuations"][0]["price"])
    import math

    assert float(d["price"]) - put == pytest.approx(100 - 100 * math.exp(-0.05), abs=1e-8)


def test_finite_difference_greeks_independent_oracle():
    from option_pricer.engine import analytical

    h = 0.001
    base = analytical(100, 100, 0.05, 0.01, 0.2, 1, "call")
    up = analytical(100 + h, 100, 0.05, 0.01, 0.2, 1, "call")["price"]
    down = analytical(100 - h, 100, 0.05, 0.01, 0.2, 1, "call")["price"]
    assert base["delta"] == pytest.approx((up - down) / (2 * h), abs=1e-8)
    assert base["gamma"] == pytest.approx((up + down - 2 * base["price"]) / h**2, abs=1e-7)
    vh = 0.00001
    assert base["vega"] == pytest.approx(
        (
            analytical(100, 100, 0.05, 0.01, 0.2 + vh, 1, "call")["price"]
            - analytical(100, 100, 0.05, 0.01, 0.2 - vh, 1, "call")["price"]
        )
        / (2 * vh),
        rel=1e-7,
    )


@pytest.mark.parametrize("side", ["call", "put"])
@pytest.mark.parametrize("boundary", ["expiry", "volatility"])
def test_expiry_and_zero_volatility_limits(sample, policy, side, boundary):
    c = sample["records"][0]["payload"]
    c.update(side=side, market_price=None)
    if boundary == "expiry":
        c["expiry_at"] = c["valuation_at"]
    else:
        c["volatility"] = "0"
    d = calculate(sample, policy)["valuations"][0]
    assert float(d["price"]) >= 0 and d["greeks_or_convergence"]["delta"] is None


def test_tree_convergence_and_american_put_exercise(sample, policy):
    sample["options"].update(method="binomial", tree_steps=400)
    sample["records"][0]["payload"]["market_price"] = None
    european = float(calculate(sample, policy)["valuations"][0]["price"])
    assert european == pytest.approx(10.450583572185565, abs=0.01)
    sample["records"][0]["payload"].update(side="put", style="american")
    american = float(calculate(sample, policy)["valuations"][0]["price"])
    sample["records"][0]["payload"]["style"] = "european"
    put = float(calculate(sample, policy)["valuations"][0]["price"])
    assert american >= put and american > 100 - 100


def test_antithetic_mc_uses_independent_pair_means(sample, policy):
    sample["options"].update(method="monte_carlo", mc_paths=20000, seed=17)
    sample["records"][0]["payload"]["market_price"] = None
    d = calculate(sample, policy)["valuations"][0]
    estimate = d["greeks_or_convergence"]
    assert estimate["independent_antithetic_pairs"] == 10000
    assert abs(float(d["price"]) - 10.450583572185565) < 5 * estimate["standard_error"]
    assert calculate(sample, policy) == calculate(sample, policy)


@pytest.mark.parametrize(
    "field,value",
    [
        ("market_price", "101"),
        ("expiry_at", "2025-01-01T00:00:00Z"),
        ("market_at", "2026-12-02T00:00:00Z"),
        ("style", "american"),
        ("rate", "Infinity"),
        ("day_count", "ACT_360"),
    ],
)
def test_impossible_or_mismatched_contract_rejected(sample, policy, field, value):
    sample["records"][0]["payload"][field] = value
    with pytest.raises(ValueError):
        calculate(sample, policy)


def test_stale_quotes_and_mc_style_or_odd_paths_rejected(sample, policy):
    sample["records"][0]["payload"]["market_at"] = "2026-11-01T00:00:00Z"
    with pytest.raises(ValueError):
        calculate(sample, policy)
    sample["records"][0]["payload"]["market_at"] = "2026-12-01T12:00:00Z"
    sample["options"].update(method="monte_carlo", mc_paths=101)
    with pytest.raises(ValueError):
        calculate(sample, policy)
    sample["options"]["mc_paths"] = 100
    sample["records"][0]["payload"]["style"] = "american"
    with pytest.raises(ValueError):
        calculate(sample, policy)


def test_implied_vol_roundtrip_negative_rates_and_no_bracket():
    from option_pricer.engine import analytical, implied_vol

    for side in ["call", "put"]:
        p = analytical(100, 110, -0.02, 0.01, 0.4, 2, side)["price"]
        assert implied_vol(100, 110, -0.02, 0.01, 2, side, p)["value"] == pytest.approx(
            0.4, abs=1e-8
        )
    with pytest.raises(ValueError):
        implied_vol(100, 100, 0, 0, 0, "call", 1)
    with pytest.raises(ValueError):
        implied_vol(100, 100, 0, 0, 0.0001, "call", 99)


def test_deterministic_tree_zero_vol_and_invalid_probability():
    from option_pricer.engine import binomial

    assert binomial(90, 100, 0.1, 0, 0, 1, "put", "american", 100) == 10
    assert binomial(90, 100, 0.1, 0, 0, 0, "put", "american", 100) == 10
    with pytest.raises(ValueError):
        binomial(100, 100, 1, 0, 0.0001, 1, "call", "european", 1)


def test_previously_available_quote_can_value_at_a_later_decision_clock(sample, policy):
    record = sample["records"][0]
    record["payload"]["market_at"] = "2026-12-01T11:59:00Z"
    record["published_at"] = record["captured_at"] = "2026-12-01T11:59:00Z"
    assert float(calculate(sample, policy)["valuations"][0]["price"]) == pytest.approx(
        10.450583572185565, abs=1e-8
    )


def test_query_cutoff_cannot_backdate_knowledge_at_valuation(sample, policy):
    sample["as_of"] = "2026-12-02T12:00:00Z"
    record = sample["records"][0]
    record["captured_at"] = "2026-12-02T12:00:00Z"
    with pytest.raises(ValueError):
        calculate(sample, policy)
    sample["knowledge_mode"] = "PUBLIC_HISTORY"
    with pytest.raises(ValueError):
        calculate(sample, policy)
    record["archived_publication_proven"] = True
    assert calculate(sample, policy)["valuations"][0]["valuation_at"] == "2026-12-01T12:00:00Z"


def test_crr_retains_nonzero_move_when_exponential_rounds_to_one():
    from option_pricer.engine import binomial

    # A tiny positive volatility previously made u == d and raised ZeroDivisionError.
    assert binomial(100, 90, 0, 0, 1e-18, 1, "call", "european", 100) == pytest.approx(
        10, abs=1e-11
    )


def test_sparse_payoffs_cannot_publish_degenerate_interval(sample, policy):
    sample["options"].update(method="monte_carlo", mc_paths=100)
    sample["records"][0]["payload"].update(strike="300", volatility="0.2", market_price=None)
    out = calculate(sample, policy)["valuations"][0]["greeks_or_convergence"]
    assert out["nonzero_antithetic_pairs"] == 0
    assert out["approximate_95_interval"] is None
    assert out["interval_status"] == "INSUFFICIENT_PAYOFF_VARIATION"


def test_deterministic_payoffs_report_exact_simulation_interval(sample, policy):
    sample["options"].update(method="monte_carlo", mc_paths=100)
    sample["records"][0]["payload"].update(volatility="0", market_price=None)
    out = calculate(sample, policy)["valuations"][0]["greeks_or_convergence"]
    assert out["approximate_95_interval"] == pytest.approx([4.8770575499286] * 2)
    assert out["interval_status"] == "DETERMINISTIC"
