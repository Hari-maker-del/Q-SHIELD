# Phase D — authenticated QDS transcripts and density-matrix channel evaluation

## Scope

Phase D advances the Phase C research gate in two independent tracks:

1. Bind the metadata checks produced by a real QDS simulator run to an ordered authenticated transcript.
2. Evaluate standard single-qubit CPTP noise channels using exact density-matrix Kraus maps.

The two result populations remain separate. A transcript authentication failure is not counted as a quantum-channel detection event.

## Authenticated QDS execution

### API

`POST /api/qds/run-authenticated`

Example:

```json
{
  "state": "Y+",
  "security_parameter": 4,
  "seed": 20261201,
  "attack": "none",
  "attack_stage": "alice_to_bob",
  "measurement_basis": "Z"
}
```

The endpoint executes the existing teleportation-QDS flow, then serializes every metadata check generated at the Alice→Bob, Bob→Trent and Trent→Bob boundaries into a canonical event payload. Each event carries a monotonically increasing sequence number and is authenticated with HMAC-SHA256. A process-local verifier enforces session binding, message authentication and strict sequence freshness. The QDS result is accepted only if every transcript event verifies.

For a controlled negative test, `tamper_sequence` may identify one event to alter before verification. The expected outcome is `REJECTED_AUTHENTICATION`, not a quantum FAR result.

### Security boundary

The event data is derived from the actual metadata checks returned by the QDS execution, so the authentication layer now gates that execution's acceptance result. However, this is still a research fixture:
- the per-run key is deterministically derived from the seed;
- the verifier is process-local and in-memory;
- no QKD, certificate authority, identity proofing, durable shared replay state, or deployed classical channel is provided;
- HMAC demonstrates integrity/authentication under a pre-shared-key assumption, not public-key non-repudiation.

Production work requires externally provisioned secrets, key rotation, authenticated peer identities, durable atomic replay state shared by all service instances, and protocol-level key separation.

## Density-matrix channel evaluation

### API

`POST /api/evaluation/qds-phase18-density`

Example:

```json
{
  "states": ["Y+", "X+"],
  "channels": ["bit_flip", "phase_flip", "depolarizing", "amplitude_damping", "phase_damping"],
  "stages": ["alice_to_bob", "bob_to_trent", "trent_to_bob"],
  "probability": 0.15
}
```

The evaluator applies each channel's Kraus operators to the density matrix:

`rho_out = sum(K_i @ rho_in @ K_i.conj().T)`

and reports state fidelity, trace, purity, von Neumann entropy and the minimum eigenvalue. The channel map is checked for trace preservation by the existing density simulator; the output diagnostics help detect numerical or physical-state violations.

The current channel conventions are those implemented by `density_simulator.channel_kraus`: bit flip, phase flip, depolarizing, amplitude damping and phase damping. The probability parameter is a model parameter, not a calibrated device error rate.

The stage dimension represents three separate placement scenarios. This first Phase D increment does not compose noise through a full teleportation circuit or model correlated temporal noise.

## Validation

Tests cover:
- honest transcript acceptance and ordered event numbering;
- event tampering rejected by HMAC verification;
- density output trace, positivity diagnostics, fidelity and purity bounds;
- invalid state, channel, stage and probability inputs;
- API response behavior for both endpoints.

## Limitations and next gate

- Logical single-qubit states only; no arbitrary unknown input states.
- Noise channels are exact ensemble-average CPTP maps, not stochastic hardware trajectories.
- No physical photon loss, detector imperfections, calibration drift, non-Markovian noise, or cross-hop channel composition yet.
- No arbitrary entangled multi-signal/coherent adversary or formal QDS security proof.
- HMAC transcript authentication remains a deterministic test fixture, not production identity, key management, or distributed replay protection.

**Next gate:** compose density-matrix channels through the actual QDS teleportation boundaries, add two-signal correlated/entangled probes to the same channel pipeline, and replace the demo transcript key/store with an explicit pluggable production-grade authentication interface.
