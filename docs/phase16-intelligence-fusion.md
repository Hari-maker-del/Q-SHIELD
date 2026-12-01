# Phase 16 — Threat Intelligence Fusion & Confidence-Aware Defense

Phase 16 connects the Phase 15 behavioral classifier to Phase 14's threshold-selection policies. It compares a single global threshold, known-family adaptive thresholds, and a confidence-gated intelligence-guided policy on a common held-out policy seed set.

## Fusion logic

1. Phase 15 trains nearest-centroid signatures on known attack families and withholds one selected family from training and novelty calibration.
2. Phase 15 per-family held-out precision is used as a **class-level reliability proxy**.
3. Phase 14 learns one global threshold and one threshold per known family using separate policy-training seeds.
4. For each family, the intelligence-guided policy selects its adaptive threshold only when the precision proxy meets `confidence_floor`; otherwise it falls back to the global threshold.
5. All three policies are measured on the same policy holdout seeds and scenario matrix.

The withheld family is reported as novel and is not assigned a family-specific threshold.

## API

`POST /api/evaluation/phase16`

Example body:

```json
{
  "attack_families": ["bit_flip", "phase_flip", "depolarizing", "amplitude_damping"],
  "unknown_attack": "amplitude_damping",
  "confidence_floor": 0.6,
  "thresholds": [0.7, 0.8, 0.9, 0.95],
  "runs_per_scenario": 1,
  "verification_repetitions": 24
}
```

## Report

Run from `backend`:

```bash
python -m qshield.phase16_report --output-dir ../phase16-report --seed 20261601
```

CI artifact: `q-shield-phase16-intelligence-fusion`.

## Interpretation and limitations

Utility is `3 × FAR + FRR` by default; this cost ratio is a modeling choice. Per-family precision is not calibrated per-event confidence. The result is a controlled simulator experiment, not autonomous production defense, arbitrary zero-day detection, or a cryptographic guarantee. The underlying protocol is idealized and replay/impersonation remain abstract guard scenarios. No physical quantum channel, QKD, secure key provisioning, formal proof, or hardware calibration is included.
