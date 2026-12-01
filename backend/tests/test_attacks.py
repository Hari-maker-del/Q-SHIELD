import pytest

from qshield.attacks import ATTACKS, run_attack


@pytest.mark.parametrize("attack", ATTACKS)
def test_attack_result_schema_and_ranges(attack):
    result = run_attack(attack, state_label="Y+", trials=100, strength=0.4, seed=21)
    assert result["attack"] == attack
    assert result["trials"] == 100
    assert 0 <= result["detection_rate"] <= 1
    assert 0 <= result["false_positive_rate"] <= 1
    assert 0 <= result["attack_success_rate"] <= 1
    assert len(result["detection_rate_95ci"]) == 2


def test_replay_and_impersonation_guard_detects_all_attempts():
    for attack in ("replay", "impersonation"):
        result = run_attack(attack, trials=200, strength=1.0, seed=4)
        assert result["detection_rate"] == 1.0
        assert result["false_positive_rate"] == 0.0
        assert result["detection_method"] == "abstract_protocol_guard"


def test_zero_attack_probability_has_no_attacked_trials():
    result = run_attack("bit_flip", trials=100, strength=0.0, seed=1)
    assert result["attacked_trials"] == 0
    assert result["detection_rate"] == 0.0


def test_seed_reproducibility():
    a = run_attack("intercept_resend", trials=100, strength=0.6, seed=88)
    b = run_attack("intercept_resend", trials=100, strength=0.6, seed=88)
    assert a == b


def test_validation_rejects_bad_threshold():
    with pytest.raises(ValueError):
        run_attack("forgery", acceptance_threshold=0.5)


def test_z_eigenstate_is_invariant_to_phase_flip():
    result = run_attack(
        "phase_flip", state_label="Z+", trials=300, strength=1.0,
        verification_repetitions=64, seed=3
    )
    assert result["detection_rate"] == 0.0
