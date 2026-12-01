"""Phase D: authenticated QDS transcript binding and density-matrix noise study.

The HMAC transcript is a deterministic research fixture, not production key
management, PKI, or a distributed replay service.
"""
from __future__ import annotations

import hashlib
from typing import Any

import numpy as np

from .adversarial import TranscriptVerifier, create_authenticated_packet
from .density_simulator import apply_kraus_channel, channel_kraus, purity, von_neumann_entropy
from .qds_protocol import run_teleportation_qds
from .quantum_core import state_from_label

STATES = ("Z+", "Z-", "X+", "X-", "Y+", "Y-")
CHANNELS = ("bit_flip", "phase_flip", "depolarizing", "amplitude_damping", "phase_damping")
STAGES = ("alice_to_bob", "bob_to_trent", "trent_to_bob")


def run_authenticated_qds(
    state_label: str = "Y+",
    security_parameter: int = 4,
    seed: int = 20261201,
    attack: str = "none",
    attack_stage: str = "alice_to_bob",
    measurement_basis: str = "Z",
    tamper_sequence: int | None = None,
) -> dict[str, Any]:
    """Run QDS, then authenticate every actual teleportation metadata check.

    A packet is emitted for each check in protocol order. The QDS acceptance
    decision is withheld unless the complete ordered transcript verifies.
    """
    result = run_teleportation_qds(
        state_label=state_label,
        security_parameter=security_parameter,
        seed=seed,
        attack=attack,
        attack_stage=attack_stage,
        measurement_basis=measurement_basis,
    )
    session_id = hashlib.sha256(f"qshield-phase-d:{seed}:{state_label}".encode()).hexdigest()[:32]
    key = hashlib.sha256(f"qshield-demo-auth-key:{seed}".encode()).hexdigest()
    verifier = TranscriptVerifier(key=key, expected_session_id=session_id)
    groups = result["teleportation_metadata_checks"]
    events: list[dict[str, Any]] = []
    sequence = 0
    for stage in STAGES:
        for index, check in enumerate(groups[stage]):
            payload = {
                "protocol": result["protocol"],
                "state": state_label,
                "stage": stage,
                "copy_index": index,
                "bell_measurement": check["bell_measurement"],
                "measured_outcome": check["measured_outcome"],
                "decoded_outcome": check["decoded_outcome"],
                "consistent": bool(check["consistent"]),
            }
            packet = create_authenticated_packet(key, session_id, sequence, payload)
            if tamper_sequence == sequence:
                packet["payload"] = {**payload, "consistent": not payload["consistent"]}
            verification = verifier.verify(packet)
            events.append({
                "sequence": sequence,
                "stage": stage,
                "copy_index": index,
                "accepted": verification["accepted"],
                "reason": verification["reason"],
            })
            sequence += 1
    transcript_ok = len(events) > 0 and all(event["accepted"] for event in events)
    result["authenticated_transcript"] = {
        "session_id": session_id,
        "events": events,
        "event_count": len(events),
        "accepted": transcript_ok,
        "replay_protection": "strict monotonically increasing sequence, process-local verifier",
        "authentication": "HMAC-SHA256 over canonical JSON event payloads",
    }
    if not transcript_ok:
        result["accepted"] = False
        result["status"] = "REJECTED_AUTHENTICATION"
        result["rejection_stage"] = "authenticated_transcript"
    result["assumptions_and_limitations"].append(
        "Phase D transcript authentication uses a deterministic per-run demo key and in-memory verifier; it is not production PKI, QKD, durable replay protection, or a deployed authenticated channel."
    )
    return result


def run_density_channel_evaluation(
    states: list[str] | None = None,
    channels: list[str] | None = None,
    stages: list[str] | None = None,
    probability: float = 0.15,
) -> dict[str, Any]:
    """Evaluate exact one-qubit CPTP noise maps on density matrices."""
    selected_states = list(STATES if states is None else states)
    selected_channels = list(CHANNELS if channels is None else channels)
    selected_stages = list(STAGES if stages is None else stages)
    if not selected_states or any(item not in STATES for item in selected_states):
        raise ValueError(f"states must be selected from: {', '.join(STATES)}")
    if not selected_channels or any(item not in CHANNELS for item in selected_channels):
        raise ValueError(f"channels must be selected from: {', '.join(CHANNELS)}")
    if not selected_stages or any(item not in STAGES for item in selected_stages):
        raise ValueError(f"stages must be selected from: {', '.join(STAGES)}")
    if not np.isfinite(probability) or not 0 <= probability <= 1:
        raise ValueError("probability must be between 0 and 1")
    rows: list[dict[str, Any]] = []
    for state_label in selected_states:
        vector = state_from_label(state_label)
        rho = np.outer(vector, vector.conj())
        for channel in selected_channels:
            output = apply_kraus_channel(rho, channel_kraus(channel, probability), [0])
            state_fidelity = float(np.clip(np.vdot(vector, output @ vector).real, 0.0, 1.0))
            eigen_min = float(np.linalg.eigvalsh((output + output.conj().T) / 2).min())
            for stage in selected_stages:
                rows.append({
                    "state": state_label,
                    "channel": channel,
                    "stage": stage,
                    "probability": float(probability),
                    "state_fidelity": state_fidelity,
                    "trace": float(np.trace(output).real),
                    "purity": purity(output),
                    "von_neumann_entropy_bits": von_neumann_entropy(output),
                    "minimum_eigenvalue": eigen_min,
                })
    return {
        "phase": "D",
        "model": "exact single-qubit density-matrix CPTP channel; one channel application per selected boundary",
        "configuration": {
            "states": selected_states,
            "channels": selected_channels,
            "stages": selected_stages,
            "probability": float(probability),
            "scenario_count": len(rows),
        },
        "scenarios": rows,
        "interpretation": "Density-matrix channel outputs are ensemble averages computed by Kraus maps; they are not sampled physical trajectories or hardware measurements.",
        "limitations": [
            "Single-qubit logical message states only; no physical teleportation network or photon loss model.",
            "Each selected stage is a separate placement scenario, not a sequential composition across all three hops.",
            "Independent Markovian CPTP channels only; correlated drift, non-Markovian noise and arbitrary coherent multi-signal adversaries are not covered.",
            "The probability parameter follows the simulator's channel-specific Kraus convention and is not calibrated to a device.",
            "Numerical channel results and transcript fixtures are research evidence, not a formal QDS security proof.",
        ],
    }
