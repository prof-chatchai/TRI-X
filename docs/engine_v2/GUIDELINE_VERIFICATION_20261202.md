# Guideline verification against primary texts (2026-12-02)

Copies read (local, not redistributed): `D:/PhD-NU/LaTeX/DiscoverAI/_REJECT_20261123/guidelines/`.

| Source | Obtained | Status |
|---|---|---|
| NICE NG127 (Suspected neurological conditions), PDF, updated 2023 | nice.org.uk PDF | read, recs 1.2.1-1.2.10 + glossary |
| NICE NG128 (Stroke and TIA in over 16s), PDF | nice.org.uk PDF | read, recs 1.1.5-1.1.6 + rationale |
| NICE NG98 (Hearing loss in adults), PDF | nice.org.uk PDF | read, rec 1.1.2 |
| AAO-HNSF BPPV CPG update 2017 (Otolaryngol Head Neck Surg 156(3S):S1-S47) | full text copy hosted by rcot.org | read, KAS 7a |
| GRACE-3 guideline (Acad Emerg Med 2023, doi 10.1111/acem.14728) | Wiley 403 | recommendations from the SAEM GRACE-3 page only (grade O) |
| GRACE-3 examination meta-analysis (PMID 36453134, doi 10.1111/acem.14630) | Wiley 403 | abstract via Europe PMC (all pooled estimates with CIs) |
| UK National Clinical Guideline for Stroke 2023 | 403 | secondary only; used only as the alternative reading in the policy family |
| JMIR AI 2026;e103273 (suggested by Reviewer 2) | page empty | per search: "Automation of Living Clinical Practice Guideline Development: Scoping Review" (Altammami et al.), PMC13755778; not read |

## Findings that changed rules (round 3)
1. NG127 glossary: "refer immediately" = seen within a few hours (G1); "refer urgently" = within 2 weeks.
2. NG127 1.2.1: sudden dizziness with a focal neurological deficit "such as vertical or rotatory
   nystagmus, new-onset unsteadiness or new-onset deafness" -> check hypoglycaemia if diabetic,
   then refer immediately unless BPPV or postural hypotension explain it. Round 2 had only `focal`.
   Added R18 (deafness in AVS), R19 (vertical/direction-changing nystagmus outside AVS), R20 (severe
   unsteadiness outside AVS). Not modelled: hypoglycaemia check, rotatory nystagmus, the BPPV /
   postural-hypotension exception for R19-R20.
3. NG127 1.2.3: central HINTS = normal head impulse, direction-changing nystagmus or skew -> refer
   immediately for neuroimaging. Matches R06. Negative HINTS: "stroke very unlikely" (no timing).
4. NG127 1.2.4: AVS without a HINTS-trained clinician -> refer immediately. Does not require
   nystagmus; round 2 R08 did. Corrected.
5. NG127 1.2.5: no imbalance or focal deficit -> serious cause unlikely (supports R17; G5 is ours).
6. NG127 1.2.6-1.2.7: BPPV and vestibular migraine named, no referral time (R14 timing from AAO-HNSF).
7. NG128 1.1.5: suspected TIA -> refer immediately, seen within 24 h. No ">1 week -> 7 days" rule;
   the rationale rejected "assessment within a week". 1.1.6: do not use risk scores such as ABCD2.
   Round 2 used a vascular-risk count as the TIA trigger, which conflicts with 1.1.6. Corrected.
8. NG98 1.1.2: sudden loss (<= 3 days) within 30 days -> immediately (seen within 24 h);
   more than 30 days ago -> urgently (2 weeks). Added the 30-day split (R11, R21).
9. AAO-HNSF KAS 7a: reassess within 1 month after observation or treatment. Confirms R14 (G4).
10. GRACE-3 meta-analysis abstract: HIT 76.8/89.1, nystagmus type 50.7/98.5, skew 23.7/97.6,
    general neuro exam 46.8/92.8, truncal/gait ataxia 69.7/83.7, HINTS 92.9/83.4, HINTS+ 99.0/84.8
    (sensitivity/specificity %, CIs in `cohort.PARAMS`). The round 1-2 claim that "HINTS components
    were solved to reproduce the composite" is replaced by direct use of component estimates.

## Still unverified
GRACE-3 recommendation wording (SAEM page only), UK stroke guideline, Dix-Hallpike accuracy
(one weak study via search), all grade A parameters and timing assumptions (R04, R12, R13, R15, R16,
default G3, reference rows for cv_stable, neuritis, meniere, migraine, pppd).
