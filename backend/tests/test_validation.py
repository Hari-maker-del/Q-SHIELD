import math

import pytest

from qshield.statistics import binomial_acceptance_probability
from qshield.validation import ATTACKS, STATES, run_validation_suite


def test_threshold_one_matches_all_success_probability():
    f_max = 0.2
    repetitions = 8
    p_equal = (1 + f_max) / 2
    assert binomial_acceptance_probability(f_max, repetitions, 1.0) == pytest.approx(p_equal ** repetitions)


def test_majority_threshold_binomial_tail():
    # For p=0.5 and n=3, P[X >= 2] = 0.5.
    assert binomial_acceptance_probability(0.0, 3, 2 / 3) == pytest.approx(0.5)


def test_fidelity_one_always_passes():
    assert binomial_acceptance_probability(1.0, 64, 0.9) == 1.0


@pytest.mark.parametrize(
    "fidelity,repetitions,threshold",
    [(-0.1, 10, 0.9), (1.1, 10, 0.9), (0.2, 0, 0.9), (0.2, 10, 0.5)],
)
def test_binomial_probability_rejects_invalid_inputs(fidelity, repetitions, threshold):
    with pytest.raises(ValueError):
        binomial_acceptance_probability(fidelity, repetitions, threshold)


def test_phase6_matrix_covers_all_states_and_attack_models():
    report = run_validation_suite(
        trials=20, seed=1234, verification_repetitions=8,
        acceptance_threshold=0.75, protocol_repeats=1,
    )
    attack_rows = report["attack_matrix"]
    assert {row["state"] for row in attack_rows} == set(STATES)
    assert {row["attack"] for row in attack_rows} == set(ATTACKS)
    assert len(attack_rows) == 6 * 8 + 6 * 2
    assert report["metadata"]["protocol_case_count"] == len(report["protocol_matrix"])
    assert len(report["protocol_matrix"]) == 6 * (1 + 6 * 3 + 2)
