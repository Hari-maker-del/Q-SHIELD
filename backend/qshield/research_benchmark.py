"""Phase 7: theory-vs-simulation benchmarks and research gap register."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

from .attacks import run_attack
from .quantum_core import X, Y, Z, fidelity, state_from_label, six_pauli_eigenstates
from .statistics import binomial_acceptance_probability

STATES = tuple(six_pauli_eigenstates())
QUANTUM_ATTACKS = ("bit_flip", "phase_flip", "depolarizing", "amplitude_damping", "intercept_resend", "forgery")
PAULI = {"X": X, "Y": Y, "Z": Z}
BASIS_LABELS = {"X": ("X+", "X-"), "Y": ("Y+", "Y-"), "Z": ("Z+", "Z-")}


def theoretical_attack_fidelity(state_label: str, attack: str, strength: float = 0.35, basis: str = "Z") -> float:
    """Expected pure-reference fidelity after the attack, conditional on attack.

    This computes the analytic expectation for the implemented single-qubit
    channel/trajectory models. It does not model a multi-qubit adversary.
    """
    if not 0.0 <= strength <= 1.0:
        raise ValueError("strength must be between 0 and 1.")
    if attack not in QUANTUM_ATTACKS:
        raise ValueError(f"Unsupported quantum attack: {attack}")
    if basis not in ("X", "Y", "Z"):
        raise ValueError("basis must be X, Y, or Z.")

    psi = state_from_label(state_label)
    if attack == "bit_flip":
        return fidelity(psi, X @ psi)
    if attack == "phase_flip":
        return fidelity(psi, Z @ psi)
    if attack == "depolarizing":
        return sum(fidelity(psi, gate @ psi) for gate in (X, Y, Z)) / 3.0
    if attack == "amplitude_damping":
        gamma = strength
        k0 = np.array([[1, 0], [0, np.sqrt(1 - gamma)]], dtype=complex)
        k1 = np.array([[0, np.sqrt(gamma)], [0, 0]], dtype=complex)
        # Average trajectory fidelity: sum_i |<psi|K_i|psi>|^2.
        return float(sum(abs(np.vdot(psi, k @ psi)) ** 2 for k in (k0, k1)))
    if attack == "intercept_resend":
        basis_states = [state_from_label(label) for label in BASIS_LABELS[basis]]
        probabilities = [abs(np.vdot(vector, psi)) ** 2 for vector in basis_states]
        # Outcome b occurs with probability p_b and resends |b>, whose fidelity is p_b.
        return float(sum(p * p for p in probabilities))
    # A normalized complex Gaussian vector is Haar distributed for a qubit;
    # expected overlap fidelity with any fixed pure qubit is 1/2.
    return 0.5


def reference_resource_counts(security_parameter: int, message_qubits: int = 1) -> dict[str, int]:
    """Counts stated by Xu et al. (2026), scaled by message-qubit count."""
    if security_parameter < 1 or message_qubits < 1:
        raise ValueError("security_parameter and message_qubits must be positive.")
    lam, n = security_parameter, message_qubits
    return {
        "security_parameter": lam,
        "message_qubits": n,
        "message_state_copies": (4 * lam + 1) * n,
        "bell_pairs": (5 * lam + 3) * n,
        "teleportation_rounds": (5 * lam + 3) * n,
        "swap_test_comparisons": 2 * lam * n,
        "controlled_swap_gates": 2 * lam * n,
    }


def current_prototype_resource_counts() -> dict[str, int | str]:
    """Logical operations currently called by one honest single-qubit run."""
    return {
        "message_qubits": 1,
        "independent_state_preparations_from_known_description": 3,
        "ideal_teleportation_calls": 3,
        "bell_pairs_consumed_in_idealized_model": 3,
        "swap_test_decision_points": 2,
        "physical_controlled_swap_gates": 0,
        "note": "Swap-test outcomes are sampled from an ideal probability formula; no physical SWAP circuit or multi-qubit resource is simulated.",
    }


def threat_coverage() -> list[dict[str, str]]:
    return [
        {"threat": "Single-qubit Pauli bit/phase manipulation", "coverage": "Implemented", "evidence": "X and Z unitary injection; eigenstate invariance is analytically tested.", "gap": "Single-qubit ideal channel only."},
        {"threat": "Random Pauli depolarization", "coverage": "Implemented", "evidence": "Uniform random X/Y/Z trajectory.", "gap": "No general CPTP noise model or correlated noise."},
        {"threat": "Amplitude damping", "coverage": "Implemented", "evidence": "Sampled single-qubit Kraus trajectories.", "gap": "No hardware-calibrated noise parameters."},
        {"threat": "Intercept-resend", "coverage": "Partial", "evidence": "Single-qubit projective measurement and resend in X/Y/Z.", "gap": "No decoy-state sequence or multi-party eavesdropper model."},
        {"threat": "State substitution / forgery", "coverage": "Partial", "evidence": "Random pure-qubit substitution.", "gap": "No chosen-message or transcript-aware forgery game."},
        {"threat": "Replay", "coverage": "Placeholder", "evidence": "Attack-marked abstract guard rejects immediately.", "gap": "No nonce, sequence number, transcript binding, or freshness protocol."},
        {"threat": "Impersonation", "coverage": "Placeholder", "evidence": "Attack-marked abstract identity guard rejects immediately.", "gap": "No credentials, signatures, certificates, or identity lifecycle."},
        {"threat": "Man-in-the-middle", "coverage": "Not implemented", "evidence": "No coordinated two-sided channel adversary.", "gap": "Needs transcript and authenticated-channel adversary model."},
        {"threat": "Entanglement-assisted attack", "coverage": "Not implemented", "evidence": "No adversarial ancilla or joint quantum state.", "gap": "Requires multi-qubit density/state-vector model."},
        {"threat": "Collective / coherent attack", "coverage": "Not implemented", "evidence": "Trials are independent single-qubit experiments.", "gap": "Requires joint multi-copy adversarial strategy and proof."},
        {"threat": "Dishonest signer / verifier", "coverage": "Not implemented", "evidence": "No formal unforgeability or non-repudiation games.", "gap": "Requires role-specific game definitions and transcript evidence."},
        {"threat": "Key compromise / side channel", "coverage": "Not implemented", "evidence": "Keys are locally generated demo values.", "gap": "No secure key lifecycle, endpoint or implementation leakage model."},
    ]


def run_research_benchmark(
    seed: int = 20261202,
    replicates: int = 20,
    trials_per_replicate: int = 250,
    attack_probability: float = 0.35,
    verification_repetitions: int = 64,
    acceptance_threshold: float = 0.90,
) -> dict[str, Any]:
    if replicates < 2:
        raise ValueError("replicates must be at least 2.")
    if trials_per_replicate < 20:
        raise ValueError("trials_per_replicate must be at least 20.")
    if not 0.0 <= attack_probability <= 1.0:
        raise ValueError("attack_probability must be between 0 and 1.")

    rows: list[dict[str, Any]] = []
    case_index = 0
    for state in STATES:
        for attack in QUANTUM_ATTACKS:
            basis = "Z"
            expected_conditional = theoretical_attack_fidelity(state, attack, attack_probability, basis)
            expected_overall = 1.0 - attack_probability * (1.0 - expected_conditional)
            replicate_means: list[float] = []
            conditional_detection: list[float] = []
            for replicate in range(replicates):
                case_index += 1
                result = run_attack(
                    attack=attack,
                    state_label=state,
                    trials=trials_per_replicate,
                    strength=attack_probability,
                    seed=seed + case_index * 1009 + replicate,
                    measurement_basis=basis,
                    verification_repetitions=verification_repetitions,
                    acceptance_threshold=acceptance_threshold,
                )
                replicate_means.append(result["mean_state_fidelity"])
                conditional_detection.append(result["detection_rate"])
            mean = float(np.mean(replicate_means))
            standard_error = float(np.std(replicate_means, ddof=1) / np.sqrt(replicates))
            low = max(0.0, mean - 1.96 * standard_error)
            high = min(1.0, mean + 1.96 * standard_error)
            z_score = (mean - expected_overall) / standard_error if standard_error > 0 else (0.0 if abs(mean - expected_overall) < 1e-12 else float("inf"))
            rows.append({
                "state": state,
                "attack": attack,
                "measurement_basis": basis,
                "attack_probability": attack_probability,
                "replicates": replicates,
                "trials_per_replicate": trials_per_replicate,
                "expected_conditional_attack_fidelity": expected_conditional,
                "expected_overall_mean_fidelity": expected_overall,
                "empirical_mean_fidelity": mean,
                "empirical_mean_fidelity_ci95_low": low,
                "empirical_mean_fidelity_ci95_high": high,
                "fidelity_z_score": float(z_score),
                "theory_consistent_within_3_5_se": bool(abs(z_score) <= 3.5),
                "mean_conditional_detection_rate": float(np.mean(conditional_detection)),
                "seed_base": seed + case_index * 1009,
            })

    threshold_rows: list[dict[str, Any]] = []
    for f_max in (0.0, 0.25, 0.5, 0.75, 0.9):
        for repetitions in (8, 16, 32, 64, 128):
            for threshold in (0.75, 0.90, 1.0):
                threshold_rows.append({
                    "fidelity_max": f_max,
                    "repetitions": repetitions,
                    "acceptance_threshold": threshold,
                    "exact_false_accept_probability": binomial_acceptance_probability(f_max, repetitions, threshold),
                })

    resource_rows = [
        reference_resource_counts(lam, n)
        for lam in (1, 8, 32, 64, 128)
        for n in (1, 4, 16)
    ]
    return {
        "metadata": {
            "project": "Q-SHIELD",
            "phase": "Phase 7 research benchmarking and security evaluation",
            "seed": seed,
            "replicates": replicates,
            "trials_per_replicate": trials_per_replicate,
            "attack_probability": attack_probability,
            "verification_repetitions": verification_repetitions,
            "acceptance_threshold": acceptance_threshold,
            "theory_comparison_cases": len(rows),
            "threshold_sweep_cases": len(threshold_rows),
            "resource_scaling_cases": len(resource_rows),
        },
        "theory_vs_simulation": rows,
        "threshold_sweep": threshold_rows,
        "reference_resource_scaling": resource_rows,
        "prototype_resource_count": current_prototype_resource_counts(),
        "threat_coverage": threat_coverage(),
        "interpretation": [
            "Theory comparisons cover only the explicitly implemented single-qubit trajectory models.",
            "The empirical fidelity confidence interval is a replicate-level normal approximation; it is a diagnostic, not a security bound.",
            "A theory-consistency flag checks model implementation against the derived expectation; it is not a cryptographic security result.",
            "Reference resource counts are transcribed from the published protocol's resource summary and are not measured by this prototype.",
            "The current prototype is a simplified three-teleportation-hop, one-qubit educational model, not a full implementation of the published multi-copy scheme.",
            "Replay and impersonation are abstract guards. MITM, entanglement-assisted, collective/coherent, dishonest-party, key-compromise and side-channel attacks are not implemented.",
        ],
        "limitations": [
            "No physical quantum device, noisy circuit, QKD, authenticated classical channel, or production key management.",
            "No formal proof of unforgeability, non-repudiation, or composable security.",
            "No multi-qubit entanglement or joint adversarial channel model.",
            "Known classical state-description assumption; no cloning of arbitrary unknown states.",
        ],
    }


def write_benchmark_reports(report: dict[str, Any], output_dir: str | Path) -> list[str]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "phase7-research-benchmark.json"
    csv_path = out / "phase7-theory-comparison.csv"
    md_path = out / "phase7-security-evaluation.md"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    csv_rows = [{"suite": "theory_vs_simulation", **row} for row in report["theory_vs_simulation"]]
    csv_rows += [{"suite": "threshold_sweep", **row} for row in report["threshold_sweep"]]
    csv_rows += [{"suite": "reference_resource_scaling", **row} for row in report["reference_resource_scaling"]]
    fields = sorted({key for row in csv_rows for key in row})
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(csv_rows)

    lines = [
        "# Q-SHIELD Phase 7 — Research benchmarking and security evaluation", "",
        "## Reproduction settings", "",
        f"- Seed: {report['metadata']['seed']}",
        f"- Replicates per state/attack: {report['metadata']['replicates']}",
        f"- Trials per replicate: {report['metadata']['trials_per_replicate']}",
        f"- Attack probability / damping strength: {report['metadata']['attack_probability']}",
        f"- Verification repetitions: {report['metadata']['verification_repetitions']}",
        f"- Acceptance threshold: {report['metadata']['acceptance_threshold']}", "",
        "## Theory versus simulation", "",
        "| State | Attack | Expected fidelity | Empirical fidelity | 95% replicate CI | z-score | Consistent? |",
        "|---|---|---:|---:|---:|---:|---|",
    ]
    for row in report["theory_vs_simulation"]:
        lines.append(
            f"| {row['state']} | {row['attack']} | {row['expected_overall_mean_fidelity']:.4f} | "
            f"{row['empirical_mean_fidelity']:.4f} | "
            f"[{row['empirical_mean_fidelity_ci95_low']:.4f}, {row['empirical_mean_fidelity_ci95_high']:.4f}] | "
            f"{row['fidelity_z_score']:.2f} | {'YES' if row['theory_consistent_within_3_5_se'] else 'REVIEW'} |"
        )
    lines += [
        "", "## Published-protocol resource comparison", "",
        "The reference scheme's resource summary states, per n-qubit message, 4λ+1 message-state copies, 5λ+3 Bell pairs/teleportation rounds, and 2λ swap-test comparisons (2λn controlled-SWAP gates overall). These are analytical counts from the paper, not measurements from Q-SHIELD.",
        "",
        "| λ | n | Message copies | Bell pairs | Teleportation rounds | Swap-test comparisons |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for row in report["reference_resource_scaling"]:
        lines.append(
            f"| {row['security_parameter']} | {row['message_qubits']} | {row['message_state_copies']} | "
            f"{row['bell_pairs']} | {row['teleportation_rounds']} | {row['swap_test_comparisons']} |"
        )
    proto = report["prototype_resource_count"]
    lines += [
        "", "### Current prototype per honest single-qubit run", "",
        f"- Independent preparations from known description: {proto['independent_state_preparations_from_known_description']}",
        f"- Ideal teleportation calls / Bell pairs in model: {proto['ideal_teleportation_calls']}",
        f"- Statistical verification decision points: {proto['swap_test_decision_points']}",
        f"- Physical controlled-SWAP gates simulated: {proto['physical_controlled_swap_gates']}",
        f"- Note: {proto['note']}", "",
        "## Threat coverage and security gaps", "",
        "| Threat | Coverage | Evidence | Remaining gap |",
        "|---|---|---|---|",
    ]
    for row in report["threat_coverage"]:
        lines.append(f"| {row['threat']} | {row['coverage']} | {row['evidence']} | {row['gap']} |")
    lines += ["", "## Interpretation and limitations", ""]
    lines.extend(f"- {item}" for item in report["interpretation"])
    lines.extend(f"- {item}" for item in report["limitations"])
    lines += ["", "## Overall assessment", "",
        "The prototype demonstrates repeatable single-qubit simulation and selected attack detection behaviours. It is not a complete implementation or independent reproduction of the published arbitrated quantum-signature protocol. The omitted multi-copy, multi-qubit, authenticated-channel, key-distribution and adversarial security-game components prevent claims of protocol-level unforgeability or non-repudiation.",
        ""]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return [str(json_path), str(csv_path), str(md_path)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Q-SHIELD Phase 7 research benchmark.")
    parser.add_argument("--output-dir", default="../phase7-report")
    parser.add_argument("--seed", type=int, default=20261202)
    parser.add_argument("--replicates", type=int, default=20)
    parser.add_argument("--trials-per-replicate", type=int, default=250)
    parser.add_argument("--attack-probability", type=float, default=0.35)
    parser.add_argument("--verification-repetitions", type=int, default=64)
    parser.add_argument("--acceptance-threshold", type=float, default=0.90)
    args = parser.parse_args()
    report = run_research_benchmark(
        seed=args.seed, replicates=args.replicates,
        trials_per_replicate=args.trials_per_replicate,
        attack_probability=args.attack_probability,
        verification_repetitions=args.verification_repetitions,
        acceptance_threshold=args.acceptance_threshold,
    )
    outputs = write_benchmark_reports(report, args.output_dir)
    print(json.dumps({"metadata": report["metadata"], "reports": outputs}, indent=2))


if __name__ == "__main__":
    main()
