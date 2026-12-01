# Q-SHIELD

### Quantum Signature Security Analysis and Adversarial Testing Framework

Q-SHIELD is a software-based research prototype for exploring quantum-state verification, teleportation-based protocol components, and adversarial testing scenarios relevant to quantum digital-signature security.

It is designed as an interactive web application backed by a Python simulation engine. The current repository contains the backend quantum core, a Monte Carlo attack engine, FastAPI endpoints, automated tests, and a CI workflow. The React frontend and full arbitrated-signature workflow are later milestones.

> **Research prototype only.** Q-SHIELD is not a production cryptographic system, does not implement a physical quantum communication network, and does not establish unconditional security. Simulation results are not a formal security proof.

## Objectives

1. Build a transparent, testable quantum state-vector simulation core.
2. Model selected components of an arbitrated quantum-signature workflow.
3. Run controlled experiments for forgery, replay, impersonation, and channel disturbance.
4. Report detection statistics, false-positive rates, confidence intervals, and experiment parameters.
5. Provide a web interface for configuring and inspecting experiments.
6. Make assumptions, limitations, and reproducibility information explicit.

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite (planned) |
| Backend API | Python, FastAPI, Pydantic |
| Quantum simulation | NumPy state-vector simulator |
| Visualization | Plotly (planned) |
| Testing | pytest |
| CI | GitHub Actions |
| Initial storage | SQLite (planned) |

## Repository structure

```text
Q-SHIELD/
├── .github/
│   └── workflows/
│       └── backend-tests.yml
├── backend/
│   ├── qshield/
│   │   ├── __init__.py
│   │   ├── quantum_core.py
│   │   ├── attacks.py
│   │   └── main.py
│   ├── tests/
│   │   ├── test_quantum_core.py
│   │   ├── test_attacks.py
│   │   └── test_api.py
│   ├── requirements.txt
│   └── README.md
├── docs/
│   └── attack-models.md
├── .gitignore
└── README.md
```

## Current implementation

| Component | Status |
|---|---|
| Normalized single-qubit state representation | Implemented |
| Six Pauli eigenstates for test coverage | Implemented |
| Four Bell states and orthogonality checks | Implemented |
| Ideal single-qubit teleportation simulation | Implemented |
| Fidelity calculation | Implemented |
| Enhanced QOTP demonstration transform and inverse | Implemented |
| Ideal swap-test probability and false-accept bound | Implemented |
| Monte Carlo attack engine | Implemented |
| Bit-flip, phase-flip, depolarizing channel models | Implemented |
| Amplitude-damping model | Implemented |
| Intercept-and-resend and random-state forgery models | Implemented |
| Replay and impersonation guard demonstrations | Implemented |
| Conditional detection and false-positive metrics | Implemented |
| Wilson 95% confidence intervals | Implemented |
| FastAPI endpoints | Implemented |
| Backend test suite | Added; CI validation pending |
| React dashboard | Planned |
| Full Alice–Bob–Trent signature workflow | Planned |
| Formal security analysis | Planned |

The six Pauli eigenstates are a test-state library. Their inclusion does **not** mean an existing protocol's security proof automatically applies to all six states.

## Attack simulator

The initial simulator supports:

- **Bit flip:** Pauli X operation.
- **Phase flip:** Pauli Z operation.
- **Depolarizing:** random non-identity Pauli operation.
- **Amplitude damping:** sampled single-qubit Kraus outcome.
- **Intercept and resend:** measurement in a configurable X, Y, or Z basis followed by state preparation.
- **Forgery:** random pure-state substitution.
- **Replay:** abstract session-freshness guard.
- **Impersonation:** abstract signer-identity guard.

For state/channel attacks, verification samples repeated ideal swap-test outcomes against the known reference state:

`P(ancilla = 0) = (1 + F) / 2`

The verifier accepts when the fraction of equal outcomes reaches the configured threshold. The API reports detection rate conditional on attack-applied trials and false-positive rate on non-attacked trials separately, with Wilson 95% confidence intervals.

Replay and impersonation are currently abstract guard demonstrations. They do not implement a real nonce protocol, identity provider, or cryptographic authentication mechanism. Full details are in [docs/attack-models.md](docs/attack-models.md).

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Service health |
| GET | `/api/states` | Available test states |
| GET | `/api/attacks` | Available attack models |
| GET | `/api/bell-states` | Bell-state vectors |
| POST | `/api/teleport` | Run ideal teleportation |
| POST | `/api/attack` | Run adversarial experiment |
| POST | `/api/qotp/roundtrip` | Validate QOTP demonstration round trip |
| POST | `/api/security/false-accept-bound` | Calculate the model-specific bound |

## Run locally

Python 3.12 is recommended.

```bash
git clone https://github.com/Hari-maker-del/Q-SHIELD.git
cd Q-SHIELD/backend

python -m venv .venv

# Windows PowerShell
.venv\\Scripts\\Activate.ps1

# macOS / Linux
source .venv/bin/activate

python -m pip install -r requirements.txt
python -m uvicorn qshield.main:app --reload
```

Open the interactive API documentation at http://127.0.0.1:8000/docs.

Run tests from the `backend` directory:

```bash
python -m pytest -q
```

## Mathematical foundations

For normalized pure states `|ψ⟩` and `|φ⟩`, fidelity is:

`F(ψ,φ) = |⟨ψ|φ⟩|²`

For an ideal swap test:

`P(equal) = (1 + F) / 2`

Under the specific repeated-independent-test assumptions used by the reference model, a commonly used false-acceptance upper bound is:

`P(false accept) ≤ ((1 + F_max) / 2)^λ`

This is not a universal security guarantee. Its applicability depends on the protocol, threat model, state assumptions, and independence conditions.

## Research assumptions and limitations

- The first implementation is an idealized single-qubit simulator.
- It does not model a physical quantum channel or actual QKD.
- It does not provide hardware-backed randomness or secure key distribution.
- It does not establish security against all possible adversaries.
- Trusted-arbitrator, authenticated-channel, key freshness, and key-management assumptions must be explicit in each protocol experiment.
- State-vector simulation scales exponentially with qubit count.
- The current swap-test model samples ideal outcomes; it does not execute a multi-qubit swap-test circuit with device noise.
- Replay and impersonation checks are placeholders for future protocol integration.
- Formal security claims require separate rigorous proof and independent review.

## Roadmap

- [x] Phase 1 — Research baseline and protocol assumptions
- [x] Phase 2 — Initial quantum simulation core
- [x] Phase 3 — Initial adversarial attack engine and API
- [ ] Phase 4 — React web application and experiment visualization
- [ ] Phase 5 — End-to-end arbitrated signature workflow
- [ ] Phase 6 — Validation, reproducibility, documentation, and demonstration

## Contributing

Contributions should include a clear experiment description, explicit assumptions and threat-model scope, tests for mathematical behavior and edge cases, and reproducible seeds and parameters where applicable. Avoid unsupported claims of cryptographic security.

## License

A license has not yet been selected. Until a license is added, all rights are reserved by the repository owner. Please do not assume the code is available for reuse under an open-source license.

## Research references

The project is informed by published work on arbitrated quantum signatures, quantum teleportation, quantum-state comparison, and quantum cryptographic protocol analysis. Exact protocol attributions and papers should be recorded in `docs/references.md` as the protocol implementation progresses.
