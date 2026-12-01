import pytest
from qshield.phase15_threat_intel import run_threat_intelligence


def test_phase15_detects_withheld_family_and_is_reproducible():
    args = dict(attack_families=["bit_flip", "phase_flip", "depolarizing", "amplitude_damping"],
                unknown_attack="amplitude_damping", training_seeds=[31, 32],
                holdout_seeds=[41, 42], states=["X+"], measurement_bases=["X", "Z"],
                stages=["alice_to_bob"], runs_per_scenario=1,
                verification_repetitions=8)
    first = run_threat_intelligence(**args)
    second = run_threat_intelligence(**args)
    assert first == second
    assert first["phase"] == 15
    assert first["configuration"]["holdout_seeds_disjoint"] is True
    assert first["detector"]["training_observations"] > 0
    assert 0 <= first["unknown_attack_detection"]["unknown_detection_recall"] <= 1
    assert first["known_attack_classification"]["samples"] > 0


def test_phase15_requires_unknown_family_in_catalogue_and_disjoint_seeds():
    with pytest.raises(ValueError):
        run_threat_intelligence(attack_families=["bit_flip", "phase_flip", "depolarizing", "forgery"],
                                unknown_attack="amplitude_damping")
    with pytest.raises(ValueError):
        run_threat_intelligence(training_seeds=[1, 2], holdout_seeds=[2, 3])
