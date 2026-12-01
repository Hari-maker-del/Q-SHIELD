# Q-SHIELD

### Quantum Signature Security Analysis and Adversarial Testing Framework

Q-SHIELD is a software-based research prototype for exploring quantum-state verification, teleportation-based protocol components, and adversarial testing scenarios relevant to quantum digital-signature security.

It is planned as an interactive web application backed by a Python simulation engine. The goal is to help students and researchers run repeatable experiments, inspect quantum-state behavior, and evaluate simplified attack models under clearly stated assumptions.

> **Research prototype only.** Q-SHIELD is not a production cryptographic system, does not implement a physical quantum communication network, and does not establish unconditional security. Simulation results are not a formal security proof.

## Problem statement

Quantum digital-signature systems raise protocol and channel-security questions that are difficult to explore using conventional software-security testing alone. Q-SHIELD aims to provide a reproducible environment to:

- Model selected single-qubit states and quantum operations.
- Experiment with Bell states and idealized quantum teleportation.
- Validate encryption/decryption transformations used in the prototype.
- Inject simplified adversarial and noisy-channel behaviors.
- Measure state fidelity and empirical detection rates.
- Compare experimental outcomes with mathematical expectations.

## Objectives

1. Build a transparent, testable quantum state-vector simulation core.
2. Model selected components of an arbitrated quantum-signature workflow.
3. Implement controlled experiments for forgery, replay, impersonation, and channel disturbance.
4. Report detection statistics, false-acceptance estimates, and experiment parameters.
5. Provide a web interface for configuring and inspecting experiments.
6. Make assumptions, limitations, and reproducibility information explicit.

## Planned technology stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend API | Python, FastAPI, Pydantic |
| Quantum simulation | NumPy state-vector simulator |
| Visualization | Plotly (planned) |
| Testing | pytest, frontend tests (planned) |
| Initial storage | SQLite (planned) |

The initial simulator uses NumPy to keep the core transparent and easy to inspect. A quantum SDK or hardware backend may be evaluated later, but is not required for the software-only prototype.

## Current implementation status

| Component | Status |
|---|---|
| Normalized single-qubit state representation | Implemented |
| Six Pauli eigenstates for test coverage | Implemented |
| Bell-state definitions and orthogonality tests | Implemented |
| Ideal single-qubit teleportation simulation | Implemented |
| Fidelity calculation | Implemented |
| Enhanced QOTP demonstration transform and inverse | Implemented |
| Ideal swap-test probability formula | Implemented |
| Core unit tests | 17 passed in the Phase 2 test run |
| FastAPI integration | In progress |
| Attack simulation engine | In progress |
| React dashboard | In progress |
| Full Alice–Bob–Trent protocol | Planned |
| Formal security analysis | Planned |

The six Pauli eigenstates are a test-state library. Their inclusion does **not** mean an existing protocol's security proof automatically applies to all six states.

## Architecture

```text
React + TypeScript Web Client
            |
            v
       FastAPI Layer
            |
            v
   Q-SHIELD Protocol Layer
            |
     +------+------+
     |             |
     v             v
Quantum State   Adversarial
Simulation      Test Engine
     |             |
     +------+------+
            |
            v
   Statistical Analysis
            |
            v
 Experiment Results / Reports
```

## Planned experiment categories

- **State and teleportation:** Bell-pair preparation, Bell-basis measurement, Pauli correction, and fidelity checks.
- **Forgery:** simplified state-substitution and unauthorized-message scenarios.
- **Replay:** stale-transcript and session-binding checks.
- **Impersonation:** signer identity and authentication failure scenarios.
- **Channel disturbance:** bit-flip, phase-flip, depolarizing, and intercept-and-resend models.
- **Statistical analysis:** empirical detection rates, confidence intervals, and false-acceptance estimates.

Attack models are simplified and must be labelled as such. For example, replay rejection in a prototype session check is not equivalent to a complete cryptographic replay-resistance proof.

## Mathematical foundations

For normalized pure states `|ψ⟩` and `|φ⟩`, state fidelity is:

`F(ψ,φ) = |⟨ψ|φ⟩|²`

For an ideal swap test:

`P(equal) = (1 + F) / 2`

Under the specific repeated-independent-test assumptions used by the reference model, a commonly used false-acceptance upper bound is:

`P(false accept) ≤ ((1 + F_max) / 2)^λ`

This is not a universal security guarantee. Its applicability depends on the protocol, threat model, state assumptions, and independence conditions.

## Repository structure

```text
q-shield/
├── README.md
├── backend/
│   ├── qshield/
│   │   ├── quantum_core.py
│   │   ├── attacks.py
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
└── frontend/
    ├── src/
    ├── package.json
    └── vite.config.ts
```

The structure will evolve as modules are integrated and tested.

## Local development

Python 3.12 is recommended.

### Backend

```bash
cd backend
python -m venv .venv

# Windows PowerShell
.venv\\Scripts\\Activate.ps1

# macOS / Linux
source .venv/bin/activate

python -m pip install -r requirements.txt
python -m uvicorn qshield.main:app --reload
```

When running, open:

- API: http://127.0.0.1:8000
- Interactive API documentation: http://127.0.0.1:8000/docs

Run tests:

```bash
python -m pytest -q
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend expects the API at `http://127.0.0.1:8000` by default. Configure `VITE_API_URL` if the backend is hosted elsewhere.

## Research assumptions and limitations

- The first implementation is an idealized state-vector simulator.
- It does not model a physical quantum channel or actual QKD.
- It does not provide hardware-backed randomness or secure key distribution.
- It does not establish security against all possible adversaries.
- Trusted-arbitrator, authenticated-channel, key freshness, and key-management assumptions must be explicit in each protocol experiment.
- Simulation scale is limited by the exponential memory cost of state-vector representations.
- Formal security claims require separate rigorous proof and independent review.

## Development roadmap

- [x] Phase 1 — Research baseline and protocol assumptions
- [x] Phase 2 — Initial quantum simulation core and unit tests
- [ ] Phase 3 — Adversarial attack engine and statistical evaluation
- [ ] Phase 4 — Web application integration
- [ ] Phase 5 — End-to-end arbitrated signature workflow
- [ ] Phase 6 — Validation, reproducibility, documentation, and demonstration

## Contributing

Contributions should include a clear experiment description, explicit assumptions and threat-model scope, tests for mathematical behavior and edge cases, and reproducible seeds and parameters where applicable. Avoid unsupported claims of cryptographic security.

## License

A license has not yet been selected. Until a license is added, all rights are reserved by the repository owner. Please do not assume the code is available for reuse under an open-source license.

## Research references

This project is informed by published work on arbitrated quantum signatures, quantum teleportation, quantum-state comparison, and quantum cryptographic protocol analysis. Exact protocol attributions and papers should be recorded in `docs/references.md` as implementation progresses.
