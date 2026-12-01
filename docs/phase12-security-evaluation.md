# Phase 12 — Quantum Security Evaluation Engine

Phase 12 evaluates the **actual end-to-end protocol decision** returned by
`run_protocol`. It is distinct from Phase 11's fidelity-threshold flag.

## Metrics
- Honest baseline acceptance/rejection and false-rejection rate (FRR).
- Attack-injected acceptance/rejection and false-acceptance rate (FAR).
- Wilson 95% intervals for observed proportions.
- Per-attack, transfer-stage, Pauli-state and measurement-basis results.
- Empirical attack ranking by false-acceptance rate.

## API
`POST /api/evaluation/phase12`

Example:
```json
{
  "states": ["Z+", "X+", "Y+"],
  "measurement_bases": ["X", "Y", "Z"],
  "attacks": ["bit_flip", "intercept_resend", "forgery", "replay"],
  "stages": ["alice_to_bob", "bob_to_trent", "trent_to_bob"],
  "runs_per_scenario": 5,
  "verification_repetitions": 64,
  "acceptance_threshold": 0.9,
  "seed": 20261212
}
```

Defaults cover six Pauli eigenstates, three bases, eight attacks and three
transfer stages. Replay and impersonation are modeled as authentication-guard
scenarios and are evaluated once per state/basis, not once per transfer stage.
The engine caps total protocol executions at 10,000.

## Reproducible report
`python -m qshield.phase12_report --output-dir ../phase12-report --seed 20261212`

Produces JSON, CSV and Markdown reports. CI uploads the report bundle as
`q-shield-phase12-security-evaluation`.

## Interpretation and limits
FAR is the observed fraction of attack-injected executions accepted by the
current simulator. FRR is the observed fraction of honest executions rejected.
Wilson intervals quantify finite-run uncertainty only. Rankings depend on the
selected state/basis matrix, seed, verifier repetitions and threshold.

This is an idealized single-qubit arbitrated-signature demonstration, not a
production quantum-signature protocol or formal security proof. Replay and
impersonation are abstract guards, not a complete identity/nonce/PKI system.
The locally generated QOTP key is not secure key provisioning. No QKD, physical
quantum network, hardware noise, or unconditional security proof is included.
