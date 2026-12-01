"""Phase 11 adversarial circuit comparison and reproducible experiment runner."""
from __future__ import annotations

from typing import Any

import numpy as np

from .density_simulator import (
    H, X, Y, Z, apply_local_operator, channel_kraus, partial_trace,
    run_density_circuit, von_neumann_entropy,
)


def _density_from_result(result: dict[str, Any]) -> np.ndarray:
    return np.asarray(result["density_matrix"], dtype=float)[..., 0] + 1j * np.asarray(
        result["density_matrix"], dtype=float
    )[..., 1]


def _fidelity(rho: np.ndarray, sigma: np.ndarray) -> float:
    vals, vecs = np.linalg.eigh((rho + rho.conj().T) / 2)
    root = (vecs * np.sqrt(np.clip(vals, 0, None))) @ vecs.conj().T
    middle = root @ sigma @ root
    middle = (middle + middle.conj().T) / 2
    score = float(np.sum(np.sqrt(np.clip(np.linalg.eigvalsh(middle), 0, None))) ** 2)
    return float(np.clip(score, 0.0, 1.0))


def _trace_distance(rho: np.ndarray, sigma: np.ndarray) -> float:
    delta = (rho - sigma + (rho - sigma).conj().T) / 2
    return float(np.clip(0.5 * np.sum(np.abs(np.linalg.eigvalsh(delta))), 0.0, 1.0))


def _matrix_payload(matrix: np.ndarray) -> list[list[list[float]]]:
    return [[[float(v.real), float(v.imag)] for v in row] for row in matrix]


def _insert_attack(
    operations: list[dict[str, Any]], position: int, attack_type: str,
    target: int, ancilla: int, strength: float,
) -> list[dict[str, Any]]:
    if not 0 <= position <= len(operations):
        raise ValueError("attack_position must be between zero and the operation count.")
    attack_ops: list[dict[str, Any]]
    if attack_type == "entangling_probe":
        # The probe starts in |0>; CNOT entangles it with a superposed signal.
        attack_ops = [
            {"type": "gate", "name": "cnot", "targets": [target, ancilla]},
        ]
    elif attack_type in {"bit_flip", "phase_flip", "depolarizing", "amplitude_damping", "phase_damping"}:
        attack_ops = [{
            "type": "channel", "name": attack_type, "targets": [target],
            "probability": strength,
        }]
    elif attack_type == "coherent_rotation":
        attack_ops = [{
            "type": "gate", "name": "rz", "targets": [target],
            "params": {"theta": float(strength)},
        }]
    else:
        raise ValueError("Unsupported attack_type.")
    return operations[:position] + attack_ops + operations[position:]


def run_adversarial_circuit_experiment(
    signal_qubits: int,
    initial_labels: list[str],
    operations: list[dict[str, Any]],
    attack_type: str,
    attack_position: int = 0,
    attack_target: int = 0,
    attack_strength: float = 0.2,
    repetitions: int = 1,
    detection_threshold: float = 0.95,
    seed: int = 2026,
) -> dict[str, Any]:
    """Compare an ideal signal circuit with an attacked signal+ancilla circuit.

    Detection is a research proxy: a run is flagged when reduced-state fidelity
    falls below the caller's threshold. It is not a protocol verifier.
    """
    if not 1 <= signal_qubits <= 6:
        raise ValueError("signal_qubits must be between 1 and 6.")
    if len(initial_labels) != signal_qubits:
        raise ValueError("initial_labels length must equal signal_qubits.")
    if len(operations) > 60:
        raise ValueError("At most 60 user circuit operations are supported.")
    if not 0 <= attack_target < signal_qubits:
        raise ValueError("attack_target must refer to a signal qubit.")
    max_strength = 2 * np.pi if attack_type == "coherent_rotation" else 1.0
    if not 0 <= attack_strength <= max_strength:
        raise ValueError(f"attack_strength must be between 0 and {max_strength:.6g} for this attack.")
    if not 1 <= repetitions <= 200:
        raise ValueError("repetitions must be between 1 and 200.")
    if not 0.5 < detection_threshold <= 1:
        raise ValueError("detection_threshold must be greater than 0.5 and at most 1.")

    # Validate the signal-only circuit first, including target bounds and gate shapes.
    for op in operations:
        for target in op.get("targets", []):
            if not isinstance(target, int) or target < 0 or target >= signal_qubits:
                raise ValueError("User circuit operations may target signal qubits only.")
    total_qubits = signal_qubits + 1
    ancilla = signal_qubits
    attacked_operations = _insert_attack(
        operations, attack_position, attack_type, attack_target, ancilla, attack_strength
    )
    fidelities: list[float] = []
    distances: list[float] = []
    signal_purities: list[float] = []
    signal_entropies: list[float] = []
    ancilla_entropies: list[float] = []
    mutual_informations: list[float] = []
    last_ideal: np.ndarray | None = None
    last_attacked: np.ndarray | None = None
    last_total: np.ndarray | None = None
    last_events: list[dict[str, Any]] = []

    for repeat in range(repetitions):
        run_seed = seed + repeat
        ideal_result = run_density_circuit(
            n_qubits=total_qubits,
            initial_labels=initial_labels + ["Z+"],
            operations=operations,
            seed=run_seed,
        )
        attacked_result = run_density_circuit(
            n_qubits=total_qubits,
            initial_labels=initial_labels + ["Z+"],
            operations=attacked_operations,
            seed=run_seed,
        )
        ideal_total = _density_from_result(ideal_result)
        attacked_total = _density_from_result(attacked_result)
        ideal_signal = partial_trace(ideal_total, range(signal_qubits))
        attacked_signal = partial_trace(attacked_total, range(signal_qubits))
        ancilla_state = partial_trace(attacked_total, [ancilla])
        f = _fidelity(ideal_signal, attacked_signal)
        d = _trace_distance(ideal_signal, attacked_signal)
        s_signal = von_neumann_entropy(attacked_signal)
        s_ancilla = von_neumann_entropy(ancilla_state)
        s_total = von_neumann_entropy(attacked_total)
        fidelities.append(f)
        distances.append(d)
        signal_purities.append(float(np.trace(attacked_signal @ attacked_signal).real))
        signal_entropies.append(s_signal)
        ancilla_entropies.append(s_ancilla)
        mutual_informations.append(max(0.0, s_signal + s_ancilla - s_total))
        last_ideal, last_attacked, last_total = ideal_signal, attacked_signal, attacked_total
        last_events = attacked_result["events"]

    values = np.asarray(fidelities, dtype=float)
    detected = int(np.count_nonzero(values < detection_threshold))
    n = len(values)
    # Wilson score interval for the observed fraction of runs flagged.
    z = 1.959963984540054
    phat = detected / n
    denom = 1 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = z * np.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    assert last_ideal is not None and last_attacked is not None and last_total is not None
    return {
        "attack_type": attack_type,
        "signal_qubits": signal_qubits,
        "total_qubits_including_probe": total_qubits,
        "attack_position": attack_position,
        "attack_target": attack_target,
        "attack_strength": None if attack_type == "entangling_probe" else attack_strength,
        "repetitions": n,
        "seed": seed,
        "detection_threshold": detection_threshold,
        "mean_fidelity": float(np.mean(values)),
        "fidelity_min": float(np.min(values)),
        "fidelity_max": float(np.max(values)),
        "mean_trace_distance": float(np.mean(distances)),
        "mean_signal_purity": float(np.mean(signal_purities)),
        "mean_signal_entropy_bits": float(np.mean(signal_entropies)),
        "mean_probe_entropy_bits": float(np.mean(ancilla_entropies)),
        "mean_signal_probe_mutual_information_bits": float(np.mean(mutual_informations)),
        "flagged_runs": detected,
        "detection_rate": phat,
        "detection_rate_wilson_95ci": [float(max(0, center - half)), float(min(1, center + half))],
        "per_run": [
            {"run": i + 1, "fidelity": fidelities[i], "trace_distance": distances[i],
             "flagged": fidelities[i] < detection_threshold}
            for i in range(n)
        ],
        "ideal_signal_density_matrix": _matrix_payload(last_ideal),
        "attacked_signal_density_matrix": _matrix_payload(last_attacked),
        "attacked_joint_density_matrix": _matrix_payload(last_total),
        "attack_events": last_events,
        "interpretation": (
            "The reduced signal state is compared with the ideal reference. "
            "The flag rate is a threshold-based distinguishability proxy, not a measured "
            "protocol detection rate or a cryptographic security guarantee."
        ),
        "limitations": [
            "The probe is one explicit ancilla interaction model; it does not represent all coherent or collective attacks.",
            "The ancilla is traced out before signal fidelity and trace distance are evaluated.",
            "The experiment uses ideal mathematical gates and Kraus channels, not calibrated quantum hardware.",
            "Repeated runs vary sampled measurement outcomes only when the supplied circuit contains measurement operations.",
            "The threshold flag is a state-distance proxy and does not replace an arbitrated-signature protocol verifier or formal proof.",
            "Dense density-matrix simulation scales as O(4^n); this experiment uses at most seven total qubits.",
        ],
    }
