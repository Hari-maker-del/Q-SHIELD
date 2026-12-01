import pytest

from qshield.phase_d_qds_research import run_authenticated_qds, run_density_channel_evaluation


def test_authenticated_qds_binds_actual_metadata_checks_and_accepts_honest_run():
    result = run_authenticated_qds(state_label="Y+", security_parameter=2, seed=71)
    assert result["accepted"] is True
    transcript = result["authenticated_transcript"]
    assert transcript["accepted"] is True
    assert transcript["event_count"] == 3 * (2 * 2 + 1) + (2 + 1)
    assert [event["sequence"] for event in transcript["events"]] == list(range(transcript["event_count"]))
    assert all(event["reason"] == "authenticated_fresh_packet" for event in transcript["events"])


def test_authenticated_qds_rejects_tampered_transcript_event():
    result = run_authenticated_qds(
        state_label="X+", security_parameter=2, seed=72, tamper_sequence=0
    )
    assert result["accepted"] is False
    assert result["status"] == "REJECTED_AUTHENTICATION"
    assert result["authenticated_transcript"]["accepted"] is False
    assert result["authenticated_transcript"]["events"][0]["reason"] == "authentication_failed"


def test_density_channel_evaluation_is_physical_and_deterministic():
    result = run_density_channel_evaluation(
        states=["X+"], channels=["amplitude_damping", "phase_damping"],
        stages=["alice_to_bob"], probability=0.2,
    )
    assert result["configuration"]["scenario_count"] == 2
    for row in result["scenarios"]:
        assert row["trace"] == pytest.approx(1.0)
        assert row["minimum_eigenvalue"] >= -1e-9
        assert 0 <= row["purity"] <= 1
        assert 0 <= row["state_fidelity"] <= 1


@pytest.mark.parametrize("kwargs", [
    {"states": ["unknown"]},
    {"channels": ["coherent_magic"]},
    {"stages": ["outside_protocol"]},
    {"probability": 1.1},
])
def test_density_channel_evaluation_rejects_invalid_inputs(kwargs):
    with pytest.raises(ValueError):
        run_density_channel_evaluation(**kwargs)
