# TRI-X engine v2

Three-valued guideline rules, an uncertainty vector u = (u_info, u_diag, u_policy), and an
ask-first control that uses u to request the missing finding that can still change the
disposition. This replaces the legacy `trix.triage` / `trix.titrate` modules for the manuscript
evaluation; the legacy code and `results/framework/` are kept unchanged for the earlier submission.

| Path | Content |
|---|---|
| `src/trix/engine/` | `logic.py` (strong Kleene logic), `rules.py` (21 rules with source and grade), `router.py` (base / worst tier, u, policy family), `ask.py` (ask-first control) |
| `src/trix/evaluation/` | `cohort.py` (latent-condition synthetic cohort, parameters with provenance), `reference.py` (guideline-derived acceptable tiers), `metrics.py` (tier-specific under/over-triage). Imports nothing from `engine` (tested). |
| `tests/test_engine_v2.py` | rule paths, invariants, separation, archive integrity |
| `scripts/evaluate_v2_round4.py` | current protocol (`PROTOCOL_R4.md`, hashes `FREEZE_R4.json`) -> `results/engine_v2_r4/` (manuscript) |

## Development rounds
Each round was frozen (SHA-256 of code + protocol) before it was run, on new seeds.

| Round | Protocol | Results | Change |
|---|---|---|---|
| 1 | `PROTOCOL.md` | `RESULTS_20261201.md`, `results/engine_v2/` | first engine; u shifts the tier |
| 2 | `PROTOCOL_R2.md` | `RESULTS_R2_20261202.md`, `results/engine_v2_r2/` | R17 guard, transient symptoms, u asks first |
| 3 | `PROTOCOL_R3.md` | `RESULTS_R3_20261202.md`, `results/engine_v2_r3/` | rules corrected against primary texts (`GUIDELINE_VERIFICATION_20261202.md`) |
| 4 | `PROTOCOL_R4.md` | `results/engine_v2_r4/` | NG127 1.2.1 scope (sudden onset, BPPV excluded) for R19-R20; R10/R20 regraded; ESI-only comparator; rule attribution |

Rounds 2 and 3 were designed after seeing the previous round on the same generator family,
so differences between rounds are not independent evidence.

## Reproduce
```bash
pip install -r requirements.txt
python -m pytest -q tests/test_engine_v2.py
python scripts/evaluate_v2_round4.py      # about 15 min; stops if FREEZE_R4.json does not match
```
Earlier rounds are replayed from their archives over a clean checkout of this commit
(verified byte-identical for rounds 1 and 2; round 3 archive in round3_frozen.zip):
```bash
python -c "import zipfile; zipfile.ZipFile('docs/engine_v2/round1_frozen.zip').extractall('.')"
python scripts/evaluate_v2.py             # round 1; use round2_frozen.zip + evaluate_v2_round2.py for round 2
git checkout -- .                         # restore the current code afterwards
```

All data are synthetic. The reference standard is guideline concordance written by the authors,
not an independent clinical judgement.
