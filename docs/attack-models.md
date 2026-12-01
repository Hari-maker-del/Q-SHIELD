# Q-SHIELD attack model notes

This document defines the scope of the initial single-qubit Monte Carlo attack experiments.

## Verification model

Each trial starts from a known reference pure state. If an attack is applied, the engine transforms or replaces that state. The verifier samples repeated ideal swap-test outcomes using:

\`P(ancilla = 0) = (1 + F) / 2\`

where \`F\` is the pure-state fidelity between the received state and reference state. The verifier accepts when the fraction of equal outcomes is at least the configured acceptance threshold.

This is an idealized statistical test. It assumes independent state preparations and ideal swap-test behavior.

## Attack catalogue

| Attack | Prototype behavior | Important caveat |
|---|---|---|
| Bit flip | Apply Pauli X | Some states are invariant up to global phase |
| Phase flip | Apply Pauli Z | Z-basis eigenstates are invariant up to global phase |
| Depolarizing | Choose X, Y, or Z uniformly | Simplified single-qubit Pauli channel |
| Amplitude damping | Sample one of two Kraus outcomes | Single-qubit channel model only |
| Intercept/resend | Measure in configured X/Y/Z basis, then resend | Does not model a full quantum network |
| Forgery | Replace with a random pure qubit | Simplified state-substitution attempt |
| Replay | Reject an attack-marked stale transcript | Abstract guard; nonce protocol not yet implemented |
| Impersonation | Reject an attack-marked unauthenticated actor | Abstract guard; identity system not yet implemented |

## Reported metrics

- Attack attempts and number of attacked trials.
- Conditional attack detection rate.
- Undetected attacks / accepted attacks.
- False-positive rate on non-attacked trials.
- Wilson 95% confidence intervals for the two rates.
- Mean received-state fidelity.
- Seed, repetitions, threshold, and measurement basis.

A result with zero attacked trials has a detection rate of zero by convention and should be interpreted as **not evaluated**, not as evidence that the attack is harmless.

## Scope limits

The engine does not establish unforgeability, non-repudiation, authentication security, or unconditional security. A full protocol-level threat model and proof are separate work items.
