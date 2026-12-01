# Phase 9 — Multi-qubit density-matrix simulator

## What changed

Phase 9 adds a NumPy-only, bounded density-matrix engine. Unlike a pure state-vector model, it represents mixed states and exact ensemble evolution under ideal Kraus channels.

The core channel rule is:

```
E(rho) = sum_k K_k rho K_k†
sum_k K_k† K_k = I
```

A trace-preserving channel is accepted only when its Kraus operators satisfy the completeness relation. Density matrices are checked for finite entries, Hermiticity, unit trace and positive semidefiniteness.

## Supported capabilities

- Density-matrix preparation for computational basis states and products of the six Pauli eigenstates.
- Arbitrary one- and two-qubit unitary matrices on selected targets, including non-adjacent targets and explicit target ordering.
- Built-in I, X, Y, Z, H, RX, RY, RZ, CNOT, CZ and SWAP gates.
- Kraus channels: bit flip, phase flip, depolarizing, amplitude damping and phase damping.
- Sampled single-qubit computational-basis measurement with post-measurement collapse.
- Partial trace, purity, von Neumann entropy and computational-basis measurement probabilities.
- Reproducible circuit execution and REST API.

## Resource limit

Dense density matrices contain 4^n complex entries. Q-SHIELD caps the simulator at eight qubits to avoid unbounded memory consumption. This cap is a deliberate safety limit, not a claim that dense simulation is efficient at eight qubits on every device.

## API

`POST /api/simulator/density/run`

Example request:

```json
{
  "n_qubits": 2,
  "initial_bits": [0, 0],
  "operations": [
    {"type": "gate", "name": "h", "targets": [0]},
    {"type": "gate", "name": "cnot", "targets": [0, 1]}
  ],
  "seed": 42
}
```

Operations use:
- Gate: `{"type":"gate","name":"cnot","targets":[0,1]}`
- Channel: `{"type":"channel","name":"amplitude_damping","targets":[1],"probability":0.2}`
- Measurement: `{"type":"measure","targets":[0]}`

Set either `initial_bits` or `initial_labels`, not both. Initial labels are one-qubit labels such as `X+`, `Y-`, `Z+`.

## Validation

The Phase 9 benchmark:
1. Creates a Bell pair and checks that the joint state is pure while either reduced qubit is maximally mixed.
2. Sweeps amplitude damping and checks excited-state population against 1-p.
3. Sweeps depolarizing noise and checks ground-state population against 1-2p/3.
4. Sweeps phase damping and checks off-diagonal coherence against (1-p)/2.

Reports:
- `phase9-density-simulator.json`
- `phase9-noise-sweeps.csv`
- `phase9-simulator-validation.md`

## Limitations

- Exact ensemble propagation is limited to small dense registers; no sparse, tensor-network or stabilizer backend.
- No pulse-level simulation, leakage, crosstalk or hardware calibration.
- Channels are ideal CPTP maps; no time-dependent drift model.
- Measurement samples one outcome and collapses the register; no general mid-circuit classical feed-forward language yet.
- No quantum hardware, QKD or formal cryptographic proof.
- This is a general quantum simulation foundation for future experiments, not proof of Q-SHIELD protocol security.

## Research references

- IBM Quantum documentation, Kraus representation: https://quantum.cloud.ibm.com/docs/en/api/qiskit/2.2/qiskit.quantum_info.Kraus
- Google Cirq, noisy simulation and Kraus channels: https://quantumai.google/cirq/simulate/noisy_simulation
- Density-matrix simulation and memory scaling: https://github.com/microsoft/qdk/wiki/QDK-Python-Simulators
