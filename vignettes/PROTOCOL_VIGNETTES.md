# Vignette reference protocol (written before any rating was collected)

## Purpose
An independent reference for the triage tier: two physicians assign a time-to-care tier to the
same vignettes without seeing the rules, the guideline-derived reference or the diagnosis. This
answers the main limitation of the synthetic evaluation (reference written by the rule authors).

## Vignettes
- 130 cases, 10 per latent condition, from the round 4 generator with seed 20261301 (never used
  in any evaluation), 15% of findings hidden (MCAR). Built by `scripts/make_vignettes.py`.
- Text shows only recorded findings; hidden findings read "not recorded". Age and sex are
  display-only (assumed ranges by condition) and not used by the rules.
- `vignettes_v1.csv` (text) and `vignettes_v1_sealed.json` (condition, recorded and complete
  findings) are fixed by `VIGNETTES_v1.sha256`, committed before ratings. The sealed file is kept
  out of the public repository until both ratings are returned, then committed unchanged.

## Raters and procedure
Two physicians (one emergency medicine, one neurology or otology/neuro-otology, at least five
years' experience), not involved in writing the rules. Each rates all vignettes independently,
in a different random order (`scripts/vignette_workbooks.py`), recording the tier G1-G5, the first
finding they would request, and confidence 1-5. No guideline consultation, no discussion.

## Pre-specified analysis (`scripts/analyze_vignettes.py`)
- References: each physician; consensus (cases where both chose the same tier); conservative (the
  more urgent of the two).
- Strategies: rules only on the recorded findings; ask-first (budget 3, requests answered from the
  complete record with the protocol success probabilities, seed 20261320); worst-case; ESI only.
- Outcomes: physician-G1 cases routed to G1, G2, G3 or lower; physician-G4/G5 cases routed to
  G1/G2; exact and within-one agreement; quadratic weighted kappa; inter-rater agreement A vs B.
- Secondary: agreement of physicians with the guideline-derived reference of the latent condition;
  agreement between the physicians' first requested finding and the ask-first first request.
- All results are reported whatever they show. Rules are not changed in response to the ratings
  within this analysis; any change becomes a new round with its own freeze and seeds.
