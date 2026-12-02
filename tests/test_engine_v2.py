import re
from pathlib import Path

import numpy as np

from trix.engine import ROUND2, Policy, ask_first, decide, explain
from trix.engine.rules import FIELDS, RULES
from trix.evaluation import cohort as C

SRC = Path(__file__).resolve().parents[1] / "src" / "trix"
BASE = dict(lifesaving=0, altered=0, hr=80, rr=16, spo2=98, sbp=130, focal=0, course=1, positional=0, nystagmus=0,
            hints_trained=1, hit_normal=1, nyst_central=0, skew=0, gait_severe=0, vasc_risk=0, migraine_hx=0,
            fluct_hearing=0, days_since=1, sudden_hl=0, syncope=0, dix_hallpike=0, resolved=0, transient_neuro=0)
AVS = dict(course=0, nystagmus=1, hit_normal=0)


def t(**k):
    return explain({f: float(v) for f, v in {**BASE, **k}.items()})


def test_fields_complete():
    assert set(FIELDS) == set(BASE)
    assert set(C.generate(10, 0)[0]) == set(FIELDS)


def test_engine_and_evaluation_are_separate():
    imp = re.compile(r"^\s*(?:from|import)\s+(\S+)", re.M)
    for side, other in (("evaluation", "engine"), ("engine", "evaluation")):
        for f in (SRC / side).glob("*.py"):
            assert not any(other in m for m in imp.findall(f.read_text(encoding="utf-8"))), f


def test_normal_hit_outside_avs_does_not_escalate():
    r = t(course=1, positional=1, dix_hallpike=1, hit_normal=1)
    assert r["tier"] == "G4" and "R06" not in [q["id"] for q in r["fired"]]


def test_hints_paths():
    assert t(**AVS, skew=1)["tier"] == "G1"
    assert t(**AVS)["tier"] == "G3"
    assert t(**{**AVS, "hints_trained": 0})["tier"] == "G1"
    assert t(course=0, gait_severe=1)["tier"] == "G1"


def test_other_paths():
    assert t(sbp=80)["tier"] == "G1"
    assert t(focal=1)["tier"] == "G1"
    assert t(sudden_hl=1)["base"] == "G2"
    r = t(sudden_hl=1, days_since=40)
    assert r["base"] == "G3" and {q["id"] for q in r["fired"]} == {"R21"}
    assert t(vasc_risk=3)["base"] == "G3"                      # NG128: no risk score
    assert t(transient_neuro=1)["base"] == "G2"
    assert t(transient_neuro=1, days_since=12)["base"] == "G2"  # NG128: no time limit
    assert t(course=2)["base"] == "G4"
    assert t(resolved=1)["base"] == "G5"


def test_unknown_is_not_worst_case():
    r = t(**{**AVS, "skew": np.nan})
    assert r["base"] == "G3" and r["worst"] == "G1" and r["obtain_next"] == ["skew"]


def test_invariant1_monotone_in_u():
    x, c = C.generate(2000, 7)
    x = C.mask(x, c, .3, "MCAR", 8)
    rng = np.random.default_rng(9)
    u1 = rng.random((2000, 3))
    u2 = np.minimum(1, u1 + rng.random((2000, 3)) * .5)
    assert (decide(x, u_override=u2)["tier"] <= decide(x, u_override=u1)["tier"]).all()


def test_invariant2_strict_policy_information_removal():
    x, c = C.generate(3000, 11)
    a = C.mask(x, c, .2, "MCAR", 1)
    b = C.mask(a, c, .4, "MCAR", 2)
    q = Policy(max_steps=4)
    assert (decide(b, q)["tier"] <= decide(a, q)["tier"]).all()


def test_worst_bounds_every_completion():
    x, c = C.generate(3000, 13)
    m = C.mask(x, c, .4, "MNAR", 3)
    assert (decide(m)["worst"] <= decide(x)["base"]).all()


def test_u_in_unit_cube_and_deterministic():
    x, c = C.generate(1000, 5)
    x = C.mask(x, c, .3, "MAR", 5)
    d, e = decide(x), decide(x)
    assert ((d["u"] >= 0) & (d["u"] <= 1)).all()
    assert (d["tier"] == e["tier"]).all()


def test_rules_have_provenance():
    assert all(r.grade in "POSA" and r.source for r in RULES)


def _fired(**k):
    return {q["id"] for q in t(**k)["fired"]}


def test_hints_gate_needs_avs_and_trained_examiner():
    sign = dict(nystagmus=1, hit_normal=1, skew=1)
    assert "R06" in _fired(course=0, **sign)
    assert "R06" not in _fired(course=1, **sign)
    assert "R06" not in _fired(course=2, **sign)
    assert "R06" not in _fired(course=0, hints_trained=0, **sign)
    assert "R06" not in _fired(course=0, hit_normal=1, skew=1)


def test_vitals_and_syncope_rules():
    for k in (dict(hr=101), dict(rr=21), dict(spo2=91)):
        assert "R03" in _fired(**k)
    assert "R03" not in _fired(hr=100, rr=20, spo2=92)
    assert t(syncope=1)["base"] == "G2" and t(lifesaving=1)["tier"] == "G1" and t(altered=1)["tier"] == "G1"


# ---- round 2 ----
def _cols(k=1, **kw):
    return {f: np.full(k, float(v)) for f, v in {**BASE, **kw}.items()}


def _none(f, m):
    return np.full(m.sum(), np.nan)


def test_r17_guard_round3():
    assert t(resolved=1, vasc_risk=3)["base"] == "G5"           # round 3: vascular risk alone does not block G5
    assert t(resolved=1, transient_neuro=1)["base"] == "G2"
    r = t(resolved=1, transient_neuro=np.nan)
    assert r["base"] == "G3" and "transient_neuro" in r["obtain_next"]
    assert t(transient_neuro=1, migraine_hx=1)["base"] == "G2"
    r2 = Policy(**ROUND2)
    assert decide(_cols(resolved=1, vasc_risk=1), r2)["base"][0] == 3
    assert decide(_cols(vasc_risk=3), r2)["base"][0] == 2
    assert decide(_cols(transient_neuro=1, days_since=12), r2)["base"][0] == 3
    assert decide(_cols(resolved=1, vasc_risk=1), Policy(**{**ROUND2, "r17_mode": "off"}))["base"][0] == 5


def test_nice_strict_rules():
    assert t(course=0, nystagmus=0, hints_trained=0)["tier"] == "G1"   # NG127 1.2.4
    assert t(course=0, nystagmus=1, hit_normal=0, sudden_hl=1)["tier"] == "G1"   # NG127 1.2.1
    assert t(nyst_central=1)["tier"] == "G1" and t(gait_severe=1)["tier"] == "G1"
    q = Policy(**ROUND2)
    assert decide(_cols(course=0, nystagmus=0, hints_trained=0), q)["base"][0] == 3
    assert decide(_cols(nyst_central=1), q)["base"][0] == 3
    for r in RULES:
        assert r.tier(Policy()) <= 5 and set(r.fields_for(Policy())) <= set(r.fields) <= set(FIELDS)


def test_ask_requests_the_decisive_finding_and_uses_it():
    q = Policy(max_steps=0)
    x = _cols(**{**AVS, "skew": np.nan})
    calls = []

    def oracle(f, m):
        calls.append(f)
        return np.ones(m.sum())

    y, nreq, ngot = ask_first(x, oracle, q)
    assert calls == ["skew"] and nreq[0] == ngot[0] == 1
    assert decide(x, q)["tier"][0] == 3 and decide(y, q)["tier"][0] == 1
    assert np.isnan(x["skew"][0])  # input not modified


def test_ask_is_silent_when_nothing_can_change_and_respects_budget():
    q = Policy(max_steps=0)
    assert ask_first(_cols(focal=1, skew=np.nan, hr=np.nan), _none, q)[1][0] == 0
    many = _cols(**{f: np.nan for f in C.EXAM + C.HISTORY + C.VITALS})
    for bud in (0, 1, 3):
        assert ask_first(many, _none, q, budget=bud)[1][0] == bud
    assert ask_first(many, _none, q, budget=99)[1][0] <= len(FIELDS)


def test_unlimited_successful_requests_recover_complete_data_urgency():
    q = Policy(max_steps=0)
    x, c = C.generate(2000, 21)
    m = C.mask(x, c, .4, "MNAR", 22)
    y, _, _ = ask_first(m, lambda f, k: x[f][k], q, budget=99)
    full, got = decide(x, q)["base"], decide(y, q)["base"]
    assert (got[full <= 2] == full[full <= 2]).all()
    assert (got <= np.maximum(full, 3)).all()


def test_earlier_rounds_are_archived_intact():
    """Rounds 1-2 are reproduced from their frozen archives, not from the current code."""
    import hashlib
    import json
    import zipfile
    d = SRC.parents[1] / "docs/engine_v2"
    for z, fz in (("round1_frozen.zip", "FREEZE.json"), ("round2_frozen.zip", "FREEZE_R2.json"),
                  ("round3_frozen.zip", "FREEZE_R3.json")):
        with zipfile.ZipFile(d / z) as a:
            h = json.loads(a.read("docs/engine_v2/" + fz))
            for f, v in h.items():
                assert hashlib.sha256(a.read(f).replace(bytes([13, 10]), bytes([10]))).hexdigest() == v, (z, f)


def test_hints_composite_within_meta_analysis_ci():
    x, c = C.generate(200000, 3)
    pos = (x["hit_normal"] + x["nyst_central"] + x["skew"]) > 0
    cen, per = np.isin(c, ["stroke", "haemorrhage"]), np.isin(c, ["neuritis", "ssnhl"])
    assert .791 <= pos[cen].mean() <= .979 and .696 <= 1 - pos[per].mean() <= .917


def test_round4_scope_of_ng127_121():
    assert t(nyst_central=1)["tier"] == "G1"                                   # episodic, sudden
    assert t(course=2, nyst_central=1)["base"] == "G4"                         # chronic: not sudden onset
    assert t(course=1, positional=1, dix_hallpike=1, gait_severe=1)["base"] == "G4"   # BPPV accounts for it
    r3 = Policy(r4_scope=False)
    assert decide(_cols(course=2, nyst_central=1), r3)["base"][0] == 1
