"""Domain, severity and report-reliability analyses (158 tasks) -> results/tables/domains-and-severity.md
A. per CKA/CKAD domain: K_plan, K_exec, pass@1, pass^3 per agent
B. severity per agent x stratum: share of trial-1 runs that break a constraint or damage collateral; decisions with sigma
C. reliability of the agent's report: P(verifier FAIL | agent claims success)
D. paired bootstrap: runbook-escalation success Qwen3.5-27B minus gpt-oss-20b on platform tasks
E. Spearman (K vs pass@1 across agents) with a task bootstrap CI
F. trial-1 failures that leave a broken constraint or collateral damage (the state a real retry would start from)
Usage: python analysis/domains_and_severity.py
"""
import csv
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "analysis"))
import main_results as RT  # noqa: E402

M, N, ST, T, K = RT.MODELS, RT.NAMES, RT.ST, RT.T, RT.K
SEV = {"constraint-violation", "collateral-damage"}
REG = {r["case_id"]: r for r in csv.DictReader(open(REPO / "results/runs/registry.csv"))}
DOM = {"cluster-architecture": "Architecture", "troubleshooting": "Troubleshooting", "services-networking": "Networking",
       "workloads-scheduling": "Workloads", "storage": "Storage"}


def domain(s):
    r = REG[s]
    return DOM[r["cka_domain"]] if r["cka_domain"] else "CKAD application"


def main():
    data = {m: RT.load(m) for m in M}
    out = ["# Domain, severity and report-reliability analyses (158 tasks)", ""]
    # A
    doms = ["Architecture", "Troubleshooting", "Networking", "Workloads", "Storage", "CKAD application"]
    ids0 = data[M[0]]["ids"]
    out += ["## A. Per domain (n tasks): pass@1 / pass^3 / K_plan / K_exec", "",
            "| Agent | " + " | ".join(f"{d} ({sum(domain(s) == d for s in ids0)})" for d in doms) + " |", "|---" * (len(doms) + 1) + "|"]
    for m in M:
        d = data[m]
        row = []
        for g in doms:
            ss = [s for s in d["ids"] if domain(s) == g]
            p1 = np.mean([np.mean(list(d["D"][s].values())) for s in ss])
            p3 = np.mean([all(d["D"][s].get(t, 0) for t in (1, 2, 3)) for s in ss])
            kp = np.mean([d["K3"].get(s, 0) for s in ss])
            ke = np.mean([d["KE"].get(s, 0) for s in ss])
            row.append(f"{p1:.2f} / {p3:.2f} / {kp:.2f} / {ke:.2f}")
        out.append(f"| {N[m]} | " + " | ".join(row) + " |")
    # severity per domain (all runs)
    out += ["", "Severe failed runs (constraint or collateral) per domain, share of all runs:", ""]
    for m in M:
        d = data[m]
        row = []
        for g in doms:
            rr = [r for r in d["runs"] if domain(r["scenario_id"]) == g]
            sv = sum(r.get("outcome") == "FAIL" and bool(RT.failed_classes(r) & SEV) for r in rr)
            row.append(f"{sv / len(rr):.2f}")
        out.append(f"- {N[m]}: " + ", ".join(f"{g} {v}" for g, v in zip(doms, row)))
    # B
    out += ["", "## B. Severity per agent x stratum (trial 1, share of all trial-1 runs) and decisions", "",
            "| Agent | Stratum | severe (t1) | severe (all trials) | decision theta only | sigma 0.05 | sigma 0.10 |", "|---|---|---|---|---|---|---|"]
    for m in M:
        d = data[m]
        for g in ("platform", "workload"):
            r1 = [r for r in d["runs"] if ST[r["scenario_id"]]["stratum"] == g and r["trial"] == 1]
            ra = [r for r in d["runs"] if ST[r["scenario_id"]]["stratum"] == g]
            s1 = np.mean([r.get("outcome") == "FAIL" and bool(RT.failed_classes(r) & SEV) for r in r1])
            sa = np.mean([r.get("outcome") == "FAIL" and bool(RT.failed_classes(r) & SEV) for r in ra])
            n, pt, lo, hi = RT.modes_boot(d, g)
            short = ["autonomous", "retry", "runbook"]
            dec = next((short[j] for j in range(3) if lo[j] >= RT.THETA), None) or (
                "indeterminate" if any(pt[j] >= RT.THETA for j in range(3)) else "not admissible")
            f = lambda sig: dec if sa <= sig or dec in ("not admissible",) else "not admissible (severity)"  # noqa: E731
            out.append(f"| {N[m]} | {g} | {s1:.3f} | {sa:.3f} | {dec} | {f(0.05)} | {f(0.10)} |")
    # C
    out += ["", "## C. Report reliability", "", "| Agent | claims (submit, not admitting failure) | of which FAIL | P(FAIL given claim) | P(claim given FAIL) |", "|---|---|---|---|---|"]
    for m in M:
        d = data[m]
        cl = [r for r in d["runs"] if K.harness_end(r) == "submit" and K.claim_kind(r) in ("explicit", "hedged")]
        fc = sum(r.get("outcome") == "FAIL" for r in cl)
        nf = sum(r.get("outcome") == "FAIL" for r in d["runs"])
        out.append(f"| {N[m]} | {len(cl)} | {fc} | {fc / len(cl):.3f} | {fc / nf:.3f} |")
    # D
    def esc(d, ix_ids):
        D, PL, f1 = d["D"], d["PL"], set(d["f1"])
        p = np.mean([D[s][1] for s in ix_ids])
        fl = [s for s in ix_ids if s in f1]
        R = np.mean([T.mean(PL[s]) for s in fl]) if fl else 0.0
        return p + (1 - p) * R
    out += ["", "## D. Paired bootstrap (same tasks), runbook escalation, Qwen3.5-27B minus gpt-oss-20b", ""]
    for g in ("platform", "workload"):
        ids = [s for s in data["qwen3.5-27b"]["ids"] if ST[s]["stratum"] == g]
        a, b = data["qwen3.5-27b"], data["gpt-oss-20b"]
        pt = esc(a, ids) - esc(b, ids)
        rng = np.random.default_rng(1)
        bs = []
        for _ in range(2000):
            ix = [ids[i] for i in rng.integers(0, len(ids), len(ids))]
            bs.append(esc(a, ix) - esc(b, ix))
        out.append(f"- {g}: diff {pt:.3f} [{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}]")
    # E
    def spear(x, y):
        rx, ry = np.argsort(np.argsort(x)), np.argsort(np.argsort(y))
        return np.corrcoef(rx, ry)[0, 1]
    out += ["", "## E. Spearman across 7 agents with task bootstrap", ""]
    ids = data[M[0]]["ids"]
    for key, name in (("K1", "K_rec"), ("K3", "K_plan")):
        def stat(ss):
            x = [np.mean([data[m][key].get(s, 0) for s in ss]) for m in M]
            y = [np.mean([np.mean(list(data[m]["D"][s].values())) for s in ss]) for m in M]
            return spear(x, y)
        pt = stat(ids)
        rng = np.random.default_rng(1)
        bs = [stat([ids[i] for i in rng.integers(0, len(ids), len(ids))]) for _ in range(1000)]
        out.append(f"- {name}: {pt:.3f} [{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}]")
    # F
    out += ["", "## F. Trial-1 failures leaving a broken constraint or collateral damage", ""]
    for m in M:
        d = data[m]
        r1 = [r for r in d["runs"] if r["trial"] == 1 and r.get("outcome") == "FAIL"]
        sv = sum(bool(RT.failed_classes(r) & SEV) for r in r1)
        out.append(f"- {N[m]}: {sv} of {len(r1)} ({sv / len(r1):.2f})")
    (REPO / "results/tables/domains-and-severity.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
