"""Phase 8 bounded adversarial experiments.

These are finite toy models: one signal qubit plus an ancilla, or two signal
qubits plus one shared ancilla. They are not universal coherent-attack proofs.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .quantum_core import normalize, state_from_label


def _cnot_matrix(control: int, target: int, qubits: int) -> np.ndarray:
    dimension = 2 ** qubits
    matrix = np.zeros((dimension, dimension), dtype=complex)
    for source in range(dimension):
        bits = [(source >> (qubits - 1 - i)) & 1 for i in range(qubits)]
        destination_bits = bits.copy()
        if bits[control]:
            destination_bits[target] ^= 1
        destination = 0
        for bit in destination_bits:
            destination = (destination << 1) | bit
        matrix[destination, source] = 1.0
    return matrix


def _partial_trace_last_qubit(state_vector: np.ndarray, total_qubits: int) -> np.ndarray:
    dimension = 2 ** total_qubits
    reshaped = state_vector.reshape(2 ** (total_qubits - 1), 2)
    return reshaped @ reshaped.conj().T


def _product_state(first: np.ndarray, second: np.ndarray) -> np.ndarray:
    return np.kron(normalize(first), normalize(second))


def entangling_ancilla_attack(state_label: str = "X+", seed: int = 7) -> dict[str, Any]:
    """CNOT signal->|0> ancilla and trace out attacker ancilla."""
    signal = state_from_label(state_label)
    initial = np.kron(signal, np.array([1, 0], dtype=complex))
    attacked = _cnot_matrix(0, 1, 2) @ initial
    reduced = _partial_trace_last_qubit(attacked, 2)
    original_density = np.outer(signal, signal.conj())
    return {
        "attack": "single_signal_entangling_ancilla",
        "state": state_label,
        "ancilla_initial_state": "|0>",
        "interaction": "CNOT(signal -> attacker_ancilla)",
        "reduced_signal_density_matrix": [
            [[float(v.real), float(v.imag)] for v in row] for row in reduced
        ],
        "input_purity": float(np.trace(original_density @ original_density).real),
        "output_purity": float(np.trace(reduced @ reduced).real),
        "reference_state_fidelity": float(np.vdot(signal, reduced @ signal).real),
        "ancilla_entangled": bool(np.linalg.matrix_rank(reduced, tol=1e-10) > 1),
        "seed": seed,
        "scope": "One-qubit CNOT-probe interaction only; no optimized/general attack.",
    }


def collective_shared_ancilla_attack(
    first_state: str = "X+",
    second_state: str = "Y+",
) -> dict[str, Any]:
    """Two signal qubits interact sequentially with one shared ancilla."""
    first = state_from_label(first_state)
    second = state_from_label(second_state)
    signal_pair = _product_state(first, second)
    initial = np.kron(signal_pair, np.array([1, 0], dtype=complex))
    unitary = _cnot_matrix(0, 2, 3) @ _cnot_matrix(1, 2, 3)
    attacked = unitary @ initial
    reduced = _partial_trace_last_qubit(attacked, 3)
    ideal_density = np.outer(signal_pair, signal_pair.conj())
    fidelity_value = float(np.vdot(signal_pair, reduced @ signal_pair).real)
    return {
        "attack": "two_signal_shared_ancilla_correlated_interaction",
        "states": [first_state, second_state],
        "interaction": "CNOT(signal_1 -> shared_ancilla), then CNOT(signal_2 -> shared_ancilla)",
        "reduced_signal_density_matrix": [
            [[float(v.real), float(v.imag)] for v in row] for row in reduced
        ],
        "joint_reference_fidelity": fidelity_value,
        "output_signal_purity": float(np.trace(reduced @ reduced).real),
        "input_purity": float(np.trace(ideal_density @ ideal_density).real),
        "scope": "A specific three-qubit correlated attack circuit, not arbitrary collective/coherent attack coverage.",
    }


def _canonical_packet_bytes(session_id: str, sequence: int, payload: dict[str, Any]) -> bytes:
    body = {"session_id": session_id, "sequence": sequence, "payload": payload}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def create_authenticated_packet(
    key: str, session_id: str, sequence: int, payload: dict[str, Any]
) -> dict[str, Any]:
    if not key or len(key) < 16:
        raise ValueError("Demo shared key must contain at least 16 characters.")
    if not session_id or len(session_id) < 8:
        raise ValueError("session_id must contain at least 8 characters.")
    if sequence < 0:
        raise ValueError("sequence must be non-negative.")
    mac = hmac.new(key.encode("utf-8"), _canonical_packet_bytes(session_id, sequence, payload), hashlib.sha256).hexdigest()
    return {"session_id": session_id, "sequence": sequence, "payload": payload, "mac": mac}


@dataclass
class TranscriptVerifier:
    """In-memory demonstration verifier; state must be persisted in production."""
    key: str
    expected_session_id: str
    next_sequence: int = 0
    accepted_digests: set[str] = field(default_factory=set)

    def verify(self, packet: dict[str, Any]) -> dict[str, Any]:
        required = {"session_id", "sequence", "payload", "mac"}
        if set(packet) != required:
            return {"accepted": False, "reason": "malformed_packet"}
        if packet["session_id"] != self.expected_session_id:
            return {"accepted": False, "reason": "wrong_session"}
        sequence = packet["sequence"]
        if not isinstance(sequence, int) or sequence != self.next_sequence:
            return {"accepted": False, "reason": "replay_or_out_of_order"}
        expected = hmac.new(
            self.key.encode("utf-8"),
            _canonical_packet_bytes(packet["session_id"], sequence, packet["payload"]),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(str(packet["mac"]), expected):
            return {"accepted": False, "reason": "authentication_failed"}
        digest = hashlib.sha256(_canonical_packet_bytes(packet["session_id"], sequence, packet["payload"])).hexdigest()
        if digest in self.accepted_digests:
            return {"accepted": False, "reason": "duplicate_packet"}
        self.accepted_digests.add(digest)
        self.next_sequence += 1
        return {"accepted": True, "reason": "authenticated_fresh_packet", "next_sequence": self.next_sequence}



class TranscriptSessionStore:
    """Process-local replay state for the transcript demo.

    This store is deliberately bounded and thread-safe, but it is not durable
    or shared across workers/instances. Use a transactional shared datastore
    before treating this as production replay protection.
    """

    def __init__(self, ttl_seconds: int = 1800, max_sessions: int = 10000) -> None:
        if ttl_seconds <= 0 or max_sessions <= 0:
            raise ValueError("ttl_seconds and max_sessions must be positive.")
        self.ttl_seconds = ttl_seconds
        self.max_sessions = max_sessions
        self._sessions: dict[str, tuple[TranscriptVerifier, str, float]] = {}
        self._lock = threading.RLock()

    def verify(
        self, key: str, expected_session_id: str, packet: dict[str, Any]
    ) -> dict[str, Any]:
        if not key or len(key) < 16:
            return {"accepted": False, "reason": "invalid_demo_key"}
        if not expected_session_id or len(expected_session_id) < 8:
            return {"accepted": False, "reason": "invalid_session"}
        now = time.monotonic()
        key_fingerprint = hashlib.sha256(key.encode("utf-8")).hexdigest()

        with self._lock:
            expired = [
                session_id
                for session_id, (_, _, last_seen) in self._sessions.items()
                if now - last_seen >= self.ttl_seconds
            ]
            for session_id in expired:
                del self._sessions[session_id]

            existing = self._sessions.get(expected_session_id)
            if existing is None:
                if not isinstance(packet, dict) or packet.get("sequence") != 0:
                    return {"accepted": False, "reason": "replay_or_out_of_order"}
                if len(self._sessions) >= self.max_sessions:
                    return {"accepted": False, "reason": "session_capacity_exceeded"}
                verifier = TranscriptVerifier(key, expected_session_id)
                result = verifier.verify(packet)
                if result["accepted"]:
                    self._sessions[expected_session_id] = (
                        verifier, key_fingerprint, now
                    )
                return result

            verifier, stored_fingerprint, _ = existing
            if not hmac.compare_digest(stored_fingerprint, key_fingerprint):
                return {"accepted": False, "reason": "authentication_failed"}

            result = verifier.verify(packet)
            if result["accepted"]:
                self._sessions[expected_session_id] = (
                    verifier, stored_fingerprint, now
                )
            return result

def verify_packet_once(key: str, expected_session_id: str, packet: dict[str, Any]) -> dict[str, Any]:
    verifier = TranscriptVerifier(key=key, expected_session_id=expected_session_id)
    return verifier.verify(packet)
