"""Run the frozen round 4 protocol. `--freeze` writes hashes; otherwise they are checked."""
import csv
import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.stats import qmc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from trix.engine import ROUND2, Policy, ask_first, decide  # noqa: E402
from trix.engine.rules import RULES  # noqa: E402
from trix.evaluation import cohort as C  # noqa: E402
from trix.evaluation.metrics import ref, score  # noqa: E402
from trix.evaluation.reference import CONDITIONS, TABLES  # noqa: E402

OUT = ROOT / "results" / "engine_v2_r4"
FREEZE = ROOT / "docs" / "engine_v2" / "FREEZE_R4.json"
FROZEN = sorted([*(ROOT / "src/trix/engine").glob("*.py"), *(ROOT / "src/trix/evaluation").glob("*.py"),
                 ROOT / "docs/engine_v2/PROTOCOL_R4.md", Path(__file__).resolve()])
SEEDS = list(range(20261261, 20261281))
N, BUDGET = 5000, 3
BASE = Policy(max_steps=0)
R2 = Policy(max_steps=0, **ROUND2)
MASKED = C.EXAM + C.HISTORY + C.VITALS + C.ROUND2
KEYS = ("T1_to_G1", "T1_to_G2", "T1_to_G3plus", "benign_to_G1", "benign_to_G1G2", "accept", "accept_anchored", "under",
        "over", "severe_under", "kappa_w", "auc_T1_vs_T45", "under_T1", "under_T2", "under_T3", "under_T4", "under_T5",
        "over_T2", "over_T3", "over_T4", "over_T5")
ORDER = []
for _r in RULES:
    ORDER += [f for f in _r.fields_for(BASE) if f in MASKED and f not in ORDER]


def hashes():
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for p in FROZEN}


def oracle_for(x, ok):
    return lambda f, m: np.where(ok[f][m], x[f][m], np.nan)


def take(m, x, ok, count, key, fields):
    """Request the `count` missing fields with the smallest finite key."""
    key = np.where(np.array([np.isnan(m[f]) for f in fields]), key, np.inf)
    rank = key.argsort(0, kind="stable").argsort(0)
    out, used = {f: v.copy() for f, v in m.items()}, np.zeros(len(count), int)
    for j, f in enumerate(fields):
        sel = np.isfinite(key[j]) & (rank[j] < count)
        out[f] = np.where(sel & ok[f], x[f], out[f])
        used += sel
    return out, used


def run_case(x, c, m, ok, s, budget=BUDGET, theta=0.0, full=True):
    """strategy -> (tier, requests per case)"""
    n, z = len(c), np.zeros(len(c))
    o = oracle_for(x, ok)
    y, nreq, _ = ask_first(m, o, BASE, budget, theta)
    rnd = np.random.default_rng(s + 3 * 10**6).random((len(MASKED), n))
    rnd_x, rnd_n = take(m, x, ok, nreq, rnd, MASKED)
    fix_x, fix_n = take(m, x, ok, np.full(n, budget), np.repeat(np.arange(len(ORDER), dtype=float)[:, None], n, 1), ORDER)
    res = {"ask_only": (decide(y, BASE)["tier"], nreq), "random_ask": (decide(rnd_x, BASE)["tier"], rnd_n),
           "fixed_upto3": (decide(fix_x, BASE)["tier"], fix_n), "rules_only": (decide(m, BASE)["tier"], z)}
    if not full:
        return res
    y2, n2, _ = ask_first(m, o, R2, budget, theta)
    every = {f: (np.where(np.isnan(m[f]) & ok[f], x[f], m[f]) if f in MASKED else m[f]) for f in m}
    res.update({
        "escalate": (decide(m, Policy())["tier"], z), "strict": (decide(m, Policy(max_steps=4))["tier"], z),
        "ask_all": (decide(every, BASE)["tier"], np.sum([np.isnan(m[f]) for f in MASKED], axis=0)),
        "complete": (decide(x, BASE)["tier"], z), "round2_rules": (decide(m, R2)["tier"], z),
        "ask_round2_rules": (decide(y2, R2)["tier"], n2)})
    esi = decide(m, BASE)["rules"][:4]
    res["esi_only"] = (np.where((esi == 1).any(0) & (np.array([1, 1, BASE.vitals_tier, 1])[:, None] * (esi == 1)).any(0),
                                np.where(((esi == 1) & (np.array([1, 1, BASE.vitals_tier, 1])[:, None] == 1)).any(0), 1, 2), 3), z)
    for name, q in (("abl_r4_off", replace(BASE, r4_scope=False)), ("abl_r17_vasc1", replace(BASE, r17_mode="vasc1")), ("abl_r17_off", replace(BASE, r17_mode="off")),
                    ("abl_tia_vasc", replace(BASE, tia_def="vasc_or_transient", tia_late_tier=3)),
                    ("abl_nice_off", replace(BASE, nice_strict=False))):
        ya, na, _ = ask_first(m, o, q, budget, theta)
        res[name] = (decide(ya, q)["tier"], na)
    return res


def row(t, nreq, c, table="r3"):
    r = score(t, c, table)
    return {**{k: r[k] for k in KEYS}, "requests": float(np.mean(nreq)), "any_request": float(np.mean(nreq > 0))}


def agg(rows, keys):
    groups = {}
    for r in rows:
        groups.setdefault(tuple(r[k] for k in keys), []).append(r)
    out = []
    for g, rs in groups.items():
        d = dict(zip(keys, g))
        for k in rs[0]:
            if k in keys or k == "seed":
                continue
            v = np.array([r[k] for r in rs], float)
            d[k], d[k + "_lo"], d[k + "_hi"] = v.mean(), *np.percentile(v, [2.5, 97.5])
        out.append(d)
    return out


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.5f}" if isinstance(v, (float, np.floating)) else v) for k, v in r.items()})


def contrasts(res):
    out = {}
    for o in ("random_ask", "fixed_upto3", "ask_round2_rules", "rules_only", "escalate"):
        if o not in res:
            continue
        for k in ("T1_to_G1", "T1_to_G3plus", "benign_to_G1G2", "accept", "kappa_w", "requests"):
            out[f"ask_only-{o}:{k}"] = res["ask_only"][k] - res[o][k]
    return out


def main():
    h = hashes()
    if "--freeze" in sys.argv:
        FREEZE.write_text(json.dumps(h, indent=1) + "\n", encoding="utf-8")
        return print("frozen", len(h))
    old = json.loads(FREEZE.read_text(encoding="utf-8"))
    if old != h:
        sys.exit("FREEZE mismatch: " + ", ".join(k for k in h if old.get(k) != h[k]))

    rows, con, cond, conf, asked, attr = [], [], [], {}, {}, []
    for s in SEEDS:
        x, c = C.generate(N, s)
        m = C.mask(x, c, .15, "MCAR", s + 10**6)
        ok = C.obtainable(N, s + 2 * 10**6)
        res = run_case(x, c, m, ok, s)
        for table in TABLES:
            rr = {k: row(t, q, c, table) for k, (t, q) in res.items()}
            rows += [{"reference": table, "strategy": k, "seed": s, **v} for k, v in rr.items()]
            con += [{"reference": table, "contrast": k, "seed": s, "diff": v} for k, v in contrasts(rr).items()]
        T = ref(c)[0]
        for k, (t, _) in res.items():
            np.add.at(conf.setdefault(k, np.zeros((5, 5), int)), (T - 1, t - 1), 1)
        for st in ("rules_only", "ask_only", "ask_round2_rules"):
            for cn in CONDITIONS:
                q = c == cn
                cond.append({"strategy": st, "condition": cn, "seed": s,
                             **{f"G{g}": (res[st][0][q] == g).mean() for g in range(1, 6)}})

        y, _, _ = ask_first(m, oracle_for(x, ok), BASE, BUDGET)
        d = decide(y, BASE)
        tiers = np.array([r.tier(BASE) for r in RULES])[:, None]
        key = np.where(d["rules"] == 1, tiers * 100 + np.arange(len(RULES))[:, None], 10**6)
        who = np.where(key.min(0) < 10**6, key.argmin(0), -1)
        for cn in CONDITIONS:
            q = c == cn
            for j in list(range(len(RULES))) + [-1]:
                attr.append({"condition": cn, "rule": RULES[j].id if j >= 0 else "default", "seed": s,
                             "share": float((who[q] == j).mean()), "share_G1": float(((who[q] == j) & (d["tier"][q] == 1)).mean())})

        def log(f, k, o=oracle_for(x, ok)):
            asked[f] = asked.get(f, 0) + int(k.sum())
            return o(f, k)
        ask_first(m, log, BASE, BUDGET)
    write("primary", agg(rows, ["reference", "strategy"]))
    write("contrasts", agg(con, ["reference", "contrast"]))
    write("by_condition", agg(cond, ["strategy", "condition"]))
    write("confusion", [{"strategy": n, "ref": f"T{i + 1}", **{f"G{j + 1}": int(v[i, j]) for j in range(5)}}
                        for n, v in conf.items() for i in range(5)])
    write("rule_attribution", agg(attr, ["condition", "rule"]))
    write("requested_fields", [{"field": f, "requests": n} for f, n in sorted(asked.items(), key=lambda p: -p[1])])

    rows = []
    for mech in ("MCAR", "MAR", "MNAR"):
        for rate in (0., .1, .2, .3, .45, .6):
            for s in SEEDS[:10]:
                x, c = C.generate(N, s)
                m = C.mask(x, c, rate, mech, s + 10**6)
                res = run_case(x, c, m, C.obtainable(N, s + 2 * 10**6), s, full=False)
                rows += [{"mech": mech, "rate": rate, "strategy": k, "seed": s, **row(t, q, c)} for k, (t, q) in res.items()]
    write("missingness", agg(rows, ["mech", "rate", "strategy"]))

    rows = []
    for bud in (0, 1, 2, 3, 5, 8):
        for th in (0., .1, 1 / 3):
            for s in SEEDS[:10]:
                x, c = C.generate(N, s)
                m = C.mask(x, c, .30, "MCAR", s + 10**6)
                res = run_case(x, c, m, C.obtainable(N, s + 2 * 10**6), s, bud, th, full=False)
                rows += [{"budget": bud, "theta": round(th, 3), "strategy": k, "seed": s, **row(*res[k], c)}
                         for k in ("ask_only", "random_ask", "fixed_upto3")]
    write("budget", agg(rows, ["budget", "theta", "strategy"]))

    keys = list(C.PARAMS)
    lo, hi = (np.array([C.PARAMS[k][i] for k in keys]) for i in (1, 2))
    lhs = qmc.scale(qmc.LatinHypercube(len(keys), rng=np.random.default_rng(20261296)).random(200), lo, hi)
    rows = []
    for i, v in enumerate(lhs):
        par = dict(zip(keys, v))
        s = 60000000 + i
        x, c = C.generate(N, s, par)
        m = C.mask(x, c, .15, "MCAR", s + 10**6)
        res = run_case(x, c, m, C.obtainable(N, s + 2 * 10**6, par), s, full=False)
        rr = {k: row(t, q, c) for k, (t, q) in res.items()}
        rows.append({"draw": i, **{f"ask_only:{k}": rr["ask_only"][k] for k in KEYS}, **contrasts(rr)})
    write("sensitivity_draws", rows)
    write("sensitivity_summary", [dict(metric=k, median=float(np.median(v)), lo=float(np.percentile(v, 2.5)),
                                       hi=float(np.percentile(v, 97.5)), share_positive=float((v > 0).mean()))
                                  for k in rows[0] if k != "draw" for v in [np.array([r[k] for r in rows])]])
    q = Policy()
    write("provenance_rules", [dict(id=r.id, tier=f"G{r.tier(q)}", grade=r.grade, source=r.source,
                                    fields=" ".join(r.fields_for(q))) for r in RULES])
    write("provenance_reference", [dict(condition=k, target=f"T{v[0]}", acceptable=" ".join(f"G{i}" for i in v[1]),
                                        grade=v[3], source=v[2]) for k, v in TABLES["r3"].items()])
    write("provenance_parameters", [dict(param=k, value=v[0], low=v[1], high=v[2], grade=v[3], note=v[4])
                                    for k, v in C.PARAMS.items()])
    print("done")


if __name__ == "__main__":
    main()
