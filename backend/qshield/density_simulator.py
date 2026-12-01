"""Small-register density-matrix simulator for Q-SHIELD Phase 9.

Dense density matrices scale as 4**n complex entries. The implementation
therefore enforces a conservative qubit cap and is intended for research
experiments, not hardware emulation or large-scale simulation.
"""
from __future__ import annotations

from typing import Any, Iterable

import numpy as np

I2 = np.eye(2, dtype=complex)
X = np.array([[0, 1], [1, 0]], dtype=complex)
Y = np.array([[0, -1j], [1j, 0]], dtype=complex)
Z = np.array([[1, 0], [0, -1]], dtype=complex)
H = np.array([[1, 1], [1, -1]], dtype=complex) / np.sqrt(2)
MAX_QUBITS = 8
TOL = 1e-9


def _dimension(n_qubits: int) -> int:
    if not isinstance(n_qubits, int) or n_qubits < 1 or n_qubits > MAX_QUBITS:
        raise ValueError(f"n_qubits must be between 1 and {MAX_QUBITS} for the dense simulator.")
    return 2 ** n_qubits


def _targets(targets: Iterable[int], n_qubits: int, expected: int | None = None) -> tuple[int, ...]:
    result = tuple(targets)
    if expected is not None and len(result) != expected:
        raise ValueError(f"Expected exactly {expected} target qubit(s).")
    if not result or len(set(result)) != len(result):
        raise ValueError("Targets must be a non-empty sequence of distinct qubit indices.")
    if any(not isinstance(q, int) or q < 0 or q >= n_qubits for q in result):
        raise ValueError("Target qubit index is outside the register.")
    return result


def validate_density_matrix(rho: np.ndarray, n_qubits: int | None = None) -> np.ndarray:
    matrix = np.asarray(rho, dtype=complex)
    if matrix.ndim != 2 or matrix.shape[0] != matrix.shape[1]:
        raise ValueError("Density matrix must be square.")
    dimension = matrix.shape[0]
    if dimension < 2 or dimension & (dimension - 1):
        raise ValueError("Density matrix dimension must be a power of two.")
    inferred = int(np.log2(dimension))
    if n_qubits is not None and inferred != n_qubits:
        raise ValueError("Density matrix dimension does not match n_qubits.")
    _dimension(inferred)
    if not np.all(np.isfinite(matrix)):
        raise ValueError("Density matrix entries must be finite.")
    if not np.allclose(matrix, matrix.conj().T, atol=TOL):
        raise ValueError("Density matrix must be Hermitian.")
    if not np.isclose(np.trace(matrix), 1.0, atol=TOL):
        raise ValueError("Density matrix must have unit trace.")
    eigenvalues = np.linalg.eigvalsh((matrix + matrix.conj().T) / 2)
    if float(np.min(eigenvalues)) < -TOL:
        raise ValueError("Density matrix must be positive semidefinite.")
    return matrix


def zero_state_density(n_qubits: int) -> np.ndarray:
    dimension = _dimension(n_qubits)
    rho = np.zeros((dimension, dimension), dtype=complex)
    rho[0, 0] = 1.0
    return rho


def basis_state_density(bits: Iterable[int]) -> np.ndarray:
    bits = tuple(bits)
    n = len(bits)
    dimension = _dimension(n)
    if any(bit not in (0, 1) for bit in bits):
        raise ValueError("Basis-state bits must contain only 0 or 1.")
    index = 0
    for bit in bits:
        index = (index << 1) | bit
    rho = np.zeros((dimension, dimension), dtype=complex)
    rho[index, index] = 1.0
    return rho


def product_state_density(labels: Iterable[str]) -> np.ndarray:
    from .quantum_core import state_from_label
    labels = tuple(labels)
    if not labels:
        raise ValueError("At least one single-qubit state label is required.")
    _dimension(len(labels))
    vector = np.array([1.0 + 0j])
    for label in labels:
        vector = np.kron(vector, state_from_label(label))
    return np.outer(vector, vector.conj())


def apply_local_operator(rho: np.ndarray, operator: np.ndarray, targets: Iterable[int]) -> np.ndarray:
    matrix = np.asarray(rho, dtype=complex)
    n = int(np.log2(matrix.shape[0]))
    validate_density_matrix(matrix, n)
    target_tuple = _targets(targets, n)
    local_dim = 2 ** len(target_tuple)
    gate = np.asarray(operator, dtype=complex)
    if gate.shape != (local_dim, local_dim) or not np.all(np.isfinite(gate)):
        raise ValueError("Operator dimensions do not match target qubits.")
    if not np.allclose(gate.conj().T @ gate, np.eye(local_dim), atol=TOL):
        raise ValueError("Unitary operator must satisfy U†U = I.")

    rest = tuple(q for q in range(n) if q not in target_tuple)
    ket_order = target_tuple + rest
    bra_order = tuple(q + n for q in target_tuple + rest)
    permutation = ket_order + bra_order
    tensor = matrix.reshape((2,) * (2 * n)).transpose(permutation)
    rest_dim = 2 ** (n - len(target_tuple))
    tensor = tensor.reshape(local_dim, rest_dim, local_dim, rest_dim)
    evolved = np.einsum("ia,arbs,jb->irjs", gate, tensor, gate.conj(), optimize=True)
    evolved = evolved.reshape((2,) * (2 * n))
    inverse = np.argsort(permutation)
    return evolved.transpose(inverse).reshape(matrix.shape)


def apply_kraus_channel(rho: np.ndarray, kraus_operators: Iterable[np.ndarray], targets: Iterable[int]) -> np.ndarray:
    operators = [np.asarray(k, dtype=complex) for k in kraus_operators]
    if not operators:
        raise ValueError("At least one Kraus operator is required.")
    target_tuple = tuple(targets)
    dimension = 2 ** len(target_tuple)
    completeness = sum((k.conj().T @ k for k in operators), np.zeros((dimension, dimension), complex))
    if not np.allclose(completeness, np.eye(dimension), atol=TOL):
        raise ValueError("Kraus operators must satisfy sum(K†K) = I (trace preserving).")
    result = np.zeros_like(np.asarray(rho, dtype=complex))
    for operator in operators:
        result += apply_local_operator_nonunitary(rho, operator, target_tuple)
    # Numerical cleanup only; do not hide a physically invalid map.
    result = (result + result.conj().T) / 2
    trace = np.trace(result)
    if not np.isclose(trace, 1.0, atol=1e-8):
        raise ValueError("Quantum channel did not preserve trace.")
    return result / trace.real


def apply_local_operator_nonunitary(rho: np.ndarray, operator: np.ndarray, targets: Iterable[int]) -> np.ndarray:
    matrix = np.asarray(rho, dtype=complex)
    n = int(np.log2(matrix.shape[0]))
    validate_density_matrix(matrix, n)
    target_tuple = _targets(targets, n)
    local_dim = 2 ** len(target_tuple)
    gate = np.asarray(operator, dtype=complex)
    if gate.shape != (local_dim, local_dim):
        raise ValueError("Kraus operator dimensions do not match target qubits.")
    rest = tuple(q for q in range(n) if q not in target_tuple)
    permutation = target_tuple + rest + tuple(q + n for q in target_tuple + rest)
    tensor = matrix.reshape((2,) * (2 * n)).transpose(permutation)
    rest_dim = 2 ** (n - len(target_tuple))
    tensor = tensor.reshape(local_dim, rest_dim, local_dim, rest_dim)
    evolved = np.einsum("ia,arbs,jb->irjs", gate, tensor, gate.conj(), optimize=True)
    inverse = np.argsort(permutation)
    return evolved.reshape((2,) * (2 * n)).transpose(inverse).reshape(matrix.shape)


def partial_trace(rho: np.ndarray, keep: Iterable[int]) -> np.ndarray:
    matrix = np.asarray(rho, dtype=complex)
    n = int(np.log2(matrix.shape[0]))
    validate_density_matrix(matrix, n)
    kept = _targets(keep, n)
    traced = tuple(q for q in range(n) if q not in kept)
    permutation = kept + traced + tuple(q + n for q in kept + traced)
    tensor = matrix.reshape((2,) * (2 * n)).transpose(permutation)
    keep_dim, trace_dim = 2 ** len(kept), 2 ** len(traced)
    tensor = tensor.reshape(keep_dim, trace_dim, keep_dim, trace_dim)
    reduced = np.einsum("atbt->ab", tensor, optimize=True)
    return (reduced + reduced.conj().T) / 2


def gate_matrix(name: str, params: dict[str, Any] | None = None) -> tuple[np.ndarray, int]:
    p = params or {}
    if name == "i":
        return I2, 1
    if name == "x":
        return X, 1
    if name == "y":
        return Y, 1
    if name == "z":
        return Z, 1
    if name == "h":
        return H, 1
    if name in ("rx", "ry", "rz"):
        theta = float(p.get("theta", 0.0))
        if not np.isfinite(theta):
            raise ValueError("Rotation angle must be finite.")
        pauli = {"rx": X, "ry": Y, "rz": Z}[name]
        return np.cos(theta / 2) * I2 - 1j * np.sin(theta / 2) * pauli, 1
    if name == "cnot":
        return np.array([[1,0,0,0],[0,1,0,0],[0,0,0,1],[0,0,1,0]], complex), 2
    if name == "cz":
        return np.diag([1, 1, 1, -1]).astype(complex), 2
    if name == "swap":
        return np.array([[1,0,0,0],[0,0,1,0],[0,1,0,0],[0,0,0,1]], complex), 2
    raise ValueError(f"Unknown gate '{name}'.")


def channel_kraus(name: str, probability: float) -> list[np.ndarray]:
    p = float(probability)
    if not np.isfinite(p) or not 0 <= p <= 1:
        raise ValueError("Channel probability must be between 0 and 1.")
    if name == "bit_flip":
        return [np.sqrt(1-p) * I2, np.sqrt(p) * X]
    if name == "phase_flip":
        return [np.sqrt(1-p) * I2, np.sqrt(p) * Z]
    if name == "depolarizing":
        return [np.sqrt(1-p) * I2, np.sqrt(p/3) * X, np.sqrt(p/3) * Y, np.sqrt(p/3) * Z]
    if name == "amplitude_damping":
        return [
            np.array([[1, 0], [0, np.sqrt(1-p)]], complex),
            np.array([[0, np.sqrt(p)], [0, 0]], complex),
        ]
    if name == "phase_damping":
        return [
            np.sqrt(1-p) * I2,
            np.sqrt(p) * np.array([[1, 0], [0, 0]], complex),
            np.sqrt(p) * np.array([[0, 0], [0, 1]], complex),
        ]
    raise ValueError(f"Unknown noise channel '{name}'.")


def measure_qubit(rho: np.ndarray, target: int, seed: int | None = None) -> tuple[np.ndarray, int, float]:
    matrix = np.asarray(rho, dtype=complex)
    n = int(np.log2(matrix.shape[0]))
    _targets([target], n, 1)
    p0, p1 = [], []
    for outcome in (0, 1):
        projector = np.zeros((2, 2), complex)
        projector[outcome, outcome] = 1
        branch = apply_local_operator_nonunitary(matrix, projector, [target])
        (p0 if outcome == 0 else p1).append(branch)
    probabilities = np.array([np.trace(p0[0]).real, np.trace(p1[0]).real])
    probabilities = np.clip(probabilities, 0, 1)
    probabilities /= probabilities.sum()
    outcome = int(np.random.default_rng(seed).choice(2, p=probabilities))
    branch = p0[0] if outcome == 0 else p1[0]
    probability = float(probabilities[outcome])
    if probability <= 0:
        raise ValueError("Cannot normalize a zero-probability measurement branch.")
    return branch / probability, outcome, probability


def purity(rho: np.ndarray) -> float:
    matrix = validate_density_matrix(rho)
    return float(np.trace(matrix @ matrix).real)


def von_neumann_entropy(rho: np.ndarray) -> float:
    matrix = validate_density_matrix(rho)
    values = np.linalg.eigvalsh((matrix + matrix.conj().T) / 2)
    values = values[values > TOL]
    return float(-np.sum(values * np.log2(values)))


def run_density_circuit(
    n_qubits: int,
    initial_bits: Iterable[int] | None = None,
    initial_labels: Iterable[str] | None = None,
    operations: Iterable[dict[str, Any]] = (),
    seed: int = 42,
) -> dict[str, Any]:
    _dimension(n_qubits)
    if initial_bits is not None and initial_labels is not None:
        raise ValueError("Specify initial_bits or initial_labels, not both.")
    if initial_labels is not None:
        labels = tuple(initial_labels)
        if len(labels) != n_qubits:
            raise ValueError("initial_labels length must equal n_qubits.")
        rho = product_state_density(labels)
    else:
        bits = tuple(initial_bits) if initial_bits is not None else (0,) * n_qubits
        if len(bits) != n_qubits:
            raise ValueError("initial_bits length must equal n_qubits.")
        rho = basis_state_density(bits)

    events: list[dict[str, Any]] = []
    rng = np.random.default_rng(seed)
    for index, operation in enumerate(operations):
        kind = operation.get("type")
        targets = operation.get("targets", [])
        if kind == "gate":
            name = str(operation.get("name", "")).lower()
            gate, count = gate_matrix(name, operation.get("params"))
            target_tuple = _targets(targets, n_qubits, count)
            rho = apply_local_operator(rho, gate, target_tuple)
            events.append({"index": index, "type": "gate", "name": name, "targets": list(target_tuple)})
        elif kind == "channel":
            name = str(operation.get("name", "")).lower()
            target_tuple = _targets(targets, n_qubits, 1)
            probability = float(operation.get("probability", 0.0))
            rho = apply_kraus_channel(rho, channel_kraus(name, probability), target_tuple)
            events.append({"index": index, "type": "channel", "name": name, "targets": list(target_tuple), "probability": probability})
        elif kind == "measure":
            target_tuple = _targets(targets, n_qubits, 1)
            rho, outcome, probability = measure_qubit(rho, target_tuple[0], seed=int(rng.integers(0, 2**31 - 1)))
            events.append({"index": index, "type": "measure", "targets": list(target_tuple), "outcome": outcome, "probability": probability})
        else:
            raise ValueError(f"Unknown operation type '{kind}'.")
        validate_density_matrix(rho, n_qubits)

    diagonal = np.real(np.diag(rho))
    return {
        "n_qubits": n_qubits,
        "dimension": 2 ** n_qubits,
        "state_dimension_entries": (2 ** n_qubits) ** 2,
        "max_supported_qubits": MAX_QUBITS,
        "density_matrix": [[[float(v.real), float(v.imag)] for v in row] for row in rho],
        "measurement_probabilities": [float(v) for v in diagonal],
        "purity": purity(rho),
        "von_neumann_entropy_bits": von_neumann_entropy(rho),
        "trace": float(np.trace(rho).real),
        "minimum_eigenvalue": float(np.min(np.linalg.eigvalsh(rho))),
        "events": events,
        "seed": seed,
        "limitations": [
            "Dense density-matrix simulation uses O(4^n) storage and is capped at eight qubits.",
            "Noise channels are ideal mathematical Kraus maps, not hardware-calibrated device models.",
            "Measurement is sampled; gates and channels otherwise propagate exact ensemble density matrices up to floating-point error.",
            "This simulator does not provide a security proof or physical quantum communication.",
        ],
    }
