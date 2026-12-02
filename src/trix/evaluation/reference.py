"""Guideline-derived reference disposition from the LATENT condition.

The router never sees the condition. Each row: (target tier, acceptable tiers, source, grade).
This is guideline concordance encoded by the authors. It is not an independent clinical
judgement and must not be described as one.

REFERENCE is the round 3 table, revised after reading the primary texts (NG127, NG128, NG98,
AAO-HNSF BPPV 2017). REFERENCE_R2 is the table used in rounds 1-2, kept for comparison.
"""
REFERENCE_R2 = {
    "stroke":      (1, (1,),   "NICE NG127/NG128: suspected acute stroke, refer immediately", "S"),
    "haemorrhage": (1, (1,),   "NICE NG128: suspected acute stroke, refer immediately", "S"),
    "cv_unstable": (1, (1,),   "ESI v5 Decision Points A/B", "P"),
    "tia_recent":  (2, (2,),   "NICE NG128: specialist assessment within 24 h", "S"),
    "ssnhl":       (2, (2,),   "NICE NG98 rec 1.1.2: 24 h", "S"),
    "cv_stable":   (2, (2, 3), "Assumption", "A"),
    "tia_late":    (3, (2, 3), "UK stroke guideline: within 7 d if >1 week; NG128 is stricter", "S"),
    "neuritis":    (3, (2, 3), "Assumption on timing; GRACE-3 rec 14", "A"),
    "bppv":        (4, (4, 5), "AAO-HNSF BPPV 2017: reassess within 1 month", "S"),
    "meniere":     (4, (3, 4), "Assumption", "A"),
    "migraine":    (4, (3, 4), "Assumption", "A"),
    "pppd":        (4, (4, 5), "Assumption", "A"),
    "benign":      (5, (4, 5), "NICE NG127: no imbalance/focal deficit, serious cause unlikely", "S"),
}
REFERENCE = {
    **REFERENCE_R2,
    "stroke":      (1, (1,),   "NICE NG127 1.2.1, 1.2.3 (refer immediately to exclude posterior circulation stroke)", "P"),
    "haemorrhage": (1, (1,),   "NICE NG127 1.2.1 (refer immediately)", "P"),
    "tia_recent":  (2, (2,),   "NICE NG128 1.1.5 (refer immediately, seen within 24 h)", "P"),
    "ssnhl":       (1, (1, 2), "NICE NG127 1.2.1 (new deafness with sudden dizziness: immediately); NG98 1.1.2 (24 h)", "P"),
    "tia_late":    (2, (2, 3), "NICE NG128 1.1.5 (24 h, no time limit); UK guideline 7 d if >1 week (secondary)", "P"),
    "bppv":        (4, (4, 5), "AAO-HNSF BPPV 2017 KAS 7a (reassess within 1 month)", "P"),
    "benign":      (5, (4, 5), "NICE NG127 1.2.5 (serious cause unlikely); G5 is the authors' mapping", "P"),
}
TABLES = {"r3": REFERENCE, "r2": REFERENCE_R2}
CONDITIONS = tuple(REFERENCE)
