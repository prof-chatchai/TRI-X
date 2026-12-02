"""Tier-specific triage metrics. Lower rank = more urgent."""
import numpy as np

from .reference import CONDITIONS, TABLES

_IX = {c: i for i, c in enumerate(CONDITIONS)}


def ref(cond, table="r3"):
    R = TABLES[table]
    t, lo, hi, a = (np.array(v) for v in zip(*[(R[c][0], min(R[c][1]), max(R[c][1]), R[c][3] != "A")
                                               for c in CONDITIONS]))
    i = np.array([_IX[c] for c in cond])
    return t[i], lo[i], hi[i], a[i]


def kappa_w(a, c, k=5):
    o = np.zeros((k, k))
    np.add.at(o, (a - 1, c - 1), 1)
    w = np.subtract.outer(np.arange(k), np.arange(k)) ** 2
    e = np.outer(o.sum(1), o.sum(0)) / o.sum()
    return 1 - (w * o).sum() / (w * e).sum()


def score(tier, cond, table="r3"):
    t, lo, hi, anchored = ref(cond, table)
    under, over = tier > hi, tier < lo
    ok = ~under & ~over
    m = {"accept": ok.mean(), "accept_anchored": ok[anchored].mean(), "under": under.mean(), "over": over.mean(),
         "severe_under": (tier - hi >= 2).mean(), "kappa_w": kappa_w(t, tier), "g1_share": (tier == 1).mean()}
    for k in range(1, 6):
        s = t == k
        m[f"under_T{k}"], m[f"over_T{k}"] = under[s].mean(), over[s].mean()
    s, ben = t == 1, t >= 4
    m["T1_to_G1"], m["T1_to_G2"], m["T1_to_G3plus"] = (tier[s] == 1).mean(), (tier[s] == 2).mean(), (tier[s] >= 3).mean()
    m["benign_to_G1"], m["benign_to_G1G2"] = (tier[ben] == 1).mean(), (tier[ben] <= 2).mean()
    # P(a T1 case is ranked more urgent than a T4-T5 case), ties half
    h1 = np.bincount(tier[s], minlength=6)[1:] / s.sum()
    h2 = np.bincount(tier[ben], minlength=6)[1:] / ben.sum()
    m["auc_T1_vs_T45"] = sum(h1[i] * (h2[i + 1:].sum() + .5 * h2[i]) for i in range(5))
    return m
