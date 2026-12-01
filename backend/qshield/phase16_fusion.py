"""Phase 16: fuse behavioral threat intelligence with confidence-aware defense policies."""
from __future__ import annotations

from typing import Any

from .phase14_adaptive import run_adaptive_defense
from .phase15_threat_intel import run_threat_intelligence
from .phase12_evaluation import run_security_evaluation


def _measure(attack: str, threshold: float, seeds: list[int], *, states: list[str],
             measurement_bases: list[str], stages: list[str], runs_per_scenario: int,
             verification_repetitions: int, false_accept_cost: float) -> dict[str, Any]:
    honest = attacked = false_rejects = false_accepts = 0
    for seed in seeds:
        result = run_security_evaluation(
            states=states, measurement_bases=measurement_bases, attacks=[attack],
            stages=stages, runs_per_scenario=runs_per_scenario,
            verification_repetitions=verification_repetitions,
            acceptance_threshold=threshold, seed=seed,
        )
        h, a = result["honest_baseline"], result["attacked_population"]
        honest += h["trials"]; false_rejects += h["false_rejection_count"]
        attacked += a["trials"]; false_accepts += a["false_acceptance_count"]
    frr = false_rejects / honest if honest else 0.0
    far = false_accepts / attacked if attacked else 0.0
    return {"honest_trials": honest, "attack_trials": attacked,
            "false_rejections": false_rejects, "false_acceptances": false_accepts,
            "false_rejection_rate": frr, "false_acceptance_rate": far,
            "utility_cost": false_accept_cost * far + frr}


def _aggregate(rows: list[dict[str, Any]], false_accept_cost: float) -> dict[str, Any]:
    honest = sum(x["honest_trials"] for x in rows)
    attacked = sum(x["attack_trials"] for x in rows)
    rejects = sum(x["false_rejections"] for x in rows)
    accepts = sum(x["false_acceptances"] for x in rows)
    frr = rejects / honest if honest else 0.0
    far = accepts / attacked if attacked else 0.0
    return {"honest_trials": honest, "attack_trials": attacked,
            "false_rejections": rejects, "false_acceptances": accepts,
            "false_rejection_rate": frr, "false_acceptance_rate": far,
            "utility_cost": false_accept_cost * far + frr}


def run_intelligence_fusion(
    attack_families: list[str] | None = None,
    unknown_attack: str = "amplitude_damping",
    confidence_floor: float = 0.60,
    thresholds: list[float] | None = None,
    intelligence_training_seeds: list[int] | None = None,
    intelligence_holdout_seeds: list[int] | None = None,
    policy_training_seeds: list[int] | None = None,
    policy_holdout_seeds: list[int] | None = None,
    states: list[str] | None = None,
    measurement_bases: list[str] | None = None,
    stages: list[str] | None = None,
    runs_per_scenario: int = 1,
    verification_repetitions: int = 24,
    false_accept_cost: float = 3.0,
) -> dict[str, Any]:
    """Fuse Phase 15 class reliability with Phase 14 policy thresholds.

    Per-family precision is used as a conservative class-level confidence proxy.
    If it clears confidence_floor, use the family-specific threshold learned by
    Phase 14; otherwise fall back to its global threshold. No attack label is
    supplied by an operator at evaluation time in this policy simulation: the
    family-level mapping represents the classifier's predicted class.
    """
    attack_families = list(attack_families or [
        "bit_flip", "phase_flip", "depolarizing", "amplitude_damping",
        "intercept_resend", "forgery",
    ])
    known = [x for x in attack_families if x != unknown_attack]
    if len(attack_families) < 4 or len(set(attack_families)) != len(attack_families):
        raise ValueError("Provide at least four unique attack families.")
    if len(known) < 3:
        raise ValueError("At least three known families are required alongside the withheld family.")
    if not 0.0 <= confidence_floor <= 1.0:
        raise ValueError("confidence_floor must be between 0 and 1.")
    states = list(states or ["X+", "Y+"])
    measurement_bases = list(measurement_bases or ["X", "Y", "Z"])
    stages = list(stages or ["alice_to_bob", "bob_to_trent", "trent_to_bob"])
    intelligence_training_seeds = list(intelligence_training_seeds or [20261601, 20261602])
    intelligence_holdout_seeds = list(intelligence_holdout_seeds or [20261611, 20261612])
    policy_training_seeds = list(policy_training_seeds or [20261621, 20261622])
    policy_holdout_seeds = list(policy_holdout_seeds or [20261631, 20261632])
    seed_groups = [intelligence_training_seeds, intelligence_holdout_seeds,
                   policy_training_seeds, policy_holdout_seeds]
    flattened = [s for group in seed_groups for s in group]
    if any(not group for group in seed_groups) or len(set(flattened)) != len(flattened):
        raise ValueError("All four seed groups must be non-empty and mutually disjoint.")
    if any(len(group) > 5 for group in seed_groups):
        raise ValueError("Each seed group supports at most five seeds.")
    if not 1 <= runs_per_scenario <= 10 or not 1 <= verification_repetitions <= 256:
        raise ValueError("runs_per_scenario must be 1–10 and verification_repetitions 1–256.")
    thresholds = list(thresholds or [0.70, 0.80, 0.90, 0.95])

    intelligence = run_threat_intelligence(
        attack_families=attack_families, unknown_attack=unknown_attack,
        training_seeds=intelligence_training_seeds,
        holdout_seeds=intelligence_holdout_seeds, states=states,
        measurement_bases=measurement_bases, stages=stages,
        runs_per_scenario=runs_per_scenario,
        verification_repetitions=verification_repetitions,
    )
    policy = run_adaptive_defense(
        thresholds=thresholds, training_seeds=policy_training_seeds,
        holdout_seeds=policy_holdout_seeds, attacks=known, states=states,
        measurement_bases=measurement_bases, stages=stages,
        runs_per_scenario=runs_per_scenario,
        verification_repetitions=verification_repetitions,
        false_accept_cost=false_accept_cost,
    )
    precision = {row["label"]: row["precision"]
                 for row in intelligence["known_attack_classification"]["per_class"]}
    static_threshold = policy["training"]["static_threshold"]
    adaptive_thresholds = policy["training"]["adaptive_thresholds"]
    by_family = []
    static_rows, adaptive_rows, fused_rows = [], [], []
    for attack in known:
        confidence = precision.get(attack, 0.0)
        selected = (adaptive_thresholds[attack]
                    if confidence >= confidence_floor else static_threshold)
        static = _measure(attack, static_threshold, policy_holdout_seeds,
                          states=states, measurement_bases=measurement_bases,
                          stages=stages, runs_per_scenario=runs_per_scenario,
                          verification_repetitions=verification_repetitions,\n                          false_accept_cost=false_accept_cost)
        adaptive = _measure(attack, adaptive_thresholds[attack], policy_holdout_seeds,
                            states=states, measurement_bases=measurement_bases,
                            stages=stages, runs_per_scenario=runs_per_scenario,
                            verification_repetitions=verification_repetitions,\n                            false_accept_cost=false_accept_cost)
        fused = _measure(attack, selected, policy_holdout_seeds,
                         states=states, measurement_bases=measurement_bases,
                         stages=stages, runs_per_scenario=runs_per_scenario,
                         verification_repetitions=verification_repetitions,\n                         false_accept_cost=false_accept_cost)
        static_rows.append(static); adaptive_rows.append(adaptive); fused_rows.append(fused)
        by_family.append({
            "attack_family": attack, "classifier_precision_proxy": confidence,
            "confidence_floor": confidence_floor,
            "confidence_gate_passed": confidence >= confidence_floor,
            "static_threshold": static_threshold,
            "adaptive_threshold": adaptive_thresholds[attack],
            "intelligence_guided_threshold": selected,
            "static": static, "adaptive": adaptive, "intelligence_guided": fused,
        })
    static_total = _aggregate(static_rows, false_accept_cost)
    adaptive_total = _aggregate(adaptive_rows, false_accept_cost)
    fused_total = _aggregate(fused_rows, false_accept_cost)
    return {
        "phase": 16,
        "title": "Quantum threat-intelligence fusion and confidence-aware defense",
        "configuration": {
            "known_attack_families": known, "withheld_unknown_family": unknown_attack,
            "confidence_floor": confidence_floor, "thresholds": thresholds,
            "intelligence_training_seeds": intelligence_training_seeds,
            "intelligence_holdout_seeds": intelligence_holdout_seeds,
            "policy_training_seeds": policy_training_seeds,
            "policy_holdout_seeds": policy_holdout_seeds,
            "all_seed_groups_disjoint": True, "states": states,
            "measurement_bases": measurement_bases, "stages": stages,
            "runs_per_scenario": runs_per_scenario,
            "verification_repetitions": verification_repetitions,
            "false_accept_cost": false_accept_cost,
        },
        "fusion": {
            "confidence_source": "held-out Phase 15 per-family precision",
            "confidence_interpretation": "Class-level precision proxy, not a calibrated per-event probability.",
            "fallback": "Use Phase 14 global threshold when class precision is below confidence_floor.",
            "unknown_family_action": "Flag as novel; no family-specific adaptive threshold is applied.",
            "unknown_detection_recall": intelligence["unknown_attack_detection"]["unknown_detection_recall"],
            "known_false_novelty_rate": intelligence["unknown_attack_detection"]["known_false_novelty_rate"],
        },
        "policy_comparison": {
            "static": static_total, "adaptive": adaptive_total,
            "intelligence_guided": fused_total,
            "adaptive_vs_static_utility_improvement": static_total["utility_cost"] - adaptive_total["utility_cost"],
            "intelligence_vs_static_utility_improvement": static_total["utility_cost"] - fused_total["utility_cost"],
            "intelligence_vs_adaptive_utility_improvement": adaptive_total["utility_cost"] - fused_total["utility_cost"],
            "by_family": by_family,
        },
        "intelligence_evidence": {
            "known_accuracy": intelligence["known_attack_classification"]["accuracy"],
            "known_macro_f1": intelligence["known_attack_classification"]["macro_f1"],
            "per_class": intelligence["known_attack_classification"]["per_class"],
            "unknown_detection": intelligence["unknown_attack_detection"],
            "detector": intelligence["detector"],
        },
        "adaptive_training": {
            "static_threshold": static_threshold,
            "adaptive_thresholds": adaptive_thresholds,
            "training_seeds": policy_training_seeds,
            "holdout_seeds": policy_holdout_seeds,
        },
        "interpretation": (
            "The intelligence-guided policy applies attack-specific thresholds only when "
            "the corresponding Phase 15 class precision proxy meets the configured floor; "
            "otherwise it falls back to the global threshold. Lower utility cost is better "
            "under the configured false-accept cost."
        ),
        "limitations": [
            "This is a controlled fusion experiment, not an autonomous production defense system.",
            "Per-class precision is a class-level reliability proxy, not calibrated confidence for individual observations.",
            "The Phase 15 novelty test withholds one selected family; it does not detect arbitrary zero-day attacks.",
            "The simulator's bounded attack catalogue and idealized Alice-Bob-Trent protocol do not represent a physical quantum network.",
            "Replay and impersonation remain abstract authentication guard cases.",
            "The utility weighting is a modeling choice; policy rankings depend on scenario matrix, seeds, and simulator behavior.",
            "No formal cryptographic security proof, QKD, hardware calibration, secure key provisioning, or production telemetry is included.",
        ],
    }
