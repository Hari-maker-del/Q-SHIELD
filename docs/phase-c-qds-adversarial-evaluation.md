# Phase C — QDS adversarial testing and statistical evaluation

**Implementation:** Phase 17 backend evaluator and API, built on the Phase B branch.

## Scientific basis

The evaluation follows the teleportation-QOTP arbitrated signature construction in:

Xu, G., Xue, S., Zou, X., & Zhang, Y. (2026). *On a Grover-Based Quantum Signature Scheme and a Teleportation-Based Design*. Entropy, 28(9), 1030. https://doi.org/10.3390/e28091030

The paper describes a logical message model with known classical state descriptions, fresh QKD-derived keys, authenticated classical channels, and a trusted non-colluding arbitrator. Its forgery analysis uses a protocol-dependent maximum fidelity (F_{\max}\) for a semantically meaningful forgery. The evaluator does not invent (F_{\max}\) or convert observed simulator rates into a universal security bound.

## Three separately reported populations

### 1. Honest baseline

Runs the Phase B logical QDS workflow without an injected attack.

- False rejection rate (FRR) = rejected honest runs / all honest runs.
- Reports accepted/rejected counts and 95% Wilson score intervals.
- Breaks honest outcomes down by message state.

### 2. Quantum-channel attacks

Injects a state-level operation at one selected teleportation boundary and uses the actual simulated Trent/Bob swap-test verdict.

Supported attacks:

- Bit flip (Pauli X)
- Phase flip (Pauli Z)
- Random Pauli channel (X, Y, or Z per trial)
- Amplitude damping (trajectory model, gamma = 0.25)
- Intercept and resend (configurable X/Y/Z measurement basis)
- Random pure-state substitution (forgery surrogate)

Each attack is tested at Alice→Bob, Bob→Trent, and Trent→Bob. Results are grouped by attack, stage, and message state.

- False acceptance rate (FAR) = attacked runs accepted / all attacked runs.
- Detection rate = attacked runs rejected / all attacked runs.
- Reports 95% Wilson intervals for both.
- An operation that preserves the tested message state is correctly allowed to pass. For example, (X|X+\rangle=|X+\rangle\); that is a negative control, not a detector failure.

Attacks are applied with probability 1.0. This is a per-trial attack injection, not a probabilistic mixture with a hidden attack rate.

### 3. Classical control-plane attacks

These are not quantum-channel attacks and are never pooled into channel FAR. The evaluator exercises a separate HMAC-SHA256 transcript fixture with a consumed-session replay cache and fixed principal roles:

- Replay: a previously accepted packet is submitted a second time with the same session ID.
- Impersonation: signer identity is modified without a valid MAC.
- Unauthorized verification: a caller other than Trent requests verification.
- Transcript tampering: the signed message digest is altered.

The fixture assumes a pre-shared authentication key. It is a test of the control checks, not a production PKI, certificate system, identity-proofing service, QKD key-management service, or distributed replay store. The per-run HMAC key is deterministically derived for reproducible tests and must not be reused as a production key.

## Statistical interpretation

For (k) observed successes in (n) independent trials, the evaluator reports the two-sided 95% Wilson score interval. These intervals describe finite-sample uncertainty around the observed simulator proportion. They do not prove security against arbitrary quantum adversaries.

The report explicitly separates:
- FRR on honest protocol runs,
- FAR on injected quantum-channel attacks,
- control-plane bypass rate on replay/identity/authorization/tamper fixtures.

The three values have different denominators and different threat-model meanings; do not combine them into one overall "detection accuracy".

## API

### `GET /api/qds/evaluation-catalog`

Returns supported states, channel attacks, control attacks, stages, and metric definitions.

### `POST /api/evaluation/qds-phase17`

Example:

```json
{
  "states": ["Y+", "X+"],
  "channel_attacks": ["bit_flip", "intercept_resend", "forgery"],
  "control_attacks": ["replay", "impersonation", "unauthorized_verification", "transcript_tamper"],
  "stages": ["alice_to_bob", "bob_to_trent", "trent_to_bob"],
  "runs_per_scenario": 20,
  "security_parameter": 4,
  "seed": 20261201,
  "measurement_basis": "Z"
}
```

Maximum total execution budget: 5,000 combined honest, quantum-channel, and control-plane trials. The backend enforces this before starting the experiment.

## Current limitations and next research gate

- Phase B's QDS implementation is an ideal logical single-qubit simulator, not a physical teleportation or entanglement network.
- The Bell-pair and encrypted outcome metadata are internally constructed from sampled Bell outcomes; this phase does not create a real authenticated classical transport channel for the quantum protocol.
- QKD and production key management remain unimplemented.
- The HMAC fixture is separate from the Phase B QDS run and does not yet bind a real signed protocol transcript end-to-end.
- Only known classical descriptions of the six Pauli eigenstates are supported.
- No arbitrary coherent multi-round quantum adversary, entangled collective signal attack, hardware loss/noise, or full formal security game is implemented.
- Empirical detection rates and Wilson intervals are not formal unforgeability or non-repudiation proofs.

**Next gate:** integrate authenticated session/transcript objects into each QDS protocol execution, then add density-matrix channel/noise trajectories and multi-signal adversary models. Preserve separate reporting for cryptographic control failures and quantum-state tampering.
