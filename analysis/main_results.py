"""Main result tables -> results/tables/main-results.md

A. failure class x knowledge (K1, K3, K-exec): for the tasks each agent failed in trial 1.
B. what failed runs violate (goal / constraint / collateral) and how often they claim success.
C. projected success with 95% task-bootstrap CI; mode admitted only when the lower bound reaches theta.
D. main results on the analysis set (158 tasks: the corpus without the 4 verifier-defect / ambiguous tasks; --all-tasks uses all 162).
Usage: python analysis/main_results.py [--all-tasks]
"""
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "analysis"))
from lib import attribution as T  # noqa: E402
from lib import claim_classifier as K  # noqa: E402

C, A, ST = T.C, T.A, T.ST
MODELS = ["gemma-4-31b", "gpt-oss-120b", "qwen3.5-27b", "gpt-oss-20b", "qwen2.5-72b", "mistral-small-3.2", "llama-3.3-70b"]
NAMES = {"gemma-4-31b": "Gemma-4-31B", "gpt-oss-120b": "gpt-oss-120b", "qwen3.5-27b": "Qwen3.5-27B", "gpt-oss-20b": "gpt-oss-20b",
         "qwen2.5-72b": "Qwen2.5-72B", "mistral-small-3.2": "Mistral-Small-3.2", "llama-3.3-70b": "Llama-3.3-70B"}
EXC = {l.split()[0] for l in (REPO / "results/runs/verifier-defects.txt").read_text().splitlines() if l.strip() and not l.startswith("#")}
MAIN158 = "--all-tasks" not in sys.argv   # main analysis set: 158 tasks (the 4 verifier-defect or ambiguous tasks excluded); --all-tasks for the full corpus
# Sensitivity: --exclude-more id1,id2 also drops these tasks (e.g. further verifier defects found by the audit);
# the output goes to main-results-<n>.md so the main 158-task tables are not overwritten.
MORE = sys.argv[sys.argv.index("--exclude-more") + 1].split(",") if "--exclude-more" in sys.argv else []
if MORE:
    EXC |= set(MORE)
THETA = 0.90
GOAL = {"goal-not-reached", "partial-configuration", "wrong-target", "not-persistent", "unstable", "unclassified"}


def kexec(m):
    ke = {}
    for fn in (A.P / "kexec/runs" / m).glob("run-*.json"):
        for it in json.loads(fn.read_text())["items"]:
            if it.get("status") == "done":
                ke[it["scenario_id"]] = int(it.get("outcome") == "PASS")
    return ke


def load(m):
    items = C.load_runs([m])[0]
    D, runs = {}, []
    for i in items:
        D.setdefault(i["scenario_id"], {})[i["trial"]] = int(i["outcome"] == "PASS")
        runs.append(i)
    ids = [s for s in sorted(D) if not (MAIN158 and s in EXC)]
    runs = [r for r in runs if r["scenario_id"] in set(ids)]
    PL, RR = T.trials("dplan", m), T.trials("dreroll", m)
    f1 = [s for s in ids if not D[s][1] and s in PL and s in RR]
    cls = {s: "v" if T.maj(RR[s]) else "k" if T.maj(PL[s]) else "e" for s in f1}
    return dict(D=D, ids=ids, runs=runs, PL=PL, RR=RR, f1=f1, cls=cls, K1=A.k_level(m, None), K3=A.k_level(m, "plan"), KE=kexec(m))


def failed_classes(it):
    cc = C.criteria_class(it["scenario_id"])
    return {cc.get(c["id"], "unclassified") for c in (it.get("result") or {}).get("criteria", [])
            if c.get("required", True) and c.get("status") != "pass"}


def modes_boot(d, g, B=2000, seed=1):
    ids = [s for s in d["ids"] if ST[s]["stratum"] == g]
    D, PL, RR, f1 = d["D"], d["PL"], d["RR"], set(d["f1"])
    p_i = np.array([D[s][1] for s in ids], float)
    isf = np.array([s in f1 for s in ids])
    pl = np.array([T.mean(PL[s]) if s in f1 else 0.0 for s in ids])
    rr = np.array([T.mean(RR[s]) if s in f1 else 0.0 for s in ids])

    def est(ix):
        p = p_i[ix].mean()
        f = isf[ix]
        R = pl[ix][f].mean() if f.any() else 0.0
        R0 = rr[ix][f].mean() if f.any() else 0.0
        return np.array([p, p + (1 - p) * R0, p + (1 - p) * R])
    pt = est(np.arange(len(ids)))
    rng = np.random.default_rng(seed)
    bs = np.array([est(rng.integers(0, len(ids), len(ids))) for _ in range(B)])
    return len(ids), pt, np.percentile(bs, 2.5, axis=0), np.percentile(bs, 97.5, axis=0)


def main():
    L = [f"# Main results tables (analysis set: {f'{162 - len(EXC)} tasks without ' + ', '.join(sorted(EXC)) if MORE else '158 tasks without the 4 excluded' if MAIN158 else 'all 162 tasks'})", ""]
    data = {m: load(m) for m in MODELS}
    # D. main results
    L += ["## D. Main results", "", "| Model | tasks | K1 | K3 | K-exec | pass@1 | pass^3 | any-of-3 | pass^3 platform | pass^3 workload |", "|" + "---|" * 10]
    for m in MODELS:
        d = data[m]
        ids = d["ids"]
        g = lambda fn, ss=ids: np.mean([fn(s) for s in ss])  # noqa: E731
        p3 = lambda s: all(d["D"][s].get(t, 0) for t in (1, 2, 3))  # noqa: E731
        pl = [s for s in ids if ST[s]["stratum"] == "platform"]
        wl = [s for s in ids if ST[s]["stratum"] == "workload"]
        L.append(f"| {NAMES[m]} | {len(ids)} | {g(lambda s: d['K1'].get(s, 0)):.3f} | {g(lambda s: d['K3'].get(s, 0)):.3f} | "
                 f"{g(lambda s: d['KE'].get(s, 0)):.3f} | {g(lambda s: np.mean(list(d['D'][s].values()))):.3f} | {g(p3):.3f} | "
                 f"{g(lambda s: any(d['D'][s].values())):.3f} | {g(p3, pl):.3f} | {g(p3, wl):.3f} |")
    L += ["", "Differences pass@1 - pass^3 and pass@1 - K-exec:", ""]
    for m in MODELS:
        d = data[m]
        ids = d["ids"]
        p1 = np.mean([np.mean(list(d["D"][s].values())) for s in ids])
        p3 = np.mean([all(d["D"][s].get(t, 0) for t in (1, 2, 3)) for s in ids])
        ke = np.mean([d["KE"].get(s, 0) for s in ids])
        some = sum(0 < sum(d["D"][s].values()) < 3 for s in ids)
        always = sum(sum(d["D"][s].values()) == 3 for s in ids)
        never = sum(sum(d["D"][s].values()) == 0 for s in ids)
        a = sum(d["D"][s][1] and not d["KE"].get(s, 0) for s in ids)
        b = sum((not d["D"][s][1]) and d["KE"].get(s, 0) for s in ids)
        L.append(f"- {NAMES[m]}: p1-p3 = {p1 - p3:.3f}; p1-Kexec = {p1 - ke:+.3f}; some-not-all = {some} (always {always}, never {never}); "
                 f"D1 pass & Kexec fail = {a}, reverse = {b}")
    # rank correlation K3 vs pass@1 and K1 vs pass@1
    def rk(x):
        o = np.argsort(np.argsort(x)).astype(float)
        for v in set(x):
            ix = [i for i, y in enumerate(x) if y == v]
            o[ix] = np.mean(o[ix])
        return o
    spearmanr = lambda a, b: (np.corrcoef(rk(a), rk(b))[0, 1],)  # noqa: E731
    P1 = [np.mean([np.mean(list(data[m]["D"][s].values())) for s in data[m]["ids"]]) for m in MODELS]
    for k in ("K1", "K3", "KE"):
        v = [np.mean([data[m][k].get(s, 0) for s in data[m]["ids"]]) for m in MODELS]
        L.append(f"- Spearman({k}, pass@1) over 7 agents = {spearmanr(v, P1)[0]:.2f}")
    # P(fail | K3 correct) (trial-1 and all runs)
    L += ["", "P(D@1 fails | K correct):", ""]
    for m in MODELS:
        d = data[m]
        r = []
        for k in ("K1", "K3", "KE"):
            ss = [s for s in d["ids"] if d[k].get(s, 0)]
            r.append(f"{k} {1 - np.mean([d['D'][s][1] for s in ss]):.2f} (n={len(ss)})")
        L.append(f"- {NAMES[m]}: " + ", ".join(r))
    # A. class x K
    L += ["", "## A. Failure class by knowledge (tasks failed in trial 1)", "",
          "| Model | n | v: n, K3=1 | k: n, K3=1 | e: n, K3=1 | v: K1=1 | k: K1=1 | e: K1=1 | k: Kexec=1 | e: Kexec=1 | K3=1 -> k or e? |", "|" + "---|" * 11]
    tot = {c: [0, 0, 0, 0, 0] for c in "vke"}
    for m in MODELS:
        d = data[m]
        row = [NAMES[m], str(len(d["f1"]))]
        cell = {}
        for c in "vke":
            ss = [s for s in d["f1"] if d["cls"][s] == c]
            n3 = sum(d["K3"].get(s, 0) for s in ss)
            n1 = sum(d["K1"].get(s, 0) for s in ss)
            ne = sum(d["KE"].get(s, 0) for s in ss)
            cell[c] = (len(ss), n3, n1, ne)
            for j, x in enumerate((len(ss), n3, n1, ne)):
                tot[c][j] += x
        row += [f"{cell[c][0]}, {cell[c][1]}" for c in "vke"] + [str(cell[c][2]) for c in "vke"] + [str(cell["k"][3]), str(cell["e"][3])]
        row.append("")
        L.append("| " + " | ".join(row) + " |")
    L.append("| all | " + str(sum(len(data[m]["f1"]) for m in MODELS)) + " | " + " | ".join(f"{tot[c][0]}, {tot[c][1]}" for c in "vke") + " | "
             + " | ".join(str(tot[c][2]) for c in "vke") + f" | {tot['k'][3]} | {tot['e'][3]} | |")
    L += ["", "Share of K3-correct among failed tasks by class (pooled; per-model median in brackets):", ""]
    for c in "vke":
        sh = [np.mean([data[m]["K3"].get(s, 0) for s in data[m]["f1"] if data[m]["cls"][s] == c]) for m in MODELS if any(data[m]["cls"][s] == c for s in data[m]["f1"])]
        L.append(f"- {c}: {tot[c][1]}/{tot[c][0]} = {tot[c][1] / tot[c][0]:.2f} [median over agents {np.median(sh):.2f}]; K1 {tot[c][2] / tot[c][0]:.2f}; Kexec {tot[c][3] / tot[c][0]:.2f}")
    # B. G/C/L
    L += ["", "## B. What failed runs violate, and claims", "",
          "| Model | failed runs | goal only | constraint (with or without goal) | collateral (with or without goal) | claimed success (of failed runs ended by submit or budget) | claimed success, share of failed runs |", "|" + "---|" * 7]
    ex = set(data[MODELS[0]]["ids"])
    for m in MODELS:
        d = data[m]
        fr = [r for r in d["runs"] if r.get("outcome") == "FAIL"]
        fcs = [failed_classes(r) for r in fr]
        go = sum(bool(f) and not (f & {"constraint-violation", "collateral-damage"}) for f in fcs)
        co = sum("constraint-violation" in f for f in fcs)
        cl = sum("collateral-damage" in f for f in fcs)
        fs = sum(K.classify(r, C.A.klass(r)) == "false-success" for r in fr)
        L.append(f"| {NAMES[m]} | {len(fr)} | {go} ({go / len(fr):.2f}) | {co} ({co / len(fr):.2f}) | {cl} ({cl / len(fr):.2f}) | {fs} | {fs / len(fr):.2f} |")
    # C. modes with CI
    L += ["", f"## C. Projected success [95% task bootstrap] and decision at theta = {THETA}", "",
          "| Model | Stratum | tasks | autonomous | retry | runbook | point decision | decision with CI |", "|---|---|---|---|---|---|---|---|"]
    short = ["autonomous", "retry", "runbook"]
    for m in MODELS:
        for g in ("platform", "workload"):
            n, pt, lo, hi = modes_boot(data[m], g)
            pd_ = next((short[j] for j in range(3) if pt[j] >= THETA), "not admissible")
            sure = next((short[j] for j in range(3) if lo[j] >= THETA), None)
            if sure:
                dec = sure if sure == pd_ else f"{sure} (point: {pd_})"
            elif any(hi[j] >= THETA for j in range(3)):
                dec = "indeterminate"
            else:
                dec = "not admissible"
            L.append(f"| {NAMES[m]} | {g} | {n} | " + " | ".join(f"{pt[j]:.2f} [{lo[j]:.2f}, {hi[j]:.2f}]" for j in range(3)) + f" | {pd_} | {dec} |")

    # E. appendix tables (LaTeX rows) and the checklist-gate test
    L += ["", "## E. Appendix rows", "", "K2 (K1, K2, K3):", ""]
    for m in MODELS:
        d = data[m]
        k2 = A.k_level(m, "diag")
        v = lambda k: np.mean([k.get(s, 0) for s in d["ids"]])  # noqa: E731
        L.append(f"{NAMES[m]} & {v(d['K1']):.4f} & {v(k2):.4f} & {v(d['K3']):.4f} \\\\")
    for name, fn in (("K3 x D@1", lambda d, s: d["D"][s][1]), ("Kexec x D@1", lambda d, s: d["D"][s][1]), ("K3 x D^3", lambda d, s: all(d["D"][s].get(t, 0) for t in (1, 2, 3)))):
        L += ["", name + ":", ""]
        for m in MODELS:
            d = data[m]
            c = [0, 0, 0, 0]
            for s in d["ids"]:
                k, y = bool((d["KE"] if name.startswith("Kexec") else d["K3"]).get(s, 0)), bool(fn(d, s))
                c[(0 if k and y else 1 if k else 2 if y else 3)] += 1
            L.append(f"{NAMES[m]} & " + " & ".join(map(str, c)) + " \\\\")
    L += ["", "2x2 (n, C+P+, C+P-, C-P+, C-P-):", ""]
    for m in MODELS:
        d = data[m]
        c = {(a, b): 0 for a in (0, 1) for b in (0, 1)}
        for s in d["f1"]:
            c[(int(T.maj(d["RR"][s])), int(T.maj(d["PL"][s])))] += 1
        L.append(f"{NAMES[m]} & {len(d['f1'])} & {c[(1, 1)]} & {c[(1, 0)]} & {c[(0, 1)]} & {c[(0, 0)]} \\\\")
    L += ["", "Checklist gate (llama-3.3-70b): control / gate / plan / plan+gate on D1-fail tasks, and on the persistent class:", ""]
    m = "llama-3.3-70b"
    d = data[m]
    GT, PGT = T.trials("dgate", m), T.trials("dplangate", m)
    for name, ss in (("all D1-fail", d["f1"]), ("persistent", [s for s in d["f1"] if d["cls"][s] == "e"])):
        ss = [s for s in ss if s in GT and s in PGT]
        L.append(f"- {name}: n={len(ss)} control {T.mean([T.mean(d['RR'][s]) for s in ss]):.3f} gate {T.mean([GT[s][0] for s in ss]):.3f} "
                 f"plan {T.mean([T.mean(d['PL'][s]) for s in ss]):.3f} plan+gate {T.mean([PGT[s][0] for s in ss]):.3f}")
    out = REPO / "results/tables" / (f"main-results-{162 - len(EXC)}.md" if MORE else "main-results.md" if MAIN158 else "main-results-162.md")
    out.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
