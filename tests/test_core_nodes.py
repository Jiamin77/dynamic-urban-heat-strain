"""Regression checks for node-specific exposure and recovery outputs."""

import itertools

import pytest

from src.run_simulation import Config, run_case, summarize


@pytest.fixture(scope="module")
def case():
    """Run one reference profile for both node checks."""
    cfg = Config()
    return cfg, run_case("sun_then_shade", 25, 1.2, cfg)


@pytest.mark.parametrize("node", ["head", "pelvis"])
def test_node_baseline_and_summary(case, node):
    cfg, rows = case
    summary = summarize(rows, cfg)
    core = f"{node}_core_c"
    delta = f"{node}_core_delta_c"
    baseline = rows[0][core]
    assert summary[f"initial_{core}"] == baseline
    assert rows[0][delta] == 0
    for row in rows:
        assert row[delta] == pytest.approx(row[core] - baseline)
    exposure = rows[1 : cfg.duration_min + 1]
    assert summary[f"peak_{delta}"] == max(row[delta] for row in exposure)
    assert summary[f"final_{delta}"] == exposure[-1][delta]
    clipped = [0, *(max(0, row[delta]) for row in exposure)]
    integral = sum((a + b) / 2 for a, b in itertools.pairwise(clipped))
    key = (
        "positive_core_integral_c_min"
        if node == "head"
        else "positive_pelvis_core_integral_c_min"
    )
    assert summary[key] == pytest.approx(integral)
    assert summary[f"recovery_end_{delta}"] == rows[-1][delta]


def test_nodes_have_distinct_initial_temperatures(case):
    _, rows = case
    assert rows[0]["head_core_c"] != rows[0]["pelvis_core_c"]
