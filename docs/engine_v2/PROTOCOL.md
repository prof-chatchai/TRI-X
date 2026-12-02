# TRI-X engine v2: evaluation protocol (written before the evaluation was run)

## Question
Does the router assign a guideline-concordant time-to-care tier to complete and incomplete
presentations, and which errors does it make at each tier?

## Separation
`src/trix/engine` sees findings only. `src/trix/evaluation/reference.py` assigns the
reference tier from the latent condition only. A test checks that neither imports the other.
Both were encoded by the same authors from overlapping guidelines, so results measure
guideline concordance on synthetic cases. They are not clinical accuracy and not agreement
with independent clinicians.

## Primary outcomes (evaluation seeds 20261201-20261220, n = 5000 each, 15% MCAR)
1. T1 cases to G1, to G2, to G3 or lower, reported separately.
2. Under- and over-triage per reference tier, against the acceptable tier set.
3. Share acceptable, over all cases and over conditions whose reference is not grade A.

## Comparators
no-u (max_steps 0), strict (worst case), HINTS-ungated, ESI-only (R01-R04, otherwise G3),
legacy-style linear score (v1 weights and cut-offs, unobserved signs set to 1), constant G3.

## Secondary
- Missingness: MCAR, MAR, MNAR at 0, 10, 20, 30, 45, 60%, engine / no-u / strict / legacy.
- Policy grid: theta scale, max_steps, vasc_cut, vitals_tier, hearing_tier.
- 300 Latin-hypercube draws over every PARAMS range.
- Over-triage of T3-T5 cases split by whether the presentation itself shows a central HINTS
  result or an untrained examiner in AVS with nystagmus (guideline-directed escalation).

## Rules of conduct
No rule, threshold, reference or parameter is changed after the first evaluation run without
an entry in this file. Hashes are in `FREEZE.json`; `evaluate_v2.py` stops on a mismatch.
Policy thresholds and grade A values were set by judgement, not by tuning on these seeds.

## Amendments
None.
