"""D+plan: the H0 agent of D (identical code and settings as experiments/run_agents.py PROFILES) with the plan pi_i
appended to the task statement. Agent code: the working tree; it differs from the code of the D runs only by the optional
escalation `monitor` hook, which is None here, so the H0 loop is the same. Runs on (task, model) pairs that did not pass all three D trials, with the seed of D
trial 1 (the instance of K and D@1). One trial.

Usage: python3 experiments/knowledge/run_plan.py --model M [--tokens t1 t2] [--only sid ...] [--no-plan] [--gate]
Output: results/probes/dplan/<model>/run-<lane>.json (+ log); --no-plan (re-roll control): results/probes/dreroll/
--gate: the checklist termination gate (variant h0-tools-cl of the agent, module experiments/harness/agent.py, which is
not part of this artifact; the released dgate/dplangate records were produced with it): the first submit is held back once with the fixed CHECKLIST message. Without the gate that agent is message for message the
D tool agent. Output: results/probes/dgate/ (--no-plan --gate) and results/probes/dplangate/ (--gate).
--reps 2 3: further repetitions of the same condition on the same instance (run-to-run variation of the plan and
control trials); output in <condition>/<model>/rep<k>/; a repetition that is already complete is skipped.
"""
import argparse
import json
import os
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import capture  # noqa: E402  (group_of, token handling)
import probe  # noqa: E402
from kubearena.agent_client import Client  # noqa: E402
from kubearena.agent_cli import TOOLS_PROMPT_VERSION, PROMPT_VERSION, make_model_agent, make_tool_agent, work  # noqa: E402
from kubearena.models import OpenAICompatModel  # noqa: E402

sys.path.insert(0, str(probe.REPO / "analysis"))
from lib import data as C  # noqa: E402  (run records of D, to pick the tasks that did not pass all trials)

SEED = 20261011
OUT = probe.OUT / "dplan"
TOOLS = {"gpt-oss-20b": True, "gpt-oss-120b": True, "qwen3.5-27b": False,     # as in run_agents.py PROFILES
         "gemma-4-31b": True, "mistral-small-3.2": True, "llama-3.3-70b": True, "qwen2.5-72b": True}
PLAN_HEADER = "\n\n## Operational plan\nA correct plan for this task is given below. Carry it out on the cluster.\n\n"


def outdir(with_plan: bool, gate: bool) -> Path:
    return OUT.parent / {(True, False): "dplan", (False, False): "dreroll", (False, True): "dgate", (True, True): "dplangate"}[(with_plan, gate)]


def make_agent(model: str, with_plan: bool = True, gate: bool = False):
    cfg = probe.MODELS[model]
    probe.model_client(model)                      # sets the API key env vars
    if gate:
        import importlib.util
        sp = importlib.util.spec_from_file_location("harness_agent", probe.REPO / "experiments/harness/agent.py")
        HA = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(HA)
        if not TOOLS[model]:
            raise SystemExit("--gate needs a native-tools model")
        base = HA.make_tools_agent(OpenAICompatModel(model, cfg["base_url"], cfg["key"], temperature=0.0, max_tokens=4096,
                                                     timeout_s=300, extra_body=cfg["extra"]), True, 3000, gate=HA.CHECKLIST)
    elif TOOLS[model]:
        base = make_tool_agent(OpenAICompatModel(model, cfg["base_url"], cfg["key"], temperature=0.0, max_tokens=4096,
                                                 timeout_s=300, extra_body=cfg["extra"]), 3000)
    else:
        base = make_model_agent(model, cfg["base_url"], cfg["key"], 0.0, 4096, "max_tokens", 3000, extra_body=cfg["extra"])

    if not with_plan:
        return base

    def agent(client, rid, task, item):
        plan = json.loads((probe.OUT / "plans" / f"{item['scenario_id']}.json").read_text())["plan"]
        task = {**task, "task": {**task["task"], "text_md": task["task"]["text_md"].rstrip() + PLAN_HEADER + plan}}
        return base(client, rid, task, item)
    return agent


def pairs(model: str) -> list[str]:
    items, _ = C.load_runs([model])
    D = {}
    for it in items:
        D.setdefault(it["scenario_id"], {})[it["trial"]] = int(it["outcome"] == "PASS")
    ids = [l.split("#")[0].strip() for l in (probe.REPO / "results/runs/corpus-v1.0.txt").read_text().splitlines() if l.split("#")[0].strip()]
    return [s for s in ids if not all(D.get(s, {}).get(t, 0) for t in (1, 2, 3))]


def lane(model, name, ids, tok, iso, log, with_plan=True, gate=False, rep=1):
    client = Client(capture.PLATFORM, capture.agent_token(tok))
    tag = ("+plan" if with_plan else "+reroll") + ("+cl1" if gate else "")
    sub = f"rep{rep}/" if rep > 1 else ""
    body = {"name": f"{outdir(with_plan, gate).name}{f' r{rep}' if rep > 1 else ''} {model} {name} {time.strftime('%m%d-%H%M')}", "seeds": [SEED], "trials": 1, "scenarios": ids,
            "labels": {"agent": "model", "model": model, "harness": ("h0-tools" if TOOLS[model] else "h0") + tag,
                       "prompt": (TOOLS_PROMPT_VERSION if TOOLS[model] else PROMPT_VERSION) + tag, "obs_chars": 3000},
            "config": {"max_steps": 30, "task_seconds": 1500, "max_checks": 0, "isolation": iso}}
    rid = client.create_run(**body)["id"]
    log(f"{name}: run {rid}, {len(ids)} task(s), token {tok}, {iso}")
    out = outdir(with_plan, gate) / model / f"{sub}run-{name}.json"
    res = work(client, rid, make_agent(model, with_plan, gate), log=lambda *a: log(f"{name}:", *a), out=out)
    log(f"{name}: done {json.dumps(res.get('summary', {}).get('overall'))}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=list(TOOLS))
    ap.add_argument("--tokens", nargs="+", required=True, help="first = reset lane(s); last = fresh lane")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--no-plan", action="store_true", help="control: same pairs and seed, no plan (re-roll baseline)")
    ap.add_argument("--gate", action="store_true", help="checklist termination gate before the submit is accepted")
    ap.add_argument("--reps", nargs="+", type=int, default=[1], help="repetition numbers to run (1 = the original run)")
    a = ap.parse_args(argv)
    ids = a.only or pairs(a.model)
    missing = [s for s in ids if not (probe.OUT / "plans" / f"{s}.json").exists()]
    if missing:
        raise SystemExit(f"plans missing for {len(missing)} task(s), e.g. {missing[:3]}")
    wp = not a.no_plan
    main_ids = [s for s in ids if capture.group_of(s) == "main"]
    fresh_ids = [s for s in ids if capture.group_of(s) != "main"]
    lock = threading.Lock()

    def log(*x):
        with lock:
            print(time.strftime("%H:%M:%S"), *x, flush=True)
    for rep in a.reps:
        d = outdir(wp, a.gate) / a.model / (f"rep{rep}" if rep > 1 else "")
        d.mkdir(parents=True, exist_ok=True)
        n_done = sum(i.get("status") == "done" for f in d.glob("run-*.json") for i in json.loads(f.read_text())["items"])
        if rep > 1 and not a.only and n_done >= len(ids):
            log(f"{a.model}: rep {rep} already complete")
            continue
        # resume a stopped repetition: keep its finished items, run only the rest, into new part files (run-<lane>-<time>.json)
        done = {i["scenario_id"] for f in d.glob("run-*.json") for i in json.loads(f.read_text())["items"] if i.get("status") == "done"} if rep > 1 else set()
        sfx = time.strftime("-%m%d%H%M") if done else ""
        m_ids, f_ids = [s for s in main_ids if s not in done], [s for s in fresh_ids if s not in done]
        log(f"{a.model}: rep {rep}: {len(ids)} pair(s): main {len(main_ids)}, fresh {len(fresh_ids)}" + (f"; resuming, {len(done)} done" if done else ""))
        toks_main = a.tokens[:-1] or a.tokens
        th = [threading.Thread(target=lane, args=(a.model, f"main{k + 1}{sfx}", m_ids[k::len(toks_main)], t, "reset", log, wp, a.gate, rep))
              for k, t in enumerate(toks_main) if m_ids[k::len(toks_main)]]
        if f_ids:
            th.append(threading.Thread(target=lane, args=(a.model, f"fresh{sfx}", f_ids, a.tokens[-1], "fresh", log, wp, a.gate, rep)))
        for t in th:
            t.start()
        for t in th:
            t.join()


if __name__ == "__main__":
    main()
