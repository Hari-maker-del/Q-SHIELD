import pytest

from qshield.protocol import run_protocol


def test_honest_protocol_accepts():
    result = run_protocol(state_label="Y+", seed=13, verification_repetitions=64)
    assert result["status"] == "ACCEPTED"
    assert result["accepted"] is True
    assert result["trent_verification"]["accepted"] is True
    assert result["bob_verification"]["accepted"] is True
    assert len(result["teleportation_fidelities"]) == 3
    assert all(value > 1 - 1e-12 for value in result["teleportation_fidelities"])


def test_channel_attack_can_be_rejected_at_trent():
    result = run_protocol(
        state_label="Y+", seed=21, attack="bit_flip",
        attack_stage="alice_to_bob", attack_probability=1.0,
        verification_repetitions=256, acceptance_threshold=0.9,
    )
    assert result["attack_applied"] is True
    assert result["status"] == "REJECTED_BY_TRENT"
    assert result["bob_verification"] is None


@pytest.mark.parametrize("attack", ["replay", "impersonation"])
def test_authentication_guard_rejects_abstract_attacks(attack):
    result = run_protocol(attack=attack, seed=5)
    assert result["status"] == "REJECTED"
    assert result["rejection_stage"] == "authentication_guard"


def test_attack_stage_validation():
    with pytest.raises(ValueError):
        run_protocol(attack_stage="unknown")


def test_seed_reproducibility():
    first = run_protocol(state_label="X-", seed=71, verification_repetitions=50)
    second = run_protocol(state_label="X-", seed=71, verification_repetitions=50)
    assert first == second
