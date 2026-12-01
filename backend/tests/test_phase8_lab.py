from qshield.phase8_lab import run_phase8_suite


def test_phase8_suite_is_complete_and_reproducible():
    first = run_phase8_suite()
    second = run_phase8_suite()
    assert first == second
    assert first["metadata"]["single_signal_ancilla_cases"] == 6
    assert first["metadata"]["two_signal_shared_ancilla_cases"] == 36
    assert first["metadata"]["transcript_security_scenarios"] == 5
    assert first["transcript_scenarios"][0]["accepted"] is True
    assert first["transcript_scenarios"][2]["reason"] == "replay_or_out_of_order"
    assert first["transcript_scenarios"][3]["reason"] == "authentication_failed"
