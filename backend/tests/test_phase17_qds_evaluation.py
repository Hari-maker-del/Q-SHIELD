import pytest

from qshield.phase17_qds_evaluation import (
    _run_control_attack,
    run_qds_adversarial_evaluation,
    wilson_interval,
)


@pytest.mark.parametrize(
    "attack,expected_reason",
    [
        ("replay", "replayed_session"),
        ("impersonation", "transcript_authentication_failed"),
        ("unauthorized_verification", "unauthorized_verifier"),
        ("transcript_tamper", "transcript_authentication_failed"),
    ],
)
def test_control_plane_attacks_are_rejected_by_their_specific_guard(attack, expected_reason):
    result = _run_control_attack(attack, seed=51, trial=1)
    assert result["accepted"] is False
    assert result["reason"] == expected_reason


def test_wilson_interval_is_bounded_and_contains_observed_rate():
    interval = wilson_interval(7, 10)
    assert 0 <= interval[0] <= 0.7 <= interval[1] <= 1


def test_phase17_keeps_quantum_and_control_attack_populations_separate():
    result = run_qds_adversarial_evaluation(
        states=["X+"],
        channel_attacks=["bit_flip"],
        control_attacks=["replay", "impersonation"],
        stages=["alice_to_bob"],
        runs_per_scenario=2,
        security_parameter=2,
        seed=91,
    )
    assert result["phase"] == 17
    assert result["honest_baseline"]["trials"] == 2
    assert result["quantum_channel_attacks"]["trials"] == 2
    assert result["classical_control_attacks"]["trials"] == 4
    assert result["classical_control_attacks"]["bypass_count"] == 0
    assert result["quantum_channel_attacks"]["scenarios"][0]["attack"] == "bit_flip"
    assert "false_rejection_rate_wilson_95ci" in result["honest_baseline"]
    assert "false_acceptance_rate_wilson_95ci" in result["quantum_channel_attacks"]


def test_phase17_preserves_state_invariant_pauli_attack_as_a_negative_control():
    result = run_qds_adversarial_evaluation(
        states=["X+"], channel_attacks=["bit_flip"],
        control_attacks=["replay"], stages=["alice_to_bob"],
        runs_per_scenario=1, security_parameter=2, seed=93,
    )
    # X|X+> = |X+>: a state-preserving operation is not evidence of tampering.
    assert result["quantum_channel_attacks"]["accepted"] == 1
    assert result["classical_control_attacks"]["rejected"] == 1


@pytest.mark.parametrize(
    "kwargs",
    [
        {"states": ["invalid"]},
        {"channel_attacks": ["replay"]},
        {"control_attacks": ["bit_flip"]},
        {"stages": ["invalid"]},
        {"runs_per_scenario": 0},
        {"security_parameter": 17},
        {"measurement_basis": "W"},
    ],
)
def test_phase17_rejects_invalid_evaluation_configuration(kwargs):
    with pytest.raises(ValueError):
        run_qds_adversarial_evaluation(**kwargs)


def test_phase17_rejects_excessive_trial_matrix():
    with pytest.raises(ValueError, match="5,000"):
        run_qds_adversarial_evaluation(
            states=["Z+", "Z-", "X+", "X-", "Y+", "Y-"],
            channel_attacks=["bit_flip", "phase_flip", "depolarizing"],
            control_attacks=["replay"], stages=["alice_to_bob", "bob_to_trent", "trent_to_bob"],
            runs_per_scenario=100, security_parameter=1,
        )
