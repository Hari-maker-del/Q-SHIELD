# Phase A — SIH26141 QDS scientific foundation

**Status:** Research specification and implementation gate  
**Repository:** Q-SHIELD  
**Problem statement:** SIH26141 — Quantum-Inspired Cyber Threat Detection for Digital Signature Security

## 1. Problem-statement requirements

The SIH26141 brief calls for a software framework tailored to teleportation-based Quantum Digital Signature (QDS) systems. It specifically names:

- Bell-state entanglement and quantum teleportation for quantum public-key distribution simulation.
- Pauli correction operations and projective measurements for signature verification.
- Detection of forgery, impersonation, replay and unauthorized verification.
- Statistical measurement analysis and threshold-based decisions, without AI or machine learning.
- Mathematical modelling, attack simulations, security analysis and performance evaluation.
- Deterministic acceptance of legitimate signatures, low verification complexity and strong security guarantees as goals to evaluate.

Source record: [SIH26141 problem statement](https://sih2026.vuce.in/ps/SIH26141).

## 2. Current implementation assessment

The repository already contains useful primitives: six Pauli eigenstates, Bell states, an ideal three-qubit teleportation simulator, Pauli corrections, pure-state fidelity, a swap-test probability model, channel attack simulations, and statistical reporting.

These are reusable research components, but the current `run_protocol` is explicitly an idealized demonstration. It prepares independent copies from a known classical state description; it locally generates a QOTP demonstration key; and it does not implement a complete QDS signing/public-key distribution/authentication lifecycle. The replay and impersonation cases in the protocol and attack engines are abstract guards, not measured cryptographic attacks.

Phases 15–16 use nearest-centroid classification and classifier-derived class precision. They must not be described as the SIH core detector because the brief explicitly excludes AI/ML.

**No current result should be described as an information-theoretic security proof.** A simulator can test a model and estimate finite-sample error rates; it cannot, by itself, prove unforgeability, non-repudiation or unconditional security.

## 3. Security goals and trust boundaries

The design must state the following goals separately:

1. **Correctness / completeness:** an honestly generated, correctly transmitted signature is accepted under the protocol's stated ideal assumptions.
2. **Unforgeability:** an adversary without the signing capability should not be able to produce an accepted signature for a new message.
3. **Non-repudiation:** Alice should not be able to plausibly deny a signature she generated, under the protocol's identity and evidence assumptions.
4. **Transferability:** Bob's acceptance evidence should support later verification by the designated recipient / arbitrator, if required by the selected QDS construction.
5. **Freshness:** a previously accepted transcript must not be accepted as a new signing session.
6. **Authorization:** only principals authorized by the protocol may request or perform verification.
7. **Channel integrity:** modifications, substitutions, interception/resend and loss/noise must be represented as explicit channel events.

These are protocol properties, not labels that can be assigned merely because an API returns `REJECTED`.

### Trust boundaries to model

- Alice: signer and source of the signed message.
- Bob: recipient / verifier.
- Trent: arbitrator, only if required by the selected published protocol.
- Quantum channel: carries qubits / entangled systems and is subject to the declared channel model.
- Classical channel: carries Bell-measurement outcomes, identifiers and protocol messages. Its authentication assumptions must be explicit.
- Key provisioning: must be specified; a random key generated inside one simulation call is not a key-distribution protocol.
- Session state: nonce, session identifier, transcript binding, expiry and replay state.

## 4. Protocol-selection gate — do not invent a security proof

The phrase “teleportation-based QDS” describes a family of protocol constructions, not a complete set of signing and verification equations. Before implementing a new protocol, select and document one published discrete-variable protocol whose steps and security assumptions can be inspected.

Candidate research starting points:

- [On a Grover-Based Quantum Signature Scheme and a Teleportation-Based Design](https://pmc.ncbi.nlm.nih.gov/articles/PMC13605562/) — a recent teleportation-based design to review for its initialization, signing, verification, resource requirements and proof assumptions.
- [Teleportation-based continuous-variable quantum digital signature](https://doi.org/10.1016/j.rinp.2023.107018) — relevant background, but it is a continuous-variable scheme and must not be silently treated as the discrete single-qubit Pauli-eigenstate protocol required by the current simulator.

**Decision rule:** Q-SHIELD will not claim to reproduce either paper until the selected paper's protocol steps, notation, resource assumptions and security proof have been checked against the implementation. If the selected construction requires primitives outside the current simulator, the gap must be explicit.

## 5. Proposed simulator contract

Once a published construction is selected, implement it as explicit, testable stages rather than one opaque `run_protocol` function:

1. **Initialize:** create protocol parameters, parties, session identifier, key material and entanglement resources according to the selected construction.
2. **Prepare:** prepare the message and the protocol-defined quantum public-key / signature states. Record which states are known classical preparations and which are treated as unknown inputs.
3. **Distribute:** create Bell pairs and perform teleportation. Record Bell measurement outcomes and apply the exact Pauli correction table.
4. **Sign:** execute the selected scheme's signing operation and bind the signature to the message digest, signer and session.
5. **Verify:** perform the scheme-defined projective measurements in the selected Pauli bases; retain raw counts and expected distributions.
6. **Decide:** apply a documented statistical acceptance rule, including threshold, sample count and false-accept / false-reject estimates.
7. **Audit:** produce a verifiable transcript with protocol version, session, message digest, measurement settings, outcomes and decision evidence. Never log secret key material.

Every stage must have typed inputs/outputs, deterministic seed support for simulation, validation and isolated tests.

## 6. Measurement and statistical decision model

For a Pauli observable (P \in \{X,Y,Z\}), its projectors are:

\[
\Pi_{P,+}=\frac{I+P}{2}, \qquad
\Pi_{P,-}=\frac{I-P}{2}.
\]

For a qubit density operator \(\rho\), the outcome probabilities are:

\[
p_{P,\pm}=\operatorname{Tr}(\Pi_{P,\pm}\rho).
\]

For \(N\) independent measurements in one declared basis, record the counts \(n_+\) and \(n_-\), with \(n_++n_-=N\). A decision rule must be derived from the selected protocol's expected distribution and security assumptions; it must not simply treat a high fidelity or a single matching outcome as proof of authenticity.

For an ideal Pauli eigenstate, measurement in its matching basis is deterministic. Under a declared noise model, the expected error probability is non-zero and must be estimated or derived. The verifier should calculate the relevant binomial tail probability for the observed count and compare it with a protocol-defined significance / acceptance threshold.

For a simple one-sided test with expected error probability \(q\), an observed error count \(k\) has tail probability:

\[
\Pr[K\geq k]=\sum_{j=k}^{N}\binom Nj q^j(1-q)^{N-j}.
\]

This is a statistical test under the assumed model, not a universal quantum-forgery bound. A security bound against an adversary requires a separate analysis of what information the adversary can obtain and the exact protocol.

### Required reporting

- Honest acceptance rate and false-rejection rate (FRR).
- Attack acceptance rate and false-acceptance rate (FAR), by attack family and stage.
- Forgery success probability under explicitly stated adversary knowledge.
- Confidence intervals and sample counts.
- Measurement count / communication cost / runtime.
- Noise parameters, basis distribution, seed and threshold.
- Theoretical bound (only where derived for the selected protocol) alongside empirical estimate.

## 7. Threat model and attack coverage

| Threat | Required simulation | What must be tested |
|---|---|---|
| Forgery | Attacker constructs a candidate signature without Alice's signing capability | Acceptance probability under stated knowledge and query access |
| Impersonation | Attacker claims Alice's identity or submits under another principal | Identity binding and authenticated classical-channel checks |
| Replay | Re-submit an old valid transcript | Fresh nonce/session binding, sequence, expiry and duplicate rejection |
| Unauthorized verification | Caller without verifier role attempts verification or reads protected evidence | Authorization decision and audit event |
| Intercept/resend | Measure in a declared basis and prepare a replacement state | Measurement disturbance and detection probability |
| Pauli manipulation | Apply X, Y or Z error operations | Basis-dependent outcome changes |
| Depolarizing noise | Apply a declared depolarizing channel | FAR/FRR under controlled channel noise |
| Amplitude damping | Apply a declared amplitude-damping channel | FAR/FRR and state-dependent effects |
| Entanglement / teleportation interference | Tamper with Bell resources or teleportation outcomes | Correction mismatch, fidelity and protocol rejection |

**Important separations:**

- Replay prevention is primarily a freshness / authenticated-session property. The quantum measurement model alone does not make an old classical transcript fresh.
- Impersonation prevention requires identity binding and authenticated classical communication. A hard-coded guard is not an identity system.
- Authorization is an application access-control property and must be tested separately from quantum-state verification.
- Intercept/resend and channel manipulation are physical / quantum-channel experiments and should not be conflated with protocol-level authentication failures.

## 8. No-ML core detector

The SIH core path will use deterministic rules and statistical calculations only:

- Pauli-basis projective measurement probabilities.
- Count-based hypothesis tests and binomial tail probabilities.
- Protocol-defined threshold checks.
- Nonce, session, transcript and signer binding checks.
- Explicit channel-noise models.
- Reproducible attack simulations and transparent rule outcomes.

Nearest-centroid classification and any other learned classifier must be excluded from the core detector and from headline SIH results. Existing Phases 15–16 may remain as separately labelled optional research experiments, but they must not feed the core acceptance decision or the SIH headline metrics.

## 9. Evaluation matrix

The acceptance test suite must include:

1. All six Pauli eigenstates, measured in X, Y and Z bases.
2. All four Bell states and Bell-basis measurement outcomes.
3. All four teleportation correction outcomes, including state recovery up to global phase.
4. Honest end-to-end signing and verification.
5. Message alteration after signing.
6. Signature substitution / random forgery attempts.
7. Impersonation with mismatched signer identity.
8. Replay of an already accepted transcript in the same session and in a new session.
9. Unauthorized verification requests.
10. Each declared channel attack at each supported protocol boundary.
11. Honest operation under each declared noise level.
12. Boundary tests around the statistical acceptance threshold.

For each scenario, run fixed-seed regression tests and multi-seed experiments. Do not mix protocol guard outcomes with measured quantum-channel attack statistics in one aggregate.

## 10. Implementation decisions and gates

| Decision | Phase A position |
|---|---|
| Protocol family | Select one published discrete-variable teleportation-based QDS construction after reviewing its full steps and proof |
| State alphabet | Reuse X/Y/Z Pauli eigenstates where consistent with the selected construction |
| Teleportation | Reuse Bell-pair simulator, but expose Bell measurement and correction as protocol events |
| Verification | Projective measurements and count-based statistical test derived from the selected construction |
| Replay | Fresh session nonce and transcript binding; durable atomic storage required for multi-worker production |
| Identity | Explicit signer identity binding and authenticated classical-channel assumption |
| Core detector | Deterministic, non-ML |
| Security claims | Empirical simulation results only until a formal proof is mapped to the implementation |
| Existing Phases 15–16 | Optional research modules, excluded from SIH core metrics |

### Exit criteria for Phase A

- One selected reference protocol and a reviewed step-by-step protocol table.
- Explicit definitions of signer, recipient, arbitrator, public key, secret key, signature and verification evidence.
- A threat model with attacker capabilities and channel assumptions.
- Mathematical acceptance / rejection rules and stated error bounds.
- A resource and complexity model.
- A traceability matrix mapping every SIH objective to a module and a test.

**No protocol code is changed in Phase A.** The next implementation phase begins only after these decisions are checked, so that Q-SHIELD does not accidentally turn an educational teleportation demo into an unsupported claim of quantum-signature security.
