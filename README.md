# Q-SHIELD

### Quantum Signature Security Analysis and Adversarial Testing Framework

Q-SHIELD is a software-based research prototype for exploring quantum-state verification, teleportation-based protocol components, and adversarial testing scenarios relevant to quantum digital-signature security.

> **Research prototype only.** It is not a production cryptographic system, does not implement a physical quantum communication network, and does not establish unconditional security. Simulation results are not a formal security proof.

## Architecture

- **Frontend:** React, TypeScript, Vite
- **Backend:** Python, FastAPI, Pydantic
- **Quantum simulation:** NumPy single-qubit state-vector and bounded multi-qubit density-matrix models
- **Testing:** pytest and GitHub Actions
- **Visualization:** Responsive dashboard, attack telemetry, and interactive quantum circuit workbench

```text
Q-SHIELD/
├── .github/workflows/
│   ├── backend-tests.yml
│   └── frontend-build.yml
├── backend/
│   ├── qshield/
│   │   ├── quantum_core.py
│   │   ├── attacks.py
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   ├── styles.css
│   │   └── vite-env.d.ts
│   ├── package.json
│   └── README.md
├── docs/
│   └── attack-models.md
└── README.md
```

## Implemented capabilities

### Quantum core
- Normalized single-qubit states and six Pauli eigenstates.
- Four Bell states and orthogonality checks.
- Ideal single-qubit teleportation simulation.
- Pure-state fidelity calculation.
- Enhanced QOTP demonstration transform and inverse.
- Ideal swap-test probability and model-specific false-acceptance bound.

### Adversarial engine
Eight attack scenarios:
1. Bit flip (Pauli X)
2. Phase flip (Pauli Z)
3. Depolarizing channel (random Pauli)
4. Amplitude damping (sampled Kraus outcome)
5. Intercept and resend (projective measurement in X/Y/Z)
6. Forgery (random pure-state substitution)
7. Replay (abstract session-freshness guard)
8. Impersonation (abstract signer-identity guard)

Metrics include conditional detection rate, undetected attacks, false-positive rate, mean state fidelity, Wilson 95% confidence intervals, and reproducible random seeds.

Replay and impersonation currently use abstract guard demonstrations. They do not implement a real nonce protocol, identity provider, or production cryptographic authentication mechanism. The transcript demo endpoint now keeps bounded, thread-safe replay state per session within one running API process; state is lost on restart and is not shared across workers or instances. Its key is supplied in the request body. Do not treat it as production replay protection or send real secrets to it.

### Web dashboard
- Attack configuration with attack probability, test state, basis, trial count, repetitions, acceptance threshold, and random seed.
- Detection and false-positive metrics with confidence interval.
- Teleportation experiment panel.
- QOTP encryption/decryption round-trip panel.
- False-acceptance bound calculator.
- Recent experiment history for the current browser session.
- Responsive dark research-lab interface.
- API health indicator and error handling.

## Run locally

Use two terminals.

**Terminal 1 — Backend**

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.venv\\Scripts\\Activate.ps1

# macOS/Linux
source .venv/bin/activate

python -m pip install -r requirements.txt
python -m uvicorn qshield.main:app --reload
```

API documentation: http://127.0.0.1:8000/docs

**Terminal 2 — Frontend**

```bash
cd frontend
npm install

# Optional: configure API URL
# Copy .env.example to .env and edit VITE_API_URL if needed.

npm run dev
```

Open http://localhost:5173.

**Production frontend build**

```bash
cd frontend
npm run build
npm run preview
```

## API reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Service health |
| GET | `/api/states` | Available test states |
| GET | `/api/attacks` | Attack catalogue |
| GET | `/api/bell-states` | Bell-state vectors |
| POST | `/api/teleport` | Ideal teleportation |
| POST | `/api/attack` | Adversarial experiment |
| POST | `/api/qotp/roundtrip` | QOTP demonstration round trip |
| POST | `/api/security/false-accept-bound` | All-equal theoretical bound under stated assumptions |
| POST | `/api/security/false-accept-probability` | Exact threshold-aware binomial false-accept probability |\n| POST | `/api/advanced/circuit-experiment` | Compare ideal and attacked signal circuits with a traced-out probe ancilla |

Phase 6–9 reproducible reports and the Phase 11 adversarial circuit benchmark are generated as GitHub Actions artifacts. Phase 10 adds an interactive frontend circuit builder; Phase 11 compares ideal and attacked circuits using the density-matrix engine.
| GET | `/api/protocol/attacks` | Protocol attack catalogue and injection stages |
| POST | `/api/protocol/run` | End-to-end Alice–Bob–Trent protocol simulation |
| POST | `/api/simulator/density/run` | Execute a bounded multi-qubit density-matrix circuit |

## Mathematical model

For normalized pure states `|ψ⟩` and `|φ⟩`:

`F(ψ,φ) = |⟨ψ|φ⟩|²`

For an ideal swap test:

`P(equal) = (1 + F) / 2`

Under the repeated-independent-test assumptions of the reference model:

`P(false accept) ≤ ((1 + F_max) / 2)^λ`

This is not a universal security guarantee. Applicability depends on protocol details, state assumptions, adversary capabilities, and independence conditions.

## End-to-end protocol simulator\n\nThe initial single-qubit arbitrated-signature demonstration models Alice preparing independent copies from a known state description, teleporting a message to Bob, Bob relaying it to Trent, Trent decrypting a QOTP-protected reference and performing a statistical comparison, and Bob performing a final comparison after Trent returns the checked state. Attacks can be injected at each transfer boundary. Replay and impersonation are abstract guard demonstrations. See [docs/protocol-workflow.md](docs/protocol-workflow.md). The validation methodology and report generation are documented in [docs/phase6-validation.md](docs/phase6-validation.md). Phase 7 research benchmarks and security-gap analysis are documented in [docs/phase7-research-evaluation.md](docs/phase7-research-evaluation.md). Phase 8 attack labs are documented in [docs/phase8-advanced-adversarial-simulation.md](docs/phase8-advanced-adversarial-simulation.md). Phase 9 density-matrix simulation is documented in [docs/phase9-density-matrix-simulator.md](docs/phase9-density-matrix-simulator.md). Phase 11 adversarial circuit experiments are documented in [docs/phase11-adversarial-circuit-lab.md](docs/phase11-adversarial-circuit-lab.md).\n\n## Assumptions and limitations

- Idealized single-qubit simulator; no physical quantum hardware or channel.
- No real QKD or hardware-backed key generation.
- No production key management or authentication.
- Replay and impersonation checks are placeholders for future protocol integration.
- The swap-test engine samples ideal outcomes from the pure-state formula; it does not execute a noisy multi-qubit swap-test circuit.
- The simulator does not prove unforgeability, non-repudiation, or unconditional security.
- State-vector simulation scales exponentially with qubit count.
- Formal security claims require separate rigorous proof and independent review.

## Roadmap

- [x] Phase 1 — Research baseline and protocol assumptions
- [x] Phase 2 — Initial quantum simulation core
- [x] Phase 3 — Initial adversarial attack engine and API
- [x] Phase 4 — React dashboard and API integration (initial implementation)
- [x] Phase 5 — Initial end-to-end Alice–Bob–Trent signature workflow
- [x] Phase 6 — Initial reproducible validation harness, attack/protocol matrices, and threshold-aware statistical analysis
- [x] Phase 7 — Analytic theory-vs-simulation benchmarks, published resource scaling, and explicit threat-coverage evaluation
- [x] Phase 8 — Bounded entangling/collective-ancilla experiments and authenticated transcript demonstration
- [x] Phase 9 — Bounded multi-qubit density-matrix simulator, CPTP noise channels, measurement and entropy
- [x] Phase 10 — Interactive circuit workbench with gate palette, noise injection, probability bars and density-matrix heatmap\n- [x] Phase 11 — Adversarial circuit comparison, entangling probe, noise/rotation injection, state metrics and reproducible reports
- [x] Phase 12 — End-to-end protocol FAR/FRR security evaluation
- [x] Phase 13 — Threshold optimization and robustness analysis
- [x] Phase 14 — Held-out red-team / blue-team adaptive threshold policies
- [x] Phase 15 — Behavioral threat classification and withheld-family novelty detection
- [x] Phase 16 — Threat-intelligence fusion and confidence-aware defense comparison
- [ ] Independent formal security analysis and physical/noisy hardware validation

## License

A license has not yet been selected. Until one is added, all rights are reserved by the repository owner. Do not assume the code is available for reuse under an open-source license.


## Phase 12 — Quantum Security Evaluation Engine

Phase 12 evaluates actual end-to-end Alice–Bob–Trent verifier decisions, reporting honest false-rejection rate, attack-injected false-acceptance rate, Wilson 95% confidence intervals, and empirical attack rankings across Pauli states, measurement bases, and protocol stages.

- API: `POST /api/evaluation/phase12`
- Report: `python -m qshield.phase12_report --output-dir ../phase12-report --seed 20261212`
- Documentation: [Phase 12 security evaluation](docs/phase12-security-evaluation.md)
- CI artifact: `q-shield-phase12-security-evaluation`

The results are empirical for this idealized simulator and are not a formal cryptographic security proof.


## Phase 13 — Quantum Protocol Threshold Optimization

Phase 13 sweeps acceptance thresholds using Phase 12 end-to-end protocol decisions, reuses random seeds for paired comparisons, estimates pooled FAR/FRR with Wilson intervals, and identifies balanced-error and FRR-constrained operating points.

- API: `POST /api/evaluation/phase13`
- Report: `python -m qshield.phase13_report --output-dir ../phase13-report --seed 20261301`
- Documentation: [Phase 13 threshold optimization](docs/phase13-threshold-optimization.md)
- CI artifact: `q-shield-phase13-threshold-optimization`

Recommendations are simulator- and scenario-dependent operating points, not universal cryptographic thresholds.


## Phase 14 — Red-Team vs Blue-Team Adaptive Defense

Phase 14 learns a global verification threshold and attack-specific thresholds from a bounded known attack catalogue. Both policies are evaluated on disjoint held-out seeds using actual Phase 12 protocol decisions. The default utility is 3 × FAR + FRR, with the false-accept cost configurable in the API.

- API: `POST /api/evaluation/phase14`
- Report: `python -m qshield.phase14_report --output-dir ../phase14-report --seed 20261401`
- Documentation: [Phase 14 adaptive defense](docs/phase14-adaptive-defense.md)
- CI artifact: `q-shield-phase14-adaptive-defense`

The policy assumes the attack family is already known; no attack classifier or online learning is claimed. Held-out seed evaluation is not evidence of generalization to unknown adversaries or a formal cryptographic security guarantee.


## Phase 15 — Quantum Threat Intelligence & Unknown-Attack Detection

Phase 15 builds a transparent nearest-centroid classifier from aggregate protocol acceptance/rejection behavior and known state, basis, and transfer-stage context. It trains on known attack families and withholds one family from training and novelty-threshold calibration, then tests both on disjoint seeds.

- API: `POST /api/evaluation/phase15`
- Report: `python -m qshield.phase15_report --output-dir ../phase15-report --seed 20261501`
- Documentation: [Phase 15 threat intelligence](docs/phase15-threat-intelligence.md)
- CI artifact: `q-shield-phase15-threat-intelligence`

This is a controlled novelty-detection experiment on the idealized simulator, not a general zero-day detector or production intrusion-detection system. Attack labels are training targets, never input features.


## Phase 16 — Threat Intelligence Fusion & Confidence-Aware Defense

Phase 16 fuses Phase 15's held-out behavioral classification with Phase 14's learned verification thresholds. It compares a global static threshold, attack-family adaptive thresholds, and a confidence-gated intelligence-guided policy on the same held-out policy seeds. A class-level precision proxy above the configured confidence floor selects the family threshold; otherwise the policy falls back to the global threshold.

- API: `POST /api/evaluation/phase16`
- Report: `python -m qshield.phase16_report --output-dir ../phase16-report --seed 20261601`
- Documentation: [Phase 16 intelligence fusion](docs/phase16-intelligence-fusion.md)
- CI artifact: `q-shield-phase16-intelligence-fusion`

The precision value is a class-level reliability proxy, not calibrated per-event confidence. The experiment is not autonomous production defense, arbitrary zero-day detection, or a formal security guarantee.


### Transcript replay-state scope

The transcript verification demo rejects duplicate and out-of-order packets
across requests handled by the same running API process. Its in-memory session
state expires after 30 minutes of inactivity and is not durable or distributed.
Production replay protection requires atomic shared persistence and production
key management. See [Phase 8 documentation](docs/phase8-advanced-adversarial-simulation.md).


## Teleportation-based arbitrated QDS simulator (Phase B)

The dedicated `/api/qds/run` workflow models a published teleportation-QOTP arbitrated quantum-signature construction by Xu et al. (Entropy 2026, 28(9), 1030; [DOI](https://doi.org/10.3390/e28091030)). It simulates the logical Alice → Bob → Trent → Bob flow, strengthened-QOTP protected teleportation metadata, and one swap-test shot for each of the `lambda` physical copy pairs at each verifier.

This is a separate research protocol module; the earlier `/api/protocol/run` endpoint remains the original simplified demonstration for backward compatibility. See [docs/phase-b-teleportation-qds.md](docs/phase-b-teleportation-qds.md) for the algorithm, resource accounting, API example, and assumptions.

**Security and deployment limits:** this simulator does not implement QKD, physical Bell-pair distribution, authenticated classical channels, or hardware noise. Seeded random keys model ideal fresh pre-shared keys. The paper's overall signature analysis assumes a trusted non-colluding Trent and authenticated classical channels; this code does not prove those assumptions or the formal security games. Do not describe the implementation as production cryptography or an unconditional-security proof.


## Phase C — QDS adversarial evaluation (Phase 17)

The new `POST /api/evaluation/qds-phase17` endpoint evaluates the Phase B teleportation-QOTP QDS model across honest runs, quantum-channel attacks, and classical control-plane attacks. It reports FRR, quantum-channel FAR, attack detection rates, and 95% Wilson intervals. Replay, impersonation, unauthorized-verification and transcript-tampering results are kept in a separate HMAC transcript-guard population and are never pooled with quantum-channel results.

Supported channel attacks: bit flip, phase flip, random Pauli, amplitude damping, intercept/resend, and random-state substitution. Each can be injected at Alice→Bob, Bob→Trent, or Trent→Bob. Supported control tests: replay, signer impersonation, unauthorized verifier, and transcript tampering.

See [docs/phase-c-qds-adversarial-evaluation.md](docs/phase-c-qds-adversarial-evaluation.md) for the threat model, formulas, endpoint schema, sample-size cap, and limitations. Wilson intervals describe experiment sampling uncertainty; they are not cryptographic security proofs. The HMAC control fixture assumes a pre-shared test key and is not production PKI or a deployed authentication service.


## Phase D — authenticated QDS transcripts and density-matrix channels

Phase D adds `POST /api/qds/run-authenticated`, which binds every metadata check emitted by the QDS execution to an ordered HMAC-SHA256 transcript and gates the final acceptance result on transcript verification. The optional `tamper_sequence` field supports a negative integrity test. The demo key is deterministically derived per run and the verifier is in-memory; this is not production PKI, QKD, or distributed replay protection.

The `POST /api/evaluation/qds-phase18-density` endpoint applies exact Kraus CPTP maps to single-qubit density matrices for bit flip, phase flip, depolarizing, amplitude damping, and phase damping at each of the three separately modelled teleportation boundaries. It reports fidelity, trace, purity, entropy and minimum eigenvalue. Channel populations are separate from transcript-control failures.

See [Phase D documentation](docs/phase-d-authenticated-qds-density-evaluation.md). The current model is logical single-qubit research simulation, not calibrated hardware noise or a formal security proof.


## Phase E — sequential multi-hop density channels and correlated probes

Phase E adds `POST /api/evaluation/qds-phase19-multihop`. Unlike Phase D's separate boundary placements, this evaluator composes exact single-qubit CPTP density-matrix channels sequentially across Alice→Bob, Bob→Trent and Trent→Bob. It reports fidelity, trace, purity, entropy and positivity diagnostics after each hop.

A separate two-signal population begins with a specific shared-ancilla CNOT probe, traces out the ancilla, then propagates the resulting two-qubit density matrix through all three channel boundaries. The correlated-probe population is not pooled with single-signal results.

The module also defines pluggable `KeyProvider` and `TranscriptAuthenticator` interfaces with a deterministic HMAC demo adapter for interface tests. This is not production key management, QKD, PKI or durable distributed replay protection.

See [Phase E documentation](docs/phase-e-multihop-correlated-qds.md). The model remains an ideal logical research experiment, not a full density-matrix implementation of every teleportation/QOTP protocol operation or a formal QDS security proof.
