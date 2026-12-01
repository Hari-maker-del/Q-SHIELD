import pytest

from fastapi.testclient import TestClient

from qshield.main import app

client = TestClient(app)


def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_teleport_endpoint():
    response = client.post("/api/teleport", json={"state": "Y+", "seed": 12})
    assert response.status_code == 200
    assert response.json()["fidelity"] > 0.999999


def test_attack_endpoint():
    response = client.post("/api/attack", json={
        "attack": "intercept_resend", "state": "Y+",
        "trials": 100, "strength": 0.5, "seed": 9
    })
    assert response.status_code == 200
    assert 0 <= response.json()["detection_rate"] <= 1


def test_invalid_attack_returns_400():
    response = client.post("/api/attack", json={"attack": "made_up"})
    assert response.status_code == 400


def test_attack_catalog():
    response = client.get("/api/attacks")
    assert response.status_code == 200
    assert "amplitude_damping" in response.json()["attacks"]


def test_qotp_roundtrip_endpoint():
    response = client.post("/api/qotp/roundtrip", json={
        "state": "X+", "key": [1, 0, 1, 1]
    })
    assert response.status_code == 200
    assert response.json()["status"] == "PASS"




def test_teleportation_qds_info_endpoint():
    response = client.get("/api/qds/info")
    assert response.status_code == 200
    body = response.json()
    assert body["security_parameter_range"] == [1, 16]
    assert "QKD is not implemented" in body["key_provisioning"]


def test_teleportation_qds_run_endpoint():
    response = client.post("/api/qds/run", json={
        "state": "Y+", "security_parameter": 2, "seed": 14
    })
    assert response.status_code == 200
    body = response.json()
    assert body["protocol"].startswith("xu-xue-zou-zhang-2026")
    assert body["status"] == "ACCEPTED"
    assert body["resources"]["bell_pairs_consumed"] == 13


def test_teleportation_qds_invalid_attack_returns_400():
    response = client.post("/api/qds/run", json={
        "state": "Y+", "security_parameter": 2, "attack": "replay"
    })
    assert response.status_code == 400


def test_teleportation_qds_security_parameter_bounds():
    response = client.post("/api/qds/run", json={
        "state": "Y+", "security_parameter": 17
    })
    assert response.status_code == 422


def test_phase17_qds_evaluation_endpoint_separates_attack_populations():
    response = client.post("/api/evaluation/qds-phase17", json={
        "states": ["X+"],
        "channel_attacks": ["bit_flip"],
        "control_attacks": ["replay", "impersonation"],
        "stages": ["alice_to_bob"],
        "runs_per_scenario": 1,
        "security_parameter": 2,
        "seed": 92
    })
    assert response.status_code == 200
    body = response.json()
    assert body["phase"] == 17
    assert body["honest_baseline"]["trials"] == 1
    assert body["quantum_channel_attacks"]["trials"] == 1
    assert body["classical_control_attacks"]["trials"] == 2
    assert body["classical_control_attacks"]["bypass_count"] == 0


def test_phase17_qds_evaluation_catalog_endpoint():
    response = client.get("/api/qds/evaluation-catalog")
    assert response.status_code == 200
    body = response.json()
    assert body["populations_are_separate"] is True
    assert "transcript_tamper" in body["control_attacks"]


def test_phase17_qds_evaluation_rejects_unknown_attack():
    response = client.post("/api/evaluation/qds-phase17", json={
        "states": ["X+"], "channel_attacks": ["replay"],
        "control_attacks": ["replay"], "stages": ["alice_to_bob"],
        "runs_per_scenario": 1, "security_parameter": 1
    })
    assert response.status_code == 400

def test_protocol_honest_run():
    response = client.post("/api/protocol/run", json={
        "state": "Y+", "seed": 10, "attack": "none",
        "verification_repetitions": 64
    })
    assert response.status_code == 200
    assert response.json()["status"] == "ACCEPTED"


def test_protocol_attack_catalog():
    response = client.get("/api/protocol/attacks")
    assert response.status_code == 200
    assert "bit_flip" in response.json()["attacks"]
    assert "trent_to_bob" in response.json()["stages"]


def test_protocol_invalid_attack_rejected():
    response = client.post("/api/protocol/run", json={"attack": "not_an_attack"})
    assert response.status_code == 400



def test_threshold_aware_false_accept_probability():
    response = client.post("/api/security/false-accept-probability", json={
        "f_max": 0.0, "repetitions": 3, "acceptance_threshold": 2 / 3
    })
    assert response.status_code == 200
    assert response.json()["false_accept_probability"] == pytest.approx(0.5)
    assert response.json()["minimum_equal_outcomes"] == 2


def test_threshold_aware_probability_rejects_invalid_threshold():
    response = client.post("/api/security/false-accept-probability", json={
        "f_max": 0.2, "repetitions": 8, "acceptance_threshold": 0.5
    })
    assert response.status_code == 422


def test_phase8_entangling_attack_endpoint():
    response = client.post("/api/advanced/entangling-attack", json={"state": "X+"})
    assert response.status_code == 200
    assert response.json()["output_purity"] == pytest.approx(0.5)


def test_phase8_collective_attack_endpoint():
    response = client.post("/api/advanced/collective-attack", json={
        "first_state": "X+", "second_state": "X-"
    })
    assert response.status_code == 200
    assert len(response.json()["reduced_signal_density_matrix"]) == 4


def test_phase8_transcript_create_and_verify_endpoints():
    body = {
        "key": "demo-key-with-at-least-16-chars",
        "session_id": "session-0001",
        "sequence": 0,
        "payload": {"event": "signed"}
    }
    packet = client.post("/api/advanced/transcript/create", json=body)
    assert packet.status_code == 200
    verified = client.post("/api/advanced/transcript/verify", json={
        "key": body["key"], "expected_session_id": body["session_id"],
        "packet": packet.json()
    })
    assert verified.status_code == 200
    assert verified.json()["accepted"] is True


def test_phase9_density_simulator_bell_state_endpoint():
    response = client.post("/api/simulator/density/run", json={
        "n_qubits": 2,
        "initial_bits": [0, 0],
        "operations": [
            {"type": "gate", "name": "h", "targets": [0]},
            {"type": "gate", "name": "cnot", "targets": [0, 1]}
        ]
    })
    assert response.status_code == 200
    assert response.json()["purity"] == pytest.approx(1.0)
    assert response.json()["von_neumann_entropy_bits"] == pytest.approx(0.0)


def test_phase9_density_simulator_channel_endpoint():
    response = client.post("/api/simulator/density/run", json={
        "n_qubits": 1,
        "initial_bits": [1],
        "operations": [{"type": "channel", "name": "amplitude_damping", "targets": [0], "probability": 1.0}]
    })
    assert response.status_code == 200
    assert response.json()["measurement_probabilities"] == pytest.approx([1.0, 0.0])


def test_phase9_density_simulator_rejects_invalid_operation():
    response = client.post("/api/simulator/density/run", json={
        "n_qubits": 1, "operations": [{"type": "gate", "name": "unknown", "targets": [0]}]
    })
    assert response.status_code == 400


def test_phase11_adversarial_circuit_endpoint():
    response = client.post("/api/advanced/circuit-experiment", json={
        "signal_qubits": 1,
        "initial_labels": ["X+"],
        "operations": [],
        "attack_type": "entangling_probe", "attack_strength": 0.5,
        "repetitions": 3,
        "seed": 21
    })
    assert response.status_code == 200
    body = response.json()
    assert body["mean_fidelity"] == pytest.approx(0.5)
    assert body["mean_signal_probe_mutual_information_bits"] == pytest.approx(2.0)
    assert len(body["per_run"]) == 3


def test_phase11_rejects_invalid_signal_target():
    response = client.post("/api/advanced/circuit-experiment", json={
        "signal_qubits": 1, "initial_labels": ["Z+"],
        "attack_type": "bit_flip", "attack_target": 2
    })
    assert response.status_code == 400


def test_phase12_security_evaluation_endpoint():
    response = client.post("/api/evaluation/phase12", json={
        "states": ["X+"], "measurement_bases": ["X"],
        "attacks": ["bit_flip", "replay"], "stages": ["alice_to_bob"],
        "runs_per_scenario": 2, "verification_repetitions": 16, "seed": 19
    })
    assert response.status_code == 200
    body = response.json()
    assert body["phase"] == 12
    assert body["honest_baseline"]["trials"] == 2
    assert body["attacked_population"]["trials"] == 4


def test_phase12_invalid_configuration_returns_400():
    response = client.post("/api/evaluation/phase12", json={"states": ["invalid"]})
    assert response.status_code == 400


def test_phase13_threshold_optimization_endpoint():
    response = client.post("/api/evaluation/phase13", json={
        "thresholds": [0.7, 0.9], "seeds": [11, 12],
        "states": ["X+"], "measurement_bases": ["X"],
        "attacks": ["bit_flip", "replay"], "stages": ["alice_to_bob"],
        "runs_per_scenario": 2, "verification_repetitions": 16
    })
    assert response.status_code == 200
    body = response.json()
    assert body["phase"] == 13
    assert len(body["threshold_results"]) == 2
    assert body["recommended_threshold"]["threshold"] in [0.7, 0.9]


def test_phase13_invalid_thresholds_return_400():
    response = client.post("/api/evaluation/phase13", json={"thresholds": [0.5, 0.9]})
    assert response.status_code == 400


def test_phase_d_authenticated_qds_endpoint_accepts_honest_transcript():
    response = client.post("/api/qds/run-authenticated", json={
        "state": "Y+", "security_parameter": 2, "seed": 73
    })
    assert response.status_code == 200
    body = response.json()
    assert body["authenticated_transcript"]["accepted"] is True
    assert body["accepted"] is True


def test_phase_d_authenticated_qds_endpoint_rejects_transcript_tampering():
    response = client.post("/api/qds/run-authenticated", json={
        "state": "X+", "security_parameter": 2, "seed": 74,
        "tamper_sequence": 0
    })
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "REJECTED_AUTHENTICATION"
    assert body["accepted"] is False


def test_phase_d_density_endpoint_returns_cptp_scenarios():
    response = client.post("/api/evaluation/qds-phase18-density", json={
        "states": ["X+"], "channels": ["amplitude_damping"],
        "stages": ["alice_to_bob"], "probability": 0.2
    })
    assert response.status_code == 200
    body = response.json()
    assert body["phase"] == "D"
    assert body["configuration"]["scenario_count"] == 1
    assert body["scenarios"][0]["trace"] == pytest.approx(1.0)


def test_phase_e_multihop_correlated_endpoint():
    response = client.post("/api/evaluation/qds-phase19-multihop", json={
        "states": ["X+"], "channels": ["phase_damping"],
        "probabilities": [0.1, 0.2, 0.3],
        "first_state": "X+", "second_state": "Y+", "seed": 91
    })
    assert response.status_code == 200
    body = response.json()
    assert body["phase"] == "E"
    assert body["configuration"]["single_signal_scenario_count"] == 1
    assert body["configuration"]["correlated_two_signal_scenario_count"] == 1
    assert body["authentication_interface"]["signature_verified"] is True
    assert body["authentication_interface"]["tamper_rejected"] is True


def test_phase_e_invalid_channel_probability_count_rejected():
    response = client.post("/api/evaluation/qds-phase19-multihop", json={
        "states": ["X+"], "channels": ["phase_damping"],
        "probabilities": [0.1, 0.2]
    })
    assert response.status_code == 422
