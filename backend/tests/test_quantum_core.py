import numpy as np
import pytest

from qshield.quantum_core import (
    bell_states, fidelity, false_accept_bound, qotp_decrypt, qotp_encrypt,
    six_pauli_eigenstates, state_from_label, teleport_once,
)


def test_six_states_are_normalized():
    for state in six_pauli_eigenstates().values():
        assert np.isclose(np.linalg.norm(state), 1.0)


def test_bell_states_are_orthonormal():
    vectors = list(bell_states().values())
    for i, first in enumerate(vectors):
        assert np.isclose(np.linalg.norm(first), 1.0)
        for second in vectors[i + 1:]:
            assert np.isclose(np.vdot(first, second), 0.0)


@pytest.mark.parametrize("label", ["Z+", "Z-", "X+", "X-", "Y+", "Y-"])
def test_ideal_teleportation(label):
    result = teleport_once(state_from_label(label), seed=11)
    assert result["fidelity"] > 1 - 1e-12
    assert np.allclose(result["outcome_probabilities"], [0.25] * 4)


def test_teleportation_is_seed_reproducible():
    state = state_from_label("Y-")
    assert teleport_once(state, seed=123) == teleport_once(state, seed=123)


@pytest.mark.parametrize("key", [
    (0, 0, 0, 0), (0, 0, 0, 1), (0, 1, 1, 0),
    (1, 1, 1, 1), (1, 0, 1, 0), (1, 1, 0, 1),
])
def test_qotp_round_trip(key):
    original = state_from_label("X+")
    recovered = qotp_decrypt(qotp_encrypt(original, key), key)
    assert fidelity(original, recovered) > 1 - 1e-12


def test_false_accept_bound():
    assert false_accept_bound(0, 5) == pytest.approx(1 / 32)


def test_invalid_state_rejected():
    with pytest.raises(ValueError):
        state_from_label("unknown")
