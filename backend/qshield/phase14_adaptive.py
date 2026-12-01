"""Phase 14: bounded red-team/blue-team policy learning with held-out evaluation."""
from __future__ import annotations

from typing import Any
from .phase12_evaluation import run_security_evaluation

DEFAULT_THRESHOLDS = (0.70, 0.80, 0.90, 0.95)
DEFAULT_ATTACKS = ("bit_flip", "intercept_resend", "forgery")


def _evaluate(attack: str, threshold: float, seeds: list[int], *,
              states: list[str], measurement_bases: list[str], stages: list[str],
              runs_per_scenario: int, verification_repetitions: int) -> dict[str, Any]:
    honest = attacked = false_rejects = false_accepts = 0
    per_seed = []
    for seed in seeds:
        result = run_security_evaluation(
            states=states, measurement_bases=measurement_bases, attacks=[attack],
            stages=stages, runs_per_scenario=runs_per_scenario,
            verification_repetitions=verification_repetitions,
            acceptance_threshold=threshold, seed=seed,
        )
        h = result["honest_baseline"]
        a = result["attacked_population"]
        honest += h["trials"]; false_rejects += h["false_rejection_count"]
        attacked += a["trials"]; false_accepts += a["false_acceptance_count"]
        per_seed.append({"seed": seed, "honest_trials": h["trials"],
                         "false_rejections": h["false_rejection_count"],
                         "attack_trials": a["trials"],
                         "false_acceptances": a["false_acceptance_count"]})
    frr = false_rejects / honest if honest else 0.0
    far = false_accepts / attacked if attacked else 0.0
    return {"threshold": threshold, "honest_trials": honest, "attack_trials": attacked,
            "false_rejections": false_rejects, "false_acceptances": false_accepts,
            "false_rejection_rate": frr, "false_acceptance_rate": far,
            "utility_cost": 3.0 * far + frr, "per_seed": per_seed}


def run_adaptive_defense(thresholds: list[float] | None = None,
                         training_seeds: list[int] | None = None,
                         holdout_seeds: list[int] | None = None,
                         attacks: list[str] | None = None,
                         states: list[str] | None = None,
                         measurement_bases: list[str] | None = None,
                         stages: list[str] | None = None,
                         runs_per_scenario: int = 2,
                         verification_repetitions: int = 32,
                         false_accept_cost: float = 3.0) -> dict[str, Any]:
    """Learn a threshold per known attack family, then compare on disjoint seeds.

    The static baseline learns one pooled threshold. Adaptive policy selects one
    threshold per attack family. Both are evaluated on identical held-out seeds.
    """
    thresholds = list(DEFAULT_THRESHOLDS if thresholds is None else thresholds)
    training_seeds = list([20261401, 20261402] if training_seeds is None else training_seeds)
    holdout_seeds = list([20261411, 20261412] if holdout_seeds is None else holdout_seeds)
    attacks = list(DEFAULT_ATTACKS if attacks is None else attacks)
    states = list(states or ["X+", "Y+"])
    measurement_bases = list(measurement_bases or ["X", "Y", "Z"])
    stages = list(stages or ["alice_to_bob", "bob_to_trent", "trent_to_bob"])
    if not 2 <= len(thresholds) <= 10 or len(set(thresholds)) != len(thresholds) or any(not 0.5 < x <= 1 for x in thresholds):
        raise ValueError("Provide 2–10 unique thresholds in (0.5, 1].")
    thresholds.sort()
    if not training_seeds or not holdout_seeds or len(set(training_seeds + holdout_seeds)) != len(training_seeds + holdout_seeds):
        raise ValueError("Training and holdout seeds must be non-empty, unique, and disjoint.")
    if not 1 <= len(training_seeds) <= 5 or not 1 <= len(holdout_seeds) <= 5:
        raise ValueError("Use 1–5 training seeds and 1–5 holdout seeds.")
    if not 1 <= len(attacks) <= 8 or len(set(attacks)) != len(attacks):
        raise ValueError("Provide 1–8 unique attack families.")
    if not 1 <= runs_per_scenario <= 10 or not 1 <= verification_repetitions <= 256:
        raise ValueError("runs_per_scenario must be 1–10 and verification_repetitions 1–256.")
    if not 1 <= len(states) <= 6 or not 1 <= len(measurement_bases) <= 3 or not 1 <= len(stages) <= 3:
        raise ValueError("State, basis, or stage matrix exceeds supported bounds.")

    # Training data: all candidate thresholds see the same seed set and scenario matrix.
    training: dict[str, list[dict[str, Any]]] = {}
    pooled = []
    for attack in attacks:
        training[attack] = []
        for threshold in thresholds:
            row = _evaluate(attack, threshold, training_seeds, states=states,
                            measurement_bases=measurement_bases, stages=stages,
                            runs_per_scenario=runs_per_scenario,
                            verification_repetitions=verification_repetitions)
            training[attack].append(row)
            pooled.append(row)

    # A single global policy minimizes pooled weighted error; adaptive picks per attack.
    def pooled_cost(rows: list[dict[str, Any]]) -> float:
        h = sum(x["honest_trials"] for x in rows)
        a = sum(x["attack_trials"] for x in rows)
        fr = sum(x["false_rejections"] for x in rows)
        fa = sum(x["false_acceptances"] for x in rows)
        return false_accept_cost * (fa / a if a else 0.0) + (fr / h if h else 0.0)

    static_threshold = min(
        thresholds,
        key=lambda t: (pooled_cost([next(x for x in training[a] if x["threshold"] == t) for a in attacks]), t),
    )
    adaptive_thresholds = {
        attack: min(training[attack], key=lambda x: (false_accept_cost * x["false_acceptance_rate"] + x["false_rejection_rate"], x["threshold"]))["threshold"]
        for attack in attacks
    }

    holdout = []
    for attack in attacks:
        static = _evaluate(attack, static_threshold, holdout_seeds, states=states,
                           measurement_bases=measurement_bases, stages=stages,
                           runs_per_scenario=runs_per_scenario,
                           verification_repetitions=verification_repetitions)
        adaptive = _evaluate(attack, adaptive_thresholds[attack], holdout_seeds,
                             states=states, measurement_bases=measurement_bases,
                             stages=stages, runs_per_scenario=runs_per_scenario,
                             verification_repetitions=verification_repetitions)
        holdout.append({"attack": attack, "static": static, "adaptive": adaptive,
                        "threshold_selected": adaptive_thresholds[attack]})

    def aggregate(key: str) -> dict[str, Any]:
        rows = [x[key] for x in holdout]
        h = sum(x["honest_trials"] for x in rows); a = sum(x["attack_trials"] for x in rows)
        fr = sum(x["false_rejections"] for x in rows); fa = sum(x["false_acceptances"] for x in rows)
        frr = fr / h if h else 0.0; far = fa / a if a else 0.0
        return {"honest_trials": h, "attack_trials": a, "false_rejections": fr,
                "false_acceptances": fa, "false_rejection_rate": frr,
                "false_acceptance_rate": far,
                "utility_cost": false_accept_cost * far + frr}

    static_result = aggregate("static")
    adaptive_result = aggregate("adaptive")
    return {
        "phase": 14, "title": "Red-team versus blue-team adaptive defense evaluation",
        "configuration": {"thresholds": thresholds, "training_seeds": training_seeds,
            "holdout_seeds": holdout_seeds, "attacks": attacks, "states": states,
            "measurement_bases": measurement_bases, "stages": stages,
            "runs_per_scenario": runs_per_scenario,
            "verification_repetitions": verification_repetitions,
            "false_accept_cost": false_accept_cost, "holdout_is_disjoint": True},
        "training": {"static_threshold": static_threshold,
            "adaptive_thresholds": adaptive_thresholds,
            "candidate_scores": {a: training[a] for a in attacks}},
        "holdout": {"static_policy": static_result, "adaptive_policy": adaptive_result,
            "by_attack": holdout,
            "utility_improvement": static_result["utility_cost"] - adaptive_result["utility_cost"]},
        "interpretation": "A lower held-out utility cost is better under the configured false-accept cost. The adaptive policy is selected from a bounded, known attack catalogue; this is not online learning against arbitrary adversaries.",
        "limitations": [
            "Attack recognition is assumed to be available as an input label; this experiment does not build an attack classifier.",
            "The adaptive policy selects among tested thresholds and known attack families only.",
            "Held-out seeds reduce seed overfitting but do not establish generalization to unseen attacks, protocols, or real-world prevalence.",
            "False-accept cost is a configurable modeling choice; utility comparisons change when operational costs change.",
            "The Phase 12 simulator is idealized; replay and impersonation remain abstract guard scenarios.",
            "No formal cryptographic proof, physical quantum network, QKD, hardware calibration, or production defense is provided."
        ],
    }
