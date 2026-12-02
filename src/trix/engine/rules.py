"""Guideline rules: id, tier, fields, source, evidence grade.

Evidence grade of the link from source to rule (round 3, after reading primary texts):
  P  primary document (or indexed primary abstract) read
  O  official summary page read (GRACE-3: SAEM page; the AEM article was not accessible)
  S  secondary / search excerpt only
  A  authors' assumption (no guideline statement; swept in sensitivity analysis)
Tiers (time to care): G1 now, G2 <=24 h, G3 <=14 d, G4 <=1 month, G5 self-care.
NICE NG127 glossary: "refer immediately" = seen within a few hours (mapped to G1);
"refer urgently" = within 2 weeks (G3).
A tier of 9 disables a rule (used to switch off round 3 amendments for ablation).
"""
from dataclasses import dataclass
from typing import Callable, Optional, Tuple

from .logic import AND, NOT, OR, b, cmp

OFF = 9
# course codes: 0 acute continuous, 1 episodic, 2 chronic (> 3 months)


def patterns(x):
    """TiTrATE timing/trigger pattern as Kleene values."""
    acute, epi, chron = (cmp(x["course"], "==", k) for k in (0, 1, 2))
    trig = b(x["positional"])
    return {"AVS": acute, "tEVS": AND(epi, trig), "sEVS": AND(epi, NOT(trig)), "CHRONIC": chron}


def hints_applicable(x, p):
    """HINTS is valid only in AVS with nystagmus and a trained examiner (GRACE-3 rec 2)."""
    return AND(p["AVS"], b(x["nystagmus"]), b(x["hints_trained"]))


def any_central_sign(x):
    return OR(b(x["hit_normal"]), b(x["nyst_central"]), b(x["skew"]))


def hints_central(x, p):
    return AND(hints_applicable(x, p), any_central_sign(x))


def hints_peripheral(x, p):
    return AND(hints_applicable(x, p), NOT(any_central_sign(x)))


def _tia_vasc(x, p, cut):
    """Round 2 definition: spontaneous episodes with vascular risk, or transient focal symptoms."""
    other = OR(b(x["migraine_hx"]), b(x["fluct_hearing"]))
    return AND(p["sEVS"], OR(AND(cmp(x["vasc_risk"], ">=", cut), NOT(other)), b(x["transient_neuro"])))


def suspected_tia(x, p, q):
    """Round 3 (NG128 1.1.5-1.1.6): suspected TIA = transient focal symptoms; no risk score."""
    if q.tia_def == "transient":
        return AND(NOT(p["AVS"]), b(x["transient_neuro"]))
    return _tia_vasc(x, p, q.vasc_cut)


def resolved_benign(x, p, q):
    c = AND(b(x["resolved"]), NOT(b(x["gait_severe"])), NOT(b(x["focal"])), NOT(p["AVS"]))
    if q.r17_mode == "transient":   # round 3: G5 only once transient focal symptoms are excluded
        return AND(c, NOT(b(x["transient_neuro"])))
    if q.r17_mode == "vasc1":       # round 2
        return AND(c, NOT(_tia_vasc(x, p, 1)))
    return c


@dataclass(frozen=True)
class Rule:
    id: str
    tier: Callable            # policy -> tier rank (OFF = disabled)
    fields: Tuple[str, ...]   # union over policies
    source: str
    grade: str
    pred: Callable            # (x, patterns, policy) -> Kleene array
    dyn: Optional[Callable] = None   # policy -> fields actually used

    def fields_for(self, q):
        return self.dyn(q) if self.dyn else self.fields


_H = ("course", "nystagmus", "hints_trained", "hit_normal", "nyst_central", "skew")
_TV = ("course", "positional", "vasc_risk", "migraine_hx", "fluct_hearing", "transient_neuro")


def _tia_fields(q):
    return ("course", "transient_neuro", "days_since") if q.tia_def == "transient" else _TV + ("days_since",)


def _r17_fields(q):
    base = ("resolved", "gait_severe", "focal", "course")
    return base + {"transient": ("transient_neuro",), "vasc1": _TV, "off": ()}[q.r17_mode]


_SUD = ("course", "positional", "dix_hallpike")


def sudden_not_bppv(x, p, q):
    """Round 4: NG127 1.2.1 applies to sudden-onset dizziness not accounted for by BPPV.

    Sudden onset = episodic (not chronic, not AVS, which has its own rules); BPPV = triggered
    episodes with a positive Dix-Hallpike test.
    """
    if not q.r4_scope:
        return NOT(p["AVS"])
    return AND(NOT(p["AVS"]), NOT(p["CHRONIC"]), NOT(AND(p["tEVS"], b(x["dix_hallpike"]))))


def _on(q, tier):
    return tier if q.nice_strict else OFF


RULES = (
    Rule("R01", lambda q: 1, ("lifesaving",),
         "ESI v5, Decision Point A (immediate lifesaving intervention)", "P",
         lambda x, p, q: b(x["lifesaving"])),
    Rule("R02", lambda q: 1, ("altered",),
         "ESI v5, Decision Point B (high-risk presentation); mapping of ESI 1-2 to G1 is the authors'", "P",
         lambda x, p, q: b(x["altered"])),
    Rule("R03", lambda q: q.vitals_tier, ("hr", "rr", "spo2"),
         "ESI v5, Decision Point D, adult HR>100, RR>20, SpO2<92% ('consider' ESI 2)", "P",
         lambda x, p, q: OR(cmp(x["hr"], ">", 100), cmp(x["rr"], ">", 20), cmp(x["spo2"], "<", 92))),
    Rule("R04", lambda q: 1, ("sbp",), "Assumption: SBP<90 treated as haemodynamic instability", "A",
         lambda x, p, q: cmp(x["sbp"], "<", 90)),
    Rule("R05", lambda q: 1, ("focal",),
         "NICE NG127 1.2.1 (sudden dizziness with focal neurological deficit: refer immediately)", "P",
         lambda x, p, q: b(x["focal"])),
    Rule("R06", lambda q: 1, _H,
         "NICE NG127 1.2.3 and GRACE-3 rec 2, 7 (central HINTS in AVS: refer immediately for imaging)", "P",
         lambda x, p, q: hints_central(x, p)),
    Rule("R07", lambda q: 1, ("course", "nystagmus", "gait_severe"),
         "GRACE-3 rec 4 (gait severity in AVS without nystagmus)", "O",
         lambda x, p, q: AND(p["AVS"], NOT(b(x["nystagmus"])), b(x["gait_severe"]))),
    Rule("R08", lambda q: 1, ("course", "nystagmus", "hints_trained"),
         "NICE NG127 1.2.4 (AVS, no HINTS-trained clinician: refer immediately)", "P",
         lambda x, p, q: AND(p["AVS"], NOT(b(x["hints_trained"])),
                             *(() if q.nice_strict else (b(x["nystagmus"]),))),
         dyn=lambda q: ("course", "hints_trained") if q.nice_strict else ("course", "nystagmus", "hints_trained")),
    Rule("R09", lambda q: 2, _TV + ("days_since",),
         "NICE NG128 1.1.5 (suspected TIA: refer immediately, seen within 24 h); 1.1.6 (no risk scores)", "P",
         lambda x, p, q: AND(suspected_tia(x, p, q), cmp(x["days_since"], "<=", 7)), dyn=_tia_fields),
    Rule("R10", lambda q: q.tia_late_tier, _TV + ("days_since",),
         "Authors' reading of NG128 1.1.5 (24 h from onset; G2) vs UK stroke guideline >1 week: 7 d (G3)", "A",
         lambda x, p, q: AND(suspected_tia(x, p, q), cmp(x["days_since"], ">", 7)), dyn=_tia_fields),
    Rule("R11", lambda q: q.hearing_tier, ("sudden_hl", "days_since"),
         "NICE NG98 1.1.2 (sudden hearing loss within 30 days: refer immediately, seen within 24 h)", "P",
         lambda x, p, q: AND(b(x["sudden_hl"]), *((cmp(x["days_since"], "<=", 30),) if q.nice_strict else ())),
         dyn=lambda q: ("sudden_hl", "days_since") if q.nice_strict else ("sudden_hl",)),
    Rule("R12", lambda q: 2, ("syncope",), "Assumption: syncope or chest pain needs same-day review", "A",
         lambda x, p, q: b(x["syncope"])),
    Rule("R13", lambda q: 3, _H,
         "Timing assumed; NG127 1.2.3 (negative HINTS: stroke very unlikely); GRACE-3 rec 14 (steroids <3 d)", "A",
         lambda x, p, q: hints_peripheral(x, p)),
    Rule("R14", lambda q: 4, ("course", "positional", "dix_hallpike"),
         "AAO-HNSF BPPV 2017 KAS 7a (reassess within 1 month); NG127 1.2.6; GRACE-3 rec 11, 15", "P",
         lambda x, p, q: AND(p["tEVS"], b(x["dix_hallpike"]))),
    Rule("R15", lambda q: 4, ("course", "positional", "migraine_hx", "fluct_hearing"),
         "Timing assumed; NG127 1.2.7 names vestibular migraine but gives no referral time", "A",
         lambda x, p, q: AND(p["sEVS"], OR(b(x["migraine_hx"]), b(x["fluct_hearing"])))),
    Rule("R16", lambda q: 4, ("course",), "Assumption on timing (chronic dizziness)", "A",
         lambda x, p, q: p["CHRONIC"]),
    Rule("R17", lambda q: 5, ("resolved", "gait_severe", "focal") + _TV,
         "NICE NG127 1.2.5 (no imbalance or focal deficit: serious cause unlikely); G5 is the authors' mapping", "P",
         lambda x, p, q: resolved_benign(x, p, q), dyn=_r17_fields),
    # round 3 additions from the NG127 / NG98 primary text (switched off when nice_strict is False)
    Rule("R18", lambda q: _on(q, 1), ("course", "sudden_hl"),
         "NICE NG127 1.2.1 (new-onset deafness with sudden-onset dizziness: refer immediately)", "P",
         lambda x, p, q: AND(p["AVS"], b(x["sudden_hl"]))),
    Rule("R19", lambda q: _on(q, 1), _SUD + ("nyst_central",),
         "NICE NG127 1.2.1 (vertical nystagmus with sudden-onset dizziness, BPPV excluded; outside AVS)", "P",
         lambda x, p, q: AND(sudden_not_bppv(x, p, q), b(x["nyst_central"]))),
    Rule("R20", lambda q: _on(q, 1), _SUD + ("gait_severe",),
         "Authors' reading of NG127 1.2.1 ('new-onset unsteadiness' taken as severe; sudden onset, BPPV excluded)", "A",
         lambda x, p, q: AND(sudden_not_bppv(x, p, q), b(x["gait_severe"]))),
    Rule("R21", lambda q: _on(q, 3), ("sudden_hl", "days_since"),
         "NICE NG98 1.1.2 (sudden hearing loss more than 30 days ago: refer urgently, 2 weeks)", "P",
         lambda x, p, q: AND(b(x["sudden_hl"]), cmp(x["days_since"], ">", 30))),
)
DEFAULT_TIER = 3  # assumption (grade A): no rule established -> early follow-up
FIELDS = tuple(sorted({f for r in RULES for f in r.fields}))
