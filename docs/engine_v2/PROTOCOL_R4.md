# TRI-X engine v2, round 4 protocol (written before the round 4 run)

Prompted by a simulated AIIM review of the round 3 manuscript. Round 3 is archived
(`round3_frozen.zip`); `Policy(r4_scope=False)` reproduces the round 3 rules.

## Amendments
- C1 R19 and R20 apply only to sudden-onset (episodic, not chronic) dizziness and not when BPPV
  accounts for it (triggered episodes with a positive Dix-Hallpike), as NG127 1.2.1 states.
- C2 R20 ("new-onset unsteadiness" read as severe unsteadiness) and R10 (TIA more than a week ago)
  are regraded A: both are the authors' reading, not the guideline text.
- No change to the generator, reference, other rules or the ask-first control.

## Additions
- ESI-only comparator: rules R01-R04 only (ESI decision points A, B, D and SBP), otherwise G3.
- Ablation `abl_r4_off` (round 3 scope), with ask-first.
- `rule_attribution.csv`: for ask-first, the rule that sets the tier, per latent condition.

Seeds 20261261-20261280 (n = 5000), LHS seed 20261296, sensitivity seeds 60000000+.
Everything else as PROTOCOL_R3.md. Hashes: `FREEZE_R4.json`.
