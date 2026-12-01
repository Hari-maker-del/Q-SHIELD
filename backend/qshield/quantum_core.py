"""Transparent single-qubit quantum primitives for the Q-SHIELD prototype.

This is an ideal mathematical simulator. It is not a physical quantum network.
"""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np

I2 = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.array([[1, 0], [0, -1]], dtype=complex)
H = np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)
T_GATE = 1j * (X - Y + Z) / np.sqrt(3)


def normalize(state: np.ndarray) -> np.ndarray:
    vector = np.asarray(state, dtype=complex).reshape(-1)
    norm = np.linalg.norm(vector)
    if vector.size != 2 or not np.isfinite(norm) or norm <= 0:
        raise ValueError("Expected a finite, non-zero two-amplitude qubit state.")
    return vector / norm


@dataclass(frozen=True)
class Qubit:
    vector: np.ndarray

    def __post_init__(self) -> None:
        object.__setattr__(self, "vector", normalize(self.vector))


def state_from_label(label: str) -> np.ndarray:
    s = 1 / np.sqrt(2)
    states = {
        "Z+": [1, 0], "Z-": [0, 1],
        "X+": [s, s], "X-": [s, -s],
        "Y+": [s, 1j * s], "Y-": [s, -1j * s],
    }
    if label not in states:
        raise ValueError(f"Unknown state '{label}'. Choose one of {', '.join(states)}.")
    return normalize(np.array(states[label], dtype=complex))


def six_pauli_eigenstates() -> dict[str, np.ndarray]:
    return {label: state_from_label(label) for label in ("Z+", "Z-", "X+", "X-", "Y+", "Y-")}


def fidelity(a: np.ndarray, b: np.ndarray) -> float:
    """Pure-state fidelity |<a|b>|^2, invariant under global phase."""
    a, b = normalize(a), normalize(b)
    return float(np.clip(abs(np.vdot(a, b)) ** 2, 0.0, 1.0))


def bell_states() -> dict[str, np.ndarray]:
    s = 1 / np.sqrt(2)
    return {
        "Phi+": np.array([s, 0, 0, s], complex),
        "Phi-": np.array([s, 0, 0, -s], complex),
        "Psi+": np.array([0, s, s, 0], complex),
        "Psi-": np.array([0, s, -s, 0], complex),
    }


def teleport_once(state: np.ndarray, seed: int | None = None) -> dict:
    """Simulate the ideal three-qubit teleportation circuit and Bell measurement."""
    psi = normalize(state)
    rng = np.random.default_rng(seed)
    # Tensor order: input qubit, Alice's Bell-pair qubit, Bob's Bell-pair qubit.
    joint = np.kron(psi, np.array([1, 0, 0, 1], complex) / np.sqrt(2))

    # CNOT(control=0, target=1).
    after_cnot = np.zeros(8, dtype=complex)
    for index, amplitude in enumerate(joint):
        bits = [(index >> 2) & 1, (index >> 1) & 1, index & 1]
        if bits[0]:
            bits[1] ^= 1
        new_index = bits[0] * 4 + bits[1] * 2 + bits[2]
        after_cnot[new_index] += amplitude

    # Hadamard on input qubit.
    after_h = np.zeros(8, dtype=complex)
    for index, amplitude in enumerate(after_cnot):
        bits = [(index >> 2) & 1, (index >> 1) & 1, index & 1]
        for output_bit in (0, 1):
            new_index = output_bit * 4 + bits[1] * 2 + bits[2]
            after_h[new_index] += H[output_bit, bits[0]] * amplitude

    probabilities = np.array([
        sum(abs(after_h[outcome * 2 + bob_bit]) ** 2 for bob_bit in (0, 1))
        for outcome in range(4)
    ], dtype=float)
    probabilities /= probabilities.sum()
    outcome = int(rng.choice(4, p=probabilities))
    m0, m1 = outcome >> 1, outcome & 1
    bob_before_correction = after_h[outcome * 2: outcome * 2 + 2] / np.sqrt(probabilities[outcome])
    correction = (X if m1 else I2) @ (Z if m0 else I2)
    recovered = normalize(correction @ bob_before_correction)

    return {
        "measurement": [int(m0), int(m1)],
        "correction": ("X" if m1 else "") + ("Z" if m0 else "") or "I",
        "recovered_state": [[float(v.real), float(v.imag)] for v in recovered],
        "fidelity": fidelity(psi, recovered),
        "outcome_probabilities": [float(v) for v in probabilities],
    }


def qotp_encrypt(state: np.ndarray, key: tuple[int, int, int, int]) -> np.ndarray:
    if len(key) != 4 or any(bit not in (0, 1) for bit in key):
        raise ValueError("QOTP key must contain exactly four binary values.")
    k1, k2, k3, k4 = key
    return normalize(
        np.linalg.matrix_power(X, k1)
        @ np.linalg.matrix_power(Z, k2)
        @ T_GATE
        @ np.linalg.matrix_power(X, k3)
        @ np.linalg.matrix_power(Z, k4)
        @ normalize(state)
    )


def qotp_decrypt(ciphertext: np.ndarray, key: tuple[int, int, int, int]) -> np.ndarray:
    if len(key) != 4 or any(bit not in (0, 1) for bit in key):
        raise ValueError("QOTP key must contain exactly four binary values.")
    k1, k2, k3, k4 = key
    inverse = (
        np.linalg.matrix_power(Z, k4)
        @ np.linalg.matrix_power(X, k3)
        @ T_GATE.conj().T
        @ np.linalg.matrix_power(Z, k2)
        @ np.linalg.matrix_power(X, k1)
    )
    return normalize(inverse @ normalize(ciphertext))


def swap_test_equal_probability(a: np.ndarray, b: np.ndarray) -> float:
    return (1.0 + fidelity(a, b)) / 2.0


def false_accept_bound(f_max: float, repetitions: int) -> float:
    if not 0 <= f_max <= 1:
        raise ValueError("f_max must be between 0 and 1.")
    if repetitions < 1:
        raise ValueError("repetitions must be at least one.")
    return ((1 + f_max) / 2) ** repetitions
