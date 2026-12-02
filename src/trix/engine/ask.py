"""Ask-first control: uncertainty requests findings before any tier is fixed.

While u_info or u_diag exceeds theta and budget remains, request the one missing finding
that belongs to the most urgent open rule (ties: more open rules, then field order),
re-evaluate, and repeat. A request that fails is not repeated. The tier is then taken
from the updated findings; u never shifts the tier when the policy has max_steps = 0.
u_policy cannot be reduced by asking and does not trigger a request.
"""
import numpy as np

from .logic import U
from .router import RULES, active_fields, decide


def next_request(x, d, policy, asked, fields):
    """Index into `fields` of the next finding to request, -1 if none."""
    tiers = np.array([r.tier(policy) for r in RULES])
    open_ = (d["rules"] == U) & (tiers[:, None] < d["base"])
    pr = np.full((len(fields), len(d["base"])), np.inf)
    for j, f in enumerate(fields):
        idx = [i for i, r in enumerate(RULES) if f in r.fields_for(policy)]
        o = open_[idx]
        best = np.where(o, tiers[idx][:, None], 99).min(0)
        ok = o.any(0) & np.isnan(x[f]) & ~asked[f]
        pr[j] = np.where(ok, best * 100 - o.sum(0), np.inf)
    return np.where(np.isfinite(pr).any(0), pr.argmin(0), -1)


def ask_first(x, oracle, policy, budget=3, theta=0.0):
    """oracle(field, mask) -> values (NaN if not obtainable) for masked cases.

    Returns (updated findings, requests per case, obtained per case).
    """
    x = {f: v.copy() for f, v in x.items()}
    fields = active_fields(policy)
    n = len(x["course"])
    asked = {f: np.zeros(n, bool) for f in fields}
    nreq, ngot = np.zeros(n, int), np.zeros(n, int)
    for _ in range(budget):
        d = decide(x, policy)
        go = (d["u"][:, 0] > theta) | (d["u"][:, 1] > theta)
        j = np.where(go, next_request(x, d, policy, asked, fields), -1)
        if (j < 0).all():
            break
        for k, f in enumerate(fields):
            m = j == k
            if m.any():
                v = oracle(f, m)
                x[f][m] = v
                asked[f] |= m
                nreq += m
                ngot[m] += ~np.isnan(v)
    return x, nreq, ngot
