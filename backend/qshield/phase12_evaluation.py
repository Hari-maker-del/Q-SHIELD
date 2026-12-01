"""Phase 12 end-to-end protocol security evaluation and confidence intervals."""
from __future__ import annotations

from collections import defaultdict
from typing import Any

import numpy as np

from .protocol import ATTACK_STAGES, PROTOCOL_ATTACKS, run_protocol

DEFAULT_STATES = ("Z+", "Z-", "X+", "X-", "Y+", "Y-")
DEFAULT_BASES = ("X", "Y", "Z")
DEFAULT_ATTACKS = ("bit_flip", "phase_flip", "depolarizing", "amplitude_damping",
                   "intercept_resend", "forgery", "replay", "impersonation")


def _wilson(successes: int, trials: int, z: float = 1.959963984540054) -> list[float]:
    if trials <= 0:
        return [0.0, 1.0]
    p = successes / trials
    den = 1.0 + z * z / trials
    center = (p + z * z / (2 * trials)) / den
    half = z * np.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials)) / den
    return [float(max(0.0, center - half)), float(min(1.0, center + half))]


def _metrics(accepted: int, total: int) -> dict[str, Any]:
    rejected = total - accepted
    return {
        "trials": total,
        "accepted": accepted,
        "rejected": rejected,
        "acceptance_rate": accepted / total if total else 0.0,
        "rejection_rate": rejected / total if total else 0.0,
        "acceptance_rate_wilson_95ci": _wilson(accepted, total),
        "rejection_rate_wilson_95ci": _wilson(rejected, total),
    }


def run_security_evaluation(
    states: list[str] | None = None,
    measurement_bases: list[str] | None = None,
    attacks: list[str] | None = None,
    stages: list[str] | None = None,
    runs_per_scenario: int = 10,
    verification_repetitions: int = 128,
    acceptance_threshold: float = 0.90,
    seed: int = 20261212,
) -> dict[str, Any]:
    """Measure verifier decisions on honest and attacked end-to-end protocol runs.

    False rejection is measured on no-attack protocol executions. False acceptance
    is measured on executions where an attack is injected with probability 1.
    Wilson intervals describe the finite experiment, not cryptographic guarantees.
    """
    states = list(states or DEFAULT_STATES)
    measurement_bases = list(measurement_bases or DEFAULT_BASES)
    attacks = list(attacks or DEFAULT_ATTACKS)
    stages = list(stages or ATTACK_STAGES)
    if not states or any(s not in DEFAULT_STATES for s in states):
        raise ValueError("states must be a non-empty subset of the six Pauli eigenstates.")
    if not measurement_bases or any(b not in DEFAULT_BASES for b in measurement_bases):
        raise ValueError("measurement_bases must be a non-empty subset of X, Y, Z.")
    if not attacks or any(a not in DEFAULT_ATTACKS for a in attacks):
        raise ValueError("attacks must be a non-empty subset of supported non-honest attacks.")
    if not stages or any(s not in ATTACK_STAGES for s in stages):
        raise ValueError("stages must be a non-empty subset of supported transfer stages.")
    if not 1 <= runs_per_scenario <= 100:
        raise ValueError("runs_per_scenario must be between 1 and 100.")
    if not 1 <= verification_repetitions <= 1000:
        raise ValueError("verification_repetitions must be between 1 and 1000.")
    if not 0.5 < acceptance_threshold <= 1:
        raise ValueError("acceptance_threshold must be greater than 0.5 and at most 1.")
    scenario_count = len(states) * len(measurement_bases) * (1 + len(attacks) * len(stages))
    if scenario_count * runs_per_scenario > 10000:
        raise ValueError("Evaluation exceeds 10,000 protocol executions; reduce the scenario matrix.")

    honest_records: list[dict[str, Any]] = []
    attack_records: list[dict[str, Any]] = []
    run_index = 0
    for state in states:
        for basis in measurement_bases:
            for repeat in range(runs_per_scenario):
                run_index += 1
                result = run_protocol(
                    state_label=state, seed=seed + run_index, attack="none",
                    measurement_basis=basis, verification_repetitions=verification_repetitions,
                    acceptance_threshold=acceptance_threshold,
                )
                honest_records.append({"state": state, "measurement_basis": basis,
                                       "accepted": bool(result["accepted"])})
            for attack in attacks:
                applicable_stages = ["authentication"] if attack in ("replay", "impersonation") else stages
                for stage in applicable_stages:
                    for repeat in range(runs_per_scenario):
                        run_index += 1
                        result = run_protocol(
                            state_label=state, seed=seed + run_index, attack=attack,
                            attack_stage="alice_to_bob" if stage == "authentication" else stage,
                            attack_probability=1.0, measurement_basis=basis,
                            verification_repetitions=verification_repetitions,
                            acceptance_threshold=acceptance_threshold,
                        )
                        attack_records.append({
                            "state": state, "measurement_basis": basis,
                            "attack": attack, "stage": stage,
                            "accepted": bool(result["accepted"]),
                            "status": result["status"],
                            "rejection_stage": result["rejection_stage"],
                        })

    honest_accepted = sum(r["accepted"] for r in honest_records)
    attack_accepted = sum(r["accepted"] for r in attack_records)
    frr = len(honest_records) - honest_accepted
    far = attack_accepted
    grouped: dict[tuple[str, str, str, str], list[bool]] = defaultdict(list)
    for row in attack_records:
        grouped[(row["attack"], row["stage"], row["state"], row["measurement_basis"])].append(row["accepted"])
    scenarios = []
    for (attack, stage, state, basis), decisions in sorted(grouped.items()):
        accepted = sum(decisions)
        metrics = _metrics(accepted, len(decisions))
        scenarios.append({
            "attack": attack, "stage": stage, "state": state,
            "measurement_basis": basis, **metrics,
            "false_accept_rate": metrics["acceptance_rate"],
            "false_accept_rate_wilson_95ci": metrics["acceptance_rate_wilson_95ci"],
        })

    honest_by_state = []
    for state in states:
        decisions = [r["accepted"] for r in honest_records if r["state"] == state]
        honest_by_state.append({"state": state, **_metrics(sum(decisions), len(decisions))})

    return {
        "phase": 12,
        "title": "End-to-end quantum signature protocol security evaluation",
        "seed": seed,
        "configuration": {
            "states": states, "measurement_bases": measurement_bases,
            "attacks": attacks, "stages": stages,
            "runs_per_scenario": runs_per_scenario,
            "verification_repetitions": verification_repetitions,
            "acceptance_threshold": acceptance_threshold,
        },
        "honest_baseline": {
            **_metrics(honest_accepted, len(honest_records)),
            "false_rejection_count": frr,
            "false_rejection_rate": frr / len(honest_records),
            "false_rejection_rate_wilson_95ci": _wilson(frr, len(honest_records)),
            "by_state": honest_by_state,
        },
        "attacked_population": {
            **_metrics(attack_accepted, len(attack_records)),
            "false_acceptance_count": far,
            "false_acceptance_rate": far / len(attack_records) if attack_records else 0.0,
            "false_acceptance_rate_wilson_95ci": _wilson(far, len(attack_records)),
        },
        "scenario_results": scenarios,
        "ranking": sorted(
            [{"attack": attack, "stage": stage,
              "trials": len([r for r in attack_records if r["attack"] == attack and r["stage"] == stage]),
              "false_acceptances": sum(r["accepted"] for r in attack_records if r["attack"] == attack and r["stage"] == stage),
              "false_acceptance_rate": (
                  sum(r["accepted"] for r in attack_records if r["attack"] == attack and r["stage"] == stage)
                  / max(1, len([r for r in attack_records if r["attack"] == attack and r["stage"] == stage]))
              )}
             for attack in attacks for stage in (["authentication"] if attack in ("replay", "impersonation") else stages)],
            key=lambda item: (item["false_acceptance_rate"], item["attack"], item["stage"]),
        ),
        "interpretation": (
            "False rejection is the observed rejection fraction in honest protocol runs. "
            "False acceptance is the observed acceptance fraction when an attack is injected. "
            "The ranking is empirical for this simulator, state set, seed, and verifier threshold."
        ),
        "limitations": [
            "This evaluates the current idealized single-qubit Alice-Bob-Trent demonstration, not a production quantum-signature scheme.",
            "Replay and impersonation are abstract authentication-guard cases, not implemented nonce, identity, certificate, or channel-security protocols.",
            "Attacks are applied with probability one in the attacked population; stochastic channel behavior is represented by the protocol simulator.",
            "Wilson intervals quantify finite-run sampling uncertainty only; they are not cryptographic security bounds.",
            "Measurement basis affects intercept-resend only; other attack models do not use the basis argument.",
            "The QOTP demo key is locally generated and not securely provisioned; no physical quantum network, QKD, or hardware noise is modeled.",
            "The protocol assumes independent preparations from a known classical state description and does not clone unknown quantum states.",
            "No formal proof of unforgeability, authentication, non-repudiation, or unconditional security is provided.",
        ],
    }
