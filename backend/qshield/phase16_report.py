"""Generate reproducible Phase 16 intelligence-fusion reports."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .phase16_fusion import run_intelligence_fusion


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="../phase16-report")
    parser.add_argument("--seed", type=int, default=20261601)
    args = parser.parse_args()
    result = run_intelligence_fusion(
        intelligence_training_seeds=[args.seed, args.seed + 1],
        intelligence_holdout_seeds=[args.seed + 10, args.seed + 11],
        policy_training_seeds=[args.seed + 20, args.seed + 21],
        policy_holdout_seeds=[args.seed + 30, args.seed + 31],
        runs_per_scenario=1, verification_repetitions=24,
    )
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "phase16-intelligence-fusion.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )
    comparison = result["policy_comparison"]
    with (out / "phase16-policy-comparison.csv").open("w", newline="", encoding="utf-8") as f:
        fields = ["attack_family", "classifier_precision_proxy", "confidence_gate_passed",
                  "static_threshold", "adaptive_threshold", "intelligence_guided_threshold",
                  "static_far", "adaptive_far", "intelligence_guided_far",
                  "static_frr", "adaptive_frr", "intelligence_guided_frr"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in comparison["by_family"]:
            writer.writerow({
                "attack_family": row["attack_family"],
                "classifier_precision_proxy": row["classifier_precision_proxy"],
                "confidence_gate_passed": row["confidence_gate_passed"],
                "static_threshold": row["static_threshold"],
                "adaptive_threshold": row["adaptive_threshold"],
                "intelligence_guided_threshold": row["intelligence_guided_threshold"],
                "static_far": row["static"]["false_acceptance_rate"],
                "adaptive_far": row["adaptive"]["false_acceptance_rate"],
                "intelligence_guided_far": row["intelligence_guided"]["false_acceptance_rate"],
                "static_frr": row["static"]["false_rejection_rate"],
                "adaptive_frr": row["adaptive"]["false_rejection_rate"],
                "intelligence_guided_frr": row["intelligence_guided"]["false_rejection_rate"],
            })
    md = [
        "# Phase 16 — Threat Intelligence Fusion & Confidence-Aware Defense", "",
        f"- Static utility cost: **{comparison['static']['utility_cost']:.4f}**",
        f"- Adaptive utility cost: **{comparison['adaptive']['utility_cost']:.4f}**",
        f"- Intelligence-guided utility cost: **{comparison['intelligence_guided']['utility_cost']:.4f}**",
        f"- Intelligence-guided improvement vs static: **{comparison['intelligence_vs_static_utility_improvement']:.4f}**",
        f"- Unknown-family detection recall: **{result['fusion']['unknown_detection_recall']:.3f}**", "",
        "| Family | Precision proxy | Gate | Static τ | Adaptive τ | Fused τ | Static FAR | Adaptive FAR | Fused FAR |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in comparison["by_family"]:
        md.append(
            f"| {row['attack_family']} | {row['classifier_precision_proxy']:.3f} | "
            f"{'pass' if row['confidence_gate_passed'] else 'fallback'} | "
            f"{row['static_threshold']:.2f} | {row['adaptive_threshold']:.2f} | "
            f"{row['intelligence_guided_threshold']:.2f} | "
            f"{row['static']['false_acceptance_rate']:.3f} | "
            f"{row['adaptive']['false_acceptance_rate']:.3f} | "
            f"{row['intelligence_guided']['false_acceptance_rate']:.3f} |"
        )
    md += ["", "## Interpretation", result["interpretation"], "", "## Limitations"]
    md += [f"- {item}" for item in result["limitations"]]
    (out / "phase16-intelligence-fusion.md").write_text("\\n".join(md) + "\\n", encoding="utf-8")


if __name__ == "__main__":
    main()
