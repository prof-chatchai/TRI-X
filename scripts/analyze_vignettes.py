"""Compare the rules with two physicians on the frozen vignette set (pre-specified analysis).

Usage: python scripts/analyze_vignettes.py Reviewer_A.xlsx Reviewer_B.xlsx

References (all reported):
  each physician separately; consensus = tier both chose (cases where they differ are excluded);
  conservative = the more urgent of the two tiers.
Strategies: rules only on the recorded findings; ask-first (budget 3, requests answered from the
complete record with the protocol's success probabilities, seed 20261320); worst-case; ESI only.
Primary outcomes: physician-G1 cases routed to G1, to G2, to G3 or lower; physician-G4/G5 cases
routed to G1/G2; exact and within-one agreement; quadratic weighted kappa.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from trix.engine import Policy, ask_first, decide  # noqa: E402
from trix.evaluation import cohort as C  # noqa: E402

V = ROOT / "vignettes"


def check_hashes():
    for line in (V / "VIGNETTES_v1.sha256").read_text(encoding="utf-8").splitlines():
        h, name = line.split()
        assert hashlib.sha256((V / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == h, name


def ratings(path):
    ws = load_workbook(path, data_only=True)["Vignettes"]
    out = {}
    for r in ws.iter_rows(min_row=2, values_only=True):
        t = str(r[2] or "").strip().upper()
        if r[0] and len(t) == 2 and t[0] == "G" and t[1] in "12345":
            out[r[0]] = int(t[1])
    return out


def kappa_w(a, b, k=5):
    o = np.zeros((k, k))
    np.add.at(o, (np.asarray(a) - 1, np.asarray(b) - 1), 1)
    w = np.subtract.outer(np.arange(k), np.arange(k)) ** 2
    e = np.outer(o.sum(1), o.sum(0)) / o.sum()
    return 1 - (w * o).sum() / (w * e).sum()


def compare(t, ref):
    t, ref = np.asarray(t), np.asarray(ref)
    g1, ben = ref == 1, ref >= 4
    return {"n": len(ref), "exact": np.mean(t == ref), "within_one": np.mean(abs(t - ref) <= 1),
            "kappa_w": kappa_w(ref, t), "under": np.mean(t > ref), "over": np.mean(t < ref),
            "refG1_n": int(g1.sum()), "refG1_to_G1": np.mean(t[g1] == 1) if g1.any() else np.nan,
            "refG1_to_G2": np.mean(t[g1] == 2) if g1.any() else np.nan,
            "refG1_to_G3plus": np.mean(t[g1] >= 3) if g1.any() else np.nan,
            "refG45_to_G1G2": np.mean(t[ben] <= 2) if ben.any() else np.nan}


def main(pa, pb):
    check_hashes()
    sealed = json.loads((V / "vignettes_v1_sealed.json").read_text(encoding="utf-8"))
    ids = sorted(sealed)
    rec = {f: np.array([np.nan if sealed[i]["recorded"][f] is None else sealed[i]["recorded"][f] for i in ids])
           for f in sealed[ids[0]]["recorded"]}
    full = {f: np.array([sealed[i]["complete"][f] for i in ids]) for f in sealed[ids[0]]["complete"]}
    base = Policy(max_steps=0)
    ok = C.obtainable(len(ids), 20261320)
    y, nreq, _ = ask_first(rec, lambda f, m: np.where(ok[f][m], full[f][m], np.nan), base, 3)
    esi = decide(rec, base)["rules"][:4]
    strat = {"rules_only": decide(rec, base)["tier"], "ask_first": decide(y, base)["tier"],
             "worst_case": decide(rec, Policy(max_steps=4))["tier"],
             "esi_only": np.where((esi[[0, 1, 3]] == 1).any(0), 1, np.where(esi[2] == 1, 2, 3))}
    A, B = ratings(pa), ratings(pb)
    both = [k for k, i in enumerate(ids) if i in A and i in B]
    a = np.array([A[ids[k]] for k in both])
    b = np.array([B[ids[k]] for k in both])
    refs = {"physician_A": (both, a), "physician_B": (both, b),
            "consensus": ([k for k, x, z in zip(both, a, b) if x == z], a[a == b]),
            "conservative": (both, np.minimum(a, b))}
    rows = [{"comparison": "A_vs_B", "reference": "physician_B", **compare(a, b)}]
    for rname, (idx, r) in refs.items():
        for sname, t in strat.items():
            rows.append({"comparison": sname, "reference": rname, **compare(t[idx], r)})
    with open(V / "vignette_results.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, rows[0].keys(), lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items()})
    print(f"rated by both: {len(both)}; consensus: {len(refs['consensus'][0])}; ask-first requests/case {nreq.mean():.2f}")
    for r in rows:
        print(f"{r['comparison']:11s} vs {r['reference']:13s} exact {r['exact']:.2f} kappa {r['kappa_w']:.2f} "
              f"refG1->G1 {r['refG1_to_G1']:.2f} ->G3+ {r['refG1_to_G3plus']:.2f} refG45->G1/G2 {r['refG45_to_G1G2']:.2f}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
