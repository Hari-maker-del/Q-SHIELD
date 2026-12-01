"""Reproducible Phase 6 validation matrix and report exporter.

Run from backend/: python -m qshield.validation --output-dir ../reports
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from .attacks import ATTACKS, run_attack
from .protocol import run_protocol
from .quantum_core import six_pauli_eigenstates

STATES = tuple(six_pauli_eigenstates())
QUANTUM_ATTACKS = (
    "bit_flip", "phase_flip", "depolarizing",
    "amplitude_damping", "intercept_resend", "forgery",
)
STAGES = ("alice_to_bob", "bob_to_trent", "trent_to_bob")


def wilson_interval(successes: int, total: int, z: float = 1.96) -> list[float]:
    if total == 0:
        return [0.0, 0.0]
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * ((p * (1 - p) / total) + z * z / (4 * total * total)) ** 0.5 / denominator
    return [max(0.0, center - margin), min(1.0, center + margin)]


def run_validation_suite(
    trials: int = 500,
    seed: int = 20261201,
    verification_repetitions: int = 64,
    acceptance_threshold: float = 0.90,
    protocol_repeats: int = 20,
) -> dict[str, Any]:
    if trials < 20:
        raise ValueError("trials must be at least 20.")
    if protocol_repeats < 1:
        raise ValueError("protocol_repeats must be at least one.")

    attack_rows: list[dict[str, Any]] = []
    sequence = 0
    for state in STATES:
        for attack in ATTACKS:
            bases = ("X", "Y", "Z") if attack == "intercept_resend" else ("Z",)
            for basis in bases:
                sequence += 1
                result = run_attack(
                    attack=attack,
                    state_label=state,
                    trials=trials,
                    strength=1.0,
                    seed=seed + sequence,
                    measurement_basis=basis,
                    verification_repetitions=verification_repetitions,
                    acceptance_threshold=acceptance_threshold,
                )
                attack_rows.append({
                    "state": state,
                    "attack": attack,
                    "measurement_basis": basis,
                    "trials": result["trials"],
                    "attacked_trials": result["attacked_trials"],
                    "detected_attacks": result["detected_attacks"],
                    "undetected_attacks": result["undetected_attacks"],
                    "detection_rate": result["detection_rate"],
                    "detection_rate_95ci_low": result["detection_rate_95ci"][0],
                    "detection_rate_95ci_high": result["detection_rate_95ci"][1],
                    "false_positive_rate": result["false_positive_rate"],
                    "mean_state_fidelity": result["mean_state_fidelity"],
                    "detection_method": result["detection_method"],
                    "seed": result["seed"],
                })

    protocol_rows: list[dict[str, Any]] = []
    protocol_sequence = 0
    for state in STATES:
        # Honest controls: no attack should alter the ideal message state.
        honest_accepted = 0
        for repeat in range(protocol_repeats):
            protocol_sequence += 1
            result = run_protocol(
                state_label=state,
                seed=seed + 100_000 + protocol_sequence,
                attack="none",
                verification_repetitions=verification_repetitions,
                acceptance_threshold=acceptance_threshold,
            )
            honest_accepted += int(result["accepted"])
        protocol_rows.append({
            "state": state, "attack": "none", "stage": "control",
            "runs": protocol_repeats, "accepted": honest_accepted,
            "rejected": protocol_repeats - honest_accepted,
            "rejection_rate": (protocol_repeats - honest_accepted) / protocol_repeats,
            "rejection_rate_95ci": wilson_interval(protocol_repeats - honest_accepted, protocol_repeats),
        })

        for attack in QUANTUM_ATTACKS:
            for stage in STAGES:
                rejected = 0
                trent_rejected = 0
                bob_rejected = 0
                for repeat in range(protocol_repeats):
                    protocol_sequence += 1
                    result = run_protocol(
                        state_label=state,
                        seed=seed + 100_000 + protocol_sequence,
                        attack=attack,
                        attack_stage=stage,
                        attack_probability=1.0,
                        verification_repetitions=verification_repetitions,
                        acceptance_threshold=acceptance_threshold,
                    )
                    rejected += int(not result["accepted"])
                    trent_rejected += int(result["status"] == "REJECTED_BY_TRENT")
                    bob_rejected += int(result["status"] == "REJECTED_BY_BOB")
                protocol_rows.append({
                    "state": state, "attack": attack, "stage": stage,
                    "runs": protocol_repeats, "accepted": protocol_repeats - rejected,
                    "rejected": rejected, "rejection_rate": rejected / protocol_repeats,
                    "rejection_rate_95ci": wilson_interval(rejected, protocol_repeats),
                    "trent_rejections": trent_rejected, "bob_rejections": bob_rejected,
                })

        for attack in ("replay", "impersonation"):
            result = run_protocol(
                state_label=state,
                seed=seed + 200_000 + protocol_sequence,
                attack=attack,
            )
            protocol_rows.append({
                "state": state, "attack": attack, "stage": "authentication_guard",
                "runs": 1, "accepted": int(result["accepted"]),
                "rejected": int(not result["accepted"]),
                "rejection_rate": float(not result["accepted"]),
                "rejection_rate_95ci": None,
                "note": "Deterministic abstract guard demonstration; not a real authentication protocol.",
            })

    return {
        "metadata": {
            "project": "Q-SHIELD",
            "phase": "Phase 6 research validation",
            "seed": seed,
            "trials_per_attack_case": trials,
            "verification_repetitions": verification_repetitions,
            "acceptance_threshold": acceptance_threshold,
            "protocol_repeats_per_case": protocol_repeats,
            "states": list(STATES),
            "attack_catalogue": list(ATTACKS),
            "quantum_protocol_attacks": list(QUANTUM_ATTACKS),
            "protocol_stages": list(STAGES),
            "attack_case_count": len(attack_rows),
            "protocol_case_count": len(protocol_rows),
        },
        "attack_matrix": attack_rows,
        "protocol_matrix": protocol_rows,
        "limitations": [
            "Idealized single-qubit state-vector and swap-test probability model; no physical quantum channel.",
            "Attack detection is conditional on attack-applied trials; empirical rates are not formal security proofs.",
            "Replay and impersonation are deterministic abstract guards, not implemented nonce or identity protocols.",
            "The protocol model assumes known classical state descriptions and independently prepared copies.",
            "The protocol QOTP key is generated locally for simulation; no real QKD or secure key provisioning.",
            "Wilson intervals describe Monte Carlo sampling uncertainty, not model uncertainty or a security guarantee.",
        ],
    }


def write_reports(report: dict[str, Any], output_dir: str | Path) -> list[str]:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    json_path = directory / "phase6-validation.json"
    csv_path = directory / "phase6-validation.csv"
    md_path = directory / "phase6-validation.md"

    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    rows = [
        {"suite": "attack", **row} for row in report["attack_matrix"]
    ] + [
        {"suite": "protocol", **row} for row in report["protocol_matrix"]
    ]
    columns = sorted({key for row in rows for key in row})
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)

    metadata = report["metadata"]
    attack_rows = report["attack_matrix"]
    protocol_rows = report["protocol_matrix"]
    lines = [
        "# Q-SHIELD Phase 6 Validation Report", "",
        "## Run configuration", "",
        f"- Seed: {metadata['seed']}",
        f"- Trials per attack case: {metadata['trials_per_attack_case']}",
        f"- Verification repetitions: {metadata['verification_repetitions']}",
        f"- Acceptance threshold: {metadata['acceptance_threshold']}",
        f"- Protocol repeats per statistical case: {metadata['protocol_repeats_per_case']}",
        f"- Attack matrix rows: {len(attack_rows)}",
        f"- Protocol matrix rows: {len(protocol_rows)}", "",
        "## Attack matrix", "",
        "| State | Attack | Basis | Detection | 95% Wilson CI | False positives | Mean fidelity |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for row in attack_rows:
        lines.append(
            f"| {row['state']} | {row['attack']} | {row['measurement_basis']} | "
            f"{row['detection_rate']:.3f} | "
            f"[{row['detection_rate_95ci_low']:.3f}, {row['detection_rate_95ci_high']:.3f}] | "
            f"{row['false_positive_rate']:.3f} | {row['mean_state_fidelity']:.4f} |"
        )
    lines += [
        "", "## Protocol matrix", "",
        "| State | Attack | Stage | Runs | Rejection rate | 95% Wilson CI | Trent rejects | Bob rejects |",
        "|---|---|---|---:|---:|---|---:|---:|",
    ]
    for row in protocol_rows:
        ci = row.get("rejection_rate_95ci")
        ci_text = f"[{ci[0]:.3f}, {ci[1]:.3f}]" if ci else "N/A (deterministic guard)"
        lines.append(
            f"| {row['state']} | {row['attack']} | {row['stage']} | {row['runs']} | "
            f"{row['rejection_rate']:.3f} | {ci_text} | "
            f"{row.get('trent_rejections', '—')} | {row.get('bob_rejections', '—')} |"
        )
    lines += ["", "## Limitations", ""]
    lines.extend(f"- {item}" for item in report["limitations"])
    lines += [
        "", "## Interpretation guidance", "",
        "A low detection rate is not automatically a software defect: some Pauli operations leave particular eigenstates unchanged up to global phase. Such cases are expected state/attack compatibility results and expose the need for diverse challenge states. Replay and impersonation results are guard-unit checks only.",
        "",
        "The Wilson intervals quantify finite Monte-carlo sampling uncertainty only. They do not account for model misspecification, adversary strategy coverage, implementation flaws, or prove cryptographic security.",
        "",
    ]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return [str(json_path), str(csv_path), str(md_path)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Q-SHIELD Phase 6 validation matrix.")
    parser.add_argument("--output-dir", default="../reports")
    parser.add_argument("--trials", type=int, default=500)
    parser.add_argument("--seed", type=int, default=20261201)
    parser.add_argument("--verification-repetitions", type=int, default=64)
    parser.add_argument("--acceptance-threshold", type=float, default=0.90)
    parser.add_argument("--protocol-repeats", type=int, default=20)
    args = parser.parse_args()
    report = run_validation_suite(
        trials=args.trials,
        seed=args.seed,
        verification_repetitions=args.verification_repetitions,
        acceptance_threshold=args.acceptance_threshold,
        protocol_repeats=args.protocol_repeats,
    )
    outputs = write_reports(report, args.output_dir)
    print(json.dumps({"metadata": report["metadata"], "reports": outputs}, indent=2))


if __name__ == "__main__":
    main()
