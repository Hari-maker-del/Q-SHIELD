import numpy as np
import pytest

from qshield.density_simulator import (
    H, I2, X, apply_kraus_channel, apply_local_operator, basis_state_density,
    channel_kraus, measure_qubit, partial_trace, purity, run_density_circuit,
    validate_density_matrix, von_neumann_entropy,
)


def test_hadamard_and_bell_entanglement_partial_trace():
    rho = basis_state_density([0, 0])
    rho = apply_local_operator(rho, H, [0])
    cnot = np.array([[1,0,0,0],[0,1,0,0],[0,0,0,1],[0,0,1,0]], complex)
    rho = apply_local_operator(rho, cnot, [0, 1])
    reduced = partial_trace(rho, [0])
    assert np.allclose(reduced, np.eye(2) / 2)
    assert purity(reduced) == pytest.approx(0.5)
    assert purity(rho) == pytest.approx(1.0)


def test_amplitude_damping_channel_matches_ground_state_limit():
    rho = basis_state_density([1])
    damped = apply_kraus_channel(rho, channel_kraus("amplitude_damping", 1.0), [0])
    assert np.allclose(damped, np.diag([1, 0]))


def test_phase_damping_removes_coherence_but_preserves_populations():
    plus = np.array([1, 1], complex) / np.sqrt(2)
    rho = np.outer(plus, plus.conj())
    out = apply_kraus_channel(rho, channel_kraus("phase_damping", 1.0), [0])
    assert np.allclose(np.diag(out), [0.5, 0.5])
    assert abs(out[0, 1]) < 1e-10
    assert purity(out) == pytest.approx(0.5)


def test_nonadjacent_target_gate_and_target_order():
    rho = basis_state_density([1, 0, 0])
    # X on non-adjacent target q2; ordering of targets is respected.
    out = apply_local_operator(rho, X, [2])
    assert np.argmax(np.real(np.diag(out))) == 5


def test_measurement_collapses_and_reproducible():
    rho = np.outer(np.array([1, 1], complex) / np.sqrt(2), np.array([1, 1], complex) / np.sqrt(2))
    a = measure_qubit(rho, 0, seed=4)
    b = measure_qubit(rho, 0, seed=4)
    assert a[1] == b[1]
    assert np.allclose(a[0], b[0])
    assert purity(a[0]) == pytest.approx(1.0)


def test_density_matrix_validation_rejects_nonphysical():
    with pytest.raises(ValueError):
        validate_density_matrix(np.array([[1, 2], [2, 0]], complex))


def test_circuit_runner_and_noise():
    result = run_density_circuit(
        1, initial_bits=[1],
        operations=[{"type":"channel","name":"amplitude_damping","targets":[0],"probability":1.0}],
    )
    assert result["measurement_probabilities"] == pytest.approx([1.0, 0.0])
    assert result["purity"] == pytest.approx(1.0)
    assert result["events"][0]["name"] == "amplitude_damping"


def test_register_size_guard_and_invalid_channel():
    with pytest.raises(ValueError):
        basis_state_density([0] * 9)
    with pytest.raises(ValueError):
        channel_kraus("made_up", 0.1)


def test_entropy_of_maximally_mixed_state():
    assert von_neumann_entropy(np.eye(2) / 2) == pytest.approx(1.0)
