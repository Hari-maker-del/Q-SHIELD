"""Teleportation-based arbitrated QDS research simulator.

Implements the logical single-qubit message flow of Xu et al. (Entropy, 2026,
28(9), 1030): Alice -> Bob -> Trent -> Bob, strengthened QOTP-protected
teleportation metadata, and repeated swap-test verification.

This is a seeded mathematical simulation. It does not implement QKD, physical
entanglement distribution, authenticated classical channels, or a security proof.
"""
from __future__ import annotations

from typing import Any

import numpy as np

from .quantum_core import (
    I2, X, Y, Z, T_GATE, bell_states, fidelity, normalize,
    state_from_label, teleport_once,
)

PROTOCOL_ID = "xu-xue-zou-zhang-2026-teleportation-qotp-aqs-logical-model"
SUPPORTED_ATTACKS = (
    "none", "bit_flip", "phase_flip", "depolarizing",
    "amplitude_damping", "intercept_resend", "forgery",
)
ATTACK_STAGES = ("alice_to_bob", "bob_to_trent", "trent_to_bob")


def _qotp_unitary(key: tuple[int, ...] | list[int]) -> np.ndarray:
    """Strengthened one-qubit QOTP unitary from Eq. (5) of the reference."""
    if len(key) != 4 or any(bit not in (0, 1) for bit in key):
        raise ValueError("A strengthened single-qubit QOTP key must contain four bits.")
    k1, k2, k3, k4 = key
    return (
        np.linalg.matrix_power(X, k1)
        @ np.linalg.matrix_power(Z, k2)
        @ T_GATE
        @ np.linalg.matrix_power(X, k3)
        @ np.linalg.matrix_power(Z, k4)
    )


def _qotp_two_qubit_unitary(key: tuple[int, ...] | list[int]) -> np.ndarray:
    """Apply the strengthened single-qubit transform independently to two bits."""
    if len(key) != 8 or any(bit not in (0, 1) for bit in key):
        raise ValueError("A two-qubit QOTP key must contain eight bits.")
    return np.kron(_qotp_unitary(key[:4]), _qotp_unitary(key[4:]))


def _random_key(rng: np.random.Generator, length: int) -> tuple[int, ...]:
    return tuple(int(bit) for bit in rng.integers(0, 2, size=length))


def _frame(outcome: list[int] | tuple[int, int]) -> np.ndarray:
    """U(X)=X^b Z^a for Bell outcome X=(a,b), up to global phase."""
    a, b = int(outcome[0]), int(outcome[1])
    if a not in (0, 1) or b not in (0, 1):
        raise ValueError("Teleportation outcome must contain two bits.")
    return (X if b else I2) @ (Z if a else I2)


def _bell_resource_for_outcome(outcome: list[int]) -> np.ndarray:
    phi_plus = bell_states()["Phi+"]
    return np.kron(I2, _frame(outcome)) @ phi_plus


def _protect_teleport_metadata(
    outcome: list[int], pair_key: tuple[int, ...], outcome_key: tuple[int, ...]
) -> tuple[np.ndarray, np.ndarray]:
    """Encrypt the Bell-pair's travelling half and the two-bit outcome register."""
    pair_cipher = np.kron(I2, _qotp_unitary(pair_key)) @ _bell_resource_for_outcome(outcome)
    basis = np.zeros(4, dtype=complex)
    basis[2 * int(outcome[0]) + int(outcome[1])] = 1.0
    outcome_cipher = _qotp_two_qubit_unitary(outcome_key) @ basis
    return pair_cipher, outcome_cipher


def _verify_teleport_metadata(
    pair_cipher: np.ndarray,
    outcome_cipher: np.ndarray,
    pair_key: tuple[int, ...],
    outcome_key: tuple[int, ...],
) -> dict[str, Any]:
    pair_plain = np.kron(I2, _qotp_unitary(pair_key).conj().T) @ pair_cipher
    bell_basis = bell_states()
    bell_name = max(
        bell_basis,
        key=lambda name: float(abs(np.vdot(bell_basis[name], pair_plain)) ** 2),
    )
    bell_to_outcome = {"Phi+": [0, 0], "Psi+": [0, 1], "Phi-": [1, 0], "Psi-": [1, 1]}
    measured_outcome = bell_to_outcome[bell_name]

    outcome_plain = _qotp_two_qubit_unitary(outcome_key).conj().T @ outcome_cipher
    probabilities = np.abs(outcome_plain) ** 2
    decoded_index = int(np.argmax(probabilities))
    decoded_outcome = [decoded_index // 2, decoded_index % 2]
    return {
        "bell_measurement": bell_name,
        "measured_outcome": measured_outcome,
        "decoded_outcome": decoded_outcome,
        "consistent": measured_outcome == decoded_outcome,
    }


def _teleport_with_frame(
    state: np.ndarray, rng: np.random.Generator
) -> tuple[np.ndarray, list[int], float]:
    result = teleport_once(state, seed=int(rng.integers(0, 2**31 - 1)))
    outcome = [int(bit) for bit in result["measurement"]]
    # The paper's protocol keeps the Pauli frame on the receiver's qubit until
    # Trent/Bob decrypts the authenticated teleportation metadata.
    framed_state = normalize(_frame(outcome) @ state)
    return framed_state, outcome, float(result["fidelity"])


def _measure_resend(
    state: np.ndarray, basis: str, rng: np.random.Generator
) -> np.ndarray:
    if basis not in ("X", "Y", "Z"):
        raise ValueError("measurement_basis must be X, Y, or Z.")
    plus = state_from_label(basis + "+")
    minus = state_from_label(basis + "-")
    p_plus = float(abs(np.vdot(plus, state)) ** 2)
    return plus if rng.random() < p_plus else minus


def _amplitude_damping(
    state: np.ndarray, gamma: float, rng: np.random.Generator
) -> np.ndarray:
    k0 = np.array([[1, 0], [0, np.sqrt(1 - gamma)]], dtype=complex)
    k1 = np.array([[0, np.sqrt(gamma)], [0, 0]], dtype=complex)
    candidates = [k0 @ state, k1 @ state]
    probabilities = np.array([np.vdot(v, v).real for v in candidates])
    total = float(probabilities.sum())
    if total <= 0:
        raise ValueError("Amplitude-damping trajectory has zero probability.")
    probabilities /= total
    selected = int(rng.choice(2, p=probabilities))
    return normalize(candidates[selected])


def _apply_attack(
    state: np.ndarray, attack: str, basis: str, rng: np.random.Generator
) -> np.ndarray:
    if attack == "none":
        return state.copy()
    if attack == "bit_flip":
        return normalize(X @ state)
    if attack == "phase_flip":
        return normalize(Z @ state)
    if attack == "depolarizing":
        return normalize({"X": X, "Y": Y, "Z": Z}[str(rng.choice(("X", "Y", "Z")))] @ state)
    if attack == "amplitude_damping":
        return _amplitude_damping(state, 0.25, rng)
    if attack == "intercept_resend":
        return _measure_resend(state, basis, rng)
    if attack == "forgery":
        return normalize(rng.normal(size=2) + 1j * rng.normal(size=2))
    raise ValueError(f"Unsupported QDS channel attack: {attack}")


def _swap_test(
    received: np.ndarray, reference: np.ndarray, rng: np.random.Generator,
) -> dict[str, Any]:
    state_fidelity = fidelity(received, reference)
    p_equal = (1.0 + state_fidelity) / 2.0
    # One physical swap-test shot per paired physical copy. The protocol
    # consumes lambda independent copy pairs; it does not repeat lambda shots
    # on each pair (which would incorrectly square the security exponent).
    equal = int(rng.binomial(1, p_equal))
    return {
        "accepted": equal == 1,
        "equal_count": equal,
        "repetitions": 1,
        "equal_fraction": float(equal),
        "ideal_equal_probability": p_equal,
        "all_pass_probability": p_equal,
        "state_fidelity": state_fidelity,
    }


def run_teleportation_qds(
    state_label: str = "Y+",
    security_parameter: int = 4,
    seed: int = 20261201,
    attack: str = "none",
    attack_stage: str = "alice_to_bob",
    measurement_basis: str = "Z",
) -> dict[str, Any]:
    """Run a logical single-qubit message instance of the published AQS flow.

    The security parameter lambda controls repeated swap tests and copy counts:
    Alice prepares 2*lambda+1 p1 copies plus lambda each of p2 and p3.
    """
    if state_label not in ("Z+", "Z-", "X+", "X-", "Y+", "Y-"):
        raise ValueError("state must be one of Z+, Z-, X+, X-, Y+, or Y-.")
    if not 1 <= security_parameter <= 16:
        raise ValueError("security_parameter must be between 1 and 16.")
    if attack not in SUPPORTED_ATTACKS:
        raise ValueError(f"attack must be one of: {', '.join(SUPPORTED_ATTACKS)}.")
    if attack_stage not in ATTACK_STAGES:
        raise ValueError(f"attack_stage must be one of: {', '.join(ATTACK_STAGES)}.")
    if measurement_basis not in ("X", "Y", "Z"):
        raise ValueError("measurement_basis must be X, Y, or Z.")

    lam = security_parameter
    rng = np.random.default_rng(seed)
    message = state_from_label(state_label)

    # I1/S1/S3: idealized fresh key pool. QKD itself is not simulated.
    p2_references = [message.copy() for _ in range(lam)]
    p3_references: list[np.ndarray] = []
    for _ in range(lam):
        key = _random_key(rng, 4)
        encrypted = _qotp_unitary(key) @ message
        p3_references.append(normalize(_qotp_unitary(key).conj().T @ encrypted))

    # S2 and S4: Alice -> Bob -> Trent. Each physical copy uses fresh
    # QOTP keys for the Bell-pair half and the two-qubit Bell-outcome register.
    first_hop_states: list[np.ndarray] = []
    trent_recovered: list[np.ndarray] = []
    first_hop_checks = []
    second_hop_checks = []
    teleport_fidelities: list[float] = []

    for _ in range(2 * lam + 1):
        bob_state, x1, fidelity1 = _teleport_with_frame(message, rng)
        teleport_fidelities.append(fidelity1)
        if attack_stage == "alice_to_bob":
            bob_state = _apply_attack(bob_state, attack, measurement_basis, rng)
        first_hop_states.append(bob_state)

        x1_pair_key = _random_key(rng, 4)
        x1_outcome_key = _random_key(rng, 8)
        x1_pair, x1_record = _protect_teleport_metadata(x1, x1_pair_key, x1_outcome_key)
        x1_check = _verify_teleport_metadata(x1_pair, x1_record, x1_pair_key, x1_outcome_key)
        first_hop_checks.append(x1_check)
        if not x1_check["consistent"]:
            return _rejected_result(
                state_label, lam, seed, attack, attack_stage, "alice_teleport_metadata",
                first_hop_checks, second_hop_checks, teleport_fidelities,
            )

        trent_state, x2, fidelity2 = _teleport_with_frame(bob_state, rng)
        teleport_fidelities.append(fidelity2)
        if attack_stage == "bob_to_trent":
            trent_state = _apply_attack(trent_state, attack, measurement_basis, rng)

        x2_pair_key = _random_key(rng, 4)
        x2_outcome_key = _random_key(rng, 8)
        x2_pair, x2_record = _protect_teleport_metadata(x2, x2_pair_key, x2_outcome_key)
        x2_check = _verify_teleport_metadata(x2_pair, x2_record, x2_pair_key, x2_outcome_key)
        second_hop_checks.append(x2_check)
        if not x2_check["consistent"]:
            return _rejected_result(
                state_label, lam, seed, attack, attack_stage, "bob_teleport_metadata",
                first_hop_checks, second_hop_checks, teleport_fidelities,
            )

        # Trent removes the two Pauli frames; Pauli products may differ by a
        # global phase, which is physically unobservable.
        recovered = normalize(_frame(x1) @ _frame(x2) @ trent_state)
        trent_recovered.append(recovered)

    # S5: Trent randomly selects lambda recovered copies and compares them
    # against the independently QOTP-protected p3 reference copies.
    trent_indices = rng.choice(2 * lam + 1, size=lam, replace=False).tolist()
    trent_tests = [
        _swap_test(trent_recovered[index], p3_references[position], rng)
        for position, index in enumerate(trent_indices)
    ]
    if not all(test["accepted"] for test in trent_tests):
        return _result(
            state_label, lam, seed, attack, attack_stage, "REJECTED_BY_TRENT",
            "trent_swap_test", False, trent_tests, [], first_hop_checks,
            second_hop_checks, [], teleport_fidelities,
        )

    remaining_indices = [i for i in range(2 * lam + 1) if i not in set(trent_indices)]
    # S6: Trent -> Bob for lambda+1 remaining message copies.
    bob_recovered: list[np.ndarray] = []
    third_hop_checks = []
    for index in remaining_indices:
        trent_state = trent_recovered[index]
        if attack_stage == "trent_to_bob":
            trent_state = _apply_attack(trent_state, attack, measurement_basis, rng)
        bob_state, x3, fidelity3 = _teleport_with_frame(trent_state, rng)
        teleport_fidelities.append(fidelity3)

        x3_pair_key = _random_key(rng, 4)
        x3_outcome_key = _random_key(rng, 8)
        x3_pair, x3_record = _protect_teleport_metadata(x3, x3_pair_key, x3_outcome_key)
        x3_check = _verify_teleport_metadata(x3_pair, x3_record, x3_pair_key, x3_outcome_key)
        third_hop_checks.append(x3_check)
        if not x3_check["consistent"]:
            return _rejected_result(
                state_label, lam, seed, attack, attack_stage, "trent_teleport_metadata",
                first_hop_checks, second_hop_checks, teleport_fidelities,
                third_hop_checks,
            )

        # Bob decrypts and applies the final Pauli correction.
        bob_recovered.append(normalize(_frame(x3) @ bob_state))

    # S7: Bob selects lambda of lambda+1 recovered copies and compares to p2.
    bob_indices = rng.choice(lam + 1, size=lam, replace=False).tolist()
    bob_tests = [
        _swap_test(bob_recovered[index], p2_references[position], rng)
        for position, index in enumerate(bob_indices)
    ]
    accepted = all(test["accepted"] for test in bob_tests)
    return _result(
        state_label, lam, seed, attack, attack_stage,
        "ACCEPTED" if accepted else "REJECTED_BY_BOB",
        None if accepted else "bob_swap_test", accepted, trent_tests, bob_tests,
        first_hop_checks, second_hop_checks, third_hop_checks, teleport_fidelities,
    )


def _rejected_result(
    state_label: str, lam: int, seed: int, attack: str, attack_stage: str,
    rejection_stage: str, first_checks: list, second_checks: list,
    teleport_fidelities: list[float], third_checks: list | None = None,
) -> dict[str, Any]:
    return _result(
        state_label, lam, seed, attack, attack_stage, "REJECTED_METADATA",
        rejection_stage, False, [], [], first_checks, second_checks,
        third_checks or [], teleport_fidelities,
    )


def _result(
    state_label: str, lam: int, seed: int, attack: str, attack_stage: str,
    status: str, rejection_stage: str | None, accepted: bool,
    trent_tests: list[dict], bob_tests: list[dict], first_checks: list[dict],
    second_checks: list[dict], third_checks: list[dict],
    teleport_fidelities: list[float],
) -> dict[str, Any]:
    trent_passes = sum(bool(test["accepted"]) for test in trent_tests)
    bob_passes = sum(bool(test["accepted"]) for test in bob_tests)
    total_teleports = 5 * lam + 3
    return {
        "protocol": PROTOCOL_ID,
        "protocol_reference": "Xu, Xue, Zou & Zhang, Entropy 2026, 28(9), 1030; DOI:10.3390/e28091030",
        "state": state_label,
        "security_parameter": lam,
        "seed": seed,
        "attack": attack,
        "attack_stage": attack_stage,
        "status": status,
        "accepted": accepted,
        "rejection_stage": rejection_stage,
        "verification": {
            "trent": {"tests": len(trent_tests), "passed": trent_passes,
                      "all_passed": bool(trent_tests) and trent_passes == len(trent_tests),
                      "joint_ideal_acceptance_probability": float(np.prod([x["ideal_equal_probability"] for x in trent_tests])) if trent_tests else 0.0},
            "bob": {"tests": len(bob_tests), "passed": bob_passes,
                    "all_passed": bool(bob_tests) and bob_passes == len(bob_tests),
                    "joint_ideal_acceptance_probability": float(np.prod([x["ideal_equal_probability"] for x in bob_tests])) if bob_tests else 0.0},
        },
        "swap_test_results": {"trent": trent_tests, "bob": bob_tests},
        "teleportation_metadata_checks": {
            "alice_to_bob": first_checks,
            "bob_to_trent": second_checks,
            "trent_to_bob": third_checks,
            "all_consistent": all(
                row["consistent"] for group in (first_checks, second_checks, third_checks) for row in group
            ),
        },
        "teleportation_fidelities": teleport_fidelities,
        "resources": {
            "message_qubit_copies_prepared": 4 * lam + 1,
            "bell_pairs_consumed": total_teleports,
            "teleportation_hops": total_teleports,
            "swap_tests": 2 * lam,
            "fresh_qotp_key_bits_simulated": 64 * lam + 36,
            "key_schedule_note": "Fresh independent seeded keys are generated per encrypted object in this simulator; this is not a QKD key pool implementation.",
        },
        "interpretation": (
            "This is an idealized logical simulation of the cited arbitrated teleportation-QOTP protocol. "
            "Acceptance means all simulated Trent and Bob swap-test repetitions passed."
        ),
        "assumptions_and_limitations": [
            "Known classical description of the pure single-qubit message; arbitrary unknown quantum states are not supported.",
            "QKD is not implemented: fresh seeded random keys stand in for an ideal pre-shared key pool.",
            "Authenticated classical channels are assumed, not implemented or cryptographically verified.",
            "Bell-pair distribution and teleportation resources are ideal; no hardware, loss, decoherence or calibration model is included.",
            "Swap tests are sampled from the ideal probability (1 + fidelity) / 2, not executed as physical ancilla circuits.",
            "The paper's security analysis assumes a trusted non-colluding Trent, authenticated classical channels and fresh secret keys.",
            "QOTP confidentiality can be information-theoretic under ideal uniformly random one-time keys; the full signature's authentication, unforgeability and non-repudiation are not claimed as unconditional by this implementation.",
            "This implementation is a research simulator, not production cryptography or a formal verification of the paper's security proof.",
        ],
    }
