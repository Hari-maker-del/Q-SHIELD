import pytest
from qshield.phase13_optimization import run_threshold_optimization

def test_phase13_sweep_reproducible_and_bounded():
    args=dict(thresholds=[.7,.9],seeds=[11,12],states=["X+"],measurement_bases=["X"],attacks=["bit_flip","replay"],stages=["alice_to_bob"],runs_per_scenario=2,verification_repetitions=16)
    a=run_threshold_optimization(**args);b=run_threshold_optimization(**args)
    assert a==b and a["phase"]==13
    assert len(a["threshold_results"])==2
    assert set(a["pareto_thresholds"]).issubset({.7,.9})
    assert 0<=a["recommended_threshold"]["balanced_error_rate"]<=1

def test_phase13_invalid_grid_rejected():
    with pytest.raises(ValueError): run_threshold_optimization(thresholds=[.5,.9])
    with pytest.raises(ValueError): run_threshold_optimization(thresholds=[.8,.8])
