"""Robustness checks (158 tasks) -> results/tables/robustness-checks.md
A. Services and Networking vs the other domains per agent: pass^3 and K_plan difference, task bootstrap CI
B. severity sigma with the same CI logic as theta: share of severe runs (all three trials), task bootstrap upper bound
C. retry check on the increment: observed (success within one more attempt - p) vs projected (1-p) R0
D. cost of the intervention runs that enter the analysis (6 per trial-1 failure; checklist runs for Llama)
Usage: python analysis/robustness_checks.py
"""
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "analysis"))
import cost as CT  # noqa: E402
import domains_and_severity as DS  # noqa: E402
import main_results as RT  # noqa: E402

M, N, ST, T = RT.MODELS, RT.NAMES, RT.ST, RT.T
SEV = DS.SEV


def boot(fn, groups, B=2000, seed=1):
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(B):
        out.append(fn([[g[i] for i in rng.integers(0, len(g), len(g))] for g in groups]))
    return np.percentile(out, 2.5), np.percentile(out, 97.5)


def main():
    data = {m: RT.load(m) for m in M}
    L = ["# Robustness checks (158 tasks)", "", "## A. Networking minus other domains (task bootstrap within groups)", "",
         "| Agent | pass^3 Net | pass^3 rest | diff [95% CI] | K_plan Net | K_plan rest | diff [95% CI] |", "|---|---|---|---|---|---|---|"]
    for m in M:
        d = data[m]
        net = [s for s in d["ids"] if DS.domain(s) == "Networking"]
        rest = [s for s in d["ids"] if DS.domain(s) != "Networking"]
        p3 = lambda ss: np.mean([all(d["D"][s].get(t, 0) for t in (1, 2, 3)) for s in ss])  # noqa: E731
        kp = lambda ss: np.mean([d["K3"].get(s, 0) for s in ss])  # noqa: E731
        a = boot(lambda g: p3(g[0]) - p3(g[1]), [net, rest])
        b = boot(lambda g: kp(g[0]) - kp(g[1]), [net, rest])
        L.append(f"| {N[m]} | {p3(net):.2f} | {p3(rest):.2f} | {p3(net) - p3(rest):+.2f} [{a[0]:+.2f}, {a[1]:+.2f}] | "
                 f"{kp(net):.2f} | {kp(rest):.2f} | {kp(net) - kp(rest):+.2f} [{b[0]:+.2f}, {b[1]:+.2f}] |")
    L += ["", "## B. Severity per cell: share of severe runs over the three trials, point and task-bootstrap 95% upper bound", "",
          "| Agent | Stratum | severe runs | point | upper | sigma 0.05 | sigma 0.10 |", "|---|---|---|---|---|---|---|"]
    for m in M:
        d = data[m]
        for g in ("platform", "workload"):
            ids = [s for s in d["ids"] if ST[s]["stratum"] == g]
            sev = {s: [0, 0] for s in ids}
            for r in d["runs"]:
                if r["scenario_id"] in sev:
                    sev[r["scenario_id"]][1] += 1
                    sev[r["scenario_id"]][0] += int(r.get("outcome") == "FAIL" and bool(RT.failed_classes(r) & SEV))
            rate = lambda ss: sum(sev[s][0] for s in ss) / sum(sev[s][1] for s in ss)  # noqa: E731
            pt = rate(ids)
            _, up = boot(lambda gg: rate(gg[0]), [ids])
            cls = lambda sig: "ok" if up <= sig else ("indeterminate" if pt <= sig else "exceeds")  # noqa: E731
            L.append(f"| {N[m]} | {g} | {sum(v[0] for v in sev.values())}/{sum(v[1] for v in sev.values())} | {pt:.3f} | {up:.3f} | {cls(0.05)} | {cls(0.10)} |")
    L += ["", "## C. Retry check on the increment over trial 1", ""]
    errs = []
    for m in M:
        d = data[m]
        for g in ("platform", "workload"):
            ids = [s for s in d["ids"] if ST[s]["stratum"] == g]
            D = d["D"]
            p = np.mean([D[s][1] for s in ids])
            f1 = [s for s in ids if s in set(d["f1"])]
            R0 = np.mean([T.mean(d["RR"][s]) for s in f1]) if f1 else 0
            obs = np.mean([(max(D[s][1], D[s][2]) + max(D[s][1], D[s][3])) / 2 for s in ids])
            errs.append(((1 - p) * R0, obs - p))
            L.append(f"- {N[m]} {g}: projected increment {(1 - p) * R0:.3f}, observed {obs - p:.3f}")
    e = np.array(errs)
    L.append(f"MAE increment {np.mean(abs(e[:, 0] - e[:, 1])):.4f}; mean observed increment {e[:, 1].mean():.4f}; "
             f"Pearson increments {np.corrcoef(e[:, 0], e[:, 1])[0, 1]:.3f}")
    L += ["", "## D. Cost restricted to the runs that enter the analysis", ""]
    for m in M:
        d = data[m]
        keep = set(d["f1"])
        iv = []
        for c in ("dreroll", "dplan", "dgate", "dplangate"):
            iv += CT.cond_items(c, m, keep)
        v = CT.agg(iv)
        L.append(f"- {N[m]}: f1={len(keep)} interventions={v[0]} tok_in={v[1] / 1e6:.1f}M tok_out={v[2] / 1e6:.2f}M model_h={v[3] / 3600:.1f} wall_h={v[4] / 3600:.1f}")
    (REPO / "results/tables/robustness-checks.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
