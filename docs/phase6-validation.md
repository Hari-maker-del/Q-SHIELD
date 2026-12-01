# Phase 6 — Validation and reproducibility

## Purpose

Phase 6 validates implementation consistency and quantifies Monte Carlo behaviour under the project's declared idealized single-qubit model. It does not prove security.

## Reproduction

From the repository root:

```bash
cd backend
python -m pip install -r requirements.txt
python -m qshield.validation --output-dir ../reports --trials 500 --seed 20261201 --verification-repetitions 64 --acceptance-threshold 0.90 --protocol-repeats 20
```

The runner writes:
- `phase6-validation.json`: complete parameters and raw case-level metrics.
- `phase6-validation.csv`: flattened matrix for analysis in spreadsheet or Python.
- `phase6-validation.md`: readable report.

The backend GitHub Actions workflow also generates a smaller repeatable report and uploads it as the `q-shield-phase6-validation` workflow artifact.

## Coverage

### Single-state attack matrix

All six Pauli eigenstates are evaluated against all eight attack models. Intercept/resend is additionally evaluated in each of the X, Y, and Z measurement bases. Each attack case uses a fixed seed, 100% attack application, a configured number of Monte Carlo trials, and repeated ideal swap-test sampling.

The output records conditional detection rate, Wilson 95% interval, false-positive rate, mean fidelity, attacked-trial count, and the exact seed.

### End-to-end protocol matrix

The six quantum-channel/state-substitution attacks are injected at each of three protocol boundaries for every Pauli eigenstate. Each case is repeated with independently derived deterministic seeds. Honest no-attack controls are run for each state. Replay and impersonation are included as separate deterministic abstract-guard checks.

Protocol rejection rates are reported with Wilson intervals where repeated trials are used. Trent and Bob rejection counts are kept separate.

## Statistical correction: threshold-aware false acceptance

The verifier accepts when at least `ceil(τλ)` out of `λ` swap-test outcomes are equal. If the adversarial reference fidelity is bounded by `Fmax`, the ideal single-test equality probability is `p=(1+Fmax)/2`. Therefore the threshold-aware false-accept probability is the binomial upper tail:

`P(false accept) = Σ[k=ceil(τλ)..λ] C(λ,k) p^k (1-p)^(λ-k)`.

The simpler expression `p^λ` applies only when the acceptance rule requires all `λ` outcomes to be equal (`τ=1`). It is not the exact probability for a lower threshold such as 0.90. Q-SHIELD now exposes the exact binomial-tail calculation at `POST /api/security/false-accept-probability`.

## Interpretation rules

- Pauli eigenstates can be invariant under some Pauli operations up to global phase. For example, a Z operation does not change the physical state of a Z-basis eigenstate. Low detection in such a case is an expected limitation of a single known challenge state, not proof that the attack is harmless.
- A 100% empirical rate from a finite number of runs is not a universal guarantee. Always inspect the confidence interval and the test model.
- Wilson intervals quantify Monte Carlo sampling uncertainty only. They do not quantify uncertainty in the model, completeness of the attack catalogue, code correctness, or cryptographic security.
- Replay and impersonation are abstract guard demonstrations only. They do not implement real nonces, identity credentials, certificates, or authenticated channels.
- The protocol uses known classical state descriptions and independently prepared copies. It does not clone arbitrary unknown quantum states.
- The protocol's QOTP key is generated locally for the simulation. This is not QKD or secure key provisioning.

## Validation exit criteria

- [x] All six test states included in the attack matrix.
- [x] All eight attack models included.
- [x] Intercept/resend basis sensitivity included.
- [x] All three protocol transfer stages included for quantum attacks.
- [x] Honest controls and deterministic authentication-guard checks included.
- [x] Reproducible seeds and Wilson confidence intervals recorded.
- [x] Threshold-aware exact binomial false-accept calculation implemented.
- [ ] Independent security review and formal proof.
- [ ] Physical/noisy quantum hardware validation.
- [ ] Real key distribution and authenticated classical-channel implementation.
