# Phase 13 — Quantum Protocol Threshold Optimization

Phase 13 uses the end-to-end Phase 12 verifier to measure how the acceptance
threshold changes honest false rejection (FRR) and attack false acceptance (FAR).

## Method
- Sweep candidate thresholds in (0.5, 1].
- Reuse the same scenario matrix and random seeds at every threshold (common
  random numbers) for paired sensitivity comparisons.
- Aggregate multi-seed FAR/FRR with Wilson 95% confidence intervals.
- Report balanced error rate, Youden's J, seed-to-seed ranges and Pareto-optimal
  thresholds.
- Recommend a minimum-balanced-error operating point and, when feasible, the
  lowest-FAR threshold satisfying an FRR ceiling.

## API
`POST /api/evaluation/phase13`

Example body:
```json
{"thresholds":[0.65,0.7,0.8,0.9,0.95],"seeds":[101,102,103],"states":["Z+","X+","Y+"],"measurement_bases":["X","Y","Z"],"attacks":["bit_flip","intercept_resend","forgery"],"stages":["alice_to_bob","bob_to_trent","trent_to_bob"],"runs_per_scenario":3,"verification_repetitions":64,"maximum_false_rejection_rate":0.05}
```

## Report
`python -m qshield.phase13_report --output-dir ../phase13-report --seed 20261301`

CI uploads JSON, CSV and Markdown as `q-shield-phase13-threshold-optimization`.

## Caveats
Recommendations are operating points for the selected simulator and test
matrix, not universally optimal cryptographic thresholds. Equal weighting of
FAR and FRR is a modeling choice. Wilson intervals do not account for unknown
attacks or model misspecification.
