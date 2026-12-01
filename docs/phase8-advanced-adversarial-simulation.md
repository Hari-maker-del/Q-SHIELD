# Phase 8 — Advanced adversarial simulation

## Purpose

Phase 8 introduces bounded multi-qubit adversarial experiments and authenticated classical transcript demonstrations. It is deliberately scoped to reproducible toy circuits and explicit protocol mechanics. It does not claim arbitrary coherent-attack resistance.

## Run

From repository root:

```bash
cd backend
python -m qshield.phase8_lab --output-dir ../phase8-report
```

Outputs:
- `phase8-adversarial-lab.json`
- `phase8-adversarial-lab.csv`
- `phase8-security-evaluation.md`

## Quantum adversarial models

### Single-signal entangling probe

An attacker prepares an ancilla in |0⟩ and applies CNOT(signal → ancilla). The ancilla is traced out and the resulting reduced signal density matrix is reported. This interaction acts as a Z-basis information probe: it leaves Z eigenstates unchanged, while it dephases X/Y superpositions and entangles the signal with the probe.

### Two-signal shared-ancilla interaction

Two signal qubits interact sequentially with one shared ancilla through CNOT gates. The joint two-qubit reduced density matrix, purity and fidelity are reported for all 36 pairs of Pauli eigenstates. This demonstrates one correlated three-qubit interaction. It is not a general collective/coherent attack, and the attacker does not optimize a unitary or perform adaptive measurement.

## Classical transcript security

The transcript demonstration uses HMAC-SHA256 over canonical JSON containing session ID, sequence number and payload. The verifier checks:
- shared-key message authentication;
- expected session binding;
- exact next sequence number;
- duplicate/replay rejection.

The API supports packet creation and one-packet verification. The Python verifier object can retain state across a sequence in one process. The API's one-shot verify endpoint creates a fresh verifier for each request, so it is not a production replay service by itself.

**Security boundary:** HMAC is symmetric authentication. It does not provide public verifiability or non-repudiation because every holder of the shared secret can generate a valid MAC. The demo key is supplied by the caller and must not be reused for real security.

## API

- `POST /api/advanced/entangling-attack`
- `POST /api/advanced/collective-attack`
- `POST /api/advanced/transcript/create`
- `POST /api/advanced/transcript/verify`

## Threat coverage status

| Threat | Phase 8 status |
|---|---|
| One-qubit entangling ancilla probe | Bounded toy circuit |
| Two-signal shared-ancilla interaction | Bounded toy circuit |
| Transcript modification | HMAC integrity check |
| Duplicate/out-of-order packet | Sequence guard in stateful verifier |
| Session substitution | Session binding |
| General coherent attack | Not implemented |
| Optimized collective attack | Not implemented |
| Durable distributed replay prevention | Not implemented |
| Public-key signer authentication | Not implemented |
| Real QKD / authenticated quantum channel | Not implemented |
| Dishonest signer/verifier formal games | Not implemented |
| Side-channel and hardware attack | Not implemented |

## Research context

The 2026 teleportation-based AQS paper explicitly examines replay, intercept-resend, man-in-the-middle, entanglement and collective/coherent attacks under its own formal model. Q-SHIELD's experiments here are bounded illustrations and do not reproduce that paper's proof. See [Xu et al. (2026)](https://doi.org/10.3390/e28091030).

A separate continuous-variable QDS construction proves security against general coherent attacks in its own model; it is not directly transferable to this discrete-variable arbitrated single-qubit prototype. See [Zhang et al., Physical Review A 110, 052613 (2024)](https://doi.org/10.1103/PhysRevA.110.052613).

## Exit criteria

- [x] Explicit single-signal entangling probe with density-matrix output.
- [x] Two-signal shared-ancilla correlated interaction.
- [x] HMAC-authenticated transcript packet.
- [x] Session binding and sequence/replay guard.
- [x] Tamper, replay and wrong-session test cases.
- [x] Reproducible JSON, CSV and Markdown report generator.
- [ ] Durable nonce store with atomic updates and expiry.
- [ ] Multi-party key lifecycle / authenticated key exchange.
- [ ] General adversarial optimization and coherent-attack security proof.
- [ ] Physical/noisy quantum hardware validation.
- [ ] Independent cryptographic review.

## Conclusion

Phase 8 adds meaningful new attack experiments and protocol-integrity mechanics, but the system remains a research simulator. A successful test demonstrates only the tested implementation path and assumptions; it is not a proof of quantum-signature security.


## Transcript replay-state correction

The HTTP verification endpoint now retains a verifier per session in a bounded,
thread-safe in-process store. A valid sequence-0 packet establishes the session;
subsequent packets must use the next sequence number, and duplicate or
out-of-order packets are rejected. The session is bound to the first accepted
key fingerprint and expires after 30 minutes of inactivity.

**Important deployment limitation:** this state is process-local and volatile.
A process restart clears it, and separate workers or service instances do not
share it. The endpoint is still a demonstration, not production replay
protection. Production use requires an atomic, durable shared store (for
example, a database transaction or Redis Lua operation) and a proper key
management/authentication design. The demo key is still supplied in the
request body and must never be a real production secret.
