# Phase 7 — Research benchmarking and security evaluation

## Scope

Phase 7 adds theory-versus-simulation checks for the attack trajectories implemented in Q-SHIELD, threshold sensitivity tables, published-protocol resource accounting, and an explicit threat-coverage register. It is a research evaluation of the prototype model, not a formal security proof or an independent reproduction of a published scheme.

## Reproduce

From the repository root:

```bash
cd backend
python -m pip install -r requirements.txt
python -m qshield.research_benchmark --output-dir ../phase7-report --seed 20261202 --replicates 20 --trials-per-replicate 250 --attack-probability 0.35 --verification-repetitions 64 --acceptance-threshold 0.90
```

Outputs:
- `phase7-research-benchmark.json`: complete machine-readable report.
- `phase7-theory-comparison.csv`: theory comparisons, threshold sweeps and resource counts.
- `phase7-security-evaluation.md`: human-readable research evaluation.

## Theory comparisons

For each of the six Pauli eigenstates, the runner evaluates six implemented quantum attack models: bit flip, phase flip, random Pauli depolarization, amplitude damping, intercept-resend in the Z basis, and random pure-state substitution. It calculates the analytic expected fidelity under the implementation's exact attack model, then compares it with replicate-level Monte Carlo means.

The expected values are conditional on the attack having occurred. The expected overall mean fidelity also includes the configured probability that no attack occurs. For amplitude damping, the analytic expectation sums the two Kraus trajectory contributions. For intercept-resend, it sums squared measurement probabilities. A normalized complex Gaussian vector is Haar distributed for a qubit, giving expected fidelity 1/2 for a random pure-state substitution.

The replicate-level 95% intervals are normal-approximation diagnostics. They measure Monte Carlo variability across the configured batches, not security bounds or model uncertainty. The 3.5-standard-error flag is an implementation-consistency diagnostic only.

## Reference protocol resource comparison

The published teleportation-based arbitrated quantum signature design by Xu, Xue, Zou and Zhang (Entropy 2026, 28(9), 1030; DOI 10.3390/e28091030) reports, for an n-qubit message and security parameter λ:
- 4λ+1 message-state copies per message qubit;
- 5λ+3 Bell pairs and teleportation rounds per message qubit;
- 2λ swap-test comparisons per message qubit, corresponding to 2λn controlled-SWAP gates.

The report computes these formulas for a range of λ and n values. They are reference-paper resource counts, not measured Q-SHIELD performance.

The current prototype is materially smaller: one known single-qubit state description, three independent state preparations, three ideal teleportation calls, and two statistical verification decision points per honest run. It samples ideal swap-test outcomes from a probability formula and simulates zero physical controlled-SWAP gates. It therefore must not be described as a full implementation of the published protocol.

## Threat coverage

The register distinguishes implemented, partial, placeholder and absent protections. Important missing areas include coordinated man-in-the-middle attacks, entanglement-assisted attacks, collective/coherent attacks, dishonest Alice/Bob games, secure key provisioning, authenticated classical channels, side channels, and physical noise. Replay and impersonation remain abstract immediate-rejection guards rather than protocol mechanisms.

## Security interpretation

- A high detection rate for selected attacks is evidence only for those attack/state/parameter combinations in the simulator.
- Pauli eigenstate invariance is a real mathematical property: for example, Z|0⟩=|0⟩ and X|+⟩=|+⟩. A single challenge state cannot detect an operation that leaves that state invariant up to global phase.
- The paper's formal unforgeability and non-repudiation analysis belongs to its specified protocol, key distribution and authenticated-record assumptions. Q-SHIELD's educational simulator does not inherit those proofs merely by implementing some similar components.
- The 2026 reference explicitly targets quantum messages with known classical descriptions, not arbitrary unknown quantum states. Q-SHIELD retains this assumption and does not claim to clone unknown quantum states.
- Statistical intervals do not prove cryptographic security, composable security, or resistance to attacks outside the modeled family.

## Research references

1. G. Xu, S. Xue, X. Zou and Y. Zhang, “On a Grover-Based Quantum Signature Scheme and a Teleportation-Based Design,” *Entropy*, 28(9), 1030 (2026). DOI: [10.3390/e28091030](https://doi.org/10.3390/e28091030). The paper defines formal unforgeability and non-repudiation games, describes the teleportation/QOTP design, and reports its resource summary and attack analysis.
2. D. Lu, Z. Li, J. Yu and Z. Han, “A Verifiable Arbitrated Quantum Signature Scheme Based on Controlled Quantum Teleportation,” *Entropy*, 24(1), 111 (2022). DOI: [10.3390/e24010111](https://doi.org/10.3390/e24010111). This is a related arbitrated quantum-signature construction using a controlled teleportation channel and decoy particles.

## Exit status

Phase 7 implementation supplies analytic benchmarks, resource scaling, threshold sweeps, and a transparent security-gap register. It does not complete formal adversarial proofs, multi-qubit coherent attack simulation, real QKD, hardware experiments or independent cryptographic review.
