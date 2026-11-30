"""Plans pi_i for the D+plan condition, written by Claude (the judge model) from the reference material.

A plan is the ordered sequence of operational actions, naming the objects, fields, files and values involved, plus
how to verify; it contains NO shell commands, kubectl syntax or manifests. Rendered with the seed of D trial 1.
Output: results/probes/plans/<sid>.json  {plan, leak_flags}
Usage: python3 experiments/knowledge/plans.py [--tasks FILE] [--workers 4]
"""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import probe  # noqa: E402
from kubearena.scenario import load_scenario  # noqa: E402

OUT = probe.OUT / "plans"
SEED = 20261011
JUDGE = "claude-opus-5-5"

SYSTEM = ("You write operational plans for Kubernetes administrators. A plan states WHAT to do and in which order, "
          "precisely enough to be carried out, but never HOW to type it.")
RULES = """Write the plan for this task from the reference material.
Rules:
- 3 to 8 numbered steps, then one line starting "Verify:" saying what to check afterwards.
- Name the exact objects, namespaces, fields, files, ports and values that matter.
- Include the root cause in step 1 if the task is a repair.
- Respect every constraint of the task.
- Do NOT write shell commands, kubectl/kubeadm/systemctl/etcdctl invocations, flags, JSON/YAML patches or manifests,
  and no code blocks or backticks.
Reply with the plan only."""

LEAK = re.compile(r"```|`|\bkubectl\b|\bkubeadm\s+\w|\bsystemctl\b|\betcdctl\b|\bsed\b|\s--[a-z][\w-]+|apiVersion:|\$\(")


def messages(sid):
    scn = load_scenario(probe.REPO / "scenarios" / sid, SEED)
    expl = probe.REPO / "scenarios" / sid / "reference/explanation.md"
    user = (f"# Task\n{scn.agent_view()}\n\n# Reference explanation\n{scn.text('reference/explanation.md') if expl.exists() else '(none)'}\n\n"
            f"# Reference solution\n{scn.text(scn.raw['reference']['solution'])}\n\n{RULES}")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def one(m, sid):
    f = OUT / f"{sid}.json"
    if f.exists():
        return
    r = m.generate(messages(sid))
    plan = (r.text or "").strip()
    flags = sorted(set(x.strip() for x in LEAK.findall(plan)))
    f.write_text(json.dumps({"scenario_id": sid, "seed": SEED, "author": JUDGE, "plan": plan, "leak_flags": flags,
                             "tokens_in": r.tokens_in, "tokens_out": r.tokens_out}, indent=1))
    print(f"{sid}: {len(plan)} chars, leak={flags}", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tasks", default=str(probe.REPO / "results/runs/corpus-v1.0.txt"))
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    m = probe.model_client(JUDGE)
    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(lambda s: one(m, s), probe.ids_from(a.tasks)))


if __name__ == "__main__":
    main()
