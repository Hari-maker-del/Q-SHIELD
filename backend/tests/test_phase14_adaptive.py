import pytest
from qshield.phase14_adaptive import run_adaptive_defense


def test_phase14_adaptive_policy_is_reproducible_and_held_out():
    args = dict(thresholds=[0.7, 0.9], training_seeds=[101, 102],
                holdout_seeds=[201, 202], attacks=["bit_flip", "replay"],
                states=["X+"], measurement_bases=["X"], stages=["alice_to_bob"],
                runs_per_scenario=1, verification_repetitions=8)
    first = run_adaptive_defense(**args)
    second = run_adaptive_defense(**args)
    assert first == second
    assert first["phase"] == 14
    assert first["configuration"]["holdout_is_disjoint"] is True
    assert set(first["training"]["adaptive_thresholds"]) == {"bit_flip", "replay"}
    assert 0 <= first["holdout"]["adaptive_policy"]["utility_cost"] <= 4


def test_phase14_rejects_overlapping_seeds_and_bad_thresholds():
    with pytest.raises(ValueError):
        run_adaptive_defense(thresholds=[0.5, 0.9])
    with pytest.raises(ValueError):
        run_adaptive_defense(training_seeds=[1, 2], holdout_seeds=[2, 3])
