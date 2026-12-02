# TRI-X engine v2, round 3 protocol (written before the round 3 run)

Rounds 1-2 stay reported and archived (`round1_frozen.zip`, `round2_frozen.zip`). Round 3 rules,
reference and generator were revised after reading primary texts and after seeing round 2
results on the same generator family. Gains over round 2 are therefore expected by design and
are not independent evidence. Source notes: `GUIDELINE_VERIFICATION_20261202.md`.

## Amendments (each can be switched off for ablation)
- B1 R17 guard (`r17_mode`): G5 for a resolved episode requires transient focal symptoms to be
  excluded (round 2 used vascular risk >= 1, which cost T5 specificity).
- B2 Suspected TIA (`tia_def`): transient focal symptoms outside AVS, no vascular-risk score
  (NG128 1.1.5-1.1.6). R10 tier 2 instead of 3 (`tia_late_tier`; NG128 has no time limit).
- B3 NG127 / NG98 text (`nice_strict`): R08 no longer needs nystagmus (1.2.4); new R18 new
  deafness in AVS -> G1, R19 vertical/direction-changing nystagmus outside AVS -> G1, R20 severe
  unsteadiness outside AVS -> G1 (1.2.1); R11 limited to onset <= 30 days, R21 > 30 days -> G3 (NG98 1.1.2).
- B4 Policy family: vitals tier 1/2, TIA definition, late-TIA tier 2/3 (hearing tier dropped,
  now fixed by NG98).
- B5 Generator: exam findings from the GRACE-3 meta-analysis abstract (PMID 36453134) with
  95% CIs as ranges; general neurologic exam abnormal in 7.2% of peripheral AVS.
- B6 Reference: stroke, haemorrhage, tia_recent, bppv, benign now grade P; ssnhl target G1
  (acceptable G1-G2) per NG127 1.2.1; tia_late target G2 (acceptable G2-G3). Round 2 table kept
  and reported as secondary.

## Strategies (seeds 20261241-20261260, n = 5000, 15% MCAR, paired)
**ask_only (primary)**, rules_only, escalate, random_ask, fixed_upto3 (pre-registered here after
the round 2 exploratory result), ask_all, complete, strict, round2_rules (no u), ask_round2_rules,
and ablations of ask_only with r17 vasc1 / off, tia vasc, nice_strict off.

## Primary contrasts (paired by seed, round 3 reference)
ask_only minus random_ask, minus fixed_upto3, minus ask_round2_rules: T1 to G1, T1 to G3+,
T4-T5 to G1/G2, acceptable share, weighted kappa, requests per case.
Everything is also scored against the round 2 reference table.

## Secondary
Missingness (MCAR/MAR/MNAR x 0-60%), budget 0-8, 200 Latin-hypercube draws over all PARAMS,
condition table, requested-field counts.

No change after the run without a new round. Hashes: `FREEZE_R3.json`.
