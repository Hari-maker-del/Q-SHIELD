import pytest

from qshield.phase_e_multihop import (
    DeterministicResearchKeyProvider,
    HMACTranscriptAuthenticator,
    run_multihop_correlated_evaluation,
)


def test_single_signal_channel_is_composed_through_all_three_hops():
    result = run_multihop_correlated_evaluation(
        states=["X+"], channels=["amplitude_damping"],
        probabilities=[0.0, 0.2, 0.2], first_state="X+", second_state="Y+",
    )
    row = result["single_signal_scenarios"][0]
    assert [item["stage"] for item in row["stage_results"]] == [
        "alice_to_bob", "bob_to_trent", "trent_to_bob"
    ]
    assert row["stage_results"][0]["reference_fidelity"] == pytest.approx(1.0)
    assert row["final"]["trace"] == pytest.approx(1.0)
    assert row["final"]["minimum_eigenvalue"] >= -1e-9


def test_correlated_two_signal_probe_is_reported_separately():
    result = run_multihop_correlated_evaluation(
        states=["Y+"], channels=["phase_damping"],
        probabilities=[0.1, 0.1, 0.1], first_state="X+", second_state="Y+",
    )
    row = result["correlated_two_signal_scenarios"][0]
    assert row["states"] == ["X+", "Y+"]
    assert len(row["stage_results"]) == 3
    assert row["final"]["trace"] == pytest.approx(1.0)
    assert row["final"]["minimum_eigenvalue"] >= -1e-9


def test_authentication_interfaces_support_injected_demo_adapters():
    provider = DeterministicResearchKeyProvider(77)
    auth = HMACTranscriptAuthenticator(provider)
    payload = {"event": "metadata_check"}
    tag = auth.sign("session-e", 0, payload)
    assert auth.verify("session-e", 0, payload, tag)
    assert not auth.verify("session-e", 0, {"event": "tampered"}, tag)


@pytest.mark.parametrize("kwargs", [
    {"states": ["unknown"]},
    {"channels": ["not_a_channel"]},
    {"probabilities": [0.1, 0.2]},
    {"probabilities": [0.1, 0.2, 1.1]},
    {"first_state": "unknown"},
])
def test_invalid_phase_e_configuration_is_rejected(kwargs):
    with pytest.raises(ValueError):
        run_multihop_correlated_evaluation(**kwargs)
