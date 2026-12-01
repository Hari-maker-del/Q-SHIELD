# Phase 11 — Advanced adversarial circuit experiments

## Purpose

Phase 11 compares an ideal signal circuit with a second execution in which an explicit adversarial operation is inserted at a selected circuit boundary. The attacked execution includes one probe ancilla. The ancilla is traced out before signal-state comparison.

## API

`POST /api/advanced/circuit-experiment`

Example request:

```json
{
  "signal_qubits": 2,
  "initial_labels": ["X+", "Z+"],
  "operations": [
    {"type": "gate", "name": "h", "targets": [0]},
    {"type": "gate", "name": "cnot", "targets": [0, 1]}
  ],
  "attack_type": "entangling_probe",
  "attack_position": 1,
  "attack_target": 0,
  "attack_strength": 0.2,
  "repetitions": 20,
  "detection_threshold": 0.95,
  "seed": 2026
}
```

Supported attack types:
- `entangling_probe`: RY probe preparation with angle π × attack_strength, followed by CNOT from the selected signal qubit to the probe.
- `bit_flip`, `phase_flip`, `depolarizing`, `amplitude_damping`, `phase_damping`: Kraus channel injected on the selected signal qubit.
- `coherent_rotation`: RZ rotation injected on the selected signal qubit.

`attack_position` is the number of user circuit operations executed before the attack is inserted (0 means before the first operation; the operation count means after the final operation). User circuit operations may target signal qubits only; the probe is reserved for the experiment engine.

## Reported measurements

- Uhlmann fidelity between ideal and attacked reduced signal density matrices.
- Trace distance between those reduced states.
- Reduced signal purity and von Neumann entropy.
- Probe entropy and signal–probe mutual information.
- Per-run results and a Wilson score interval for the fraction below the selected fidelity threshold.
- Ideal signal, attacked signal, and attacked joint density matrices.

## Interpretation

The threshold flag is a state-distinguishability proxy. It is **not** a measured detection rate of the arbitrated signature protocol, an optimal quantum measurement, or a cryptographic security guarantee. A high mutual information can indicate signal–probe correlations, but is not alone proof of information leakage in a specific protocol. The probe circuit is one bounded example, not a general coherent/collective attack optimizer.

The simulator uses ideal unitary gates and ideal mathematical Kraus channels. It does not include calibrated hardware noise, pulse errors, leakage, crosstalk, finite sampling of channels, or physical quantum communication. Dense density matrices scale as O(4^n); Phase 11 uses at most six signal qubits plus one probe, within the eight-qubit engine limit.

## Reproducible benchmark

Run from `backend/`:

```bash
python -m qshield.phase11_report --output-dir ../phase11-report --seed 20261211
```

The script generates:
- `phase11-adversarial-circuit-report.json`
- `phase11-scenario-metrics.csv`
- `phase11-adversarial-circuit-report.md`
