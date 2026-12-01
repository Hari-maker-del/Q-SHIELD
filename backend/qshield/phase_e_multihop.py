"""Phase E: sequential multi-hop density channels and correlated two-signal probes.

The channel pipeline is an exact logical CPTP ensemble model. The shared-ancilla
probe is a specific finite circuit, not an optimized or universal adversary.
Authentication classes are dependency-injection contracts with a demo adapter;
they are not production key management.
"""
from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any, Protocol, runtime_checkable

import numpy as np

from .adversarial import collective_shared_ancilla_attack
from .density_simulator import (
    apply_kraus_channel,
    channel_kraus,
    purity,
    von_neumann_entropy,
    validate_density_matrix,
)
from .quantum_core import state_from_label

STATES = ("Z+", "Z-", "X+", "X-", "Y+", "Y-")
CHANNELS = ("bit_flip", "phase_flip", "depolarizing", "amplitude_damping", "phase_damping")
STAGES = ("alice_to_bob", "bob_to_trent", "trent_to_bob")


@runtime_checkable
class KeyProvider(Protocol):
    """Injectable source of session-scoped authentication keys."""

    def get_key(self, session_id: str) -> bytes: ...


@runtime_checkable
class TranscriptAuthenticator(Protocol):
    """Injectable transcript integrity/authentication adapter."""

    def sign(self, session_id: str, sequence: int, payload: dict[str, Any]) -> str: ...
    def verify(self, session_id: str, sequence: int, payload: dict[str, Any], tag: str) -> bool: ...


class DeterministicResearchKeyProvider:
    """Reproducible demo key source; never use for production secrets."""

    def __init__(self, seed: int) -> None:
        self._seed = int(seed)

    def get_key(self, session_id: str) -> bytes:
        if not session_id or len(session_id) > 128:
            raise ValueError("session_id must contain 1 to 128 characters.")
        material = f"Q-SHIELD-PHASE-E-DEMO-ONLY:{self._seed}:{session_id}".encode()
        return hashlib.sha256(material).digest()


class HMACTranscriptAuthenticator:
    """HMAC adapter implementing the transcript-authenticator contract."""

    def __init__(self, key_provider: KeyProvider) -> None:
        self._key_provider = key_provider

    @staticmethod
    def _message(session_id: str, sequence: int, payload: dict[str, Any]) -> bytes:
        body = {"session_id": session_id, "sequence": sequence, "payload": payload}
        return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()

    def sign(self, session_id: str, sequence: int, payload: dict[str, Any]) -> str:
        if sequence < 0:
            raise ValueError("sequence must be non-negative.")
        return hmac.new(
            self._key_provider.get_key(session_id),
            self._message(session_id, sequence, payload),
            hashlib.sha256,
        ).hexdigest()

    def verify(self, session_id: str, sequence: int, payload: dict[str, Any], tag: str) -> bool:
        expected = self.sign(session_id, sequence, payload)
        return hmac.compare_digest(expected, str(tag))


def _diagnostics(rho: np.ndarray, reference: np.ndarray) -> dict[str, float]:
    matrix = validate_density_matrix(rho)
    eigen_min = float(np.linalg.eigvalsh((matrix + matrix.conj().T) / 2).min())
    fidelity_value = float(np.clip(np.vdot(reference, matrix @ reference).real, 0.0, 1.0))
    return {
        "reference_fidelity": fidelity_value,
        "trace": float(np.trace(matrix).real),
        "purity": purity(matrix),
        "von_neumann_entropy_bits": von_neumann_entropy(matrix),
        "minimum_eigenvalue": eigen_min,
    }


def _apply_stage(rho: np.ndarray, channel: str, probability: float, targets: list[int]) -> np.ndarray:
    operators = channel_kraus(channel, probability)
    result = rho
    for target in targets:
        result = apply_kraus_channel(result, operators, [target])
    return result


def run_multihop_correlated_evaluation(
    states: list[str] | None = None,
    channels: list[str] | None = None,
    probabilities: list[float] | None = None,
    first_state: str = "X+",
    second_state: str = "Y+",
    seed: int = 20261201,
) -> dict[str, Any]:
    """Compose channel maps through all three hops for single and paired signals.

    For the correlated branch, two signals first interact with one shared
    attacker ancilla (CNOT from each signal to the same ancilla), which is then
    traced out. Each hop's channel is applied independently to both signals.
    """
    selected_states = list(STATES if states is None else states)
    selected_channels = list(CHANNELS if channels is None else channels)
    stage_probabilities = [0.05, 0.05, 0.05] if probabilities is None else [float(p) for p in probabilities]

    if not selected_states or any(s not in STATES for s in selected_states):
        raise ValueError(f"states must be selected from: {', '.join(STATES)}")
    if not selected_channels or any(c not in CHANNELS for c in selected_channels):
        raise ValueError(f"channels must be selected from: {', '.join(CHANNELS)}")
    if len(set(selected_states)) != len(selected_states) or len(set(selected_channels)) != len(selected_channels):
        raise ValueError("states and channels must not contain duplicates.")
    if first_state not in STATES or second_state not in STATES:
        raise ValueError(f"correlated probe states must be selected from: {', '.join(STATES)}")
    if len(stage_probabilities) != 3 or any(not np.isfinite(p) or p < 0 or p > 1 for p in stage_probabilities):
        raise ValueError("probabilities must contain exactly three values between 0 and 1.")

    single_rows: list[dict[str, Any]] = []
    for label in selected_states:
        vector = state_from_label(label)
        reference = vector.copy()
        rho = np.outer(vector, vector.conj())
        stage_results = []
        for stage, probability in zip(STAGES, stage_probabilities):
            rho = _apply_stage(rho, selected_channels[0], probability, [0]) if len(selected_channels) == 1 else rho
            # Each selected channel is evaluated as an independent full path below.
            stage_results.append((stage, probability))
        for channel in selected_channels:
            path = np.outer(reference, reference.conj())
            trajectory = []
            for stage, probability in zip(STAGES, stage_probabilities):
                path = _apply_stage(path, channel, probability, [0])
                trajectory.append({"stage": stage, **_diagnostics(path, reference)})
            single_rows.append({
                "state": label,
                "channel": channel,
                "stage_results": trajectory,
                "final": trajectory[-1],
            })

    pair_vector = np.kron(state_from_label(first_state), state_from_label(second_state))
    pair_reference = pair_vector.copy()
    pair_rows: list[dict[str, Any]] = []
    probe = collective_shared_ancilla_attack(first_state, second_state)
    raw = np.asarray(probe["reduced_signal_density_matrix"], dtype=float)
    pair_rho = raw[:, :, 0] + 1j * raw[:, :, 1]
    validate_density_matrix(pair_rho, 2)
    initial_pair_diagnostics = _diagnostics(pair_rho, pair_reference)
    for channel in selected_channels:
        path = pair_rho.copy()
        trajectory = []
        for stage, probability in zip(STAGES, stage_probabilities):
            path = _apply_stage(path, channel, probability, [0, 1])
            trajectory.append({"stage": stage, **_diagnostics(path, pair_reference)})
        pair_rows.append({
            "states": [first_state, second_state],
            "channel": channel,
            "probe": "two signal qubits interact sequentially with one shared |0> ancilla; ancilla traced out",
            "after_probe": initial_pair_diagnostics,
            "stage_results": trajectory,
            "final": trajectory[-1],
        })

    session_id = f"phase-e-{int(seed)}"
    key_provider: KeyProvider = DeterministicResearchKeyProvider(seed)
    authenticator: TranscriptAuthenticator = HMACTranscriptAuthenticator(key_provider)
    demo_payload = {"phase": "E", "purpose": "provider-interface-self-test", "seed": int(seed)}
    tag = authenticator.sign(session_id, 0, demo_payload)
    auth_probe = {
        "key_provider": type(key_provider).__name__,
        "authenticator": type(authenticator).__name__,
        "signature_verified": authenticator.verify(session_id, 0, demo_payload, tag),
        "tamper_rejected": not authenticator.verify(session_id, 0, {**demo_payload, "tampered": True}, tag),
        "production_ready": False,
    }

    return {
        "phase": "E",
        "model": "sequential three-hop exact single-qubit CPTP composition plus a two-signal shared-ancilla probe",
        "configuration": {
            "states": selected_states,
            "channels": selected_channels,
            "stages": list(STAGES),
            "stage_probabilities": stage_probabilities,
            "correlated_probe_states": [first_state, second_state],
            "single_signal_scenario_count": len(single_rows),
            "correlated_two_signal_scenario_count": len(pair_rows),
            "seed": int(seed),
        },
        "single_signal_scenarios": single_rows,
        "correlated_two_signal_scenarios": pair_rows,
        "authentication_interface": auth_probe,
        "interpretation": "Each row composes all three hop channels in order. Correlated-probe results start from the reduced two-signal state after a specific shared-ancilla interaction; they are not a full cryptographic attack optimization.",
        "limitations": [
            "Logical known Pauli eigenstates only; no arbitrary unknown quantum message states.",
            "The three stages compose channel maps on the same density matrix, but do not implement the full Bell measurement, QOTP, metadata exchange and verifier circuit at density-matrix level.",
            "The shared-ancilla attack is one explicit CNOT probe circuit, not arbitrary coherent or optimal collective attack coverage.",
            "Channels are independent Markovian CPTP maps; no cross-hop memory, non-Markovian noise, loss, detector model or calibrated hardware parameters.",
            "KeyProvider and TranscriptAuthenticator are dependency-injection interfaces. The included deterministic seeded key adapter is a demo fixture, not production key management.",
            "No QKD, PKI, identity proofing, durable distributed replay protection, non-repudiation, or formal QDS security proof is provided.",
        ],
    }
