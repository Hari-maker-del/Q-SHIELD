"""Generate reproducible Phase 15 threat-intelligence reports."""
from __future__ import annotations
import argparse
import csv
import json
from pathlib import Path
from .phase15_threat_intel import run_threat_intelligence


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="../phase15-report")
    parser.add_argument("--seed", type=int, default=20261501)
    args = parser.parse_args()
    result = run_threat_intelligence(
        training_seeds=[args.seed, args.seed + 1, args.seed + 2],
        holdout_seeds=[args.seed + 10, args.seed + 11, args.seed + 12],
        runs_per_scenario=2, verification_repetitions=32,
    )
    out = Path(args.output_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "phase15-threat-intelligence.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    with (out / "phase15-detection-metrics.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["metric", "value"])
        writer.writeheader()
        writer.writerow({"metric": "known_attack_accuracy", "value": result["known_attack_classification"]["accuracy"]})
        writer.writerow({"metric": "known_attack_macro_f1", "value": result["known_attack_classification"]["macro_f1"]})
        writer.writerow({"metric": "unknown_detection_recall", "value": result["unknown_attack_detection"]["unknown_detection_recall"]})
        writer.writerow({"metric": "known_false_novelty_rate", "value": result["unknown_attack_detection"]["known_false_novelty_rate"]})
    md = ["# Phase 15 — Quantum Threat Intelligence", "",
          f"- Known-family accuracy: **{result['known_attack_classification']['accuracy']:.3f}**",
          f"- Known-family macro F1: **{result['known_attack_classification']['macro_f1']:.3f}**",
          f"- Withheld-family detection recall: **{result['unknown_attack_detection']['unknown_detection_recall']:.3f}**",
          f"- Known false-novelty rate: **{result['unknown_attack_detection']['known_false_novelty_rate']:.3f}**", "",
          "| Known family | Precision | Recall | F1 | Support |",
          "|---|---:|---:|---:|---:|"]
    for row in result["known_attack_classification"]["per_class"]:
        md.append(f"| {row['label']} | {row['precision']:.3f} | {row['recall']:.3f} | {row['f1']:.3f} | {row['support']} |")
    md += ["", "## Interpretation", result["interpretation"], "", "## Limitations"] + [f"- {x}" for x in result["limitations"]]
    (out / "phase15-threat-intelligence.md").write_text("\\n".join(md) + "\\n", encoding="utf-8")


if __name__ == "__main__":
    main()
