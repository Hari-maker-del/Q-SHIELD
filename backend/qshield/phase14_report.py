"""Generate reproducible Phase 14 adaptive-defense reports."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
from .phase14_adaptive import run_adaptive_defense


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="../phase14-report")
    parser.add_argument("--seed", type=int, default=20261401)
    args = parser.parse_args()
    result = run_adaptive_defense(
        training_seeds=[args.seed, args.seed + 1],
        holdout_seeds=[args.seed + 10, args.seed + 11],
        runs_per_scenario=1, verification_repetitions=24,
    )
    out = Path(args.output_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "phase14-adaptive-defense.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    with (out / "phase14-policy-comparison.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["attack", "static_threshold", "adaptive_threshold",
            "static_far", "static_frr", "adaptive_far", "adaptive_frr"])
        writer.writeheader()
        for row in result["holdout"]["by_attack"]:
            writer.writerow({"attack": row["attack"], "static_threshold": result["training"]["static_threshold"],
                "adaptive_threshold": row["threshold_selected"], "static_far": row["static"]["false_acceptance_rate"],
                "static_frr": row["static"]["false_rejection_rate"], "adaptive_far": row["adaptive"]["false_acceptance_rate"],
                "adaptive_frr": row["adaptive"]["false_rejection_rate"]})
    h = result["holdout"]
    md = ["# Phase 14 — Red-Team vs Blue-Team Adaptive Defense", "",
          f"- Static threshold learned on training seeds: **{result['training']['static_threshold']:.2f}**",
          f"- Static held-out utility cost: **{h['static_policy']['utility_cost']:.4f}**",
          f"- Adaptive held-out utility cost: **{h['adaptive_policy']['utility_cost']:.4f}**",
          f"- Utility improvement (positive favors adaptive): **{h['utility_improvement']:.4f}**", "",
          "| Attack family | Static threshold | Adaptive threshold | Static FAR | Adaptive FAR | Static FRR | Adaptive FRR |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for row in h["by_attack"]:
        md.append(f"| {row['attack']} | {result['training']['static_threshold']:.2f} | {row['threshold_selected']:.2f} | {row['static']['false_acceptance_rate']:.3f} | {row['adaptive']['false_acceptance_rate']:.3f} | {row['static']['false_rejection_rate']:.3f} | {row['adaptive']['false_rejection_rate']:.3f} |")
    md += ["", "## Interpretation", result["interpretation"], "", "## Limitations"] + [f"- {x}" for x in result["limitations"]]
    (out / "phase14-adaptive-defense.md").write_text("\n".join(md) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
