# Phase E — sequential multi-hop density channels and correlated probes

## Scope

Phase E extends Phase D's independent channel-placement tests into sequential density-matrix propagation across Alice→Bob, Bob→Trent and Trent→Bob. It also adds a specific two-signal shared-ancilla probe and dependency-injection contracts for key provision and transcript authentication.

The API keeps single-signal and correlated two-signal results in separate populations.

## API

`POST /api/evaluation/qds-phase19-multihop`

Example:

```json
{
  "states": ["X+", "Y+"],
  "channels": ["phase_flip", "amplitude_damping"],
  "probabilities": [0.05, 0.10, 0.15],
  "first_state": "X+",
  "second_state": "Y+",
  "seed": 20261201
}
```

The `probabilities` array maps in order to the three protocol boundaries. For each selected state/channel pair, the evaluator starts from the pure input density matrix and applies all three channel maps sequentially:

`rho_(j+1) = sum_i K_i rho_j K_i†`

Each hop reports reference-state fidelity, trace, purity, von Neumann entropy and minimum eigenvalue. The final metrics therefore reflect composition of the three selected channels, rather than three independent single-hop placements.

## Correlated two-signal probe

For the separate correlated population, two selected signal states interact sequentially with one shared `|0>` attacker ancilla through CNOT(signal₁→ancilla) and CNOT(signal₂→ancilla). The ancilla is traced out, leaving a two-qubit density matrix. The selected noise channel is then applied to both signals at each of the three hops.

This is one explicit finite probe circuit. It is not an optimized attack, an arbitrary entangled input, or a universal collective/coherent adversary.

## Authentication and key-management interfaces

The module defines runtime-checkable `KeyProvider` and `TranscriptAuthenticator` Protocol contracts. The supplied deterministic key provider and HMAC-SHA256 authenticator are demo adapters used for an interface self-test. The output confirms signing, verification and tamper rejection.

These contracts make future provider substitution possible; they do not make the current Phase D execution production-ready. The demo key is derived from a caller-provided seed and has no external secret store, rotation, peer identity, certificate validation, durable replay database or QKD.

## Validation

Tests cover:
- sequential three-hop composition and trace/positivity diagnostics;
- the separate shared-ancilla two-signal path;
- successful authentication and rejection of a modified payload;
- invalid state, channel and stage-probability configuration;
- API response shape and validation errors.

## Limitations and next gate

- Known single-qubit Pauli eigenstates only.
- The density model does not yet propagate the full Bell measurement, QOTP, metadata transport and swap-test verifier circuit.
- The correlated probe is a fixed three-qubit circuit, not arbitrary coherent/optimal attack coverage.
- Noise is independent Markovian CPTP ensemble propagation; no loss, detector calibration, memory effects, cross-hop correlated noise or hardware measurements.
- Authentication/key interfaces are contracts with a deterministic test adapter, not production key management.
- No formal QDS security proof, QKD, PKI, public-key non-repudiation or deployed identity infrastructure.

**Next gate:** connect density propagation to explicit teleportation/QOTP circuit states and verifier observables, then add controlled families of correlated noise and compare them against independently seeded honest baselines.
