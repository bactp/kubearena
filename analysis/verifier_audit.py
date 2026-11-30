"""Verifier audit: false-rejection estimate (failed runs, stratified) and false-acceptance count (sampled passed runs).
Reads the audit labels in results/audit/ and the runs in results/runs/."""
import csv, collections
from lib.traces import runs, regex_class, LOCAL
import lib.audit_samples as B
EXC = {l.split()[0] for l in open("results/runs/verifier-defects.txt") if l.strip() and not l.startswith("#")}
aud = {(a["scenario_id"], a["trial"], a["model"]) for a in csv.DictReader(open("results/runs/verifier-audit-failures.csv"))}
R = runs()
for r in R: r["rx"] = regex_class(r)
def fst(r):
    k = (r["scenario_id"], str(r["trial"]), r["model"]); nf = len(B.failing(r))
    if k in aud: return "audited"
    if r["scenario_id"] in EXC: return "defect-scn"
    if r["rx"] != "D" and nf <= 2: return "near-claim"
    if r["rx"] == "D" and nf == 1: return "near-quiet"
    return "far"
fr = list(csv.DictReader(open("results/audit/fr-audit.csv")))
fa = list(csv.DictReader(open("results/audit/fa-audit.csv")))
for name, keep in (("all4+162", lambda r: True), ("local+158", lambda r: r["model"] in LOCAL and r["scenario_id"] not in EXC), ("all4+158", lambda r: r["scenario_id"] not in EXC)):
    fails = [r for r in R if r["outcome"] == "FAIL" and keep(r)]
    pop = collections.Counter(fst(r) for r in fails)
    est = 0
    for st, n in pop.items():
        rows = [x for x in fr if x["fr_stratum"] == st and keep(x)]
        bad = sum(x["verdict"] in ("verifier-defect", "task-ambiguity") for x in rows)
        est += n * bad / len(rows) if rows else 0
        print(" ", name, st, n, len(rows), bad)
    fax = [x for x in fa if keep(x)]
    print(name, "fails", len(fails), "FR est", round(est, 1), round(100 * est / len(fails), 1), "% | FA", sum(x["verdict"] == "verifier-gap" for x in fax), "/", len(fax), collections.Counter(x["model"] for x in fax))
