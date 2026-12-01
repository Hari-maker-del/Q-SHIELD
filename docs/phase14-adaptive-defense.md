# Phase 14 — Red-Team vs Blue-Team Adaptive Defense

## Objective

Compare a static verification threshold with a bounded attack-specific policy. The red team chooses from the supported Phase 12 attack catalogue. The blue team learns a global threshold and one threshold per known attack family.

## Method

1. Evaluate each candidate threshold on the same training seed set and scenario matrix.
2. Select a static threshold by pooled empirical cost.
3. Select an adaptive threshold per attack family by empirical cost.
4. Evaluate both policies on the same, disjoint held-out seed set.
5. Report false-acceptance rate (FAR), false-rejection rate (FRR), and utility cost.

The default cost is 3 × FAR + FRR. It deliberately gives false acceptance greater weight, but this is a modeling choice, not a universal security objective. A positive held-out utility improvement favors the adaptive policy.

## API

POST /api/evaluation/phase14

Optional request fields: thresholds, training_seeds, holdout_seeds, attacks, states, measurement_bases, stages, runs_per_scenario, verification_repetitions, and false_accept_cost.

## Reproducible report

From backend/:

    python -m qshield.phase14_report --output-dir ../phase14-report --seed 20261401

Outputs: phase14-adaptive-defense.json, phase14-policy-comparison.csv, phase14-adaptive-defense.md. CI uploads these as q-shield-phase14-adaptive-defense.

## Interpretation and limitations

The attack label is assumed to be known by the policy selector. Phase 14 does not train or validate an attack classifier, discover unknown attacks, or perform online learning. It compares a small set of threshold policies on an idealized Phase 12 simulator. Disjoint seeds reduce seed overfitting but do not establish generalization to unseen adversaries or real-world attack prevalence. Replay and impersonation remain abstract guard scenarios. The cost ratio is configurable and should be selected from an explicit threat model. This experiment is not a formal cryptographic proof or production defense.