#!/usr/bin/env python3
r"""Analysis of the agent runs (experiments/run_agents.py): results/runs/<model>/t<trial>.json.

Library module of the paper analyses (merge, regrade, failure class, validity helpers); it also runs as a standalone report:

  python analysis/lib/runs.py                       # every model directory with t*.json
  python analysis/lib/runs.py qwen3.5-27b gpt-oss-20b --out report.md
  python analysis/lib/runs.py --json numbers.json
  python analysis/lib/runs.py --cases results/runs/corpus-v1.0.txt --defects results/runs/verifier-defects.txt

Sub-runs per model are merged per (scenario, trial) in this order: <model>/delta (scenarios changed or added after
the first pass over the corpus), then <model>/fixed (scenarios re-run after a verifier/fixture fix). --defects lists
known verifier defects: the summary is given for all cases as graded and without those cases.

Unit of analysis: (case, trial). Items graded INVALID or ended by the harness/platform rather than the model
(harness_error:*, api_error:*, resumed_graded_as_is) are environment/harness errors: reported, excluded from pass rates,
never counted as FAIL. They are re-run with `run_agents.py redo`.

Regrade of k8s.can_i (a verifier bug; the platform that graded these runs still had the old code):
`kubectl auth can-i` answering "no - RBAC: role ... not found" was raised as an error ("auth can-i unusable: rc=N no
- ..."), so the item was graded INVALID instead of FAIL. For every criterion whose status is error and whose evidence
matches /^auth can-i unusable: rc=\d+ (yes|no)\b/, the answer is that word and status = pass if (answer == yes) ==
(expect == allow) else fail, with expect read from the scenario's verify/criteria.yaml (by criterion id). The item
outcome is then recomputed with the platform rule (kubearena.verifier.Verifier.outcome): any criterion still error ->
INVALID, else PASS if every required criterion passes, else FAIL. The platform's outcome is kept as outcome_platform
and the regraded criteria are marked regraded: true. Counts per model and trial are reported.

Metrics per model:
  pass@1      mean over cases of the per-case pass rate over its valid trials; 95% bootstrap CI resampling cases
  pass^k      share of cases passed in all k trials (cases with k valid trials); pass@k: passed in at least one.
              Trial t runs seed 20261010+t, so the k trials are k seeded instances of the task (different parameters),
              not only k samples of the same instance
  breakdown   pass@1 by profile (CKA / CKAD; a case enabled in both counts in both), domain, difficulty, topology
  efficiency  steps, model calls, tokens in/out, wall seconds (all valid items; also PASS-only steps)
  rates       invalid-action rate (malformed replies / model calls; and share of items with any), budget-exhaustion
              rate (budget_steps / budget_seconds), declared-success-but-failed rate (submitted by the model, FAIL),
              environment/harness-error rate
Failure taxonomy (every non-PASS item gets exactly one class):
  env           INVALID (invalid_setup, session_lost) or platform API error
  harness       the model endpoint failed / the runner was restarted (harness_error:*, resumed_graded_as_is, or no agent
                stats at all: the platform closed the task at its deadline while no agent process drove it)
  protocol      invalid action: the model kept sending malformed replies / invalid tool calls
                (too_many_malformed_replies). A model failure (FAIL), never redone
  budget        step or time budget exhausted (budget_steps, budget_seconds)
  wrong-submit  the model declared success, the verifier failed it (declared-success-but-failed)
  other         anything else (should be empty; listed for manual review)
with example traces (last commands and the failed criteria) from results/runs/<model>/traces/.
"""
from __future__ import annotations

import argparse, csv, gzip, json, random, re, statistics, sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RUNS = REPO / "results" / "runs"
CLASSES = ["env", "harness", "protocol", "refusal", "budget", "wrong-submit", "other"]
ERROR_CLASSES = ("env", "harness")


# ---- inputs ----------------------------------------------------------------------------------------------------------
def case_meta(sid: str, cache: dict = {}) -> dict:
    if sid not in cache:
        raw = yaml.safe_load(re.sub(r"\{\{.*?\}\}", "X", (REPO / "scenarios" / sid / "scenario.yaml").read_text()))
        prof = {p: v for p, v in (raw.get("profiles") or {}).items() if v and v.get("enabled")}
        cache[sid] = {"profiles": sorted(prof), "domains": sorted(f"{p}:{v.get('domain')}" for p, v in prof.items()),
                      "difficulty": raw["difficulty"]["level"],
                      "workers": int(raw["backend"]["topology"].get("workers", 0) or 0),
                      "ha": int(raw["backend"]["topology"].get("control_planes", 1) or 1) > 1}
    return cache[sid]


def load_model(d: Path, delta: "Path | list | None" = None, cases: set | None = None) -> dict:
    """trial -> merged run. `delta`: one sub-run directory or a list applied in order (e.g. delta = scenarios changed
    or added after the first pass, then fixed = scenarios re-run after a verifier fix, run_agents.py --tag <name>); each
    one's items replace the earlier items per (scenario, trial). With `cases` (the case list), items of other
    scenarios (removed from the corpus) are dropped."""
    trials = {}
    for f in sorted(d.glob("t*.json")):
        m = re.fullmatch(r"t(\d+)\.json", f.name)
        if m:
            trials[int(m.group(1))] = json.loads(f.read_text())
    for sub in ([delta] if isinstance(delta, Path) else delta or []):
        if not sub.is_dir():
            continue
        for t, dd in load_model(sub).items():
            base = trials.setdefault(t, {**dd, "items": []})
            new = {i["scenario_id"] for i in dd["items"]}
            base["items"] = [i for i in base["items"] if i["scenario_id"] not in new] + \
                            [{**i, "part": f"{sub.name}/{i.get('part')}"} for i in dd["items"]]
            base["complete"] = bool(base.get("complete")) and bool(dd.get("complete"))
            base["agent_digests"] = sorted(set(base.get("agent_digests", [])) | set(dd.get("agent_digests", [])))
            base["replaced"] = base.get("replaced", []) + dd.get("replaced", [])
    for dd in trials.values():
        restore_model_ended(dd)
        dd["regraded"] = sorted(i["scenario_id"] for i in dd["items"] if regrade(i))
        for i in dd.get("replaced", []):
            regrade(i)
        dd["pass_harness_ended"] = sorted(i["scenario_id"] for i in dd["items"] if pass_harness_ended(i))
    if cases is not None:
        for dd in trials.values():
            dd["items"] = [i for i in dd["items"] if i["scenario_id"] in cases]
            missing = cases - {i["scenario_id"] for i in dd["items"]}
            dd["missing"] = sorted(missing)
            if missing:
                dd["complete"] = False
    return trials


def load_traces(d: Path) -> dict:
    """(scenario, trial) -> trace item (with 'trace' list), from traces/t<trial>-<part>.json.gz."""
    out = {}
    for f in sorted((d / "traces").glob("t*-*.json.gz")):
        t = int(re.match(r"t(\d+)-", f.name).group(1))
        for it in json.loads(gzip.decompress(f.read_bytes())):
            out[(it["scenario_id"], t, it.get("session_id"))] = it
    return out


# ---- can-i regrade -------------------------------------------------------------------------------------------------------------------------
CANI = re.compile(r"^auth can-i unusable: rc=\d+ (yes|no)\b")
# Platform redeploy that includes the fix: items that ended at or after this are graded by
# the fixed verifier and are never regraded.
CANI_FIXED_AT = "2026-10-29T03:57:02Z"


def cani_expect(sid: str, cache: dict = {}) -> dict:
    if sid not in cache:
        f = REPO / "scenarios" / sid / "verify" / "criteria.yaml"
        doc = yaml.safe_load(re.sub(r"\{\{.*?\}\}", "X", f.read_text())) if f.exists() else {}
        cache[sid] = {c["id"]: c["check"].get("expect") for c in (doc or {}).get("criteria", [])
                      if isinstance(c.get("check"), dict) and c["check"].get("type") == "k8s.can_i"}
    return cache[sid]


def regrade(it: dict) -> bool:
    """Apply the can-i regrade in place to items graded before CANI_FIXED_AT; True if any criterion was regraded."""
    if str(it.get("ended_at") or "") >= CANI_FIXED_AT:
        return False
    res = it.get("result") or {}
    crit = res.get("criteria") or []
    exp, changed = None, False
    for c in crit:
        m = CANI.match(str(c.get("evidence", ""))) if c.get("status") == "error" else None
        if not m:
            continue
        exp = exp if exp is not None else cani_expect(it["scenario_id"])
        if exp.get(c["id"]) not in ("allow", "deny"):
            continue
        c["status_platform"], c["regraded"] = c["status"], True
        c["status"] = "pass" if (m.group(1) == "yes") == (exp[c["id"]] == "allow") else "fail"
        changed = True
    if changed:
        it["outcome_platform"] = it.get("outcome")
        it["outcome"] = "INVALID" if any(c.get("status") == "error" for c in crit) else \
            "PASS" if all(c.get("status") == "pass" for c in crit if c.get("required", True)) else "FAIL"
        res["outcome"] = it["outcome"]
    return changed


# ---- harness-ended model failures (coordinator decision 2026-10-29) ---------------------------------------------------
# The H0 harness ends a task when the model sends too many malformed replies, or when the agent API refuses its command
# (invalid_request: empty, over 60000 characters, unknown target). The platform then grades the cluster as it stands.
# The outcome is always the verifier's (the benchmark grades cluster state): PASS stands, and a FAIL is classed
# protocol / invalid action. These items are never re-run. "PASS but ended by the harness cap" is reported apart.
MODEL_ENDED = ("too_many_malformed_replies", "api_error:invalid_request")


def refused(it: dict) -> bool:
    """A refusal by the model provider (models.py raises ModelError("refusal: ...")): a model outcome, never redone."""
    h = it.get("harness") or {}
    return str(h.get("ended", "")) == "harness_error:ModelError" and str(h.get("error", "")).startswith("refusal:")


def model_ended(it: dict) -> bool:
    return ended(it) in MODEL_ENDED or refused(it)


def restore_model_ended(dd: dict) -> None:
    """If a model-ended item was re-run anyway (by a runner started before the rule), put the original back."""
    keep = {}
    for r in dd.get("replaced", []):
        if model_ended(r):
            keep.setdefault(r["scenario_id"], r)
    if not keep:
        return
    out, back = [], []
    for i in dd["items"]:
        if i["scenario_id"] in keep and not model_ended(i):
            back.append(i)
            out.append(keep[i["scenario_id"]])
        else:
            out.append(i)
    dd["items"] = out
    dd["replaced"] = [r for r in dd["replaced"] if r not in keep.values()] + back


def pass_harness_ended(it: dict) -> bool:
    return model_ended(it) and it.get("outcome") == "PASS"


def harness_ended(it: dict) -> bool:
    return model_ended(it)


# ---- classification ----------------------------------------------------------------------------------------------
def ended(it: dict) -> str:
    return str((it.get("harness") or {}).get("ended") or "")


def klass(it: dict) -> str | None:
    """None for PASS, else one failure class."""
    if it.get("outcome") == "PASS":
        return None
    e, term = ended(it), it.get("termination") or ""
    if refused(it) and it.get("outcome") != "INVALID":
        return "refusal"            # the provider refused the request: a model outcome (coordinator rule 2026-10-29)
    if e in MODEL_ENDED and it.get("outcome") != "INVALID":
        return "protocol"           # invalid action: malformed replies or a command the agent API refused
    if it.get("outcome") == "INVALID" or e.startswith("api_error"):
        return "env"
    if e.startswith("harness_error") or e == "resumed_graded_as_is" or not it.get("harness"):
        return "harness"            # no agent stats: closed by the platform while no agent process drove the task
    if term in ("budget_steps", "budget_seconds") or e == "budget":
        return "budget"
    if term == "submitted" and e == "submit" and not (it.get("claim") or "").startswith("harness:"):
        return "wrong-submit"
    return "other"


def valid(it: dict) -> bool:
    return it.get("outcome") in ("PASS", "FAIL") and klass(it) not in ERROR_CLASSES


# ---- statistics ----------------------------------------------------------------------------------------------------
def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else float("nan")


def boot(per_case: list[float], n: int = 10000, seed: int = 1) -> tuple[float, float]:
    if not per_case:
        return float("nan"), float("nan")
    r = random.Random(seed)
    k = len(per_case)
    ms = sorted(sum(per_case[r.randrange(k)] for _ in range(k)) / k for _ in range(n))
    return ms[int(0.025 * n)], ms[int(0.975 * n) - 1]


def per_case_rates(items: list[dict]) -> dict[str, list[int]]:
    by = defaultdict(list)
    for it in items:
        if valid(it):
            by[it["scenario_id"]].append(1 if it["outcome"] == "PASS" else 0)
    return by


def pass_stats(items: list[dict], k: int) -> dict:
    by = per_case_rates(items)
    pc = [mean(v) for v in by.values()]
    lo, hi = boot(pc)
    full = [v for v in by.values() if len(v) >= k]
    return {"cases": len(by), "items": sum(len(v) for v in by.values()), "pass1": mean(pc), "ci": [lo, hi],
            "passk_all": mean(all(v) for v in full) if full else float("nan"),
            "passk_any": mean(any(v) for v in full) if full else float("nan"), "k_cases": len(full)}


def f(x, nd=2):
    return "–" if x != x else f"{x:.{nd}f}"


# ---- report ----------------------------------------------------------------------------------------------------------
def analyse(name: str, trials: dict, traces: dict, examples: int) -> tuple[list[str], dict]:
    items = [{**it, "trial": t} for t, d in sorted(trials.items()) for it in d["items"]]
    k = len(trials)
    L = [f"## {name}", ""]
    inc = [t for t, d in trials.items() if not d.get("complete")]
    digests = sorted({x for d in trials.values() for x in d.get("agent_digests", [])})
    miss = sorted({m for d in trials.values() for m in d.get("missing", [])})
    if miss:
        L.append(f"Cases of the case list without a result in some trial ({len(miss)}): {', '.join(miss[:20])}")
    L.append(f"Trials: {sorted(trials)} ({'incomplete: ' + str(inc) if inc else 'all complete'}); items: {len(items)}; "
             f"agent code digests: {', '.join(digests) or '–'}" + (" **(more than one: protocol code changed)**"
                                                                    if len(digests) > 1 else ""))
    rg = {t: d.get("regraded", []) for t, d in sorted(trials.items())}
    L.append("can-i regrade (afea48e): " + "; ".join(f"t{t} {len(v)}" + (f" ({', '.join(v)})" if v else "")
                                                  for t, v in rg.items()))
    me = {t: d.get("pass_harness_ended", []) for t, d in sorted(trials.items())}
    L.append("PASS but ended by the harness cap (malformed replies / refused command; verifier outcome kept): " +
             "; ".join(f"t{t} {len(v)}" + (f" ({', '.join(v)})" if v else "") for t, v in me.items()))
    replaced = sum(len(d.get("replaced", [])) for d in trials.values())
    if replaced:
        L.append(f"Re-run after harness/env errors (latest attempt kept): {replaced} item(s).")
    L.append("")
    s = pass_stats(items, k)
    J = {"model": name, "trials": sorted(trials), "overall": s, "pass_harness_ended": sum(len(v) for v in me.values()),
         "regraded": {t: d.get("regraded", []) for t, d in trials.items()}}
    L += ["| Cases | Valid items | pass@1 | 95% CI (cases) | " + f"pass^{k} | pass@{k} (any) |", "|---|---|---|---|---|---|",
          f"| {s['cases']} | {s['items']} | {f(s['pass1'])} | [{f(s['ci'][0])}, {f(s['ci'][1])}] | "
          f"{f(s['passk_all'])} | {f(s['passk_any'])} |", ""]
    rf = Counter(i["trial"] for i in items if refused(i))
    J["refusals"] = sum(rf.values())
    L += [f"Refusals by the model provider (class refusal, never re-run; verifier outcome kept): {sum(rf.values())}"
          + (" (" + ", ".join(f"t{t} {c}" for t, c in sorted(rf.items())) + ")" if rf else ""), ""]
    he = [i for i in items if harness_ended(i)]
    s2 = pass_stats([i for i in items if not harness_ended(i)], k)
    J["sensitivity_excl_harness_ended"] = {**s2, "excluded_items": len(he)}
    L += [f"Sensitivity, excluding the {len(he)} harness-ended items (malformed-reply cap, refused command, refusal): pass@1 "
          f"{f(s2['pass1'])} [{f(s2['ci'][0])}, {f(s2['ci'][1])}], pass^{k} {f(s2['passk_all'])} ({s2['cases']} cases)", ""]
    if k > 1:
        L += ["Per trial: " + ", ".join(f"t{t} {f(pass_stats([i for i in items if i['trial'] == t], 1)['pass1'])}"
                                         for t in sorted(trials)), ""]

    # breakdowns
    J["by"] = {}
    for dim, keyf in (("profile", lambda m: m["profiles"]), ("domain", lambda m: m["domains"]),
                      ("difficulty", lambda m: [f"L{m['difficulty']}"]),
                      ("topology", lambda m: ["ha" if m["ha"] else "workers" if m["workers"] else "single-node"])):
        groups = defaultdict(list)
        for it in items:
            for g in keyf(case_meta(it["scenario_id"])):
                groups[g].append(it)
        L += [f"| {dim} | Cases | pass@1 | 95% CI | pass^{k} |", "|---|---|---|---|---|"]
        J["by"][dim] = {}
        for g in sorted(groups):
            gs = pass_stats(groups[g], k)
            J["by"][dim][g] = gs
            L.append(f"| {g} | {gs['cases']} | {f(gs['pass1'])} | [{f(gs['ci'][0])}, {f(gs['ci'][1])}] | {f(gs['passk_all'])} |")
        L.append("")

    # efficiency and rates
    v = [i for i in items if valid(i)]
    h = [i.get("harness") or {} for i in v]
    calls = sum(x.get("model_calls", 0) for x in h)
    mal = sum(x.get("malformed", 0) for x in h)
    cls = Counter(klass(i) for i in items)
    nall = len(items)
    rates = {
        "steps": mean(i["steps"] for i in v), "steps_pass": mean(i["steps"] for i in v if i["outcome"] == "PASS"),
        "steps_fail": mean(i["steps"] for i in v if i["outcome"] == "FAIL"),
        "model_calls": mean(x.get("model_calls", 0) for x in h),
        "tokens_in": mean(x.get("tokens_in", 0) for x in h), "tokens_out": mean(x.get("tokens_out", 0) for x in h),
        "seconds": mean(i.get("seconds") or 0 for i in v),
        "seconds_median": statistics.median([i.get("seconds") or 0 for i in v]) if v else float("nan"),
        "invalid_action_rate": mal / calls if calls else float("nan"),
        "items_with_invalid_action": mean(1 if x.get("malformed", 0) else 0 for x in h),
        "budget_exhaustion_rate": cls["budget"] / len(v) if v else float("nan"),
        "declared_success_but_failed_rate": cls["wrong-submit"] / len(v) if v else float("nan"),
        "declared_success_but_failed_of_submits": cls["wrong-submit"] / max(1, sum(1 for i in v if ended(i) == "submit")),
        "env_harness_error_rate": (cls["env"] + cls["harness"]) / nall if nall else float("nan"),
    }
    J["rates"], J["classes"] = rates, dict(cls)
    L += ["| Steps (all / PASS / FAIL) | Model calls | Tokens in / out | Seconds (mean / median) | Invalid-action rate "
          "(per call / items with any) | Budget exhaustion | Declared success but failed (of valid / of submits) | "
          "Env+harness errors |", "|---|---|---|---|---|---|---|---|",
          f"| {f(rates['steps'], 1)} / {f(rates['steps_pass'], 1)} / {f(rates['steps_fail'], 1)} | {f(rates['model_calls'], 1)} "
          f"| {f(rates['tokens_in'], 0)} / {f(rates['tokens_out'], 0)} | {f(rates['seconds'], 0)} / {f(rates['seconds_median'], 0)} "
          f"| {f(rates['invalid_action_rate'], 3)} / {f(rates['items_with_invalid_action'])} | {f(rates['budget_exhaustion_rate'])} "
          f"| {f(rates['declared_success_but_failed_rate'])} / {f(rates['declared_success_but_failed_of_submits'])} "
          f"| {f(rates['env_harness_error_rate'])} ({cls['env'] + cls['harness']}) |", ""]

    # taxonomy
    L += ["Failure taxonomy (non-PASS items):", "", "| Class | Items | Share of non-PASS |", "|---|---|---|"]
    nonpass = sum(n for c, n in cls.items() if c)
    for c in CLASSES:
        L.append(f"| {c} | {cls[c]} | {f(cls[c] / nonpass) if nonpass else '–'} |")
    L.append("")
    J["failures"] = []
    for c in CLASSES:
        bad = sorted((i for i in items if klass(i) == c), key=lambda i: (i["scenario_id"], i["trial"]))
        if not bad:
            continue
        L.append(f"### {name}: {c} ({len(bad)})")
        L.append("")
        L.append(", ".join(f"{i['scenario_id']} t{i['trial']}" for i in bad))
        L.append("")
        for i in bad:
            J["failures"].append({"class": c, "scenario": i["scenario_id"], "trial": i["trial"], "steps": i["steps"],
                                  "termination": i.get("termination"), "ended": ended(i), "claim": i.get("claim"),
                                  "failed_criteria": [x["id"] for x in (i.get("result") or {}).get("criteria", [])
                                                      if x.get("required") and x.get("status") != "pass"]})
        for i in bad[:examples]:
            L += example(i, traces)
    return L, J


def example(it: dict, traces: dict, last: int = 4) -> list[str]:
    tr = traces.get((it["scenario_id"], it["trial"], it.get("session_id"))) or {}
    res = it.get("result") or {}
    failed = [x for x in res.get("criteria", []) if x.get("required") and x.get("status") != "pass"]
    out = [f"**{it['scenario_id']} t{it['trial']}**: {it.get('outcome')}, termination {it.get('termination')}, "
           f"harness ended {ended(it) or '–'}, {it['steps']} steps, {f(it.get('seconds') or 0, 0)} s",
           f"- claim: {(it.get('claim') or '–')[:300]}"]
    if (it.get("harness") or {}).get("error"):
        out.append(f"- error: {it['harness']['error'][:200]}")
    if res.get("message"):
        out.append(f"- message: {str(res['message'])[:200]}")
    for x in failed[:4]:
        out.append(f"- failed criterion `{x['id']}`: {str(x.get('evidence', ''))[:200]}")
    cmds = [s for s in tr.get("trace", []) if s.get("kind") == "exec"]
    if cmds:
        out.append(f"- last {min(last, len(cmds))} of {len(cmds)} commands:")
        out.append("```")
        for s in cmds[-last:]:
            err = (s.get("stderr") or "").strip().splitlines()
            out.append(f"$ {s.get('command', '')[:240]}   # exit {s.get('exit_code')}"
                       + (f"; {err[-1][:120]}" if err and s.get("exit_code") else ""))
        out.append("```")
    out.append("")
    return out


def read_list(path: Path) -> set:
    return {ln.split()[0] for ln in path.read_text().splitlines() if ln.strip() and not ln.lstrip().startswith("#")}


def validity_table(defects: Path, audit: Path) -> list[str]:
    """The audit's verdict counts (items and scenarios per class, from the CSV) and the excluded scenarios."""
    L = []
    if audit.exists():
        rows = [r for r in csv.DictReader(audit.open()) if r.get("verdict")]
        cls = lambda r: r["verdict"].split(":")[0].strip()
        by = defaultdict(list)
        for r in rows:
            by[cls(r)].append(r)
        L += [f"Validity audit ({audit.name}; flagged failures: every non-PASS Claude item and every (scenario, trial) "
              "with wrong-submit by 2+ models):", "", "| Verdict | Items | Scenarios | Items per model |", "|---|---|---|---|"]
        L.append(f"| audited | {len(rows)} | {len({r['scenario_id'] for r in rows})} | "
                 + ", ".join(f"{m} {c}" for m, c in sorted(Counter(r['model'] for r in rows).items())) + " |")
        for c in ("verifier defect", "task ambiguity", "genuine model error"):
            rs = by.pop(c, [])
            L.append(f"| {c} | {len(rs)} | {len({r['scenario_id'] for r in rs})} | "
                     + ", ".join(f"{m} {k}" for m, k in sorted(Counter(r['model'] for r in rs).items())) + " |")
        for c, rs in sorted(by.items()):
            L.append(f"| {c} | {len(rs)} | {len({r['scenario_id'] for r in rs})} | |")
        L.append("")
    L += ["| Excluded scenario | Class | Reason |", "|---|---|---|"]
    for ln in defects.read_text().splitlines():
        if ln.strip() and not ln.lstrip().startswith("#"):
            sid, kl, *why = ln.split(None, 2) + [""]
            L.append(f"| {sid} | {kl} | {' '.join(why).strip()} |")
    return L + [""]


def summary_row(n: str, j: dict) -> str:
    o, r = j["overall"], j["rates"]
    return (f"| {n} | {o['cases']} | {f(o['pass1'])} | [{f(o['ci'][0])}, {f(o['ci'][1])}] | {f(o['passk_all'])} "
            f"| {f(r['steps'], 1)} | {f(r['budget_exhaustion_rate'])} | {f(r['declared_success_but_failed_rate'])} "
            f"| {f(r['env_harness_error_rate'])} | {j['pass_harness_ended']} | {j.get('refusals', 0)} |")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("models", nargs="*", help="model directory names under results/runs (default: all with t*.json)")
    ap.add_argument("--root", type=Path, default=RUNS)
    ap.add_argument("--tag", help="sub-directory of each model, e.g. smoke")
    ap.add_argument("--delta", default="delta", help="sub-directory of each model with the delta runs "
                    "(merged per scenario and trial when present; '' to ignore)")
    ap.add_argument("--fixed", default="fixed", help="sub-directory of each model with re-runs of scenarios fixed after "
                    "a verifier fix, merged after the delta per scenario and trial; '' to ignore")
    ap.add_argument("--defects", type=Path, help="known verifier/fixture defects, one scenario per line (then a reason), "
                    "e.g. results/runs/verifier-defects.txt: the summary is reported with all cases and without these")
    ap.add_argument("--audit", type=Path, help="verifier audit verdicts (default: verifier-audit-failures.csv next to "
                    "--defects): reported as a validity table")
    ap.add_argument("--cases", type=Path, help="case list: keep only these scenarios (e.g. results/runs/corpus-v1.0.txt)")
    ap.add_argument("--examples", type=int, default=2, help="example traces per failure class")
    ap.add_argument("--out", type=Path, help="write the markdown report here (default: stdout)")
    ap.add_argument("--json", type=Path, help="write the numbers here")
    a = ap.parse_args(argv)
    names = a.models or sorted(p.name for p in a.root.iterdir() if p.is_dir() and any(
        re.fullmatch(r"t\d+\.json", x.name) for x in ((p / a.tag) if a.tag else p).glob("t*.json")))
    L = ["# Agent run analysis" + (f" ({a.tag})" if a.tag else ""), ""]
    J = []
    head = ["| Model | Cases | pass@1 | 95% CI | pass^k | Steps | Budget exh. | Decl. success but failed | Env+harness err. | PASS but ended by harness cap | Refusals |",
            "|---|---|---|---|---|---|---|---|---|---|---|"]
    summary, summary_x = list(head), list(head)
    defects = read_list(a.defects) if a.defects else set()
    validity = validity_table(a.defects, a.audit or (a.defects.parent / "verifier-audit-failures.csv")) if a.defects else []
    body = []
    for n in names:
        d = (a.root / n / a.tag) if a.tag else a.root / n
        cases = {ln.split()[0] for ln in a.cases.read_text().splitlines() if ln.strip() and not ln.startswith("#")} \
            if a.cases else None
        subs = [d / x for x in (a.delta, a.fixed) if x] if not a.tag else []
        trials = load_model(d, subs, cases)
        if not trials:
            print(f"{n}: no t*.json in {d}", file=sys.stderr)
            continue
        traces = load_traces(d)
        lines, j = analyse(n, trials, traces, a.examples)
        J.append(j)
        summary.append(summary_row(n, j))
        if defects:
            tx = {t: {**dd, "items": [i for i in dd["items"] if i["scenario_id"] not in defects]} for t, dd in trials.items()}
            _, jx = analyse(n, tx, traces, 0)
            j["excluding_defects"] = {"overall": jx["overall"], "rates": jx["rates"], "defects": sorted(defects)}
            summary_x.append(summary_row(n, jx))
            o = jx["overall"]
            lines[1:1] = ["", f"Excluding the {len(defects)} verifier defects / task ambiguities: {o['cases']} cases, pass@1 {f(o['pass1'])} "
                              f"[{f(o['ci'][0])}, {f(o['ci'][1])}], pass^{len(trials)} {f(o['passk_all'])}"]
        body += lines
    if defects:
        summary = ["(a) All cases, as graded:", ""] + summary + ["", f"(b) Excluding the {len(defects)} scenarios marked "
                   f"verifier defect or task ambiguity ({a.defects}):", ""] + summary_x + [""] + validity
    text = "\n".join(L + summary + [""] + body) + "\n"
    if a.out:
        a.out.write_text(text)
    else:
        print(text)
    if a.json:
        a.json.write_text(json.dumps(J, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
