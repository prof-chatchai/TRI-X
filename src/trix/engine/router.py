"""Routing f(x, u, P).

base  = most urgent rule that is TRUE (default G3 if none)
worst = most urgent rule that is TRUE or UNKNOWN, over the policy family
k(u)  = number of uncertainty components at or above their threshold, capped
tier  = max(worst, base - k)          (rank 1 = G1, most urgent)

Invariant 1 (by construction): for fixed base and worst, u <= u' implies
tier(u') <= tier(u). Invariant 2 (strict policy, max_steps = 4): removing findings
never lowers urgency, because unknown values only enlarge the set of reachable rules.
Invariant 2 is NOT claimed for the default policy; it is measured.
"""
from dataclasses import asdict, dataclass, replace
from itertools import product

import numpy as np

from .logic import U
from .rules import DEFAULT_TIER, RULES, patterns

STRICT = 4


@dataclass(frozen=True)
class Policy:
    vasc_cut: int = 2               # A
    vitals_tier: int = 2            # P: ESI says "consider" level 2
    hearing_tier: int = 2           # P: NG98 1.1.2 (24 h)
    theta: tuple = (1 / 3, 1 / 3, 2 / 3)   # A: thresholds for (info, diag, policy)
    max_steps: int = 2              # 0 = ignore uncertainty, STRICT = worst case
    # round 3 switches; the alternative values reproduce the round 2 rules
    tia_def: str = "transient"      # NG128 1.1.5-1.1.6; round 2: "vasc_or_transient"
    tia_late_tier: int = 2          # NG128 (no time limit); round 2 / UK guideline: 3
    r17_mode: str = "transient"     # round 2: "vasc1"; round 1: "off"
    nice_strict: bool = True        # NG127 1.2.1 / 1.2.4 and NG98 1.1.2 amendments (R08, R11, R18-R21)
    r4_scope: bool = True           # round 4: R19-R20 only for sudden onset, BPPV excluded; False = round 3

    def steps(self, u):
        if self.max_steps >= STRICT:
            return np.full(len(u), STRICT)
        return np.minimum((u >= np.array(self.theta)).sum(1), self.max_steps)


ROUND2 = dict(tia_def="vasc_or_transient", tia_late_tier=3, r17_mode="vasc1", nice_strict=False)


def policy_family(q):
    """Readings of the guidelines that the texts leave open (drives u_policy and the worst case)."""
    return [replace(q, vitals_tier=v, tia_def=d, tia_late_tier=t)
            for v, d, t in product((1, 2), ("transient", "vasc_or_transient"), (2, 3))]


def active_fields(q):
    return sorted({f for r in RULES if r.tier(q) < 9 for f in r.fields_for(q)})


def _eval(x, q, p):
    val = np.array([r.pred(x, p, q) for r in RULES])
    tier = np.array([r.tier(q) for r in RULES])[:, None]
    true = np.where(val == 1, tier, 9).min(0)
    reach = np.where(val >= U, tier, 9).min(0)
    base = np.where(true == 9, DEFAULT_TIER, true)
    return val, base, np.minimum(base, reach)


def decide(x, policy=Policy(), u_override=None):
    """x: dict field -> float array (NaN = not obtained). Returns dict of arrays."""
    p = patterns(x)
    val, base, worst = _eval(x, policy, p)
    fam = [_eval(x, q, p)[1:] for q in policy_family(policy)]
    u_policy = np.mean([bb != base for bb, _ in fam], axis=0)
    worst = np.minimum.reduce([worst] + [w for _, w in fam])

    # u_info: of the fields used by rules more urgent than base, the share that is
    # not obtained and belongs to a rule that is still open
    n = len(base)
    need, miss = np.zeros(n), np.zeros(n)
    tiers = [r.tier(policy) for r in RULES]
    for f in active_fields(policy):
        rel, opn = np.zeros(n, bool), np.zeros(n, bool)
        for i, r in enumerate(RULES):
            if f in r.fields_for(policy):
                m = tiers[i] < base
                rel |= m
                opn |= m & (val[i] == U)
        need += rel
        miss += opn & np.isnan(x[f])
    u_info = np.divide(miss, need, out=np.zeros(n), where=need > 0)
    u_diag = (np.sum([v > 0 for v in p.values()], axis=0) - 1).clip(0) / (len(p) - 1)
    u = np.vstack([u_info, u_diag, u_policy]).T if u_override is None else u_override
    k = policy.steps(u)
    return {"tier": np.maximum(worst, base - k), "base": base, "worst": worst, "k": k, "u": u, "rules": val}


def explain(x1, policy=Policy()):
    """Trace for one case (dict field -> scalar)."""
    x = {f: np.array([v], float) for f, v in x1.items()}
    d = decide(x, policy)
    val, base = d["rules"][:, 0], int(d["base"][0])
    fired = [dict(id=r.id, tier=r.tier(policy), source=r.source, grade=r.grade) for r, v in zip(RULES, val) if v == 1]
    open_ = [r for r, v in zip(RULES, val) if v == U and r.tier(policy) < base]
    ask = sorted({f for r in open_ for f in r.fields_for(policy) if np.isnan(x1[f])})
    return dict(tier=f"G{int(d['tier'][0])}", base=f"G{base}", worst=f"G{int(d['worst'][0])}", steps=int(d["k"][0]),
                u=dict(zip(("info", "diag", "policy"), map(float, d["u"][0]))), fired=fired,
                open_rules=[r.id for r in open_], obtain_next=ask, policy=asdict(policy))
