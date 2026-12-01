"""Phase 15: transparent behavioral threat classification and novelty detection."""
from __future__ import annotations

from collections import Counter
from typing import Any
import numpy as np

from .phase12_evaluation import DEFAULT_ATTACKS, DEFAULT_BASES, DEFAULT_STATES
from .protocol import ATTACK_STAGES
from .phase12_evaluation import run_security_evaluation

_STAGE_ORDER = ("alice_to_bob", "bob_to_trent", "trent_to_bob", "authentication")
_STATE_VECTOR = {
    "Z+": (0.0, 0.0, 1.0), "Z-": (0.0, 0.0, -1.0),
    "X+": (1.0, 0.0, 0.0), "X-": (-1.0, 0.0, 0.0),
    "Y+": (0.0, 1.0, 0.0), "Y-": (0.0, -1.0, 0.0),
}
_BASIS_VECTOR = {"X": (1.0, 0.0, 0.0), "Y": (0.0, 1.0, 0.0), "Z": (0.0, 0.0, 1.0)}


def _features(row: dict[str, Any]) -> np.ndarray:
    """Features are observable protocol outcomes/context, never the attack label."""
    stage = [float(row["stage"] == s) for s in _STAGE_ORDER]
    return np.asarray([
        float(row["acceptance_rate"]),
        float(row["rejection_rate"]),
        *_STATE_VECTOR[row["state"]],
        *_BASIS_VECTOR[row["measurement_basis"]],
        *stage,
    ], dtype=float)


def _nearest(point: np.ndarray, centroids: dict[str, np.ndarray]) -> tuple[str, float]:
    distances = {label: float(np.linalg.norm(point - center)) for label, center in centroids.items()}
    label = min(distances, key=lambda k: (distances[k], k))
    return label, distances[label]


def _metrics(y_true: list[str], y_pred: list[str], labels: list[str]) -> dict[str, Any]:
    rows = []
    for label in labels:
        tp = sum(t == label and p == label for t, p in zip(y_true, y_pred))
        fp = sum(t != label and p == label for t, p in zip(y_true, y_pred))
        fn = sum(t == label and p != label for t, p in zip(y_true, y_pred))
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        rows.append({"label": label, "support": sum(t == label for t in y_true),
                     "precision": precision, "recall": recall,
                     "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0})
    total = len(y_true)
    return {"samples": total, "accuracy": sum(t == p for t, p in zip(y_true, y_pred)) / total if total else 0.0,
            "per_class": rows,
            "macro_f1": sum(x["f1"] for x in rows) / len(rows) if rows else 0.0}


def run_threat_intelligence(
    attack_families: list[str] | None = None,
    unknown_attack: str = "amplitude_damping",
    training_seeds: list[int] | None = None,
    holdout_seeds: list[int] | None = None,
    states: list[str] | None = None,
    measurement_bases: list[str] | None = None,
    stages: list[str] | None = None,
    runs_per_scenario: int = 3,
    verification_repetitions: int = 48,
) -> dict[str, Any]:
    """Train nearest-centroid signatures on known families; reject distant held-out family."""
    attack_families = list(DEFAULT_ATTACKS if attack_families is None else attack_families)
    training_seeds = list([20261501, 20261502, 20261503] if training_seeds is None else training_seeds)
    holdout_seeds = list([20261511, 20261512, 20261513] if holdout_seeds is None else holdout_seeds)
    states = list(states or ["X+", "Y+", "Z+"])
    measurement_bases = list(measurement_bases or ["X", "Y", "Z"])
    stages = list(stages or list(ATTACK_STAGES))
    if len(attack_families) < 4 or len(set(attack_families)) != len(attack_families) or any(a not in DEFAULT_ATTACKS for a in attack_families):
        raise ValueError("Provide at least four unique supported attack families.")
    if unknown_attack not in attack_families:
        raise ValueError("unknown_attack must be included in attack_families and withheld from training.")
    known = [a for a in attack_families if a != unknown_attack]
    if len(known) < 3:
        raise ValueError("At least three known training families are required.")
    if not training_seeds or not holdout_seeds or len(set(training_seeds + holdout_seeds)) != len(training_seeds + holdout_seeds):
        raise ValueError("Training and holdout seeds must be non-empty, unique, and disjoint.")
    if len(training_seeds) > 5 or len(holdout_seeds) > 5:
        raise ValueError("Use at most five training and five holdout seeds.")
    if not states or any(s not in DEFAULT_STATES for s in states):
        raise ValueError("states must be a non-empty subset of Pauli eigenstates.")
    if not measurement_bases or any(b not in DEFAULT_BASES for b in measurement_bases):
        raise ValueError("measurement_bases must be a non-empty subset of X, Y, Z.")
    if not stages or any(s not in ATTACK_STAGES for s in stages):
        raise ValueError("stages must be a non-empty subset of protocol transfer stages.")
    if not 1 <= runs_per_scenario <= 10 or not 1 <= verification_repetitions <= 256:
        raise ValueError("runs_per_scenario must be 1–10 and verification_repetitions 1–256.")
    if len(states) * len(measurement_bases) * len(stages) * runs_per_scenario * len(attack_families) * (len(training_seeds)+len(holdout_seeds)) > 30000:
        raise ValueError("Threat-intelligence experiment exceeds 30,000 protocol scenario runs.")

    def collect(families: list[str], seeds: list[int]) -> dict[str, list[np.ndarray]]:
        result: dict[str, list[np.ndarray]] = {a: [] for a in families}
        for attack in families:
            for seed in seeds:
                report = run_security_evaluation(
                    states=states, measurement_bases=measurement_bases, attacks=[attack],
                    stages=stages, runs_per_scenario=runs_per_scenario,
                    verification_repetitions=verification_repetitions, seed=seed,
                )
                for row in report["scenario_results"]:
                    result[attack].append(_features(row))
        return result

    train = collect(known, training_seeds)
    test = collect(attack_families, holdout_seeds)
    centroids = {label: np.mean(np.vstack(rows), axis=0) for label, rows in train.items() if rows}
    # Calibrate a novelty threshold using leave-one-out distances within each known family.
    calibration = []
    for label, rows in train.items():
        matrix = np.vstack(rows)
        if len(matrix) < 2:
            continue
        for i, point in enumerate(matrix):
            other = np.delete(matrix, i, axis=0)
            calibration.append(float(np.linalg.norm(point - np.mean(other, axis=0))))
    if not calibration:
        raise ValueError("Not enough training observations to calibrate novelty threshold.")
    novelty_threshold = float(np.quantile(calibration, 0.95))
    known_true: list[str] = []
    known_pred: list[str] = []
    unknown_scores: list[float] = []
    known_scores: list[float] = []
    for label in known:
        for point in test[label]:
            predicted, distance = _nearest(point, centroids)
            known_true.append(label)
            known_pred.append("unknown" if distance > novelty_threshold else predicted)
            known_scores.append(distance)
    for point in test[unknown_attack]:
        _, distance = _nearest(point, centroids)
        unknown_scores.append(distance)
    known_unknowns = sum(p == "unknown" for p in known_pred)
    unknown_detected = sum(score > novelty_threshold for score in unknown_scores)
    known_metrics = _metrics(known_true, known_pred, known)
    total_known = len(known_true)
    total_unknown = len(unknown_scores)
    return {
        "phase": 15, "title": "Behavioral quantum threat intelligence and novelty detection",
        "configuration": {"known_training_families": known, "withheld_unknown_family": unknown_attack,
            "training_seeds": training_seeds, "holdout_seeds": holdout_seeds,
            "holdout_seeds_disjoint": True, "states": states,
            "measurement_bases": measurement_bases, "stages": stages,
            "runs_per_scenario": runs_per_scenario,
            "verification_repetitions": verification_repetitions,
            "feature_names": ["acceptance_rate", "rejection_rate", "state_bloch_x", "state_bloch_y",
                "state_bloch_z", "basis_x", "basis_y", "basis_z", "stage_alice_to_bob",
                "stage_bob_to_trent", "stage_trent_to_bob", "stage_authentication"]},
        "detector": {"algorithm": "Euclidean nearest centroid over bounded protocol feature vectors",
            "novelty_threshold": novelty_threshold,
            "training_observations": sum(len(x) for x in train.values()),
            "known_holdout_observations": total_known, "unknown_holdout_observations": total_unknown},
        "known_attack_classification": known_metrics,
        "unknown_attack_detection": {
            "unknown_family": unknown_attack, "true_unknowns": total_unknown,
            "detected_unknowns": unknown_detected,
            "unknown_detection_recall": unknown_detected / total_unknown if total_unknown else 0.0,
            "known_observations_flagged_unknown": known_unknowns,
            "known_false_novelty_rate": known_unknowns / total_known if total_known else 0.0,
            "mean_known_nearest_centroid_distance": float(np.mean(known_scores)) if known_scores else 0.0,
            "mean_unknown_nearest_centroid_distance": float(np.mean(unknown_scores)) if unknown_scores else 0.0},
        "interpretation": "The withheld family is never used to fit centroids or calibrate the novelty threshold. Results test novelty rejection on one selected simulator attack family, not general zero-day detection.",
        "limitations": [
            "The detector uses aggregate verifier acceptance/rejection behavior plus known state, basis, and transfer-stage context; it is not trained on raw quantum states or network telemetry.",
            "The nearest-centroid model is a transparent baseline, not a deep-learning or production intrusion-detection system.",
            "One selected attack family is withheld; results do not establish detection of arbitrary unseen attacks.",
            "The novelty threshold is calibrated from leave-one-out distances on the training set and may be sensitive to scenario distribution.",
            "Replay and impersonation are abstract authentication guard cases in the underlying simulator.",
            "No physical quantum channel, QKD, formal security proof, or production deployment is represented."
        ],
    }
