# TRI-X engine v2, round 2 protocol (written before the round 2 run)

Round 1 stays reported (`RESULTS_20261201.md`, `round1_frozen.zip`). Round 2 was designed after
seeing round 1 results on the same generator, so any gain from the rule amendments is expected
by design and is not independent evidence. The reference table is unchanged.

## Amendments
- A1 R17 (G5 when symptoms resolved) no longer fires when a TIA cannot be excluded at
  vascular-risk cut 1 (`r17_guard`).
- A2 New finding `transient_neuro`; R09/R10 accept it as TIA concern (`use_transient`). The
  generator gains this finding (TIA 0.5, migraine 0.15, other 0.02; grade A). This adds
  information as well as a rule, so A1 and A2 are also run separately.
- A3 u no longer shifts the tier. It requests missing findings (`ask.py`): at most 3 sequential
  requests per case, trigger u_info > 0 or u_diag > 0. Requests succeed with probability
  0.70 (exam), 0.80 (history), 0.95 (vitals), all grade A.
- Not changed: sudden hearing loss / untrained-examiner conflict (R08 vs R11).

## Strategies (seeds 20261221-20261240, n = 5000, 15% MCAR, paired)
r1_engine, rules_only (new rules, no u), escalate (new rules, round 1 use of u), **ask_only
(primary)**, ask_then_escalate, random_ask (same number of requests per case, random missing
field, same success draws), ask_all (every missing field requested), complete, strict;
ablations guard_only and transient_only (no u).

## Primary contrasts (paired by seed)
ask_only minus rules_only, ask_only minus random_ask, ask_only minus escalate, for: T1 to G1,
T1 to G3 or lower, T4-T5 to G1/G2, acceptable share, weighted kappa, requests per case.
A benefit specific to u requires ask_only to beat random_ask. Benefit over rules_only alone
only shows that more findings help.

## Secondary
Missingness mechanism and rate; budget 0-8; trigger theta 0, 0.1, 1/3; 200 Latin-hypercube
draws over all PARAMS (including success probabilities) for the paired contrasts; condition
table for ask_only.

No change after the run without a new round. Hashes: `FREEZE_R2.json`.
