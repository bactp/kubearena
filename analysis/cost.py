"""Per-model cost of the evaluation on the 158 analysis tasks, from the run records -> results/tables/cost.md
Execution D (trials 1-3, final graded attempts), interventions on the trial-1 failures of the analysis (control and plan trials, 3 reps each; checklist gate runs
for Llama-3.3-70B), knowledge probes (recognition and written plan; K_exec reuses the written plan).
Tokens are prompt (in) and generated (out) tokens reported by the serving gateway per call; model time is the summed
generation time of the agent's model calls; wall time is the summed duration of the runs (sandbox included).
Usage: python analysis/cost.py
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "analysis"))
import main_results as RT  # noqa: E402

P = REPO / "results/probes"


def agg(items):
    n = ti = to = ms = wall = 0
    for it in items:
        h = it.get("harness") or {}
        n += 1
        ti += h.get("tokens_in") or 0
        to += h.get("tokens_out") or 0
        ms += h.get("model_seconds") or 0
        wall += it.get("seconds") or 0
    return n, ti, to, ms, wall


def cond_items(cond, m, keep):
    out = []
    for rep in ("", "rep2", "rep3"):
        d = P / cond / m / rep
        for fn in sorted(d.glob("run-*.json")) if d.exists() else []:
            out += [it for it in json.loads(fn.read_text())["items"]
                    if it.get("status") == "done" and it.get("outcome") in ("PASS", "FAIL") and it["scenario_id"] in keep]
    return out


def main():
    L = ["# Cost per model (158 tasks)", "",
         "| Model | exec runs | exec tok in (M) | exec tok out (M) | exec model h | exec wall h | interv. runs | interv. tok in (M) | interv. tok out (M) | interv. wall h | probe calls | probe tok in (M) | probe tok out (M) |",
         "|" + "---|" * 13]
    tot = [0] * 12
    comb = []
    for m in RT.MODELS:
        d = RT.load(m)
        keep = set(d["ids"])
        e = agg(d["runs"])
        iv = []
        for c in ("dreroll", "dplan", "dgate", "dplangate"):
            iv += cond_items(c, m, set(d["f1"]))  # only the trial-1 failures that enter the analysis
        v = agg(iv)
        pn = pti = pto = 0
        for c in ("mc", "open"):
            for fn in (P / "k" / c / m).glob("*.json"):
                k = json.loads(fn.read_text())
                if k.get("scenario_id") in keep:
                    pn += 1
                    pti += k.get("tokens_in") or 0
                    pto += k.get("tokens_out") or 0
        row = [e[0], e[1] / 1e6, e[2] / 1e6, e[3] / 3600, e[4] / 3600, v[0], v[1] / 1e6, v[2] / 1e6, v[4] / 3600, pn, pti / 1e6, pto / 1e6]
        comb.append((RT.NAMES[m], e[0], v[0], pn, (e[1] + v[1] + pti) / 1e6, (e[2] + v[2] + pto) / 1e6, (e[3] + v[3]) / 3600, (e[4] + v[4]) / 3600))
        tot = [a + b for a, b in zip(tot, row)]
        L.append(f"| {RT.NAMES[m]} | " + " | ".join(f"{x:.2f}" if isinstance(x, float) else str(x) for x in row) + " |")
    L.append("| Total | " + " | ".join(f"{x:.2f}" if isinstance(x, float) else str(x) for x in tot) + " |")
    L += ["", "Combined (paper appendix): model | exec runs | intervention runs | probe calls | tokens in M | tokens out M | model time h | run time h", ""]
    L += [" & ".join([c[0]] + [str(x) for x in c[1:4]] + [f"{x:.1f}" for x in c[4:]]) + " \\\\" for c in comb]
    (REPO / "results/tables/cost.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
