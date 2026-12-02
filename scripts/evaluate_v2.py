"""Run the frozen engine v2 protocol. `--freeze` writes hashes; otherwise they are checked."""
import csv
import hashlib
import json
import sys
from itertools import product
from pathlib import Path

import numpy as np
from scipy.stats import qmc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from trix.engine import Policy, decide  # noqa: E402
from trix.engine.rules import RULES  # noqa: E402
from trix.evaluation import cohort as C  # noqa: E402
from trix.evaluation.metrics import ref, score  # noqa: E402
from trix.evaluation.reference import CONDITIONS, REFERENCE  # noqa: E402

OUT = ROOT / "results" / "engine_v2"
FREEZE = ROOT / "docs" / "engine_v2" / "FREEZE.json"
FROZEN = sorted([*(ROOT / "src/trix/engine").glob("*.py"), *(ROOT / "src/trix/evaluation").glob("*.py"),
                 ROOT / "docs/engine_v2/PROTOCOL.md", Path(__file__).resolve()])
SEEDS = range(20261201, 20261221)
N = 5000


def hashes():
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            for p in FROZEN}


def hints_ungated(x):
    t = decide(x)["tier"]
    sign = (x["hit_normal"] > .5) | (x["nyst_central"] > .5) | (x["skew"] > .5)
    return np.where(sign, 1, t)


def esi_only(x):
    with np.errstate(invalid="ignore"):
        g1 = (x["lifesaving"] > .5) | (x["altered"] > .5) | (x["sbp"] < 90)
        g2 = (x["hr"] > 100) | (x["rr"] > 20) | (x["spo2"] < 92)
    return np.where(g1, 1, np.where(g2, 2, 3))


def legacy(x):
    """v1 weights and cut-offs; direction-changing/vertical nystagmus share one field here."""
    f = {k: np.nan_to_num(x[k], nan=1.) for k in ("hit_normal", "nyst_central", "skew", "focal", "gait_severe")}
    s = .30 * f["hit_normal"] + .22 * f["nyst_central"] + .25 * f["skew"] + .35 * f["focal"] + .12 * f["gait_severe"]
    s = s + .05 * np.nan_to_num(x["vasc_risk"]) + .06 * (np.nan_to_num(x["course"], nan=0.) == 0)
    p = 1 / (1 + np.exp(-4 * (s - .30)))
    return np.select([(s >= .30 - 1e-9) & (p >= .7), s >= .30 - 1e-9, p >= .45, p >= .25], [1, 2, 3, 4], 5)


SYSTEMS = {
    "engine": lambda x: decide(x)["tier"],
    "no_u": lambda x: decide(x, Policy(max_steps=0))["tier"],
    "strict": lambda x: decide(x, Policy(max_steps=4))["tier"],
    "hints_ungated": hints_ungated,
    "esi_only": esi_only,
    "legacy_score": legacy,
    "constant_G3": lambda x: np.full(len(x["hr"]), 3),
}


def agg(rows, keys):
    """Mean and 2.5-97.5 percentile over seeds (simulation variability only)."""
    groups = {}
    for r in rows:
        groups.setdefault(tuple(r[k] for k in keys), []).append(r)
    out = []
    for g, rs in groups.items():
        d = dict(zip(keys, g))
        for m in rs[0]:
            if m in keys or m == "seed":
                continue
            v = np.array([r[m] for r in rs], float)
            d[m], d[m + "_lo"], d[m + "_hi"] = v.mean(), *np.percentile(v, [2.5, 97.5])
        out.append(d)
    return out


def write(name, rows):
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.5f}" if isinstance(v, (float, np.floating)) else v) for k, v in r.items()})


def main():
    h = hashes()
    if "--freeze" in sys.argv:
        FREEZE.write_text(json.dumps(h, indent=1) + "\n", encoding="utf-8")
        return print("frozen", len(h))
    old = json.loads(FREEZE.read_text(encoding="utf-8"))
    if old != h:
        sys.exit("FREEZE mismatch: " + ", ".join(k for k in h if old.get(k) != h[k]))

    # E1 primary
    rows, conf, split, condrows = [], {}, [], []
    for s in SEEDS:
        x, c = C.generate(N, s)
        m = C.mask(x, c, .15, "MCAR", s + 10**6)
        for name, f in SYSTEMS.items():
            t = f(m)
            rows.append({"system": name, "seed": s, **score(t, c)})
            T = ref(c)[0]
            k = conf.setdefault(name, np.zeros((5, 5), int))
            np.add.at(k, (T - 1, t - 1), 1)
            if name == "engine":
                for cn in CONDITIONS:
                    q = c == cn
                    condrows.append({"condition": cn, "seed": s, **{f"G{g}": (t[q] == g).mean() for g in range(1, 6)}})
        d = decide(m)
        T, lo, _, _ = ref(c)
        over = (d["tier"] < lo) & (T >= 3)
        ids = [r.id for r in RULES]
        pres = (d["rules"][ids.index("R06")] == 1) | (d["rules"][ids.index("R08")] == 1)
        uesc = d["tier"] < d["base"]
        split.append({"group": "T3-T5", "seed": s, "over_rate": over[T >= 3].mean(),
                      "guideline_directed": (over & pres).sum() / over.sum(),
                      "uncertainty_escalated": (over & ~pres & uesc).sum() / over.sum(),
                      "other_rule_fired": (over & ~pres & ~uesc).sum() / over.sum()})
    write("primary", agg(rows, ["system"]))
    write("engine_by_condition", agg(condrows, ["condition"]))
    write("overtriage_split", agg(split, ["group"]))
    write("confusion", [{"system": n, "ref": f"T{i + 1}", **{f"G{j + 1}": int(v[i, j]) for j in range(5)}}
                        for n, v in conf.items() for i in range(5)])

    # E2 missingness
    rows = []
    for mech, rate, s in product(("MCAR", "MAR", "MNAR"), (0., .1, .2, .3, .45, .6), list(SEEDS)[:10]):
        x, c = C.generate(N, s)
        m = C.mask(x, c, rate, mech, s + 10**6)
        full = {"engine": decide(x)["tier"]}
        for name in ("engine", "no_u", "strict", "legacy_score"):
            t = SYSTEMS[name](m)
            r = score(t, c)
            rows.append({"mech": mech, "rate": rate, "system": name, "seed": s,
                         **{k: r[k] for k in ("accept", "under", "over", "severe_under", "T1_to_G1", "T1_to_G2",
                                              "T1_to_G3plus", "benign_to_G1", "benign_to_G1G2", "auc_T1_vs_T45")},
                         "less_urgent_than_complete": (t > full["engine"]).mean() if name == "engine" else np.nan})
    write("missingness", agg(rows, ["mech", "rate", "system"]))

    # E3 policy grid
    rows = []
    for sc, ms, vc, vt, ht in product((.5, 1., 1.5), (0, 1, 2, 4), (1, 2, 3), (1, 2), (1, 2)):
        q = Policy(vasc_cut=vc, vitals_tier=vt, hearing_tier=ht, max_steps=ms, theta=(sc / 3, sc / 3, min(1., sc * 2 / 3)))
        for s in list(SEEDS)[:3]:
            x, c = C.generate(N, s)
            t = decide(C.mask(x, c, .15, "MCAR", s + 10**6), q)["tier"]
            r = score(t, c)
            rows.append({"theta_scale": sc, "max_steps": ms, "vasc_cut": vc, "vitals_tier": vt, "hearing_tier": ht,
                         "seed": s, **{k: r[k] for k in ("accept", "under", "over", "T1_to_G1", "T1_to_G3plus",
                                                          "benign_to_G1G2", "kappa_w")}})
    write("policy_grid", agg(rows, ["theta_scale", "max_steps", "vasc_cut", "vitals_tier", "hearing_tier"]))

    # E4 parameter sensitivity
    keys = list(C.PARAMS)
    lo, hi = (np.array([C.PARAMS[k][i] for k in keys]) for i in (1, 2))
    lhs = qmc.scale(qmc.LatinHypercube(len(keys), rng=np.random.default_rng(20261299)).random(300), lo, hi)
    rows = []
    for i, v in enumerate(lhs):
        x, c = C.generate(N, 30000000 + i, dict(zip(keys, v)))
        r = score(decide(C.mask(x, c, .15, "MCAR", 31000000 + i))["tier"], c)
        rows.append({"draw": i, **dict(zip(keys, v)), **{"out_" + k: r[k] for k in (
            "accept", "accept_anchored", "under", "over", "T1_to_G1", "T1_to_G2", "T1_to_G3plus", "benign_to_G1G2", "kappa_w")}})
    write("sensitivity_lhs", rows)
    outs = [k for k in rows[0] if k.startswith("out_")]
    write("sensitivity_summary", [{"metric": k, "median": float(np.median([r[k] for r in rows])),
                                   "p2.5": float(np.percentile([r[k] for r in rows], 2.5)),
                                   "p97.5": float(np.percentile([r[k] for r in rows], 97.5))} for k in outs])
    from scipy.stats import spearmanr
    write("sensitivity_rank", [{"metric": o, "param": k,
                                "rho": float(spearmanr([r[k] for r in rows], [r[o] for r in rows])[0])}
                               for o in ("out_T1_to_G1", "out_over") for k in keys])

    # provenance tables
    q = Policy()
    write("provenance_rules", [dict(id=r.id, tier=f"G{r.tier(q)}", grade=r.grade, source=r.source,
                                    fields=" ".join(r.fields)) for r in RULES])
    write("provenance_reference", [dict(condition=k, target=f"T{v[0]}", acceptable=" ".join(f"G{i}" for i in v[1]),
                                        grade=v[3], source=v[2]) for k, v in REFERENCE.items()])
    write("provenance_parameters", [dict(param=k, value=v[0], low=v[1], high=v[2], grade=v[3], note=v[4])
                                    for k, v in C.PARAMS.items()])
    print("done")


if __name__ == "__main__":
    main()
