# Phase 15 — Behavioral Quantum Threat Intelligence

## Objective

Classify known attack families from observable protocol behavior and detect one attack family deliberately withheld from model training. The detector is a transparent nearest-centroid baseline with a novelty-rejection threshold.

## Features

The model uses aggregate verifier acceptance and rejection rates plus state, measurement-basis, and protocol-stage context. Attack labels are used only as training targets; they are not input features. It does not inspect or classify raw quantum states.

## Method

1. Run Phase 12 protocol evaluations separately for each attack family and training seed.
2. Convert each scenario result into a fixed behavioral feature vector.
3. Fit one Euclidean centroid per known attack family.
4. Calibrate a novelty threshold from the 95th percentile of leave-one-out within-class distances.
5. Evaluate known families and one withheld family on disjoint holdout seeds.
6. Report known-family accuracy, per-class precision/recall/F1, unknown-family detection recall, and known false-novelty rate.

## API

`POST /api/evaluation/phase15`

The request accepts `attack_families`, `unknown_attack`, `training_seeds`, `holdout_seeds`, `states`, `measurement_bases`, `stages`, `runs_per_scenario`, and `verification_repetitions`.

## Reproducible report

From `backend/`:

```bash
python -m qshield.phase15_report --output-dir ../phase15-report --seed 20261501
```

Outputs:
- `phase15-threat-intelligence.json`
- `phase15-detection-metrics.csv`
- `phase15-threat-intelligence.md`

CI uploads these as `q-shield-phase15-threat-intelligence`.

## Interpretation and limitations

The withheld family is excluded from centroid fitting and novelty-threshold calibration. However, this is a controlled simulator novelty test, not evidence of general zero-day detection. The model is a simple Euclidean nearest-centroid baseline, not a deep-learning or production IDS. Features are aggregate protocol outcomes and known context, not raw channel telemetry. The novelty threshold depends on the training scenario distribution. Replay and impersonation remain abstract guard scenarios. No formal cryptographic proof, physical quantum network, QKD, or production deployment is represented.
