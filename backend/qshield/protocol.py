"""End-to-end idealized arbitrated quantum-signature workflow.

This module is an educational protocol simulation, not a production QDS scheme
or a formal security proof. It models one known single-qubit message per run.
"""
from __future__ import annotations

import numpy as np

from .quantum_core import (
    I2, X, Y, Z, fidelity, normalize, qotp_decrypt, qotp_encrypt,
    state_from_label, teleport_once, swap_test_equal_probability,
)

PROTOCOL_ATTACKS = (
    "none", "bit_flip", "phase_flip", "depolarizing",
    "amplitude_damping", "intercept_resend", "forgery",
    "replay", "impersonation",
)
ATTACK_STAGES = ("alice_to_bob", "bob_to_trent", "trent_to_bob")


def _state_from_pairs(pairs: list[list[float]]) -> np.ndarray:
    return normalize(np.array([complex(real, imag) for real, imag in pairs], dtype=complex))


def _intercept_resend(state: np.ndarray, basis: str, rng: np.random.Generator) -> np.ndarray:
    if basis == "X":
        plus, minus = normalize(np.array([1, 1], complex)), normalize(np.array([1, -1], complex))
    elif basis == "Y":
        plus, minus = normalize(np.array([1, 1j], complex)), normalize(np.array([1, -1j], complex))
    else:
        plus, minus = np.array([1, 0], complex), np.array([0, 1], complex)
    return plus if rng.random() < abs(np.vdot(plus, state)) ** 2 else minus


def _apply_attack(
    state: np.ndarray,
    attack: str,
    strength: float,
    basis: str,
    rng: np.random.Generator,
) -> np.ndarray:
    if attack == "bit_flip":
        return normalize(X @ state)
    if attack == "phase_flip":
        return normalize(Z @ state)
    if attack == "depolarizing":
        return normalize({"X": X, "Y": Y, "Z": Z}[rng.choice(("X", "Y", "Z"))] @ state)
    if attack == "amplitude_damping":
        k0 = np.array([[1, 0], [0, np.sqrt(1 - strength)]], complex)
        k1 = np.array([[0, np.sqrt(strength)], [0, 0]], complex)
        candidates = [k0 @ state, k1 @ state]
        probabilities = np.array([np.vdot(v, v).real for v in candidates])
        probabilities /= probabilities.sum()
        return normalize(candidates[int(rng.choice(2, p=probabilities))])
    if attack == "intercept_resend":
        return _intercept_resend(state, basis, rng)
    if attack == "forgery":
        return normalize(rng.normal(size=2) + 1j * rng.normal(size=2))
    return state.copy()


def _compare(
    received: np.ndarray,
    reference: np.ndarray,
    repetitions: int,
    threshold: float,
    rng: np.random.Generator,
) -> dict:
    probability_equal = swap_test_equal_probability(received, reference)
    equal_count = int(rng.binomial(repetitions, probability_equal))
    fraction = equal_count / repetitions
    return {
        "accepted": bool(fraction >= threshold),
        "equal_count": equal_count,
        "repetitions": repetitions,
        "equal_fraction": float(fraction),
        "ideal_equal_probability": float(probability_equal),
        "state_fidelity": fidelity(received, reference),
    }


def run_protocol(
    state_label: str = "Y+",
    seed: int = 42,
    attack: str = "none",
    attack_stage: str = "alice_to_bob",
    attack_probability: float = 1.0,
    measurement_basis: str = "Z",
    verification_repetitions: int = 128,
    acceptance_threshold: float = 0.90,
) -> dict:
    """Run one Alice-Bob-Trent-Bob arbitrated signature demonstration."""
    if attack not in PROTOCOL_ATTACKS:
        raise ValueError(f"Unsupported protocol attack. Choose: {', '.join(PROTOCOL_ATTACKS)}.")
    if attack_stage not in ATTACK_STAGES:
        raise ValueError(f"attack_stage must be one of: {', '.join(ATTACK_STAGES)}.")
    if not 0 <= attack_probability <= 1:
        raise ValueError("attack_probability must be between 0 and 1.")
    if measurement_basis not in ("X", "Y", "Z"):
        raise ValueError("measurement_basis must be X, Y, or Z.")
    if not 1 <= verification_repetitions <= 10000:
        raise ValueError("verification_repetitions must be between 1 and 10000.")
    if not 0.5 < acceptance_threshold <= 1:
        raise ValueError("acceptance_threshold must be greater than 0.5 and at most 1.")

    rng = np.random.default_rng(seed)
    message = state_from_label(state_label)
    # These are separate preparations of the same known classical description.
    alice_teleport_copy = message.copy()
    bob_reference = message.copy()
    trent_reference = message.copy()
    alice_trent_demo_key = tuple(int(bit) for bit in rng.integers(0, 2, size=4))
    encrypted_trent_reference = qotp_encrypt(trent_reference, alice_trent_demo_key)
    decrypted_trent_reference = qotp_decrypt(encrypted_trent_reference, alice_trent_demo_key)

    event_log = [
        {"step": 1, "actor": "Alice", "event": "Prepared independent copies from a known state description."},
        {"step": 2, "actor": "Alice → Bob", "event": "Teleported the message using an ideal Bell pair."},
        {"step": 3, "actor": "Alice → Trent", "event": "Sent the QOTP-protected reference state (simulated key provisioning)."},
        {"step": 4, "actor": "Bob → Trent", "event": "Bob relayed the received state using ideal teleportation."},
        {"step": 5, "actor": "Trent", "event": "Decrypted reference and performed arbitrator comparison."},
        {"step": 6, "actor": "Trent → Bob", "event": "Trent returned the verified state using ideal teleportation."},
        {"step": 7, "actor": "Bob", "event": "Compared returned state with his independent reference."},
    ]

    if attack in ("replay", "impersonation"):
        return {
            "protocol": "single_qubit_arbitrated_signature_demo",
            "state": state_label,
            "seed": seed,
            "attack": attack,
            "attack_stage": "authentication",
            "attack_applied": True,
            "accepted": False,
            "status": "REJECTED",
            "rejection_stage": "authentication_guard",
            "trent_verification": None,
            "bob_verification": None,
            "teleportation_fidelities": [],
            "event_log": event_log[:1] + [{
                "step": 2, "actor": "Protocol guard",
                "event": "Rejected replay/impersonation attempt in this abstract demonstration guard.",
            }],
            "limitations": [
                "Replay and impersonation are abstract guard demonstrations; no real nonce, identity, certificate, or authenticated-channel protocol is implemented.",
                "This is not a formal proof of quantum-signature security.",
            ],
        }

    attack_applied = attack != "none" and rng.random() < attack_probability
    teleport_fidelities: list[float] = []

    first = teleport_once(alice_teleport_copy, seed=int(rng.integers(0, 2**31 - 1)))
    bob_state = _state_from_pairs(first["recovered_state"])
    teleport_fidelities.append(first["fidelity"])
    if attack_applied and attack_stage == "alice_to_bob":
        bob_state = _apply_attack(bob_state, attack, attack_probability, measurement_basis, rng)

    second = teleport_once(bob_state, seed=int(rng.integers(0, 2**31 - 1)))
    trent_state = _state_from_pairs(second["recovered_state"])
    teleport_fidelities.append(second["fidelity"])
    if attack_applied and attack_stage == "bob_to_trent":
        trent_state = _apply_attack(trent_state, attack, attack_probability, measurement_basis, rng)

    trent_check = _compare(
        trent_state, decrypted_trent_reference, verification_repetitions,
        acceptance_threshold, rng,
    )
    if not trent_check["accepted"]:
        event_log.append({"step": 5, "actor": "Trent", "event": "Rejected: arbitrator comparison did not meet threshold."})
        return {
            "protocol": "single_qubit_arbitrated_signature_demo",
            "state": state_label,
            "seed": seed,
            "attack": attack,
            "attack_stage": attack_stage,
            "attack_applied": attack_applied,
            "accepted": False,
            "status": "REJECTED_BY_TRENT",
            "rejection_stage": "trent_verification",
            "trent_verification": trent_check,
            "bob_verification": None,
            "teleportation_fidelities": teleport_fidelities,
            "event_log": event_log,
            "limitations": [
                "Ideal single-qubit state-vector simulation; no physical quantum network or real QKD.",
                "The QOTP demonstration key is generated locally for simulation and is not securely provisioned.",
                "The comparison is sampled from the ideal swap-test probability, not a noisy multi-qubit circuit.",
                "A successful run is not a formal proof of unforgeability, authentication, or non-repudiation.",
            ],
        }

    returned = teleport_once(trent_state, seed=int(rng.integers(0, 2**31 - 1)))
    bob_final = _state_from_pairs(returned["recovered_state"])
    teleport_fidelities.append(returned["fidelity"])
    if attack_applied and attack_stage == "trent_to_bob":
        bob_final = _apply_attack(bob_final, attack, attack_probability, measurement_basis, rng)

    bob_check = _compare(
        bob_final, bob_reference, verification_repetitions,
        acceptance_threshold, rng,
    )
    accepted = bool(trent_check["accepted"] and bob_check["accepted"])
    event_log.append({
        "step": 7, "actor": "Bob",
        "event": "Accepted final state." if bob_check["accepted"] else "Rejected: receiver comparison did not meet threshold.",
    })
    return {
        "protocol": "single_qubit_arbitrated_signature_demo",
        "state": state_label,
        "seed": seed,
        "attack": attack,
        "attack_stage": attack_stage,
        "attack_applied": attack_applied,
        "accepted": accepted,
        "status": "ACCEPTED" if accepted else "REJECTED_BY_BOB",
        "rejection_stage": None if accepted else "bob_verification",
        "trent_verification": trent_check,
        "bob_verification": bob_check,
        "teleportation_fidelities": teleport_fidelities,
        "event_log": event_log,
        "limitations": [
            "Ideal single-qubit state-vector simulation; no physical quantum network or real QKD.",
            "The QOTP demonstration key is generated locally for simulation and is not securely provisioned.",
            "The comparison is sampled from the ideal swap-test probability, not a noisy multi-qubit circuit.",
            "A successful run is not a formal proof of unforgeability, authentication, or non-repudiation.",
            "The model assumes Alice can prepare independent copies from a known classical state description; it does not clone an arbitrary unknown quantum state.",
        ],
    }
