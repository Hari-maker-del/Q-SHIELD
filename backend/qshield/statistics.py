"""Exact binomial-tail probabilities for repeated swap-test decisions."""
from __future__ import annotations

import math


def binomial_acceptance_probability(
    fidelity_max: float,
    repetitions: int,
    acceptance_threshold: float,
) -> float:
    """P[X >= ceil(threshold*n)] where X~Binomial(n, (1+Fmax)/2).

    This is the exact ideal-model false-accept probability for the dashboard's
    threshold rule. It is distinct from the all-success bound p**n.
    """
    if not 0.0 <= fidelity_max <= 1.0:
        raise ValueError("fidelity_max must be between 0 and 1.")
    if repetitions < 1:
        raise ValueError("repetitions must be at least one.")
    if not 0.5 < acceptance_threshold <= 1.0:
        raise ValueError("acceptance_threshold must be greater than 0.5 and at most 1.")

    minimum_successes = math.ceil(acceptance_threshold * repetitions - 1e-12)
    probability_equal = (1.0 + fidelity_max) / 2.0
    if probability_equal <= 0.0:
        return 1.0 if minimum_successes == 0 else 0.0
    if probability_equal >= 1.0:
        return 1.0

    log_p = math.log(probability_equal)
    log_q = math.log1p(-probability_equal)
    log_terms = [
        math.lgamma(repetitions + 1)
        - math.lgamma(k + 1)
        - math.lgamma(repetitions - k + 1)
        + k * log_p
        + (repetitions - k) * log_q
        for k in range(minimum_successes, repetitions + 1)
    ]
    peak = max(log_terms)
    result = math.exp(peak) * sum(math.exp(term - peak) for term in log_terms)
    return float(min(1.0, max(0.0, result)))
