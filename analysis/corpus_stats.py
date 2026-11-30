"""Corpus numbers of the paper (Task Corpus subsection and Table tab:corpus), recomputed from scenarios/.

Reads only: scenarios/tasks-158.txt, scenarios/<id>/{scenario.yaml,verify/criteria.yaml,reference/wrong-*.sh}, and two
small tables that hold facts not stored in scenario files:
  results/runs/strata-v1.0.tsv  platform/workload stratum of each task (hand-assigned rule per row)
  results/runs/registry.csv     reset kind (api vs vm) and self-test runs/passes per task (export of the corpus)
Run from the repository root: python analysis/corpus_stats.py
"""
import collections, csv, glob, re
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
TASKS = (ROOT / "scenarios/tasks-158.txt").read_text().split()
WEIGHT = {"cluster-architecture": 25, "troubleshooting": 30, "services-networking": 20, "workloads-scheduling": 15,
          "storage": 10, "design-build": 20, "deployment": 20, "observability-maintenance": 15,
          "environment-config-security": 25}
CKA = ["cluster-architecture", "troubleshooting", "services-networking", "workloads-scheduling", "storage"]
CKAD = ["design-build", "deployment", "observability-maintenance", "environment-config-security"]
NAME = {"cluster-architecture": "Cluster Architecture, Installation and Configuration", "troubleshooting": "Troubleshooting",
        "services-networking": "Services and Networking", "workloads-scheduling": "Workloads and Scheduling",
        "storage": "Storage", "design-build": "Application Design and Build", "deployment": "Application Deployment",
        "observability-maintenance": "Application Observability and Maintenance",
        "environment-config-security": "Application Environment, Configuration and Security"}


def load_templated(p):  # criteria contain {{param}} placeholders that are not valid YAML flow keys
    return yaml.safe_load(re.sub(r"\{\{.*?\}\}", "X", p.read_text()))


def tsv(p, key, delim):
    return {r[key]: r for r in csv.DictReader(open(ROOT / p), delimiter=delim)}


strata = tsv("results/runs/strata-v1.0.tsv", "scenario_id", "\t")
reg = tsv("results/runs/registry.csv", "case_id", ",")

dom = {}        # task -> (curriculum, domain), CKA first, CKAD only for tasks without a CKA domain
ncrit, nwrong = {}, 0
for t in TASKS:
    d = yaml.safe_load((ROOT / f"scenarios/{t}/scenario.yaml").read_text())
    cka, ckad = d["profiles"]["cka"], d["profiles"]["ckad"]
    if cka.get("enabled"):
        dom[t] = ("CKA", cka["domain"])
    else:
        assert ckad.get("enabled"), t
        dom[t] = ("CKAD", ckad["domain"])
    ncrit[t] = len(load_templated(ROOT / f"scenarios/{t}/verify/criteria.yaml")["criteria"])
    nwrong += len(glob.glob(str(ROOT / f"scenarios/{t}/reference/wrong-*.sh")))

# CKAD domain for tasks without a CKA domain: the task's own ckad profile domain (21 tasks)
ckad_dom_21 = collections.Counter(d for t, (c, d) in dom.items() if c == "CKAD")
stratum = collections.Counter(strata[t]["stratum"] for t in TASKS)
reset = collections.Counter(reg[t]["reset_kind"] for t in TASKS)
selftest_runs = sum(int(reg[t]["validation_runs"]) for t in TASKS)
selftest_pass = sum(int(reg[t]["validation_passes"]) for t in TASKS)
counts = list(ncrit.values())

L = ["# Corpus statistics (158 tasks)", "",
     "| Item | Value | Paper |", "|---|---|---|",
     f"| Tasks | {len(TASKS)} | 158 |",
     f"| Platform / workload | {stratum['platform']} / {stratum['workload']} | 74 / 84 |",
     f"| Object-level (API reset) / node-level (VM reset) | {reset['api']} / {reset['vm']} | 91 / 67 |",
     f"| Tasks without a CKA domain (mapped to CKAD) | {sum(ckad_dom_21.values())} | 21 |",
     f"| State criteria per task (min-max) | {min(counts)}-{max(counts)} | 2-19 |",
     f"| State criteria in total | {sum(counts)} | 1,183 |",
     f"| Self-test runs / passing | {selftest_runs} / {selftest_pass} | 388 / 388 |",
     f"| Wrong-fix scripts (reference/wrong-*.sh) | {nwrong} | 403 |", "",
     "## Table tab:corpus", "", "| Domain | Weight | Tasks | Platf. | Workl. |", "|---|---:|---:|---:|---:|"]
for title, doms, cur in (("CKA curriculum", CKA, "CKA"), ("CKAD curriculum (tasks without a CKA domain)", CKAD, "CKAD")):
    L.append(f"| *{title}* | | | | |")
    for k in doms:
        ts = [t for t in TASKS if dom[t] == (cur, k)]
        s = collections.Counter(strata[t]["stratum"] for t in ts)
        L.append(f"| {NAME[k]} | {WEIGHT[k]}% | {len(ts)} | {s['platform']} | {s['workload']} |")
L.append(f"| Total | | {len(TASKS)} | {stratum['platform']} | {stratum['workload']} |")
print("\n".join(L))
