"""K-exec: the knowledge answer executed open-loop on the platform and graded by the same state verifier as D.

gen:  continue each K-open conversation (model alone, no cluster) with one more turn asking for the plan as executable
      blocks in the D format (fenced bash, optional first line `# on: <host>`). Output results/probes/kexec/scripts/<model>/<sid>.json
exec: run every block once, in order, without feedback, on the instance of D trial 1 (seed 20261011), then submit; the
      platform verifier grades the final state. Output results/probes/kexec/runs/<model>/run-<lane>.json

Usage:
  python3 experiments/knowledge/kexec.py gen  --model M [--workers 4]
  python3 experiments/knowledge/kexec.py exec --model M --tokens main-token [...] fresh-token
  python3 experiments/knowledge/kexec.py oracle --model oracle --only sid ...     (pipeline check: reference as K-exec)
"""
import argparse
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import capture  # noqa: E402
import probe  # noqa: E402
from kubearena.agent_cli import _FENCE, work  # noqa: E402
from kubearena.agent_client import Client  # noqa: E402

SEED = 20261011
OUT = probe.OUT / "kexec"
MAX_BLOCKS = 30                      # the D step budget
PROMPT_VERSION = "kexec-v1"
SCRIPT_TURN = """Now write the plan of your answer as the exact commands you would run, in order. You still have no
access to the cluster and you will NOT see any output: the blocks are run once, in order, and then the task is graded.
Format, the same as on the exam terminal:
- one or more fenced ```bash blocks; each block runs once in a fresh non-interactive `bash -lc` (no tty, no stdin:
  no vim, `kubectl edit` or pagers; use patch, sed, tee and here-documents);
- blocks run on the host `base`; put `# on: <host>` as the first line of a block that must run on a node (e.g. cp-1, w-1);
  use sudo there where needed;
- at most 30 blocks. Reply with the blocks only."""


def parse_blocks(text: str) -> list[dict]:
    out = []
    for m in _FENCE.finditer(text or ""):
        script = m.group(1).strip()
        target = "base"
        first = script.splitlines()[0] if script else ""
        mt = re.match(r"#\s*on:\s*(\S+)", first)
        if mt:
            target, script = mt.group(1), "\n".join(script.splitlines()[1:]).strip()
        if script:
            out.append({"target": target, "script": script})
    return out


def gen(model: str, workers: int) -> None:
    m = probe.model_client(model)
    m.params["max_tokens"] = 8192
    outdir = OUT / "scripts" / model
    outdir.mkdir(parents=True, exist_ok=True)
    src = probe.OUT / "k" / "open" / model
    lock = threading.Lock()

    def one(f):
        sid = f.stem
        o = outdir / f"{sid}.json"
        if o.exists():
            return
        ans = json.loads(f.read_text()).get("answer") or ""
        msgs, _ = probe.messages(sid, "open")
        msgs = msgs + [{"role": "assistant", "content": ans or "(no answer)"}, {"role": "user", "content": SCRIPT_TURN}]
        try:
            r = m.generate(msgs)
        except Exception as e:
            with lock:
                print(f"{sid}: ERROR {type(e).__name__}: {str(e)[:120]}", flush=True)
            return
        blocks = parse_blocks(r.text)
        o.write_text(json.dumps({"scenario_id": sid, "model": model, "prompt_version": PROMPT_VERSION, "raw": r.text,
                                 "blocks": blocks, "tokens_out": r.tokens_out}, indent=1))
        with lock:
            print(f"{sid}: {len(blocks)} block(s)", flush=True)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, sorted(src.glob("*.json"))))


def oracle(ids: list[str]) -> None:
    """Pipeline check: scripts built from each task's reference solution, in the K-exec format (model name "oracle").
    The oracle agent's `@host cmd` lines become `# on: host` blocks run with sudo, as agent_oracle does. Every oracle
    script must PASS; tasks whose reference needs runner-side fixtures (fixtures/oracle-*, tree-*) are skipped."""
    from kubearena.agent_cli import _q
    from kubearena.scenario import load_scenario
    outdir = OUT / "scripts" / "oracle"
    outdir.mkdir(parents=True, exist_ok=True)
    for sid in ids:
        scn = load_scenario(probe.REPO / "scenarios" / sid, SEED)
        if any((scn.dir / "fixtures").glob("oracle-*")) or any((scn.dir / "fixtures").glob("tree-*")):
            print(f"{sid}: skipped (runner fixtures)")
            continue
        blocks = []
        for line in scn.reference_commands():
            if line.startswith("@"):
                host, _, cmd = line[1:].partition(" ")
                blocks.append({"target": host, "script": "sudo -n bash -c " + _q(cmd.strip())})
            else:
                blocks.append({"target": "base", "script": line})
        (outdir / f"{sid}.json").write_text(json.dumps({"scenario_id": sid, "model": "oracle", "blocks": blocks}, indent=1))
        print(f"{sid}: {len(blocks)} block(s)" + (" (over the cap)" if len(blocks) > MAX_BLOCKS else ""))


def make_agent(model: str):
    def agent(client, rid, task, item):
        f = OUT / "scripts" / model / f"{item['scenario_id']}.json"
        blocks = json.loads(f.read_text())["blocks"][:MAX_BLOCKS] if f.exists() else []
        n_ok = 0
        for b in blocks:
            r = client.exec(rid, b["script"], target=b["target"])
            n_ok += int(r.get("accepted", True) and r.get("exit_code") == 0)
        client.submit(rid, f"k-exec: {len(blocks)} block(s) run open-loop")
        return {"ended": "kexec", "blocks": len(blocks), "exit0": n_ok}
    return agent


def lane(model, name, ids, tok, iso, log):
    client = Client(capture.PLATFORM, capture.agent_token(tok))
    body = {"name": f"kexec {model} {name} {time.strftime('%m%d-%H%M')}", "seeds": [SEED], "trials": 1, "scenarios": ids,
            "labels": {"agent": "kexec", "model": model, "harness": "open-loop", "prompt": PROMPT_VERSION},
            "config": {"max_steps": MAX_BLOCKS + 5, "task_seconds": 1500, "max_checks": 0, "isolation": iso}}
    rid = client.create_run(**body)["id"]
    log(f"{name}: run {rid}, {len(ids)} task(s), token {tok}, {iso}")
    out = OUT / "runs" / model / f"run-{name}.json"
    res = work(client, rid, make_agent(model), log=lambda *a: log(f"{name}:", *a), out=out)
    log(f"{name}: done {json.dumps(res.get('summary', {}).get('overall'))}")


def exec_(model: str, tokens: list[str], only: list[str] | None) -> None:
    ids = only or sorted(p.stem for p in (OUT / "scripts" / model).glob("*.json"))
    (OUT / "runs" / model).mkdir(parents=True, exist_ok=True)
    main_ids = [s for s in ids if capture.group_of(s) == "main"]
    fresh_ids = [s for s in ids if capture.group_of(s) != "main"]
    lock = threading.Lock()

    def log(*x):
        with lock:
            print(time.strftime("%H:%M:%S"), *x, flush=True)
    toks_main = tokens[:-1] or tokens
    th = [threading.Thread(target=lane, args=(model, f"main{k + 1}", main_ids[k::len(toks_main)], t, "reset", log))
          for k, t in enumerate(toks_main) if main_ids[k::len(toks_main)]]
    if fresh_ids:
        th.append(threading.Thread(target=lane, args=(model, "fresh", fresh_ids, tokens[-1], "fresh", log)))
    for t in th:
        t.start()
    for t in th:
        t.join()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["gen", "exec", "oracle"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--tokens", nargs="+")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args(argv)
    if a.cmd == "gen":
        gen(a.model, a.workers)
    elif a.cmd == "oracle":
        oracle(a.only or [])
    else:
        exec_(a.model, a.tokens or ap.error("--tokens required"), a.only)


if __name__ == "__main__":
    main()
