"""Latent-variable synthetic cohort. PARAMS: value, low, high, grade, note.

Round 3: examination findings take the pooled estimates of the GRACE-3 examination
meta-analysis (Acad Emerg Med 2023;30:552-578, PMID 36453134; abstract read via Europe PMC,
grade P), ranges = reported 95% CIs. The HINTS composite is then implied under conditional
independence (about 0.91 / 0.86) and is checked against the pooled HINTS estimate
(0.929, CI 0.791-0.979; 0.834, CI 0.696-0.917) by a test. Specificities are applied to the
peripheral AVS group (vestibular neuritis, sudden hearing loss). Literal constants inside
`generate` are grade A (assumptions).
"""
import numpy as np

from .reference import CONDITIONS

PM = "PMID 36453134"
PARAMS = {
    # prevalence weights (normalised)
    "prev_stroke": (.04, .02, .10, "A", "order of magnitude only"),
    "prev_haemorrhage": (.005, .002, .01, "A", ""),
    "prev_cv_unstable": (.03, .01, .06, "A", ""),
    "prev_tia_recent": (.03, .01, .06, "A", ""),
    "prev_ssnhl": (.02, .005, .05, "A", ""),
    "prev_cv_stable": (.10, .05, .20, "A", ""),
    "prev_tia_late": (.01, .005, .03, "A", ""),
    "prev_neuritis": (.10, .05, .15, "A", ""),
    "prev_bppv": (.25, .15, .35, "A", ""),
    "prev_meniere": (.04, .02, .08, "A", ""),
    "prev_migraine": (.12, .06, .18, "A", ""),
    "prev_pppd": (.075, .03, .12, "A", ""),
    "prev_benign": (.18, .10, .28, "A", ""),
    # HINTS
    "hit_sens": (.768, .644, .858, "P", PM + " head impulse test"),
    "hit_spec": (.891, .758, .956, "P", PM),
    "nystc_sens": (.507, .411, .602, "P", PM + " nystagmus type (vertical/direction-changing)"),
    "nystc_spec": (.985, .917, .997, "P", PM),
    "skew_sens": (.237, .150, .354, "P", PM + " test of skew"),
    "skew_spec": (.976, .960, .986, "P", PM),
    "p_trained": (.5, .1, .9, "A", "availability of a HINTS-trained examiner"),
    "nyst_avs": (.9, .7, 1., "A", "nystagmus visible in AVS"),
    # other findings
    "focal_stroke": (.468, .323, .619, "P", PM + " general neurologic examination, sensitivity"),
    "focal_periph_avs": (.072, .019, .243, "P", PM + " general neurologic examination, 1 - specificity"),
    "focal_haem": (.6, .4, .8, "A", ""),
    "focal_tia": (.1, .0, .25, "A", "residual deficit"),
    "focal_other": (.02, .005, .05, "A", ""),
    "gait_central": (.697, .433, .879, "P", PM + " truncal/gait ataxia (any severity)"),
    "gait_periph_avs": (.163, .040, .479, "P", PM + " truncal/gait ataxia, 1 - specificity"),
    "gait_other": (.05, .01, .1, "A", ""),
    "dix_sens": (.79, .65, .94, "S", "one weak study, 79% (65-94)"),
    "dix_spec": (.95, .75, 1., "A", ""),
    "timing_error": (.10, .0, .25, "A", "misreported course"),
    "hl_central": (.08, .02, .2, "A", "AICA-type hearing loss"),
    "migraine_hx_migraine": (.8, .6, .95, "A", ""),
    "migraine_hx_other": (.12, .05, .2, "A", ""),
    "fluct_meniere": (.8, .6, .95, "A", ""),
    "fluct_other": (.05, .01, .1, "A", ""),
    "vasc_central": (2.2, 1.5, 3., "A", "Poisson mean of risk factors"),
    "vasc_other": (.9, .5, 1.4, "A", ""),
    "abn_vitals_other": (.06, .02, .15, "A", "incidental tachycardia"),
    "alter_haem": (.35, .15, .6, "A", ""),
    "unstable_sbp": (.7, .5, .9, "A", ""),
    "syncope_cv": (.35, .2, .6, "A", ""),
    "syncope_other": (.02, .005, .05, "A", ""),
    # round 2
    "transient_tia": (.5, .3, .7, "A", "transient focal symptom reported in TIA"),
    "transient_migraine": (.15, .05, .3, "A", "aura reported as focal symptom"),
    "transient_other": (.02, .005, .05, "A", ""),
    # probability that a requested finding is obtained (round 2)
    "get_exam": (.7, .4, .95, "A", ""),
    "get_history": (.8, .5, .95, "A", ""),
    "get_vitals": (.95, .8, 1., "A", ""),
}


def defaults():
    return {k: v[0] for k, v in PARAMS.items()}


def generate(n, seed, par=None):
    """Return (complete findings, condition array)."""
    P = defaults() if par is None else par
    r = np.random.default_rng(seed)
    w = np.array([P["prev_" + c] for c in CONDITIONS])
    cond = r.choice(np.array(CONDITIONS), n, p=w / w.sum())

    def is_(*c):
        return np.isin(cond, c)

    def flip(p):
        return (r.random(n) < p).astype(float)

    cen, tia = is_("stroke", "haemorrhage"), is_("tia_recent", "tia_late")
    per, unst = is_("neuritis", "ssnhl"), is_("cv_unstable")
    course = np.where(cen | per | unst, 0., np.where(is_("pppd"), 2., 1.))
    course = np.where(r.random(n) < P["timing_error"], r.integers(0, 3, n).astype(float), course)
    x = {"course": course}
    x["positional"] = flip(np.where(is_("bppv"), .9, np.where(is_("cv_stable", "migraine", "pppd"), .3, .1)))
    x["hints_trained"] = flip(P["p_trained"])
    x["nystagmus"] = flip(np.where(cen | per, P["nyst_avs"], .08))
    # head impulse is normal in most people without an acute vestibular lesion (A)
    x["hit_normal"] = flip(np.where(cen, P["hit_sens"], np.where(per, 1 - P["hit_spec"], .9)))
    x["nyst_central"] = flip(np.where(cen, P["nystc_sens"], np.where(per, 1 - P["nystc_spec"], .03)))
    x["skew"] = flip(np.where(cen, P["skew_sens"], np.where(per, 1 - P["skew_spec"], .03)))
    x["focal"] = flip(np.select([is_("stroke"), is_("haemorrhage"), tia, per],
                                [P["focal_stroke"], P["focal_haem"], P["focal_tia"], P["focal_periph_avs"]],
                                P["focal_other"]))
    x["gait_severe"] = flip(np.where(cen, P["gait_central"], np.where(per, P["gait_periph_avs"], P["gait_other"])))
    x["dix_hallpike"] = flip(np.where(is_("bppv"), P["dix_sens"], 1 - P["dix_spec"]))
    x["sudden_hl"] = flip(np.where(is_("ssnhl"), 1., np.where(cen, P["hl_central"], .01)))
    x["migraine_hx"] = flip(np.where(is_("migraine"), P["migraine_hx_migraine"], P["migraine_hx_other"]))
    x["fluct_hearing"] = flip(np.where(is_("meniere"), P["fluct_meniere"], P["fluct_other"]))
    vasc = cen | tia | is_("cv_unstable", "cv_stable")
    x["vasc_risk"] = np.minimum(r.poisson(np.where(vasc, P["vasc_central"], P["vasc_other"])), 5).astype(float)
    x["days_since"] = np.select([is_("tia_late"), tia | cen | per],
                                [r.uniform(8, 30, n), r.uniform(0, 7, n)], r.uniform(0, 30, n))
    abn = r.random(n) < np.where(unst, .85, P["abn_vitals_other"])
    x["hr"] = np.where(abn, r.normal(118, 8, n), r.normal(80, 8, n))
    x["rr"] = np.where(unst & (r.random(n) < .4), r.normal(25, 2, n), r.normal(16, 1.5, n))
    x["spo2"] = np.where(unst & (r.random(n) < .3), r.normal(89, 1.5, n), np.minimum(r.normal(97, 1, n), 100))
    x["sbp"] = np.where(unst & (r.random(n) < P["unstable_sbp"]), r.normal(80, 5, n), r.normal(138, 14, n))
    x["lifesaving"] = flip(np.where(unst, .15, np.where(is_("haemorrhage"), .1, 0.)))
    x["altered"] = flip(np.where(is_("haemorrhage"), P["alter_haem"], np.where(unst, .25, .005)))
    x["syncope"] = flip(np.where(unst | is_("cv_stable"), P["syncope_cv"], P["syncope_other"]))
    x["resolved"] = flip(np.where(is_("benign"), .7, np.where(tia, .9, np.where(cen | per | unst, .02, .3))))
    # drawn last so that every round 1 field keeps its round 1 value for a given seed
    x["transient_neuro"] = flip(np.select([tia, cen, is_("migraine")],
                                          [P["transient_tia"], P["focal_stroke"], P["transient_migraine"]],
                                          P["transient_other"]))
    return x, cond


EXAM = ("nystagmus", "hit_normal", "nyst_central", "skew", "gait_severe", "dix_hallpike", "focal")
HISTORY = ("course", "positional", "migraine_hx", "fluct_hearing", "vasc_risk", "days_since", "sudden_hl",
           "syncope", "resolved")
VITALS = ("hr", "rr", "spo2", "sbp")
ROUND2 = ("transient_neuro",)  # history item, masked last to keep round 1 draws


def mask(x, cond, rate, mech, seed):
    """MCAR; MAR (exam/history missed more if HR>100); MNAR (positive exam signs missed more)."""
    r = np.random.default_rng(seed)
    n = len(cond)
    out = {k: v.copy() for k, v in x.items()}
    for f in EXAM + HISTORY + VITALS + ROUND2:
        p = np.full(n, rate * (.5 if f in VITALS else 1.))
        if mech == "MAR" and f not in VITALS:
            p = np.where(x["hr"] > 100, 2 * p, p)
        if mech == "MNAR" and f in EXAM:
            p = np.where(x[f] > .5, 1.5 * p, .75 * p)
        out[f] = np.where(r.random(n) < np.minimum(p, .95), np.nan, out[f])
    return out


def obtainable(n, seed, par=None):
    """field -> bool array: would a request for this finding succeed? (paired across strategies)"""
    P = defaults() if par is None else par
    r = np.random.default_rng(seed)
    grp = [(EXAM, "get_exam"), (HISTORY + ROUND2, "get_history"), (VITALS, "get_vitals")]
    return {f: r.random(n) < P[k] for fs, k in grp for f in fs}
