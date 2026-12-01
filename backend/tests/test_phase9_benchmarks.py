import pytest

from qshield.phase9_benchmarks import run_phase9_benchmarks


def test_phase9_benchmark_analytic_errors_are_small():
    report = run_phase9_benchmarks()
    assert report["bell_state"]["joint_purity"] == pytest.approx(1.0)
    assert report["bell_state"]["reduced_qubit_purity"] == pytest.approx(0.5)
    for suite in ("amplitude_damping_sweep", "depolarizing_sweep", "phase_damping_sweep"):
        assert len(report[suite]) == 6
        assert max(row["absolute_error"] for row in report[suite]) < 1e-10
