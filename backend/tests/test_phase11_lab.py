import pytest

from qshield.phase11_lab import run_adversarial_circuit_experiment


def test_entangling_probe_reduces_signal_purity_and_correlates_probe():
    result = run_adversarial_circuit_experiment(
        signal_qubits=1, initial_labels=["X+"], operations=[],
        attack_type="entangling_probe", attack_strength=0.5, repetitions=3, seed=11,
    )
    assert result["mean_fidelity"] == pytest.approx(0.5)
    assert result["mean_signal_purity"] == pytest.approx(0.5)
    assert result["mean_signal_probe_mutual_information_bits"] == pytest.approx(2.0)
    assert result["detection_rate"] == 1.0
    assert len(result["attacked_joint_density_matrix"]) == 4


def test_honest_strength_zero_noise_has_unit_fidelity():
    result = run_adversarial_circuit_experiment(
        signal_qubits=1, initial_labels=["X+"], operations=[],
        attack_type="bit_flip", attack_strength=0, repetitions=2,
    )
    assert result["mean_fidelity"] == pytest.approx(1.0)
    assert result["mean_trace_distance"] == pytest.approx(0.0)
    assert result["detection_rate"] == 0.0


def test_attack_insertion_position_is_applied_to_user_circuit():
    result = run_adversarial_circuit_experiment(
        signal_qubits=1, initial_labels=["Z+"],
        operations=[{"type": "gate", "name": "h", "targets": [0]}],
        attack_type="bit_flip", attack_position=1, attack_strength=1,
    )
    assert result["mean_fidelity"] == pytest.approx(1.0)


@pytest.mark.parametrize("kwargs", [
    {"signal_qubits": 0, "initial_labels": [], "operations": [], "attack_type": "bit_flip"},
    {"signal_qubits": 1, "initial_labels": ["Z+"], "operations": [], "attack_type": "not-real"},
    {"signal_qubits": 1, "initial_labels": ["Z+"], "operations": [], "attack_type": "bit_flip", "attack_position": 2},
    {"signal_qubits": 1, "initial_labels": ["Z+"], "operations": [], "attack_type": "bit_flip", "attack_target": 1},
    {"signal_qubits": 1, "initial_labels": ["Z+"], "operations": [], "attack_type": "bit_flip", "attack_strength": 1.2},
])
def test_invalid_experiment_configuration_is_rejected(kwargs):
    defaults = dict(signal_qubits=1, initial_labels=["Z+"], operations=[], attack_type="bit_flip")
    defaults.update(kwargs)
    with pytest.raises(ValueError):
        run_adversarial_circuit_experiment(**defaults)
