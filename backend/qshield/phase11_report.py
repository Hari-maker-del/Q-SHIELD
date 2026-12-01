"""Generate deterministic Phase 11 adversarial-circuit research artifacts."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .phase11_lab import run_adversarial_circuit_experiment


def generate_report(output_dir: Path, seed: int = 20261211) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    circuit = [
        {"type": "gate", "name": "h", "targets": [0]},
        {"type": "gate", "name": "cnot", "targets": [0, 1]},
    ]
    scenarios = [
        ("entangling_probe", 0.0),
        ("bit_flip", 0.15),
        ("phase_flip", 0.15),
        ("depolarizing", 0.15),
        ("amplitude_damping", 0.15),
        ("coherent_rotation", 0.5),
    ]
    results = []
    for index, (attack_type, strength) in enumerate(scenarios):
        results.append(run_adversarial_circuit_experiment(
            signal_qubits=2,
            initial_labels=["X+", "Z+"],
            operations=circuit,
            attack_type=attack_type,
            attack_position=1,
            attack_target=0,
            attack_strength=strength,
            repetitions=12,
            detection_threshold=0.95,
            seed=seed + index * 100,
        ))
    summary = {
        "phase": 11,
        "title": "Adversarial circuit comparison benchmark",
        "seed": seed,
        "scenario_count": len(results),
        "circuit": {"signal_qubits": 2, "initial_labels": ["X+", "Z+"], "operations": circuit},
        "results": results,
        "methodology": (
            "For each scenario, compare the ideal circuit output with the reduced signal state "
            "after an injected attack and tracing out the probe ancilla. Detection is a fidelity "
            "threshold proxy, not a protocol verification result."
        ),
    }
    (output_dir / "phase11-adversarial-circuit-report.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    with (output_dir / "phase11-scenario-metrics.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[
            "attack_type", "attack_strength", "mean_fidelity", "mean_trace_distance",
            "mean_signal_purity", "mean_signal_entropy_bits",
            "mean_signal_probe_mutual_information_bits", "detection_rate",
            "detection_ci_low", "detection_ci_high",
        ])
        writer.writeheader()
        for item in results:
            writer.writerow({
                "attack_type": item["attack_type"],
                "attack_strength": item["attack_strength"],
                "mean_fidelity": item["mean_fidelity"],
                "mean_trace_distance": item["mean_trace_distance"],
                "mean_signal_purity": item["mean_signal_purity"],
                "mean_signal_entropy_bits": item["mean_signal_entropy_bits"],
                "mean_signal_probe_mutual_information_bits": item["mean_signal_probe_mutual_information_bits"],
                "detection_rate": item["detection_rate"],
                "detection_ci_low": item["detection_rate_wilson_95ci"][0],
                "detection_ci_high": item["detection_rate_wilson_95ci"][1],
            })
    lines = [
        "# Phase 11 — Adversarial circuit benchmark",
        "",
        f"- Seed: {seed}",
        f"- Scenarios: {len(results)}",
        "- Signal circuit: H(q0), CNOT(q0 → q1)",
        "- Probe: separate ancilla, traced out before signal-state comparison",
        "- Repetitions per scenario: 12",
        "",
        "| Attack | Strength | Mean fidelity | Trace distance | Signal purity | Probe mutual information | Flag rate |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for item in results:
        lines.append(
            f"| {item['attack_type']} | {'n/a' if item['attack_strength'] is None else format(item['attack_strength'], '.3f')} | "
            f"{item['mean_fidelity']:.6f} | {item['mean_trace_distance']:.6f} | "
            f"{item['mean_signal_purity']:.6f} | "
            f"{item['mean_signal_probe_mutual_information_bits']:.6f} | "
            f"{item['detection_rate']:.3f} |"
        )
    lines += [
        "",
        "## Interpretation and limitations",
        "",
        "The flag rate is a threshold-based state-distinguishability proxy. It is not an observed "
        "protocol detection rate. The ancilla model is one explicit CNOT probe, not a universal "
        "coherent-attack optimizer. Results use ideal gates and mathematical Kraus channels; "
        "they do not establish a security proof or predict calibrated hardware performance.",
        "",
    ]
    (output_dir / "phase11-adversarial-circuit-report.md").write_text("\n".join(lines), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("phase11-report"))
    parser.add_argument("--seed", type=int, default=20261211)
    args = parser.parse_args()
    summary = generate_report(args.output_dir, args.seed)
    print(f"Generated {summary['scenario_count']} Phase 11 scenarios in {args.output_dir}")


if __name__ == "__main__":
    main()
