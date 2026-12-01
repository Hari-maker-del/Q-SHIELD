import pytest

from qshield.phase12_evaluation import run_security_evaluation


def test_phase12_honest_and_attacked_metrics_are_bounded():
    result = run_security_evaluation(
        states=["X+"], measurement_bases=["X"],
        attacks=["bit_flip", "replay"], stages=["alice_to_bob"],
        runs_per_scenario=2, verification_repetitions=16, seed=91,
    )
    assert result["phase"] == 12
    assert result["honest_baseline"]["trials"] == 2
    assert result["honest_baseline"]["false_rejection_rate"] == 0
    assert result["attacked_population"]["trials"] == 4
    assert 0 <= result["attacked_population"]["false_acceptance_rate"] <= 1
    assert len(result["attacked_population"]["false_acceptance_rate_wilson_95ci"]) == 2


def test_phase12_replay_guard_has_zero_false_accepts():
    result = run_security_evaluation(
        states=["Z+"], measurement_bases=["Z"], attacks=["replay"],
        stages=["alice_to_bob"], runs_per_scenario=3,
        verification_repetitions=8, seed=7,
    )
    assert result["attacked_population"]["false_acceptance_count"] == 0
    assert result["scenario_results"][0]["stage"] == "authentication"


def test_phase12_rejects_invalid_configuration():
    with pytest.raises(ValueError):
        run_security_evaluation(states=["bad"])
    with pytest.raises(ValueError):
        run_security_evaluation(runs_per_scenario=101)
