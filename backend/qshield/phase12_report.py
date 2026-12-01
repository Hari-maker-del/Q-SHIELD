"""Generate reproducible Phase 12 protocol-security evaluation reports."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .phase12_evaluation import run_security_evaluation


def generate(output_dir: Path, seed: int = 20261212) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    result = run_security_evaluation(
        states=["Z+", "X+", "Y+"],
        measurement_bases=["X", "Y", "Z"],
        attacks=["bit_flip", "phase_flip", "intercept_resend", "forgery", "replay", "impersonation"],
        stages=["alice_to_bob", "bob_to_trent", "trent_to_bob"],
        runs_per_scenario=5, verification_repetitions=64,
        acceptance_threshold=0.90, seed=seed,
    )
    (output_dir / "phase12-security-evaluation.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    with (output_dir / "phase12-scenario-results.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["attack", "stage", "state", "measurement_basis", "trials",
                  "false_acceptances", "false_accept_rate"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in result["scenario_results"]:
            writer.writerow({
                "attack": row["attack"], "stage": row["stage"], "state": row["state"],
                "measurement_basis": row["measurement_basis"], "trials": row["trials"],
                "false_acceptances": row["accepted"], "false_accept_rate": row["false_accept_rate"],
            })
    honest = result["honest_baseline"]
    attacked = result["attacked_population"]
    lines = [
        "# Phase 12 — End-to-end protocol security evaluation", "",
        f"- Seed: {seed}",
        f"- Honest executions: {honest['trials']}",
        f"- False rejection rate: {honest['false_rejection_rate']:.4f} "
        f"(Wilson 95% CI {honest['false_rejection_rate_wilson_95ci'][0]:.4f}–{honest['false_rejection_rate_wilson_95ci'][1]:.4f})",
        f"- Attacked executions: {attacked['trials']}",
        f"- False acceptance rate: {attacked['false_acceptance_rate']:.4f} "
        f"(Wilson 95% CI {attacked['false_acceptance_rate_wilson_95ci'][0]:.4f}–{attacked['false_acceptance_rate_wilson_95ci'][1]:.4f})",
        "", "## Attack resilience ranking", "",
        "| Attack | Stage | Trials | False accepts | False-accept rate |",
        "|---|---|---:|---:|---:|",
    ]
    for row in result["ranking"]:
        lines.append(f"| {row['attack']} | {row['stage']} | {row['trials']} | {row['false_acceptances']} | {row['false_acceptance_rate']:.4f} |")
    lines += ["", "## Interpretation", "", result["interpretation"], "",
              "## Limitations", ""] + [f"- {item}" for item in result["limitations"]]
    (output_dir / "phase12-security-evaluation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path("../phase12-report"))
    parser.add_argument("--seed", type=int, default=20261212)
    args = parser.parse_args()
    generate(args.output_dir, args.seed)


if __name__ == "__main__":
    main()
