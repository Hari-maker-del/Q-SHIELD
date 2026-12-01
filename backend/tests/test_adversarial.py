import pytest

from qshield.adversarial import (
    TranscriptVerifier,
    collective_shared_ancilla_attack,
    create_authenticated_packet,
    entangling_ancilla_attack,
    verify_packet_once,
)


def test_entangling_ancilla_attack_dephases_plus_state():
    result = entangling_ancilla_attack("X+")
    assert result["output_purity"] == pytest.approx(0.5)
    assert result["reference_state_fidelity"] == pytest.approx(0.5)
    assert result["ancilla_entangled"] is True


def test_z_eigenstate_does_not_entangle_with_cnot_probe():
    result = entangling_ancilla_attack("Z+")
    assert result["output_purity"] == pytest.approx(1.0)
    assert result["reference_state_fidelity"] == pytest.approx(1.0)
    assert result["ancilla_entangled"] is False


def test_two_signal_shared_ancilla_attack_returns_joint_density():
    result = collective_shared_ancilla_attack("X+", "X+")
    assert len(result["reduced_signal_density_matrix"]) == 4
    assert result["output_signal_purity"] <= 1.0 + 1e-10
    assert 0 <= result["joint_reference_fidelity"] <= 1


def test_authenticated_packet_accepts_once_and_replay_rejected():
    key = "demo-key-with-at-least-16-chars"
    packet = create_authenticated_packet(key, "session-0001", 0, {"message": "hello"})
    verifier = TranscriptVerifier(key, "session-0001")
    assert verifier.verify(packet)["accepted"] is True
    assert verifier.verify(packet)["reason"] == "replay_or_out_of_order"


def test_packet_tampering_is_rejected():
    key = "demo-key-with-at-least-16-chars"
    packet = create_authenticated_packet(key, "session-0001", 0, {"amount": 10})
    packet["payload"]["amount"] = 1000
    assert verify_packet_once(key, "session-0001", packet)["reason"] == "authentication_failed"


def test_wrong_session_and_wrong_key_are_rejected():
    key = "demo-key-with-at-least-16-chars"
    packet = create_authenticated_packet(key, "session-0001", 0, {"ok": True})
    assert verify_packet_once(key, "session-0002", packet)["reason"] == "wrong_session"
    assert verify_packet_once("different-demo-key-123", "session-0001", packet)["reason"] == "authentication_failed"


@pytest.mark.parametrize("key,session", [("", "session-0001"), ("short", "session-0001"), ("valid-key-long-enough", "s")])
def test_packet_creation_validates_demo_credentials(key, session):
    with pytest.raises(ValueError):
        create_authenticated_packet(key, session, 0, {})



def test_session_store_rejects_replay_across_verification_calls():
    from qshield.adversarial import TranscriptSessionStore

    key = "demo-key-with-at-least-16-chars"
    packet = create_authenticated_packet(key, "session-store-01", 0, {"message": "hello"})
    store = TranscriptSessionStore()

    assert store.verify(key, "session-store-01", packet)["accepted"] is True
    assert store.verify(key, "session-store-01", packet) == {
        "accepted": False,
        "reason": "replay_or_out_of_order",
    }


def test_session_store_accepts_next_sequence_and_rejects_old_sequence():
    from qshield.adversarial import TranscriptSessionStore

    key = "demo-key-with-at-least-16-chars"
    store = TranscriptSessionStore()
    first = create_authenticated_packet(key, "session-store-02", 0, {"n": 0})
    second = create_authenticated_packet(key, "session-store-02", 1, {"n": 1})

    assert store.verify(key, "session-store-02", first)["accepted"] is True
    assert store.verify(key, "session-store-02", second)["accepted"] is True
    assert store.verify(key, "session-store-02", first)["reason"] == "replay_or_out_of_order"


def test_session_store_binds_session_to_original_key():
    from qshield.adversarial import TranscriptSessionStore

    key = "demo-key-with-at-least-16-chars"
    packet = create_authenticated_packet(key, "session-store-03", 0, {"ok": True})
    store = TranscriptSessionStore()

    assert store.verify(key, "session-store-03", packet)["accepted"] is True
    assert store.verify("different-demo-key-123", "session-store-03", packet)["reason"] == "authentication_failed"


def test_session_store_does_not_create_session_from_invalid_packet():
    from qshield.adversarial import TranscriptSessionStore

    key = "demo-key-with-at-least-16-chars"
    packet = create_authenticated_packet(key, "session-store-04", 0, {"ok": True})
    packet["mac"] = "0" * 64
    store = TranscriptSessionStore()

    assert store.verify(key, "session-store-04", packet)["reason"] == "authentication_failed"
    assert store.verify(key, "session-store-04", create_authenticated_packet(
        key, "session-store-04", 0, {"ok": True}
    ))["accepted"] is True
