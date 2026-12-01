import pytest

from qshield.qds_protocol import run_teleportation_qds


@pytest.mark.parametrize("state", ["Z+", "Z-", "X+", "X-", "Y+", "Y-"])
def test_honest_teleportation_qds_accepts_all_pauli_eigenstates(state):
    result = run_teleportation_qds(
        state_label=state, security_parameter=3, seed=100,
    )
    assert result["status"] == "ACCEPTED"
    assert result["accepted"] is True
    assert result["verification"]["trent"]["all_passed"] is True
    assert result["verification"]["bob"]["all_passed"] is True
    assert result["teleportation_metadata_checks"]["all_consistent"] is True
    assert all(value > 1 - 1e-10 for value in result["teleportation_fidelities"])


def test_qds_resource_counts_follow_protocol_copy_and_bell_pair_formulas():
    lam = 3
    result = run_teleportation_qds(security_parameter=lam, seed=44)
    assert result["resources"]["message_qubit_copies_prepared"] == 4 * lam + 1
    assert result["resources"]["bell_pairs_consumed"] == 5 * lam + 3
    assert result["resources"]["teleportation_hops"] == 5 * lam + 3
    assert result["resources"]["swap_tests"] == 2 * lam
    assert result["resources"]["fresh_qotp_key_bits_simulated"] == 64 * lam + 36


def test_qds_pauli_attack_is_rejected_for_non_eigenbasis_state():
    result = run_teleportation_qds(
        state_label="Y+", security_parameter=8, seed=77,
        attack="bit_flip", attack_stage="alice_to_bob",
    )
    assert result["accepted"] is False
    assert result["status"] in ("REJECTED_BY_TRENT", "REJECTED_BY_BOB")


def test_qds_attack_that_preserves_selected_state_can_pass():
    # X|X+> = |X+>; this is a useful negative control, not a detector failure.
    result = run_teleportation_qds(
        state_label="X+", security_parameter=4, seed=78,
        attack="bit_flip", attack_stage="alice_to_bob",
    )
    assert result["status"] == "ACCEPTED"


def test_qds_attack_on_final_hop_is_checked_by_bob():
    result = run_teleportation_qds(
        state_label="Y+", security_parameter=8, seed=79,
        attack="phase_flip", attack_stage="trent_to_bob",
    )
    assert result["accepted"] is False
    assert result["status"] == "REJECTED_BY_BOB"


def test_qds_seed_reproducibility():
    first = run_teleportation_qds(
        state_label="Y-", security_parameter=3, seed=2026,
        attack="intercept_resend", attack_stage="bob_to_trent",
        measurement_basis="Z",
    )
    second = run_teleportation_qds(
        state_label="Y-", security_parameter=3, seed=2026,
        attack="intercept_resend", attack_stage="bob_to_trent",
        measurement_basis="Z",
    )
    assert first == second


@pytest.mark.parametrize(
    "kwargs",
    [
        {"state_label": "not-a-state"},
        {"security_parameter": 0},
        {"security_parameter": 17},
        {"attack": "replay"},
        {"attack_stage": "unknown"},
        {"measurement_basis": "W"},
    ],
)
def test_qds_rejects_invalid_configuration(kwargs):
    with pytest.raises(ValueError):
        run_teleportation_qds(**kwargs)
