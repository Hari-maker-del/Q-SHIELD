"""Monte Carlo adversarial experiments for the Q-SHIELD research prototype.

Detection is estimated using repeated ideal swap-test outcomes against a known
reference state. Replay and impersonation use deliberately simplified protocol
guards, not production authentication or a formal security proof.
"""
from __future__ import annotations

import numpy as np

from .quantum_core import X, Y, Z, fidelity, normalize, state_from_label, swap_test_equal_probability

ATTACKS = (
    "bit_flip",
    "phase_flip",
    "depolarizing",
    "amplitude_damping",
    "intercept_resend",
    "forgery",
    "replay",
    "impersonation",
)


def _measure_and_prepare(state: np.ndarray, basis: str, rng: np.random.Generator) -> np.ndarray:
    """Projectively measure in X/Y/Z basis and resend the observed eigenstate."""
    basis_gates = {"X": X, "Y": Y, "Z": Z}
    if basis not in basis_gates:
        raise ValueError("measurement_basis must be X, Y, or Z.")
    gate = basis_gates[basis]
    plus = normalize(np.array([1, 1], complex)) if basis == "X" else (
        normalize(np.array([1, 1j], complex)) if basis == "Y" else np.array([1, 0], complex)
    )
    minus = normalize(np.array([1, -1], complex)) if basis == "X" else (
        normalize(np.array([1, -1j], complex)) if basis == "Y" else np.array([0, 1], complex)
    )
    p_plus = float(abs(np.vdot(plus, state)) ** 2)
    return plus if rng.random() < p_plus else minus


def _amplitude_damping(state: np.ndarray, gamma: float, rng: np.random.Generator) -> np.ndarray:
    """Sample one Kraus outcome for an amplitude-damping channel."""
    k0 = np.array([[1, 0], [0, np.sqrt(1 - gamma)]], dtype=complex)
    k1 = np.array([[0, np.sqrt(gamma)], [0, 0]], dtype=complex)
    candidates = [k0 @ state, k1 @ state]
    probabilities = np.array([np.vdot(v, v).real for v in candidates], dtype=float)
    probabilities /= probabilities.sum()
    selected = int(rng.choice(2, p=probabilities))
    return normalize(candidates[selected])


def _wilson_interval(successes: int, total: int, z: float = 1.96) -> list[float]:
    if total == 0:
        return [0.0, 0.0]
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * np.sqrt((p * (1 - p) / total) + z * z / (4 * total * total)) / denominator
    return [float(max(0, center - margin)), float(min(1, center + margin))]


def run_attack(
    attack: str,
    state_label: str = "Y+",
    trials: int = 500,
    strength: float = 0.15,
    seed: int = 7,
    measurement_basis: str = "Z",
    verification_repetitions: int = 64,
    acceptance_threshold: float = 0.90,
) -> dict:
    """Run a reproducible experiment and return conditional detection metrics."""
    if attack not in ATTACKS:
        raise ValueError(f"Unsupported attack. Choose one of: {', '.join(ATTACKS)}.")
    if not 20 <= trials <= 10000:
        raise ValueError("trials must be between 20 and 10000.")
    if not 0 <= strength <= 1:
        raise ValueError("strength must be between 0 and 1.")
    if not 1 <= verification_repetitions <= 10000:
        raise ValueError("verification_repetitions must be between 1 and 10000.")
    if not 0.5 < acceptance_threshold <= 1:
        raise ValueError("acceptance_threshold must be greater than 0.5 and at most 1.")
    if measurement_basis not in ("X", "Y", "Z"):
        raise ValueError("measurement_basis must be X, Y, or Z.")

    reference = state_from_label(state_label)
    rng = np.random.default_rng(seed)
    attacked_trials = 0
    detected_attacks = 0
    false_positives = 0
    undetected_attacks = 0
    accepted_attacks = 0
    fidelities: list[float] = []
    detection_modes: dict[str, str] = {}

    for _ in range(trials):
        attack_applied = rng.random() < strength
        received = reference.copy()
        protocol_guard_rejected = False

        if attack_applied:
            attacked_trials += 1
            if attack == "bit_flip":
                received = X @ received
            elif attack == "phase_flip":
                received = Z @ received
            elif attack == "depolarizing":
                received = {"X": X, "Y": Y, "Z": Z}[rng.choice(("X", "Y", "Z"))] @ received
            elif attack == "amplitude_damping":
                received = _amplitude_damping(received, strength, rng)
            elif attack == "intercept_resend":
                received = _measure_and_prepare(received, measurement_basis, rng)
            elif attack == "forgery":
                received = normalize(rng.normal(size=2) + 1j * rng.normal(size=2))
            elif attack in ("replay", "impersonation"):
                # Explicitly abstract guard checks; no real identity or nonce system is implemented.
                protocol_guard_rejected = True

        if attack in ("replay", "impersonation"):
            accepted = not protocol_guard_rejected
            detection_modes[attack] = "abstract_protocol_guard"
            measured_fidelity = 1.0 if accepted else 0.0
        else:
            measured_fidelity = fidelity(reference, received)
            p_equal = swap_test_equal_probability(reference, received)
            equal_count = int(rng.binomial(verification_repetitions, p_equal))
            equal_fraction = equal_count / verification_repetitions
            accepted = equal_fraction >= acceptance_threshold
            detection_modes[attack] = "repeated_ideal_swap_test"

        fidelities.append(measured_fidelity)
        if attack_applied and not accepted:
            detected_attacks += 1
        elif attack_applied and accepted:
            undetected_attacks += 1
            accepted_attacks += 1
        elif not attack_applied and not accepted:
            false_positives += 1

    non_attacked_trials = trials - attacked_trials
    detection_rate = detected_attacks / attacked_trials if attacked_trials else 0.0
    false_positive_rate = false_positives / non_attacked_trials if non_attacked_trials else 0.0
    attack_success_rate = accepted_attacks / attacked_trials if attacked_trials else 0.0

    return {
        "attack": attack,
        "state": state_label,
        "trials": trials,
        "attack_probability": strength,
        "attacked_trials": attacked_trials,
        "non_attacked_trials": non_attacked_trials,
        "detected_attacks": detected_attacks,
        "undetected_attacks": undetected_attacks,
        "false_positives": false_positives,
        "detection_rate": float(detection_rate),
        "detection_rate_95ci": _wilson_interval(detected_attacks, attacked_trials),
        "false_positive_rate": float(false_positive_rate),
        "false_positive_rate_95ci": _wilson_interval(false_positives, non_attacked_trials),
        "attack_success_rate": float(attack_success_rate),
        "mean_state_fidelity": float(np.mean(fidelities)) if fidelities else 1.0,
        "verification_repetitions": verification_repetitions,
        "acceptance_threshold": acceptance_threshold,
        "measurement_basis": measurement_basis,
        "detection_method": detection_modes[attack],
        "seed": seed,
        "interpretation": _interpretation(attack, measurement_basis),
        "limitations": [
            "Single-qubit idealized Monte Carlo model; not a physical quantum channel.",
            "Swap-test outcomes are sampled from the ideal pure-state formula.",
            "Replay and impersonation are abstract guard demonstrations, not implemented authentication protocols.",
            "Empirical detection rates are not formal security proofs.",
        ],
    }


def _interpretation(attack: str, basis: str) -> str:
    descriptions = {
        "bit_flip": "An X operation is injected on attacked trials. Detection depends on the chosen test state.",
        "phase_flip": "A Z operation is injected on attacked trials. Some eigenstates of Z are invariant to this attack.",
        "depolarizing": "A random non-identity Pauli operation is selected on attacked trials; this is a single-qubit Pauli-channel model.",
        "amplitude_damping": "A sampled amplitude-damping Kraus outcome is applied using the configured damping strength.",
        "intercept_resend": f"The adversary measures in the {basis} basis and resends the observed basis state.",
        "forgery": "The adversary substitutes a randomly sampled pure single-qubit state.",
        "replay": "An abstract session-freshness guard rejects an attack-marked stale transcript.",
        "impersonation": "An abstract signer-identity guard rejects an attack-marked unauthenticated actor.",
    }
    return descriptions[attack]
