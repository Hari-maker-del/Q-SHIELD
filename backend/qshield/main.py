"""FastAPI interface for Q-SHIELD experiments."""
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .attacks import ATTACKS, run_attack
from .protocol import PROTOCOL_ATTACKS, run_protocol
from .qds_protocol import (
    ATTACK_STAGES as QDS_ATTACK_STAGES,
    SUPPORTED_ATTACKS as QDS_ATTACKS,
    run_teleportation_qds,
)
from .phase_d_qds_research import run_authenticated_qds, run_density_channel_evaluation
from .phase_e_multihop import run_multihop_correlated_evaluation
from .phase17_qds_evaluation import (
    CHANNEL_ATTACKS as QDS_CHANNEL_ATTACKS,
    CONTROL_ATTACKS as QDS_CONTROL_ATTACKS,
    run_qds_adversarial_evaluation,
)
from .statistics import binomial_acceptance_probability
from .adversarial import collective_shared_ancilla_attack, create_authenticated_packet, entangling_ancilla_attack, TranscriptSessionStore
from .density_simulator import run_density_circuit
from .phase11_lab import run_adversarial_circuit_experiment
from .phase12_evaluation import run_security_evaluation
from .phase13_optimization import run_threshold_optimization
from .phase14_adaptive import run_adaptive_defense
from .phase15_threat_intel import run_threat_intelligence
from .quantum_core import (
    bell_states, false_accept_bound, qotp_decrypt, qotp_encrypt,
    state_from_label, teleport_once, fidelity,
)

transcript_sessions = TranscriptSessionStore(ttl_seconds=1800, max_sessions=10000)


app = FastAPI(
    title="Q-SHIELD API",
    description="Research prototype for quantum-state and adversarial security experiments.",
    version="0.3.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://frontend-git-main-paramasivamhari88-1981s-projects.vercel.app",
        "https://frontend-8pbu-git-main-paramasivamhari88-1981s-projects.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TeleportRequest(BaseModel):
    state: str = "Y+"
    seed: int = 42


class AttackRequest(BaseModel):
    attack: str
    state: str = "Y+"
    trials: int = Field(default=500, ge=20, le=10000)
    strength: float = Field(default=0.15, ge=0, le=1)
    seed: int = 7
    measurement_basis: str = "Z"
    verification_repetitions: int = Field(default=64, ge=1, le=10000)
    acceptance_threshold: float = Field(default=0.90, gt=0.5, le=1)


class QOTPRequest(BaseModel):
    state: str = "Y+"
    key: list[int] = Field(min_length=4, max_length=4)


class BoundRequest(BaseModel):
    f_max: float = Field(ge=0, le=1)
    repetitions: int = Field(ge=1, le=100000)


class AcceptanceProbabilityRequest(BaseModel):
    f_max: float = Field(ge=0, le=1)
    repetitions: int = Field(ge=1, le=10000)
    acceptance_threshold: float = Field(default=0.90, gt=0.5, le=1)


class DensityCircuitRequest(BaseModel):
    n_qubits: int = Field(ge=1, le=8)
    initial_bits: list[int] | None = None
    initial_labels: list[str] | None = None
    operations: list[dict[str, Any]] = Field(default_factory=list, max_length=100)
    seed: int = 42


class AdversarialCircuitRequest(BaseModel):
    signal_qubits: int = Field(default=2, ge=1, le=6)
    initial_labels: list[str] = Field(default_factory=lambda: ["X+", "Z+"], min_length=1, max_length=6)
    operations: list[dict[str, Any]] = Field(default_factory=list, max_length=60)
    attack_type: str = "entangling_probe"
    attack_position: int = Field(default=0, ge=0, le=60)
    attack_target: int = Field(default=0, ge=0, le=5)
    attack_strength: float = Field(default=0.2, ge=0, le=6.283185307179586)
    repetitions: int = Field(default=20, ge=1, le=200)
    detection_threshold: float = Field(default=0.95, gt=0.5, le=1)
    seed: int = 2026


class Phase12EvaluationRequest(BaseModel):
    states: list[str] = Field(default_factory=lambda: ["Z+", "Z-", "X+", "X-", "Y+", "Y-"], min_length=1, max_length=6)
    measurement_bases: list[str] = Field(default_factory=lambda: ["X", "Y", "Z"], min_length=1, max_length=3)
    attacks: list[str] = Field(default_factory=lambda: ["bit_flip", "phase_flip", "depolarizing", "amplitude_damping", "intercept_resend", "forgery", "replay", "impersonation"], min_length=1, max_length=8)
    stages: list[str] = Field(default_factory=lambda: ["alice_to_bob", "bob_to_trent", "trent_to_bob"], min_length=1, max_length=3)
    runs_per_scenario: int = Field(default=10, ge=1, le=100)
    verification_repetitions: int = Field(default=128, ge=1, le=1000)
    acceptance_threshold: float = Field(default=0.90, gt=0.5, le=1)
    seed: int = 20261212


class EntanglingAttackRequest(BaseModel):
    state: str = "X+"
    seed: int = 7


class CollectiveAttackRequest(BaseModel):
    first_state: str = "X+"
    second_state: str = "Y+"


class AuthenticatedPacketRequest(BaseModel):
    key: str = Field(min_length=16, max_length=256)
    session_id: str = Field(min_length=8, max_length=128)
    sequence: int = Field(ge=0)
    payload: dict[str, Any]


class TranscriptVerifyRequest(BaseModel):
    key: str = Field(min_length=16, max_length=256)
    expected_session_id: str = Field(min_length=8, max_length=128)
    packet: dict[str, Any]


class ProtocolRequest(BaseModel):
    state: str = "Y+"
    seed: int = 42
    attack: str = "none"
    attack_stage: str = "alice_to_bob"
    attack_probability: float = Field(default=1.0, ge=0, le=1)
    measurement_basis: str = "Z"
    verification_repetitions: int = Field(default=128, ge=1, le=10000)
    acceptance_threshold: float = Field(default=0.90, gt=0.5, le=1)


class QDSProtocolRequest(BaseModel):
    state: str = "Y+"
    security_parameter: int = Field(default=4, ge=1, le=16)
    seed: int = 20261201
    attack: str = "none"
    attack_stage: str = "alice_to_bob"
    measurement_basis: str = "Z"


class QDSAdversarialEvaluationRequest(BaseModel):
    states: list[str] = Field(default_factory=lambda: ["Z+", "Z-", "X+", "X-", "Y+", "Y-"], min_length=1, max_length=6)
    channel_attacks: list[str] = Field(default_factory=lambda: list(QDS_CHANNEL_ATTACKS), min_length=1, max_length=6)
    control_attacks: list[str] = Field(default_factory=lambda: list(QDS_CONTROL_ATTACKS), min_length=1, max_length=4)
    stages: list[str] = Field(default_factory=lambda: list(QDS_ATTACK_STAGES), min_length=1, max_length=3)
    runs_per_scenario: int = Field(default=20, ge=1, le=100)
    security_parameter: int = Field(default=4, ge=1, le=16)
    seed: int = 20261201
    measurement_basis: str = "Z"


class AuthenticatedQDSRequest(BaseModel):
    state: str = "Y+"
    security_parameter: int = Field(default=4, ge=1, le=16)
    seed: int = 20261201
    attack: str = "none"
    attack_stage: str = "alice_to_bob"
    measurement_basis: str = "Z"
    tamper_sequence: int | None = Field(default=None, ge=0)


class QDSDensityEvaluationRequest(BaseModel):
    states: list[str] = Field(default_factory=lambda: ["Z+", "Z-", "X+", "X-", "Y+", "Y-"], min_length=1, max_length=6)
    channels: list[str] = Field(default_factory=lambda: ["bit_flip", "phase_flip", "depolarizing", "amplitude_damping", "phase_damping"], min_length=1, max_length=5)
    stages: list[str] = Field(default_factory=lambda: ["alice_to_bob", "bob_to_trent", "trent_to_bob"], min_length=1, max_length=3)
    probability: float = Field(default=0.15, ge=0, le=1)


class PhaseEMultihopRequest(BaseModel):
    states: list[str] = Field(default_factory=lambda: ["Z+", "Z-", "X+", "X-", "Y+", "Y-"], min_length=1, max_length=6)
    channels: list[str] = Field(default_factory=lambda: ["bit_flip", "phase_flip", "depolarizing", "amplitude_damping", "phase_damping"], min_length=1, max_length=5)
    probabilities: list[float] = Field(default_factory=lambda: [0.05, 0.05, 0.05], min_length=3, max_length=3)
    first_state: str = "X+"
    second_state: str = "Y+"
    seed: int = 20261201


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "Q-SHIELD API", "version": app.version}


@app.get("/api/states")
def states():
    return {"states": ["Z+", "Z-", "X+", "X-", "Y+", "Y-"]}


@app.get("/api/attacks")
def attacks():
    return {"attacks": list(ATTACKS)}


@app.get("/api/bell-states")
def get_bell_states():
    return {
        name: [[float(v.real), float(v.imag)] for v in vector]
        for name, vector in bell_states().items()
    }


@app.post("/api/teleport")
def teleport(payload: TeleportRequest):
    try:
        return teleport_once(state_from_label(payload.state), payload.seed)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/attack")
def attack(payload: AttackRequest):
    try:
        return run_attack(
            attack=payload.attack,
            state_label=payload.state,
            trials=payload.trials,
            strength=payload.strength,
            seed=payload.seed,
            measurement_basis=payload.measurement_basis,
            verification_repetitions=payload.verification_repetitions,
            acceptance_threshold=payload.acceptance_threshold,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/qotp/roundtrip")
def qotp_roundtrip(payload: QOTPRequest):
    try:
        key = tuple(payload.key)
        original = state_from_label(payload.state)
        encrypted = qotp_encrypt(original, key)
        decrypted = qotp_decrypt(encrypted, key)
        score = fidelity(original, decrypted)
        return {
            "state": payload.state,
            "roundtrip_fidelity": score,
            "status": "PASS" if score > 1 - 1e-10 else "FAIL",
            "note": "Demonstration only; never use prototype keys for real cryptography.",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/security/false-accept-bound")
def security_bound(payload: BoundRequest):
    try:
        return {
            "f_max": payload.f_max,
            "repetitions": payload.repetitions,
            "upper_bound": false_accept_bound(payload.f_max, payload.repetitions),
            "assumption": "Only applies under the specified repeated-independent-test model; not a universal security guarantee.",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



class Phase13OptimizationRequest(BaseModel):
    thresholds: list[float] = Field(default_factory=lambda: [0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 0.98], min_length=2, max_length=20)
    seeds: list[int] = Field(default_factory=lambda: [20261301, 20261302, 20261303], min_length=1, max_length=10)
    states: list[str] | None = None
    measurement_bases: list[str] | None = None
    attacks: list[str] | None = None
    stages: list[str] | None = None
    runs_per_scenario: int = Field(default=5, ge=1, le=30)
    verification_repetitions: int = Field(default=64, ge=1, le=1000)
    maximum_false_rejection_rate: float = Field(default=0.05, ge=0, le=1)


@app.post("/api/evaluation/phase12")
def phase12_evaluation(payload: Phase12EvaluationRequest):
    try:
        return run_security_evaluation(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/evaluation/phase13")
def phase13_optimization(payload: Phase13OptimizationRequest):
    try:
        return run_threshold_optimization(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class Phase14AdaptiveRequest(BaseModel):
    thresholds: list[float] = Field(default_factory=lambda: [0.70, 0.80, 0.90, 0.95], min_length=2, max_length=10)
    training_seeds: list[int] = Field(default_factory=lambda: [20261401, 20261402], min_length=1, max_length=5)
    holdout_seeds: list[int] = Field(default_factory=lambda: [20261411, 20261412], min_length=1, max_length=5)
    attacks: list[str] = Field(default_factory=lambda: ["bit_flip", "intercept_resend", "forgery"], min_length=1, max_length=8)
    states: list[str] | None = None
    measurement_bases: list[str] | None = None
    stages: list[str] | None = None
    runs_per_scenario: int = Field(default=2, ge=1, le=10)
    verification_repetitions: int = Field(default=32, ge=1, le=256)
    false_accept_cost: float = Field(default=3.0, gt=0, le=20)


@app.post("/api/evaluation/phase14")
def phase14_adaptive(payload: Phase14AdaptiveRequest):
    try:
        return run_adaptive_defense(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class Phase15ThreatIntelligenceRequest(BaseModel):
    attack_families: list[str] = Field(default_factory=lambda: ["bit_flip", "phase_flip", "depolarizing", "amplitude_damping"], min_length=4, max_length=8)
    unknown_attack: str = "amplitude_damping"
    training_seeds: list[int] = Field(default_factory=lambda: [20261501, 20261502, 20261503], min_length=1, max_length=5)
    holdout_seeds: list[int] = Field(default_factory=lambda: [20261511, 20261512, 20261513], min_length=1, max_length=5)
    states: list[str] | None = None
    measurement_bases: list[str] | None = None
    stages: list[str] | None = None
    runs_per_scenario: int = Field(default=3, ge=1, le=10)
    verification_repetitions: int = Field(default=48, ge=1, le=256)


@app.post("/api/evaluation/phase15")
def phase15_threat_intelligence(payload: Phase15ThreatIntelligenceRequest):
    try:
        return run_threat_intelligence(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/qds/info")
def qds_info():
    return {
        "protocol": "xu-xue-zou-zhang-2026-teleportation-qotp-aqs-logical-model",
        "reference": "Xu, Xue, Zou & Zhang, Entropy 2026, 28(9), 1030; DOI:10.3390/e28091030",
        "security_parameter_range": [1, 16],
        "attacks": list(QDS_ATTACKS),
        "attack_stages": list(QDS_ATTACK_STAGES),
        "key_provisioning": "idealized fresh seeded keys; QKD is not implemented",
        "classical_channel": "authenticated channel is an assumption, not implemented",
        "verification": "lambda one-shot swap tests at Trent and lambda one-shot swap tests at Bob; all must pass",
        "limitations": [
            "known classical description of a pure single-qubit message only",
            "ideal Bell pairs and teleportation; no physical quantum hardware",
            "swap tests sampled from the ideal fidelity probability",
            "research simulation only; not production cryptography or a formal security proof",
        ],
    }


@app.post("/api/qds/run")
def qds_run(payload: QDSProtocolRequest):
    try:
        return run_teleportation_qds(
            state_label=payload.state,
            security_parameter=payload.security_parameter,
            seed=payload.seed,
            attack=payload.attack,
            attack_stage=payload.attack_stage,
            measurement_basis=payload.measurement_basis,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/evaluation/qds-phase17")
def qds_phase17_evaluation(payload: QDSAdversarialEvaluationRequest):
    try:
        return run_qds_adversarial_evaluation(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/qds/run-authenticated")
def qds_run_authenticated(payload: AuthenticatedQDSRequest):
    try:
        return run_authenticated_qds(
            state_label=payload.state, security_parameter=payload.security_parameter,
            seed=payload.seed, attack=payload.attack, attack_stage=payload.attack_stage,
            measurement_basis=payload.measurement_basis, tamper_sequence=payload.tamper_sequence,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/evaluation/qds-phase18-density")
def qds_phase18_density(payload: QDSDensityEvaluationRequest):
    try:
        return run_density_channel_evaluation(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/evaluation/qds-phase19-multihop")
def qds_phase19_multihop(payload: PhaseEMultihopRequest):
    try:
        return run_multihop_correlated_evaluation(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/qds/evaluation-catalog")
def qds_evaluation_catalog():
    return {
        "channel_attacks": list(QDS_CHANNEL_ATTACKS),
        "control_attacks": list(QDS_CONTROL_ATTACKS),
        "stages": list(QDS_ATTACK_STAGES),
        "states": ["Z+", "Z-", "X+", "X-", "Y+", "Y-"],
        "metrics": ["false_rejection_rate", "false_acceptance_rate", "detection_rate", "control_plane_bypass_rate"],
        "confidence_interval": "95% Wilson score interval",
        "populations_are_separate": True,
    }


@app.get("/api/protocol/attacks")
def protocol_attacks():
    return {
        "attacks": list(PROTOCOL_ATTACKS),
        "stages": ["alice_to_bob", "bob_to_trent", "trent_to_bob"],
    }


@app.post("/api/protocol/run")
def protocol_run(payload: ProtocolRequest):
    try:
        return run_protocol(
            state_label=payload.state,
            seed=payload.seed,
            attack=payload.attack,
            attack_stage=payload.attack_stage,
            attack_probability=payload.attack_probability,
            measurement_basis=payload.measurement_basis,
            verification_repetitions=payload.verification_repetitions,
            acceptance_threshold=payload.acceptance_threshold,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@app.post("/api/security/false-accept-probability")
def security_false_accept_probability(payload: AcceptanceProbabilityRequest):
    try:
        return {
            "f_max": payload.f_max,
            "repetitions": payload.repetitions,
            "acceptance_threshold": payload.acceptance_threshold,
            "minimum_equal_outcomes": __import__("math").ceil(
                payload.acceptance_threshold * payload.repetitions - 1e-12
            ),
            "false_accept_probability": binomial_acceptance_probability(
                payload.f_max, payload.repetitions, payload.acceptance_threshold
            ),
            "model": "Exact binomial tail for independent ideal swap-test outcomes with P(equal)=(1+Fmax)/2.",
            "assumption": "Applies only under the specified ideal pure-state model and independent repetitions; not a universal security guarantee.",
        }
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/advanced/entangling-attack")
def advanced_entangling_attack(payload: EntanglingAttackRequest):
    try:
        return entangling_ancilla_attack(payload.state, payload.seed)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/advanced/collective-attack")
def advanced_collective_attack(payload: CollectiveAttackRequest):
    try:
        return collective_shared_ancilla_attack(payload.first_state, payload.second_state)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/advanced/transcript/create")
def advanced_transcript_create(payload: AuthenticatedPacketRequest):
    try:
        return create_authenticated_packet(
            payload.key, payload.session_id, payload.sequence, payload.payload
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/advanced/transcript/verify")
def advanced_transcript_verify(payload: TranscriptVerifyRequest):
    return transcript_sessions.verify(payload.key, payload.expected_session_id, payload.packet)


@app.post("/api/simulator/density/run")
def density_simulator_run(payload: DensityCircuitRequest):
    try:
        return run_density_circuit(
            n_qubits=payload.n_qubits,
            initial_bits=payload.initial_bits,
            initial_labels=payload.initial_labels,
            operations=payload.operations,
            seed=payload.seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/advanced/circuit-experiment")
def advanced_circuit_experiment(payload: AdversarialCircuitRequest):
    try:
        return run_adversarial_circuit_experiment(
            signal_qubits=payload.signal_qubits,
            initial_labels=payload.initial_labels,
            operations=payload.operations,
            attack_type=payload.attack_type,
            attack_position=payload.attack_position,
            attack_target=payload.attack_target,
            attack_strength=payload.attack_strength,
            repetitions=payload.repetitions,
            detection_threshold=payload.detection_threshold,
            seed=payload.seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class Phase16FusionRequest(BaseModel):
    attack_families: list[str] = Field(default_factory=lambda: ["bit_flip", "phase_flip", "depolarizing", "amplitude_damping", "intercept_resend", "forgery"], min_length=4, max_length=8)
    unknown_attack: str = "amplitude_damping"
    confidence_floor: float = Field(default=0.60, ge=0, le=1)
    thresholds: list[float] = Field(default_factory=lambda: [0.70, 0.80, 0.90, 0.95], min_length=2, max_length=10)
    intelligence_training_seeds: list[int] = Field(default_factory=lambda: [20261601, 20261602], min_length=1, max_length=5)
    intelligence_holdout_seeds: list[int] = Field(default_factory=lambda: [20261611, 20261612], min_length=1, max_length=5)
    policy_training_seeds: list[int] = Field(default_factory=lambda: [20261621, 20261622], min_length=1, max_length=5)
    policy_holdout_seeds: list[int] = Field(default_factory=lambda: [20261631, 20261632], min_length=1, max_length=5)
    states: list[str] | None = None
    measurement_bases: list[str] | None = None
    stages: list[str] | None = None
    runs_per_scenario: int = Field(default=1, ge=1, le=10)
    verification_repetitions: int = Field(default=24, ge=1, le=256)
    false_accept_cost: float = Field(default=3.0, gt=0, le=20)


@app.post("/api/evaluation/phase16")
def phase16_intelligence_fusion(payload: Phase16FusionRequest):
    try:
        from .phase16_fusion import run_intelligence_fusion
        return run_intelligence_fusion(**payload.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
