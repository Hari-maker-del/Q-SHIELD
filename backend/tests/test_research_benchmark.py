import pytest

from qshield.research_benchmark import (
    current_prototype_resource_counts,
    reference_resource_counts,
    run_research_benchmark,
    theoretical_attack_fidelity,
    threat_coverage,
)


def test_pauli_eigenstate_invariance_and_flip_expectations():
    assert theoretical_attack_fidelity("Z+", "phase_flip") == pytest.approx(1.0)
    assert theoretical_attack_fidelity("Z+", "bit_flip") == pytest.approx(0.0)
    assert theoretical_attack_fidelity("X+", "bit_flip") == pytest.approx(1.0)
    assert theoretical_attack_fidelity("X+", "phase_flip") == pytest.approx(0.0)


def test_depolarizing_and_haar_forgery_expectations():
    assert theoretical_attack_fidelity("Z+", "depolarizing") == pytest.approx(1 / 3)
    assert theoretical_attack_fidelity("Y-", "forgery") == pytest.approx(0.5)


def test_intercept_resend_basis_alignment():
    assert theoretical_attack_fidelity("Z+", "intercept_resend", basis="Z") == pytest.approx(1.0)
    assert theoretical_attack_fidelity("Z+", "intercept_resend", basis="X") == pytest.approx(0.5)


def test_resource_formula_matches_published_summary():
    counts = reference_resource_counts(64, 2)
    assert counts["message_state_copies"] == (4 * 64 + 1) * 2
    assert counts["bell_pairs"] == (5 * 64 + 3) * 2
    assert counts["swap_test_comparisons"] == 2 * 64 * 2


def test_prototype_resource_disclosure_and_coverage_gaps():
    assert current_prototype_resource_counts()["physical_controlled_swap_gates"] == 0
    coverage = {row["threat"]: row["coverage"] for row in threat_coverage()}
    assert coverage["Man-in-the-middle"] == "Not implemented"
    assert coverage["Replay"] == "Placeholder"


def test_phase7_benchmark_is_reproducible_and_complete():
    a = run_research_benchmark(seed=10, replicates=2, trials_per_replicate=20)
    b = run_research_benchmark(seed=10, replicates=2, trials_per_replicate=20)
    assert a == b
    assert len(a["theory_vs_simulation"]) == 6 * 6
    assert len(a["threshold_sweep"]) == 5 * 5 * 3
    assert len(a["reference_resource_scaling"]) == 5 * 3
