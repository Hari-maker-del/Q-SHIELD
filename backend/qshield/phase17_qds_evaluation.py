"""Phase 17: QDS-specific adversarial evaluation.

Channel attacks are injected into the logical qubit at the selected teleportation
boundary and evaluated by Trent/Bob's actual simulated swap-test decisions.
Classical control-plane attacks are evaluated separately with an HMAC-authenticated
transcript fixture and a session replay cache. The two populations are never pooled.
"""
from __future__ import annotations

from collections import defaultdict
import hashlib
import hmac
import json
from typing import Any

import numpy as np

from .qds_protocol import ATTACK_STAGES, run_teleportation_qds

DEFAULT_STATES = ("Z+", "Z-", "X+", "X-", "Y+", "Y-")
CHANNEL_ATTACKS = (
    "bit_flip", "phase_flip", "depolarizing",
    "amplitude_damping", "intercept_resend", "forgery",
)
CONTROL_ATTACKS = (
    "replay", "impersonation", "unauthorized_verification", "transcript_tamper",
)
PRINCIPALS = {"signer": "Alice", "recipient": "Bob", "arbitrator": "Trent"}


def wilson_interval(successes: int, trials: int, z: float = 1.959963984540054) -> list[float]:
    """Two-sided 95% Wilson score interval for a binomial proportion."""
    if trials <= 0:
        return [0.0, 1.0]
    p = successes / trials
    den = 1.0 + z * z / trials
    center = (p + z * z / (2.0 * trials)) / den
    half = z * np.sqrt(p * (1.0 - p) / trials + z * z / (4.0 * trials * trials)) / den
    return [float(max(0.0, center - half)), float(min(1.0, center + half))]


def _rate_metrics(successes: int, trials: int, label: str) -> dict[str, Any]:
    rate = successes / trials if trials else 0.0
    return {
        "trials": trials,
        label + "_count": successes,
        label + "_rate": rate,
        label + "_rate_wilson_95ci": wilson_interval(successes, trials),
    }


def _canonical_bytes(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _sign_transcript(payload: dict[str, Any], key: bytes) -> dict[str, Any]:
    return {
        "payload": payload,
        "mac": hmac.new(key, _canonical_bytes(payload), hashlib.sha256).hexdigest(),
    }


def _verify_transcript(
    packet: dict[str, Any],
    key: bytes,
    caller: str,
    consumed_sessions: set[str],
) -> tuple[bool, str]:
    payload = packet.get("payload")
    mac = packet.get("mac")
    if not isinstance(payload, dict) or not isinstance(mac, str):
        return False, "malformed_packet"
    expected_mac = hmac.new(key, _canonical_bytes(payload), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(mac, expected_mac):
        return False, "transcript_authentication_failed"
    if payload.get("signer") != PRINCIPALS["signer"]:
        return False, "signer_identity_mismatch"
    if payload.get("recipient") != PRINCIPALS["recipient"]:
        return False, "recipient_binding_mismatch"
    if payload.get("arbitrator") != PRINCIPALS["arbitrator"]:
        return False, "arbitrator_binding_mismatch"
    if caller != PRINCIPALS["arbitrator"]:
        return False, "unauthorized_verifier"
    session_id = payload.get("session_id")
    if not isinstance(session_id, str) or not session_id:
        return False, "missing_session_id"
    if session_id in consumed_sessions:
        return False, "replayed_session"
    consumed_sessions.add(session_id)
    return True, "accepted"


def _run_control_attack(attack: str, seed: int, trial: int) -> dict[str, Any]:
    """Exercise a separate authenticated-classical-control model."""
    key = hashlib.sha256(f"Q-SHIELD-phase17-test-key:{seed}:{trial}".encode()).digest()
    payload = {
        "session_id": f"qds-{seed}-{trial}",
        "signer": PRINCIPALS["signer"],
        "recipient": PRINCIPALS["recipient"],
        "arbitrator": PRINCIPALS["arbitrator"],
        "message_digest": hashlib.sha256(f"message:{seed}:{trial}".encode()).hexdigest(),
        "sequence": 0,
    }
    packet = _sign_transcript(payload, key)
    consumed: set[str] = set()

    if attack == "replay":
        first_ok, _ = _verify_transcript(packet, key, "Trent", consumed)
        accepted, reason = _verify_transcript(packet, key, "Trent", consumed)
        if not first_ok:
            raise RuntimeError("Control fixture failed to accept its initial valid session.")
    elif attack == "impersonation":
        forged = json.loads(json.dumps(packet))
        forged["payload"]["signer"] = "Mallory"
        accepted, reason = _verify_transcript(forged, key, "Trent", consumed)
    elif attack == "unauthorized_verification":
        accepted, reason = _verify_transcript(packet, key, "Mallory", consumed)
    elif attack == "transcript_tamper":
        altered = json.loads(json.dumps(packet))
        altered["payload"]["message_digest"] = "00" * 32
        accepted, reason = _verify_transcript(altered, key, "Trent", consumed)
    else:
        raise ValueError(f"Unsupported control-plane attack: {attack}")
    return {"accepted": accepted, "reason": reason, "mode": "hmac_transcript_guard_fixture"}


def _summarize_decisions(rows: list[dict[str, Any]], decision_key: str = "accepted") -> dict[str, Any]:
    accepted = sum(bool(row[decision_key]) for row in rows)
    rejected = len(rows) - accepted
    return {
        "trials": len(rows),
        "accepted": accepted,
        "rejected": rejected,
        "acceptance_rate": accepted / len(rows) if rows else 0.0,
        "rejection_rate": rejected / len(rows) if rows else 0.0,
        "acceptance_rate_wilson_95ci": wilson_interval(accepted, len(rows)),
        "rejection_rate_wilson_95ci": wilson_interval(rejected, len(rows)),
    }


def run_qds_adversarial_evaluation(
    states: list[str] | None = None,
    channel_attacks: list[str] | None = None,
    control_attacks: list[str] | None = None,
    stages: list[str] | None = None,
    runs_per_scenario: int = 20,
    security_parameter: int = 4,
    seed: int = 20261201,
    measurement_basis: str = "Z",
) -> dict[str, Any]:
    """Run separate honest, quantum-channel, and classical-control populations."""
    states = list(states or DEFAULT_STATES)
    channel_attacks = list(channel_attacks or CHANNEL_ATTACKS)
    control_attacks = list(control_attacks or CONTROL_ATTACKS)
    stages = list(stages or ATTACK_STAGES)
    if not states or len(set(states)) != len(states) or any(s not in DEFAULT_STATES for s in states):
        raise ValueError("states must be a non-empty unique subset of the six Pauli eigenstates.")
    if not channel_attacks or len(set(channel_attacks)) != len(channel_attacks) or any(a not in CHANNEL_ATTACKS for a in channel_attacks):
        raise ValueError("channel_attacks must be a non-empty unique subset of supported quantum attacks.")
    if not control_attacks or len(set(control_attacks)) != len(control_attacks) or any(a not in CONTROL_ATTACKS for a in control_attacks):
        raise ValueError("control_attacks must be a non-empty unique subset of supported control attacks.")
    if not stages or len(set(stages)) != len(stages) or any(s not in ATTACK_STAGES for s in stages):
        raise ValueError("stages must be a non-empty unique subset of the three teleportation stages.")
    if not 1 <= runs_per_scenario <= 100:
        raise ValueError("runs_per_scenario must be between 1 and 100.")
    if not 1 <= security_parameter <= 16:
        raise ValueError("security_parameter must be between 1 and 16.")
    if measurement_basis not in ("X", "Y", "Z"):
        raise ValueError("measurement_basis must be X, Y, or Z.")
    channel_trials = len(states) * len(channel_attacks) * len(stages) * runs_per_scenario
    honest_trials = len(states) * runs_per_scenario
    control_trials = len(control_attacks) * runs_per_scenario
    if channel_trials + honest_trials + control_trials > 5000:
        raise ValueError("Evaluation exceeds 5,000 protocol/control trials; reduce states, attacks, stages, or runs_per_scenario.")

    honest_rows: list[dict[str, Any]] = []
    channel_rows: list[dict[str, Any]] = []
    control_rows: list[dict[str, Any]] = []
    run_index = 0

    for state in states:
        for repeat in range(runs_per_scenario):
            run_index += 1
            result = run_teleportation_qds(
                state_label=state, security_parameter=security_parameter,
                seed=seed + run_index, attack="none",
            )
            honest_rows.append({
                "state": state, "accepted": bool(result["accepted"]),
                "status": result["status"], "rejection_stage": result["rejection_stage"],
            })

        for attack in channel_attacks:
            for stage in stages:
                for repeat in range(runs_per_scenario):
                    run_index += 1
                    result = run_teleportation_qds(
                        state_label=state, security_parameter=security_parameter,
                        seed=seed + run_index, attack=attack, attack_stage=stage,
                        measurement_basis=measurement_basis,
                    )
                    channel_rows.append({
                        "state": state, "attack": attack, "stage": stage,
                        "accepted": bool(result["accepted"]), "status": result["status"],
                        "rejection_stage": result["rejection_stage"],
                        "trent_tests": result["verification"]["trent"]["tests"],
                        "trent_passed": result["verification"]["trent"]["passed"],
                        "bob_tests": result["verification"]["bob"]["tests"],
                        "bob_passed": result["verification"]["bob"]["passed"],
                    })

    for attack in control_attacks:
        for repeat in range(runs_per_scenario):
            run_index += 1
            row = _run_control_attack(attack, seed, run_index)
            control_rows.append({"attack": attack, **row})

    honest = _summarize_decisions(honest_rows)
    channel_summary = _summarize_decisions(channel_rows)
    control_summary = _summarize_decisions(control_rows)

    channel_groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in channel_rows:
        channel_groups[(row["attack"], row["stage"], row["state"])].append(row)
    channel_scenarios = []
    for (attack, stage, state), rows in sorted(channel_groups.items()):
        summary = _summarize_decisions(rows)
        channel_scenarios.append({
            "attack": attack, "stage": stage, "state": state, **summary,
            "false_accept_rate": summary["acceptance_rate"],
            "false_accept_rate_wilson_95ci": summary["acceptance_rate_wilson_95ci"],
        })

    control_scenarios = []
    for attack in control_attacks:
        rows = [row for row in control_rows if row["attack"] == attack]
        summary = _summarize_decisions(rows)
        control_scenarios.append({
            "attack": attack, **summary,
            "bypass_rate": summary["acceptance_rate"],
            "bypass_rate_wilson_95ci": summary["acceptance_rate_wilson_95ci"],
            "rejection_reasons": dict(sorted({
                reason: sum(row["reason"] == reason for row in rows)
                for reason in {row["reason"] for row in rows}
            }.items())),
            "model": "HMAC-SHA256 authenticated transcript and in-memory session replay guard",
        })

    honest_rejections = honest["rejected"]
    channel_false_accepts = channel_summary["accepted"]
    control_bypasses = control_summary["accepted"]
    return {
        "phase": 17,
        "title": "QDS adversarial testing and statistical evaluation",
        "seed": seed,
        "configuration": {
            "states": states, "channel_attacks": channel_attacks,
            "control_attacks": control_attacks, "stages": stages,
            "runs_per_scenario": runs_per_scenario,
            "security_parameter": security_parameter,
            "measurement_basis": measurement_basis,
            "channel_attack_trials": channel_trials,
            "honest_trials": honest_trials,
            "control_attack_trials": control_trials,
        },
        "honest_baseline": {
            **honest,
            "false_rejection_count": honest_rejections,
            "false_rejection_rate": honest_rejections / honest_trials if honest_trials else 0.0,
            "false_rejection_rate_wilson_95ci": wilson_interval(honest_rejections, honest_trials),
            "by_state": [
                {"state": state, **_summarize_decisions([r for r in honest_rows if r["state"] == state])}
                for state in states
            ],
        },
        "quantum_channel_attacks": {
            **channel_summary,
            "false_acceptance_count": channel_false_accepts,
            "false_acceptance_rate": channel_false_accepts / channel_trials if channel_trials else 0.0,
            "false_acceptance_rate_wilson_95ci": wilson_interval(channel_false_accepts, channel_trials),
            "detection_rate": channel_summary["rejected"] / channel_trials if channel_trials else 0.0,
            "detection_rate_wilson_95ci": wilson_interval(channel_summary["rejected"], channel_trials),
            "scenarios": channel_scenarios,
        },
        "classical_control_attacks": {
            **control_summary,
            "bypass_count": control_bypasses,
            "bypass_rate": control_bypasses / control_trials if control_trials else 0.0,
            "bypass_rate_wilson_95ci": wilson_interval(control_bypasses, control_trials),
            "blocked_rate": control_summary["rejected"] / control_trials if control_trials else 0.0,
            "scenarios": control_scenarios,
        },
        "interpretation": (
            "FRR is measured only on honest logical QDS executions. Channel FAR is measured only "
            "on attacks injected into the quantum state at a specified teleportation boundary. "
            "Classical control-plane bypass is measured separately by an HMAC-SHA256 transcript "
            "fixture and an in-memory replay cache. Wilson intervals quantify finite-sample "
            "uncertainty only; none of these empirical rates is a cryptographic security proof."
        ),
        "limitations": [
            "Quantum channel attacks are applied to ideal logical single-qubit states; no physical channel, photon loss, hardware noise, or entangled multi-signal adversary is modeled.",
            "The teleportation-QDS engine remains a logical model: its Bell-pair/outcome metadata is constructed from the sampled Bell outcome rather than transmitted through a physical authenticated channel.",
            "QKD and long-term key management are not implemented; seeded test keys stand in for pre-shared secret material.",
            "The HMAC-SHA256 control-plane fixture assumes a pre-shared authentication key. It is not a PKI, certificate, identity-proofing, distributed replay store, or production channel implementation.",
            "Replay, impersonation, unauthorized-verification and transcript-tampering results are separate control-plane checks and are not counted as quantum-channel attack detections.",
            "The simulator supports known classical descriptions of pure single-qubit Pauli eigenstates only.",
            "Wilson intervals express sampling uncertainty, not a bound against arbitrary quantum adversaries. Formal unforgeability and non-repudiation proofs remain outside this implementation.",
        ],
    }
