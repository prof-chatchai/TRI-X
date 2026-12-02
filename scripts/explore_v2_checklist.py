"""POST HOC, exploratory (not in PROTOCOL_R2): does ask_only beat a fixed-order checklist?

fixed_same_n   same number of requests per case as ask_only, missing fields in rule order
fixed_upto3    up to 3 missing fields in rule order for every case (no u, no open-rule logic)
open_random    same trigger and count, but a random field of the open more-urgent rules at the start
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate_v2_round2 as E  # noqa: E402
from trix.engine import ask_first, decide  # noqa: E402
from trix.engine.logic import U  # noqa: E402
from trix.engine.rules import RULES  # noqa: E402
from trix.evaluation import cohort as C  # noqa: E402

ORDER = []
for r in RULES:
    ORDER += [f for f in r.fields if f in E.MASKED and f not in ORDER]


def take(m, x, ok, count, key):
    """Request the `count` fields with the smallest finite key among missing fields."""
    key = np.where(np.array([np.isnan(m[f]) for f in ORDER]), key, np.inf)
    rank = key.argsort(0, kind="stable").argsort(0)
    out, used = {f: v.copy() for f, v in m.items()}, np.zeros(len(count), int)
    for j, f in enumerate(ORDER):
        sel = np.isfinite(key[j]) & (rank[j] < count)
        out[f] = np.where(sel & ok[f], x[f], out[f])
        used += sel
    return out, used


def main():
    rows = []
    tiers = np.array([r.tier(E.BASE) for r in RULES])
    for rate in (.15, .30, .45):
        for s in E.SEEDS:
            x, c = C.generate(E.N, s)
            m = C.mask(x, c, rate, "MCAR", s + 10**6)
            ok = C.obtainable(E.N, s + 2 * 10**6)
            y, nreq, _ = ask_first(m, E.oracle_for(x, ok), E.BASE, E.BUDGET)
            fixed = np.repeat(np.arange(len(ORDER), dtype=float)[:, None], E.N, 1)
            d = decide(m, E.BASE)
            op = (d["rules"] == U) & (tiers[:, None] < d["base"])
            rel = np.array([op[[i for i, r in enumerate(RULES) if f in r.fields]].any(0) for f in ORDER])
            rnd = np.where(rel, np.random.default_rng(s + 4 * 10**6).random(rel.shape), np.inf)
            sets = {"rules_only": (m, np.zeros(E.N)), "ask_only": (y, nreq),
                    "fixed_same_n": take(m, x, ok, nreq, fixed),
                    "fixed_upto3": take(m, x, ok, np.full(E.N, 3), fixed),
                    "open_random": take(m, x, ok, nreq, rnd)}
            rows += [{"rate": rate, "strategy": k, "seed": s, **E.row(decide(z, E.BASE)["tier"], q, c)}
                     for k, (z, q) in sets.items()]
    E.write("exploratory_checklist", E.agg(rows, ["rate", "strategy"]))


if __name__ == "__main__":
    main()
