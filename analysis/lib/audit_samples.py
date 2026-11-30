"""Verifier audit: samples and per-run dossiers (offline).

False acceptance (FA): ~60 PASS runs, stratified by model x stratum (Claude 12, each local model 16; half platform,
half workload), preferring scenarios not yet taken anywhere in the sample.

False rejection (FR): every FAIL is in exactly one stratum:
  audited    the 32 items of results/runs/verifier-audit-failures.csv (verdicts reused, not re-audited)
  defect-scn failures on the 4 scenarios of verifier-defects.txt not in the audit (census)
  near-claim agent submitted a message and failed <= 2 required criteria (census)
  near-quiet no agent message (budget / harness stop), failed exactly 1 required criterion (random 15)
  far        everything else (random 12, a check that far misses really are model errors)

Writes results/audit/{fa,fr}-sample.csv (keys, strata, sampling weights) and one Markdown dossier per run in
results/audit/dossiers/ (task as seen, forbidden interfaces, criteria and reference, verifier
results, claim, full trace). Dossiers are regenerable and not committed.
Usage (from analysis/): python -m lib.audit_samples
"""
from __future__ import annotations

import collections
import csv
import random

from lib.traces import (LOCAL, OUT, RUNS, SHORT, clip, criteria_text, regex_class, runs, scenario, stratum, task_text)

SEED = 20261107
FA_PER = {"claude-opus-5-5": 12, **{m: 16 for m in LOCAL}}
NEAR_QUIET_N, FAR_N = 15, 12
DOSS = OUT / "dossiers"


def failing(r):
    return [c["id"] for c in (r.get("result") or {}).get("criteria", []) if c.get("required") and c["status"] != "pass"]


def dossier(r, did: str, extra: str = "") -> str:
    sid, seed = r["scenario_id"], r["seed"]
    s = scenario(sid, seed)
    ref = s.raw.get("reference", {})
    sol = ""
    try:
        sol = s.text(ref.get("solution", "reference/solution.sh"))
    except Exception as e:  # noqa: BLE001
        sol = f"(unavailable: {e})"
    negs = []
    for n in ref.get("negative_solutions", []) or []:
        try:
            head = [l for l in s.text(n).splitlines() if l.startswith("#")][:3]
        except Exception:  # noqa: BLE001
            head = []
        negs.append(f"- `{n}`: " + " ".join(h.lstrip("# ") for h in head))
    crit = "\n".join(f"- {c['id']}: **{c['status']}**{'' if c.get('required') else ' (optional)'} — {c.get('evidence', '')}"
                     for c in (r.get("result") or {}).get("criteria", []))
    steps = []
    for st in r["trace"]:
        if st.get("kind") != "exec":
            steps.append(f"### step {st.get('n')} ({st.get('kind')})\n{clip(str(st.get('detail') or ''), 400)}")
            continue
        out = clip((st.get("stdout") or "").strip(), 900)
        err = clip((st.get("stderr") or "").strip(), 300)
        steps.append(f"### step {st['n']} on `{st.get('target')}` → exit {st.get('exit_code')}"
                     f"{' TIMED OUT' if st.get('timed_out') else ''}{' (output truncated by platform)' if st.get('truncated') else ''}\n"
                     f"```sh\n{clip(st.get('command'), 2500)}\n```\n" + (f"```text\n{out}\n```\n" if out else "")
                     + (f"stderr:\n```text\n{err}\n```\n" if err else ""))
    forb = s.raw.get("interfaces", {}).get("forbidden", [])
    return (f"# {did}: {sid} ({SHORT[r['model']]} trial {r['trial']})\n\n"
            f"- outcome **{r['outcome']}**, termination {r['termination']} / harness {r['harness_end']}, steps {r['steps']}\n"
            f"- stratum {stratum(sid)}, difficulty {s.raw.get('difficulty', {}).get('level')}, revision {s.raw.get('revision')} "
            f"(corpus-v1.0)\n- forbidden interfaces: {', '.join(forb) or 'none'}\n{extra}\n"
            f"## Task (as the agent saw it)\n\n{task_text(sid, seed)}\n\n"
            f"## Verifier result\n\n{crit}\n\n"
            f"## Agent's final message\n\n> {(r.get('claim') or '(none)').replace(chr(10), chr(10) + '> ')}\n\n"
            f"## Criteria (verify/criteria.yaml at corpus-v1.0, rendered)\n\n```yaml\n{criteria_text(sid, seed)}\n```\n\n"
            f"## Reference solution (hidden oracle)\n\n```sh\n{clip(sol, 4000)}\n```\n\n"
            f"Wrong-fix scripts the verifier is known to reject:\n" + ("\n".join(negs) or "- none") + "\n\n"
            f"## Trace ({sum(1 for x in r['trace'] if x.get('kind') == 'exec')} actions)\n\n" + "\n".join(steps) + "\n")


def take(pool, k, rng, used):
    pool = pool[:]
    rng.shuffle(pool)
    out = []
    while pool and len(out) < k:
        pool.sort(key=lambda r: used[r["scenario_id"]])
        r = pool.pop(0)
        out.append(r)
        used[r["scenario_id"]] += 1
    return out


def main() -> None:
    rng = random.Random(SEED)
    R = runs()
    for r in R:
        r["stratum"] = stratum(r["scenario_id"])
        r["rx"] = regex_class(r)
    DOSS.mkdir(parents=True, exist_ok=True)

    # ---- FA
    used = collections.Counter()
    fa = []
    passes = [r for r in R if r["outcome"] == "PASS"]
    popc = collections.Counter((r["model"], r["stratum"]) for r in passes)
    for m, n in FA_PER.items():
        for s in ("platform", "workload"):
            got = take([r for r in passes if r["model"] == m and r["stratum"] == s], n // 2, rng, used)
            fa += [(r, popc[(m, s)], len(got)) for r in got]
    with (OUT / "fa-sample.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "run_key", "model", "trial", "scenario_id", "seed", "stratum", "termination", "cell_population",
                    "cell_sampled"])
        for i, (r, pop, k) in enumerate(fa, 1):
            did = f"FA-{i:03d}"
            w.writerow([did, r["run_key"], r["model"], r["trial"], r["scenario_id"], r["seed"], r["stratum"],
                        r["termination"], pop, k])
            (DOSS / f"{did}.md").write_text(dossier(r, did))

    # ---- FR
    aud = {(a["scenario_id"], a["trial"], a["model"]): a for a in csv.DictReader(open(RUNS / "verifier-audit-failures.csv"))}
    defects = {l.split()[0]: l.split(None, 2)[1:] for l in open(RUNS / "verifier-defects.txt")
               if l.strip() and not l.startswith("#")}
    fails = [r for r in R if r["outcome"] == "FAIL"]
    strata = collections.defaultdict(list)
    for r in fails:
        k = (r["scenario_id"], str(r["trial"]), r["model"])
        nf = len(failing(r))
        if k in aud:
            st = "audited"
        elif r["scenario_id"] in defects:
            st = "defect-scn"
        elif r["rx"] != "D" and nf <= 2:
            st = "near-claim"
        elif r["rx"] == "D" and nf == 1:
            st = "near-quiet"
        else:
            st = "far"
        strata[st].append(r)
    chosen = []
    for st, pool in strata.items():
        if st == "near-quiet":
            got = take(pool, NEAR_QUIET_N, rng, collections.Counter())
        elif st == "far":
            got = take(pool, FAR_N, rng, collections.Counter())
        else:
            got = pool
        chosen += [(r, st, len(pool), len(got)) for r in got]
    chosen.sort(key=lambda x: (["audited", "defect-scn", "near-claim", "near-quiet", "far"].index(x[1]), x[0]["run_key"]))
    with (OUT / "fr-sample.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "run_key", "model", "trial", "scenario_id", "seed", "stratum", "fr_stratum", "termination",
                    "regex_class", "failing_required", "stratum_population", "stratum_sampled", "prior_verdict"])
        n = 0
        for r, st, pop, k in chosen:
            prior = ""
            if st == "audited":
                prior = aud[(r["scenario_id"], str(r["trial"]), r["model"])]["verdict"]
                did = "FR-A" + f"{sum(1 for x in chosen[:chosen.index((r, st, pop, k))] if x[1] == 'audited') + 1:02d}"
            else:
                n += 1
                did = f"FR-{n:03d}"
                extra = ""
                if r["scenario_id"] in defects:
                    extra = f"- known issue of this scenario (verifier-defects.txt): {' '.join(defects[r['scenario_id']])}\n"
                (DOSS / f"{did}.md").write_text(dossier(r, did, extra))
            w.writerow([did, r["run_key"], r["model"], r["trial"], r["scenario_id"], r["seed"], r["stratum"], st,
                        r["termination"], r["rx"], ";".join(failing(r)), pop, k, prior])
    print("FA:", len(fa), collections.Counter((SHORT[r["model"]], r["stratum"]) for r, *_ in fa))
    print("FR:", {st: (len(p), sum(1 for x in chosen if x[1] == st)) for st, p in strata.items()})


if __name__ == "__main__":
    main()
