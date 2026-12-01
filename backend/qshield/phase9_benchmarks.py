"""Phase 9 density-matrix simulator reference checks and noise sweeps."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

import numpy as np

from .density_simulator import (
    H, apply_kraus_channel, apply_local_operator, basis_state_density,
    channel_kraus, partial_trace, purity, von_neumann_entropy,
)


def run_phase9_benchmarks() -> dict[str, Any]:
    # Bell pair: local subsystems are maximally mixed while the joint state is pure.
    bell = basis_state_density([0, 0])
    bell = apply_local_operator(bell, H, [0])
    cnot = np.array([[1,0,0,0],[0,1,0,0],[0,0,0,1],[0,0,1,0]], complex)
    bell = apply_local_operator(bell, cnot, [0, 1])
    bell_reduced = partial_trace(bell, [0])

    amplitude_rows = []
    depolarizing_rows = []
    phase_rows = []
    for p in (0.0, 0.1, 0.25, 0.5, 0.75, 1.0):
        excited = basis_state_density([1])
        damped = apply_kraus_channel(excited, channel_kraus("amplitude_damping", p), [0])
        amplitude_rows.append({
            "probability": p,
            "excited_population": float(damped[1, 1].real),
            "expected_excited_population": 1.0 - p,
            "absolute_error": abs(float(damped[1, 1].real) - (1.0 - p)),
        })

        ground = basis_state_density([0])
        depolarized = apply_kraus_channel(ground, channel_kraus("depolarizing", p), [0])
        depolarizing_rows.append({
            "probability": p,
            "ground_population": float(depolarized[0, 0].real),
            "expected_ground_population": 1.0 - 2.0 * p / 3.0,
            "absolute_error": abs(float(depolarized[0, 0].real) - (1.0 - 2.0 * p / 3.0)),
        })

        plus = np.array([1, 1], complex) / np.sqrt(2)
        plus_rho = np.outer(plus, plus.conj())
        dephased = apply_kraus_channel(plus_rho, channel_kraus("phase_damping", p), [0])
        phase_rows.append({
            "probability": p,
            "coherence_magnitude": float(abs(dephased[0, 1])),
            "expected_coherence_magnitude": (1.0 - p) / 2.0,
            "absolute_error": abs(float(abs(dephased[0, 1])) - (1.0 - p) / 2.0),
        })

    return {
        "metadata": {
            "phase": "Phase 9 multi-qubit density-matrix simulator",
            "bell_state_check": "H on q0 then CNOT(q0,q1)",
            "noise_probability_points": 6,
            "channels_checked": ["amplitude_damping", "depolarizing", "phase_damping"],
        },
        "bell_state": {
            "joint_purity": purity(bell),
            "joint_entropy_bits": von_neumann_entropy(bell),
            "reduced_qubit_purity": purity(bell_reduced),
            "reduced_qubit_entropy_bits": von_neumann_entropy(bell_reduced),
            "reduced_density_matrix": [[[float(v.real), float(v.imag)] for v in row] for row in bell_reduced],
        },
        "amplitude_damping_sweep": amplitude_rows,
        "depolarizing_sweep": depolarizing_rows,
        "phase_damping_sweep": phase_rows,
        "limitations": [
            "Dense density matrices scale as O(4^n); the implementation is capped at eight qubits.",
            "The simulator uses ideal Kraus channels, not calibrated device noise.",
            "No pulse-level, leakage, crosstalk, or hardware-specific effects.",
            "This numerical engine is not a cryptographic security proof.",
        ],
    }


def write_reports(report: dict[str, Any], output_dir: str | Path) -> list[str]:
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "phase9-density-simulator.json"
    csv_path = out / "phase9-noise-sweeps.csv"
    md_path = out / "phase9-simulator-validation.md"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    rows = []
    for suite in ("amplitude_damping_sweep", "depolarizing_sweep", "phase_damping_sweep"):
        rows.extend({"suite": suite, **r} for r in report[suite])
    fields = sorted({key for row in rows for key in row})
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    bell = report["bell_state"]
    lines = [
        "# Q-SHIELD Phase 9 — Density simulator validation", "",
        "## Bell-state / partial-trace check", "",
        f"- Joint purity: {bell['joint_purity']:.6f} (expected 1)",
        f"- Joint entropy: {bell['joint_entropy_bits']:.6f} bits (expected 0)",
        f"- Reduced-qubit purity: {bell['reduced_qubit_purity']:.6f} (expected 0.5)",
        f"- Reduced-qubit entropy: {bell['reduced_qubit_entropy_bits']:.6f} bits (expected 1)", "",
        "## Noise-channel analytic sweeps", "",
        "| Channel | p | Observed quantity | Expected | Absolute error |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in report["amplitude_damping_sweep"]:
        lines.append(f"| Amplitude damping | {r['probability']:.2f} | {r['excited_population']:.8f} | {r['expected_excited_population']:.8f} | {r['absolute_error']:.2e} |")
    for r in report["depolarizing_sweep"]:
        lines.append(f"| Depolarizing | {r['probability']:.2f} | {r['ground_population']:.8f} | {r['expected_ground_population']:.8f} | {r['absolute_error']:.2e} |")
    for r in report["phase_damping_sweep"]:
        lines.append(f"| Phase damping | {r['probability']:.2f} | {r['coherence_magnitude']:.8f} | {r['expected_coherence_magnitude']:.8f} | {r['absolute_error']:.2e} |")
    lines += ["", "## Limitations", ""]
    lines.extend(f"- {item}" for item in report["limitations"])
    lines += ["", "The report checks mathematical consistency for selected ideal channels and a Bell-state example. It does not validate hardware calibration, large-register scalability, or protocol security.", ""]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return [str(json_path), str(csv_path), str(md_path)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Q-SHIELD Phase 9 density simulator benchmarks.")
    parser.add_argument("--output-dir", default="../phase9-report")
    args = parser.parse_args()
    report = run_phase9_benchmarks()
    outputs = write_reports(report, args.output_dir)
    print(json.dumps({"metadata": report["metadata"], "reports": outputs}, indent=2))


if __name__ == "__main__":
    main()
