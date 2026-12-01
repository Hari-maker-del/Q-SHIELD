import pytest

from qshield.phase16_fusion import run_intelligence_fusion


def test_phase16_fuses_intelligence_with_policy_and_is_reproducible():
    args = dict(
        attack_families=["bit_flip", "phase_flip", "depolarizing", "amplitude_damping"],
        unknown_attack="amplitude_damping", confidence_floor=0.5,
        thresholds=[0.7, 0.9],
        intelligence_training_seeds=[11, 13], intelligence_holdout_seeds=[12],
        policy_training_seeds=[21], policy_holdout_seeds=[22],
        states=["X+"], measurement_bases=["X"], stages=["alice_to_bob"],
        runs_per_scenario=1, verification_repetitions=8,
    )
    first = run_intelligence_fusion(**args)
    second = run_intelligence_fusion(**args)
    assert first == second
    assert first["phase"] == 16
    assert first["configuration"]["all_seed_groups_disjoint"] is True
    assert set(first["policy_comparison"]["by_family"][0]) >= {
        "classifier_precision_proxy", "intelligence_guided_threshold", "intelligence_guided"
    }
    assert 0 <= first["fusion"]["unknown_detection_recall"] <= 1


def test_phase16_rejects_seed_leakage_and_invalid_confidence():
    with pytest.raises(ValueError):
        run_intelligence_fusion(
            attack_families=["bit_flip", "phase_flip", "depolarizing", "amplitude_damping"],
            intelligence_training_seeds=[1], intelligence_holdout_seeds=[2],
            policy_training_seeds=[3], policy_holdout_seeds=[3],
        )
    with pytest.raises(ValueError):
        run_intelligence_fusion(confidence_floor=1.5)
