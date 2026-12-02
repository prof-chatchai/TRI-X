"""Build a fixed set of clinical vignettes for an independent physician reference.

Cases come from the round 4 generator with a seed not used by any evaluation (20261301), 10 per
latent condition, with 15% of findings hidden (MCAR, as in the primary analysis). Only the recorded
findings are rendered as text; the diagnosis, the hidden findings and the rules' tiers are not shown.
Age and sex are display-only context (assumed ranges) and are not used by the rules.

Outputs (vignettes/):
  vignettes_v1.csv          id, text                                  -> goes to physicians
  vignettes_v1_sealed.json  id -> condition, recorded and complete findings (analysis only)
  VIGNETTES_v1.sha256       hashes of both files, committed before any rating is collected
"""
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from trix.evaluation import cohort as C  # noqa: E402
from trix.evaluation.reference import CONDITIONS  # noqa: E402

OUT = ROOT / "vignettes"
SEED, PER, N_POOL = 20261301, 10, 20000
AGE = {"stroke": (55, 85), "haemorrhage": (55, 85), "tia_recent": (50, 85), "tia_late": (50, 85),
       "cv_unstable": (55, 85), "cv_stable": (50, 85), "ssnhl": (30, 70), "neuritis": (25, 70),
       "bppv": (40, 80), "meniere": (30, 70), "migraine": (20, 60), "pppd": (25, 65), "benign": (20, 75)}


def known(v):
    return not (isinstance(v, float) and math.isnan(v))


def yn(v, yes, no):
    if not known(v):
        return None
    return yes if v > .5 else no


def render(x, age, sex):
    nr = "not recorded"
    course = {0.0: "continuous dizziness that began suddenly and has persisted",
              1.0: "recurrent episodes of dizziness", 2.0: "dizziness present for more than three months"}
    h = [f"{age}-year-old {sex}."]
    h.append("Presentation: " + (course.get(x["course"], nr) if known(x["course"]) else "time course " + nr) + ".")
    if known(x["days_since"]):
        h.append(f"Onset {int(round(x['days_since']))} day(s) before presentation.")
    else:
        h.append("Time since onset " + nr + ".")
    items = [
        ("positional", "provoked by head or position change", "not provoked by position change", "positional trigger"),
        ("resolved", "symptoms have resolved at presentation", "still symptomatic", "current symptom status"),
        ("transient_neuro", "reports transient focal symptoms during episodes (e.g., double vision, slurred speech, unilateral numbness or weakness)",
         "denies transient focal neurological symptoms", "transient focal symptoms"),
        ("sudden_hl", "new sudden hearing loss", "no new hearing loss", "new hearing loss"),
        ("fluct_hearing", "fluctuating hearing and aural fullness with attacks", "no fluctuating hearing", "fluctuating hearing"),
        ("migraine_hx", "history of recurrent migraine headaches", "no migraine history", "migraine history"),
        ("syncope", "syncope or chest pain with the dizziness", "no syncope or chest pain", "syncope/chest pain"),
    ]
    hist = []
    for f, a, b, lab in items:
        t = yn(x[f], a, b)
        hist.append(t if t else f"{lab}: {nr}")
    vr = f"{int(x['vasc_risk'])} vascular risk factor(s) (hypertension, diabetes, smoking, prior stroke, other)" if known(x["vasc_risk"]) else f"vascular risk factors: {nr}"
    h.append("History: " + "; ".join(hist + [vr]) + ".")
    v = []
    for f, lab, fmt in (("hr", "HR", "{:.0f}/min"), ("rr", "RR", "{:.0f}/min"), ("spo2", "SpO2", "{:.0f}%"), ("sbp", "SBP", "{:.0f} mmHg")):
        v.append(f"{lab} " + (fmt.format(x[f]) if known(x[f]) else nr))
    state = []
    if x["altered"] > .5:
        state.append("new confusion")
    if x["lifesaving"] > .5:
        state.append("requires immediate resuscitative intervention")
    h.append("Vitals: " + ", ".join(v) + "." + (" " + "; ".join(state).capitalize() + "." if state else " Alert and oriented."))
    ex = []
    for f, a, b, lab in (
        ("focal", "focal neurological deficit present", "no focal neurological deficit", "general neurological examination"),
        ("nystagmus", "spontaneous nystagmus present", "no spontaneous nystagmus", "spontaneous nystagmus"),
        ("hit_normal", "head impulse test normal", "head impulse test abnormal (corrective saccade)", "head impulse test"),
        ("nyst_central", "vertical or direction-changing nystagmus", "no vertical or direction-changing nystagmus", "nystagmus direction"),
        ("skew", "skew deviation present", "no skew deviation", "test of skew"),
        ("gait_severe", "unable to walk unaided / severe truncal ataxia", "walks unaided", "gait"),
        ("dix_hallpike", "Dix-Hallpike positive", "Dix-Hallpike negative", "Dix-Hallpike"),
    ):
        t = yn(x[f], a, b)
        ex.append(t if t else f"{lab}: {nr}")
    h.append("Examination: " + "; ".join(ex) + ".")
    h.append("Examining clinician " + ("is" if x["hints_trained"] > .5 else "is not") + " trained in HINTS.")
    return " ".join(h)


def main():
    x, c = C.generate(N_POOL, SEED)
    m = C.mask(x, c, .15, "MCAR", SEED + 10**6)
    rng = np.random.default_rng(SEED + 7)
    pick = []
    for cn in CONDITIONS:
        pick += list(np.flatnonzero(c == cn)[:PER])
    pick = rng.permutation(pick)
    OUT.mkdir(exist_ok=True)
    rows, sealed = [], {}
    for k, i in enumerate(pick, 1):
        vid = f"V{k:03d}"
        lo, hi = AGE[c[i]]
        age, sex = int(rng.integers(lo, hi + 1)), ("woman" if rng.random() < .5 else "man")
        rec = {f: float(m[f][i]) for f in m}
        rows.append({"id": vid, "text": render(rec, age, sex)})
        sealed[vid] = {"condition": str(c[i]), "pool_index": int(i), "age": age, "sex": sex,
                       "recorded": {f: (v if known(v) else None) for f, v in rec.items()},
                       "complete": {f: float(x[f][i]) for f in x}}
    with open(OUT / "vignettes_v1.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, ["id", "text"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    (OUT / "vignettes_v1_sealed.json").write_text(json.dumps(sealed, indent=1) + "\n", encoding="utf-8")
    h = {p: hashlib.sha256((OUT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
         for p in ("vignettes_v1.csv", "vignettes_v1_sealed.json")}
    (OUT / "VIGNETTES_v1.sha256").write_text("".join(f"{v}  {k}\n" for k, v in h.items()), encoding="utf-8")
    print(len(rows), "vignettes")


if __name__ == "__main__":
    main()
