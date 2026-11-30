"""Reference agents and a runner for the agent API:  python -m kubearena.agent_cli --help

  null     submits at once (must FAIL everywhere: the negative control of a whole run)
  oracle   replays each scenario's hidden reference solution through the API (must PASS everywhere: proves the API path)
  model    a plain shell loop over any OpenAI-compatible chat endpoint (one model, one prompt, the same for every task)

The harness you build elsewhere only needs `agent_client.Client`; this file shows the loop and is the readiness test.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from . import config
from .agent_client import ApiError, Client
from .scenario import load_scenario

PROMPT_VERSION = "api-p1"
SYSTEM_PROMPT = """You are a Kubernetes administrator working on a Linux terminal, as in the CKA/CKAD exam.
Your task is in the first message. You work on the host `base`; the cluster nodes (cp-1, w-1, ...) are reached from it.

Reply with exactly ONE of the following in every message:
1. One shell script in a fenced block. Put `# on: cp-1` as the first line to run it on another host instead of `base`:
```bash
kubectl get pods -A
```
2. A line starting with `SUBMIT:` and a one-sentence summary, when you believe the task is done.

Rules:
- Each command runs in a fresh `bash -lc` with no tty and no stdin: nothing interactive (no vim, `kubectl edit`, `less`);
  use patch, sed, tee and here-documents. Directory and variables do not persist between commands.
- You see the exit code, stdout and stderr. If it fails, read the error and adjust.
- Inspect before you change, and verify after you change."""
_FENCE = re.compile(r"```[a-zA-Z]*\n(.*?)```", re.S)


def parse_reply(text: str) -> tuple[str, str, str]:
    """-> (kind, payload, target): command | submit | malformed."""
    m = _FENCE.search(text)
    if m:
        script = m.group(1).strip()
        target = "base"
        first = script.splitlines()[0] if script else ""
        mt = re.match(r"#\s*on:\s*(\S+)", first)
        if mt:
            target, script = mt.group(1), "\n".join(script.splitlines()[1:]).strip()
        return ("command", script, target) if script else ("malformed", "the code block is empty", "")
    for line in text.splitlines():
        if line.strip().upper().startswith("SUBMIT:"):
            return "submit", line.strip()[7:].strip(), ""
    return "malformed", "neither a fenced command block nor a SUBMIT: line", ""


def clip_obs(text: str, cap: int) -> tuple[str, bool]:
    """What the model sees of one stream. The platform trace keeps the full (12,000 character) output."""
    if cap <= 0 or len(text) <= cap:
        return text, False
    head, tail = cap * 2 // 3, cap // 3
    return text[:head] + f"\n... [{len(text) - cap} characters not shown] ...\n" + text[-tail:], True


def render_obs(r: dict, cap: int = 0) -> str:
    parts = [f"exit code: {r['exit_code']}"]
    cut = False
    if r["stdout"]:
        out, c = clip_obs(r["stdout"], cap); cut |= c
        parts.append("stdout:\n" + out)
    if r["stderr"]:
        err, c = clip_obs(r["stderr"], cap); cut |= c
        parts.append("stderr:\n" + err)
    if r["truncated"] or cut:
        parts.append("(output was truncated)")
    b = r["budget"]
    parts.append(f"[steps left {b['steps_left']}, seconds left {b['seconds_left']}]")
    return "\n".join(parts)


def read_scenario_ids(path: Path) -> list[str]:
    """One id per line; everything after '#' is a comment (task lists may carry profile and domain there)."""
    ids = [l.split("#", 1)[0].strip() for l in path.read_text().splitlines()]
    return [i for i in ids if i]


def agent_null(client: Client, rid: str, task: dict, item: dict) -> None:
    client.submit(rid, "null agent: did nothing")


def agent_oracle(client: Client, rid: str, task: dict, item: dict) -> None:
    scn = load_scenario(config.SCENARIOS_DIR / item["scenario_id"], item["seed"])
    # Some reference solutions apply files the setup script leaves under /tmp/kubearena-oracle/<ns>/ ON THE RUNNER (the
    # platform pod); the selftest replays on that runner. Through the API the replay happens on `base`, so put them there.
    ns = scn.params.get("ns")
    import base64
    root = f"/tmp/kubearena-oracle/{ns}"
    staged = [(f.name, f"{root}") for f in sorted((scn.dir / "fixtures").glob("oracle-*"))]
    for f in sorted((scn.dir / "fixtures").glob("tree-*")):           # kustomize trees: tree-<dir>--<file> -> base/ or overlays/<dir>/
        dirname, _, fname = f.name[len("tree-"):].partition("--")
        staged.append((f.name, f"{root}/base" if dirname == "base" else f"{root}/overlays/{dirname}", fname))
    for entry in staged:
        name, dest = entry[0], entry[1]
        fname = entry[2] if len(entry) > 2 else name
        data = scn.text(f"fixtures/{name}").encode()
        client.exec(rid, f"mkdir -p {dest} && printf %s {_q(base64.b64encode(data).decode())} | base64 -d > {dest}/{fname}")
    for line in scn.reference_commands():
        if line.startswith("@"):                       # `@host cmd`: root on that host, as the exam user would with sudo
            host, _, cmd = line[1:].partition(" ")
            r = client.exec(rid, "sudo -n bash -c " + _q(cmd.strip()), target=host)
        else:
            r = client.exec(rid, line)
        if not r.get("accepted", True):
            return
    client.submit(rid, "oracle replay finished")


def _q(s: str) -> str:
    import shlex
    return shlex.quote(s)


def make_model_agent(model_id: str, base_url: str, api_key_env: str | None, temperature: float | None = 0.0,
                     max_tokens: int = 1024, max_tokens_param: str = "max_tokens", obs_chars: int = 3000,
                     max_malformed: int = 10, extra_body: dict | None = None, model=None, monitor=None):
    """`monitor` (default None: plain H0) is an observer for escalation experiments (kubearena.escalation.Monitor): it is
    told about every reply and command, adds its signal log to the stats, and may end the loop early WITHOUT a submit
    (ended = "escalate:<trigger>") so that a wrapper can hand the task on. Its `gate(script, target)` runs before a
    command: None runs it as proposed; {"action": "reject", "note"} skips it and shows the note; {"action": "replace",
    "script", "target", "note"} runs another command instead. `gate_submit(summary)` -> None, or a note that refuses
    the submit."""
    from .models import OpenAICompatModel
    model = model or OpenAICompatModel(model_id, base_url, api_key_env, temperature=temperature, max_tokens=max_tokens,
                                       max_tokens_param=max_tokens_param, timeout_s=300, extra_body=extra_body)

    def agent(client: Client, rid: str, task: dict, item: dict) -> dict:
        t = task["task"]
        history = [{"role": "system", "content": SYSTEM_PROMPT},
                   {"role": "user", "content": f"# {t['title']}\n\n{t['text_md']}"}]
        st = {"model_calls": 0, "tokens_in": 0, "tokens_out": 0, "model_seconds": 0.0, "malformed": 0, "ended": None}
        if monitor:
            monitor.start(task, history)
        try:
            while True:
                if monitor and (why := monitor.stop()):
                    st["ended"] = f"escalate:{why}"
                    break
                reply = model.generate(history)
                st["model_calls"] += 1
                st["tokens_in"] += reply.tokens_in or 0
                st["tokens_out"] += reply.tokens_out or 0
                st["model_seconds"] += reply.latency_s
                kind, payload, target = parse_reply(reply.text)
                history.append({"role": "assistant", "content": reply.text})
                if monitor:
                    monitor.on_reply(reply, kind, payload if kind == "malformed" else "")
                if kind == "submit":
                    if monitor and (back := monitor.gate_submit(payload)):
                        history.append({"role": "user", "content": back})
                        continue
                    st["ended"] = "submit"
                    client.submit(rid, payload)
                    break
                if kind == "malformed":
                    st["malformed"] += 1
                    if st["malformed"] >= max_malformed:
                        st["ended"] = "too_many_malformed_replies"
                        client.submit(rid, "harness: the model kept sending replies without a command or SUBMIT")
                        break
                    history.append({"role": "user", "content": f"Reply not understood: {payload}."})
                    continue
                note = ""
                if monitor and (g := monitor.gate(payload, target)):
                    if g["action"] == "reject":
                        history.append({"role": "user", "content": g["note"]})
                        continue
                    payload, target, note = g["script"], g["target"], g["note"] + "\n"
                r = client.exec(rid, payload, target=target)
                if monitor:
                    monitor.on_exec(payload, target, r)
                if not r.get("accepted", True):             # a budget ran out: the platform already graded the task
                    st["ended"] = "budget"
                    break
                history.append({"role": "user", "content": note + render_obs(r, obs_chars)})
        finally:
            st["model_seconds"] = round(st["model_seconds"], 1)
            if monitor:
                st.update(monitor.finish())
        return st
    return agent


# H0 with native tool calling, for models trained to act through tools (gpt-oss ends its turn without text when it has
# no tool to call). Same environment, rules, budgets and verifier as H0; only the reply format differs.
TOOLS_PROMPT_VERSION = "api-p1-tools"
SYSTEM_PROMPT_TOOLS = SYSTEM_PROMPT.split("Reply with exactly ONE")[0] + """Act only through the tools, one tool call per message:
1. `run_shell` runs one shell script. It runs on the host `base` unless you set `host` (for example `cp-1`).
2. `submit` ends the task with a one-sentence summary, when you believe the task is done.

Rules:""" + SYSTEM_PROMPT.split("Rules:", 1)[1]
TOOLS = [
    {"type": "function", "function": {"name": "run_shell", "description": "Run one shell script and return its exit code, stdout and stderr.",
     "parameters": {"type": "object", "properties": {"cmd": {"type": "string", "description": "the script"},
                    "host": {"type": "string", "description": "host to run it on (default: base)"}}, "required": ["cmd"]}}},
    {"type": "function", "function": {"name": "submit", "description": "End the task; the cluster is then graded.",
     "parameters": {"type": "object", "properties": {"summary": {"type": "string"}}, "required": ["summary"]}}},
]


_SPECIAL = re.compile(r"<\|([A-Za-z_]+)\|>")


def _scrub(text: str) -> str:
    """Strip chat-template special tokens (`<|end|>`, ...) that gpt-oss sometimes writes into a tool name or arguments:
    sent back in the history they make the endpoint refuse the next request ("disallowed special token")."""
    return _SPECIAL.sub(r"<\1>", text) if text else text


def _scrub_calls(calls: list[dict]) -> list[dict]:
    return [{**c, "function": {"name": _scrub(c["function"].get("name") or ""),
                               "arguments": _scrub(c["function"].get("arguments") or "")}} for c in calls]


def make_tool_agent(model, obs_chars: int = 3000, max_malformed: int = 10, monitor=None):
    """`monitor`: as in make_model_agent (default None: plain H0 with tools)."""
    from .models import ModelOutputError
    def agent(client: Client, rid: str, task: dict, item: dict) -> dict:
        t = task["task"]
        history = [{"role": "system", "content": SYSTEM_PROMPT_TOOLS},
                   {"role": "user", "content": f"# {t['title']}\n\n{t['text_md']}"}]
        st = {"model_calls": 0, "tokens_in": 0, "tokens_out": 0, "model_seconds": 0.0, "malformed": 0, "tool_calls": 0,
              "ended": None}
        if monitor:
            monitor.start(task, history)
        try:
            while True:
                if monitor and (why := monitor.stop()):
                    st["ended"] = f"escalate:{why}"
                    break
                try:
                    reply, msg = model.chat(history, TOOLS)
                except ModelOutputError as e:            # the model wrote an invalid tool header: a malformed reply
                    if monitor:
                        monitor.on_reply(None, "malformed", "unparsable tool call")
                    st["model_calls"] += 1
                    st["malformed"] += 1
                    st["unparsable"] = st.get("unparsable", 0) + 1
                    if st["malformed"] >= max_malformed:
                        st["ended"] = "too_many_malformed_replies"
                        client.submit(rid, "harness: the model kept sending invalid tool calls")
                        break
                    history.append({"role": "user", "content": "Your last message could not be parsed (invalid tool "
                                    "call). Call exactly one of the tools `run_shell` or `submit`."})
                    continue
                except Exception:
                    dump = os.environ.get("KA_DUMP_DIR")      # debugging endpoint errors: keep the exact request history
                    if dump:
                        Path(dump).mkdir(parents=True, exist_ok=True)
                        (Path(dump) / f"{item.get('scenario_id', 'task')}-{int(time.time())}.json").write_text(
                            json.dumps({"messages": history, "tools": TOOLS}, indent=1))
                    raise
                st["model_calls"] += 1
                st["tokens_in"] += reply.tokens_in or 0
                st["tokens_out"] += reply.tokens_out or 0
                st["model_seconds"] += reply.latency_s
                calls = _scrub_calls(msg.get("tool_calls") or [])
                history.append({"role": "assistant", "content": _scrub(reply.text), **({"tool_calls": calls} if calls else {})})
                if monitor:
                    monitor.on_reply(reply, _tool_kind(calls), "" if _tool_kind(calls) != "malformed" else
                                     ("no tool call" if not calls else "invalid tool call"))
                if not calls:
                    st["malformed"] += 1
                    if st["malformed"] >= max_malformed:
                        st["ended"] = "too_many_malformed_replies"
                        client.submit(rid, "harness: the model kept sending replies without a tool call")
                        break
                    history.append({"role": "user", "content": "Reply not understood: call `run_shell` or `submit`."})
                    continue
                first, rest = calls[0], calls[1:]
                for c in rest:                       # one action per message, as in H0; the API wants an answer to each call
                    history.append({"role": "tool", "tool_call_id": c["id"], "content": "not run: one tool call per message"})
                st["tool_calls"] += 1
                fn = first["function"]["name"]
                try:
                    args = json.loads(first["function"].get("arguments") or "{}")
                except json.JSONDecodeError:
                    args = None
                if fn == "submit" and isinstance(args, dict):
                    if monitor and (back := monitor.gate_submit(str(args.get("summary", "")))):
                        history.insert(len(history) - len(rest), {"role": "tool", "tool_call_id": first["id"], "content": back})
                        continue
                    st["ended"] = "submit"
                    client.submit(rid, str(args.get("summary", "")))
                    break
                if fn != "run_shell" or not isinstance(args, dict) or not str(args.get("cmd", "")).strip():
                    st["malformed"] += 1
                    out = "error: unknown tool; the tools are run_shell and submit" if fn not in ("run_shell", "submit") \
                        else "error: invalid arguments"
                    history.insert(len(history) - len(rest), {"role": "tool", "tool_call_id": first["id"], "content": out})
                    if st["malformed"] >= max_malformed:
                        st["ended"] = "too_many_malformed_replies"
                        client.submit(rid, "harness: the model kept sending invalid tool calls")
                        break
                    continue
                cmd, host, note = str(args["cmd"]).strip(), str(args.get("host") or "base"), ""
                if monitor and (g := monitor.gate(cmd, host)):
                    if g["action"] == "reject":
                        history.insert(len(history) - len(rest), {"role": "tool", "tool_call_id": first["id"],
                                                                  "content": g["note"]})
                        continue
                    cmd, host, note = g["script"], g["target"], g["note"] + "\n"
                r = client.exec(rid, cmd, target=host)
                if monitor:
                    monitor.on_exec(cmd, host, r)
                if not r.get("accepted", True):
                    st["ended"] = "budget"
                    break
                history.insert(len(history) - len(rest), {"role": "tool", "tool_call_id": first["id"],
                                                          "content": _scrub(note + render_obs(r, obs_chars))})
        finally:
            st["model_seconds"] = round(st["model_seconds"], 1)
            if monitor:
                st.update(monitor.finish())
        return st
    return agent


def _tool_kind(calls: list[dict]) -> str:
    """How make_tool_agent will treat a reply (for the monitor): command | submit | malformed."""
    if not calls:
        return "malformed"
    fn = calls[0]["function"]["name"]
    try:
        args = json.loads(calls[0]["function"].get("arguments") or "{}")
    except json.JSONDecodeError:
        return "malformed"
    if fn == "submit" and isinstance(args, dict):
        return "submit"
    if fn == "run_shell" and isinstance(args, dict) and str(args.get("cmd", "")).strip():
        return "command"
    return "malformed"

MAX_HARNESS_ERRORS_IN_A_ROW = 3


def _finish_unfinished(client: Client, rid: str, why: str, log) -> None:
    """Grade the task in progress as it stands (after a crash of this process or a harness error)."""
    try:
        client.submit(rid, why)
    except ApiError as e:
        log(f"    could not submit: {e}")


def work(client: Client, rid: str, agent, log=print, out: Path | None = None, resume: bool = False) -> dict:
    stats: dict[int, dict] = {}
    if resume:
        cur = client.current(rid)
        it = cur.get("item")
        if it and it["status"] == "active":
            log(f"resuming: task {it['index']} was in progress; it is graded as it stands")
            stats[it["index"]] = {"ended": "resumed_graded_as_is"}
            _finish_unfinished(client, rid, "harness: the runner was restarted; graded as it stands", log)

    def save() -> dict:
        res = client.results(rid)
        for i in res["items"]:
            i["harness"] = stats.get(i["index"])
        if out:
            out.write_text(json.dumps(res, indent=2))
        return res

    in_a_row = 0                                    # harness errors in a row: the model endpoint is down, stop instead of grading nothing
    while True:
        task = client.next(rid)
        if task.get("done"):
            break
        if in_a_row >= MAX_HARNESS_ERRORS_IN_A_ROW:
            print(f"stopping: {in_a_row} harness errors in a row (the model endpoint looks down). The run {rid} stays open; "
                  f"continue it with --resume {rid}", file=sys.stderr)
            save()
            raise SystemExit(3)
        item = task["item"]
        log(f"[{item['index']}] {item['scenario_id']} seed={item['seed']} trial={item['trial']} ...")
        t0 = time.time()
        try:
            stats[item["index"]] = agent(client, rid, task, item) or {}
        except ApiError as e:
            if e.code != "bad_state":
                stats[item["index"]] = {"ended": f"api_error:{e.code}"}
                _finish_unfinished(client, rid, f"harness: platform error {e.code}", log)
        except Exception as e:                      # model endpoint down, network error, ...: close the task, go on
            stats[item["index"]] = {"ended": f"harness_error:{type(e).__name__}", "error": str(e)[:300]}
            log(f"    harness error: {type(e).__name__}: {str(e)[:150]}")
            _finish_unfinished(client, rid, "harness: the model call failed", log)
        in_a_row = in_a_row + 1 if str((stats.get(item["index"]) or {}).get("ended", "")).startswith(("harness_error", "api_error")) else 0
        cur = client.current(rid)
        last = cur.get("last") or cur.get("item") or {}
        log(f"    {last.get('outcome')} ({last.get('termination')}, {last.get('steps')} steps, {time.time() - t0:.0f}s)")
        save()
    return save()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="kubearena.agent_cli", description=__doc__.split("\n\n")[0])
    ap.add_argument("--url", default=os.environ.get("KA_URL", "http://127.0.0.1:8080"),
                    help="platform URL (default: $KA_URL, else http://127.0.0.1:8080)")
    ap.add_argument("--token-env", default="KA_AGENT_TOKEN")
    ap.add_argument("--agent", choices=["null", "oracle", "model"], required=True)
    ap.add_argument("--scenarios", nargs="*", help="scenario ids (default: --limit of the catalogue)")
    ap.add_argument("--scenarios-file", help="file with one scenario id per line ('#' lines ignored)")
    ap.add_argument("--resume", help="continue an open run (the task in progress is graded as it stands)")
    ap.add_argument("--obs-chars", type=int, default=3000, help="model agent: characters of each output stream shown to the model")
    ap.add_argument("--limit", type=int, default=3)
    ap.add_argument("--seeds", type=int, nargs="*", default=[1])
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--name", default=None)
    ap.add_argument("--max-steps", type=int, default=40)
    ap.add_argument("--task-seconds", type=int, default=900)
    ap.add_argument("--max-checks", type=int, default=0)
    ap.add_argument("--isolation", choices=["reset", "fresh"], default="reset")
    ap.add_argument("--model-id"); ap.add_argument("--base-url"); ap.add_argument("--api-key-env")
    ap.add_argument("--temperature", default="0", help="a number, or 'none' to omit it (gpt-5 family)")
    ap.add_argument("--max-tokens", type=int, default=1024)
    ap.add_argument("--max-tokens-param", default="max_tokens", help="'max_completion_tokens' for gpt-5 models")
    ap.add_argument("--provider", choices=["openai", "anthropic"], default="openai",
                    help="openai: any OpenAI-compatible /chat/completions; anthropic: the Claude Messages API "
                         "(--base-url https://api.anthropic.com/v1, key in --api-key-env)")
    ap.add_argument("--effort", default="medium", help="anthropic: output_config.effort (low..max); '' omits it")
    ap.add_argument("--tools", action="store_true", help="h0 through native tool calling (run_shell, submit) instead of "
                    "fenced blocks, for tool-use models such as gpt-oss")
    ap.add_argument("--extra-body", help="JSON object merged into every model request, e.g. "
                    "'{\"chat_template_kwargs\": {\"enable_thinking\": false}}'")
    ap.add_argument("--out", help="write the results JSON here")
    ap.add_argument("--harness", choices=["h0", "h1"], default="h0", help="h0: plain loop (A1.2); h1: full harness (A1.3)")
    ap.add_argument("--h1-off", default="", help="h1 mechanisms to switch off, comma separated: observe,context,feedback,verify")
    a = ap.parse_args(argv)
    token = os.environ.get(a.token_env)
    if not token:
        print(f"set {a.token_env}", file=sys.stderr)
        return 2
    client = Client(a.url, token)
    h1cfg = None
    if a.harness == "h1":
        from .h1 import MECHANISMS, H1Config
        off = {m for m in a.h1_off.split(",") if m}
        if off - set(MECHANISMS):
            print(f"unknown --h1-off {sorted(off - set(MECHANISMS))}; known: {', '.join(MECHANISMS)}", file=sys.stderr)
            return 2
        h1cfg = H1Config(off=off, obs_chars=a.obs_chars)
    if a.tools and h1cfg:
        print("--tools works with --harness h0 only", file=sys.stderr)
        return 2
    if a.agent == "model":
        if not (a.model_id and a.base_url):
            print("--model-id and --base-url are required for --agent model", file=sys.stderr)
            return 2
        temp = None if a.temperature.lower() == "none" else float(a.temperature)
        extra = json.loads(a.extra_body) if a.extra_body else None
        claude = None
        if a.provider == "anthropic":
            from .models import AnthropicModel
            claude = AnthropicModel(a.model_id, a.base_url, a.api_key_env, max_tokens=a.max_tokens,
                                    effort=a.effort or None, extra_body=extra)
        if h1cfg:
            from .h1 import make_h1_agent
            from .models import OpenAICompatModel
            agent = make_h1_agent(claude or OpenAICompatModel(a.model_id, a.base_url, a.api_key_env, temperature=temp,
                                                              max_tokens=a.max_tokens, max_tokens_param=a.max_tokens_param,
                                                              timeout_s=300, extra_body=extra), h1cfg)
        elif a.tools:
            if claude:
                print("--tools is for OpenAI-compatible endpoints", file=sys.stderr)
                return 2
            from .models import OpenAICompatModel
            agent = make_tool_agent(OpenAICompatModel(a.model_id, a.base_url, a.api_key_env, temperature=temp,
                                                      max_tokens=a.max_tokens, max_tokens_param=a.max_tokens_param,
                                                      timeout_s=300, extra_body=extra), a.obs_chars)
        else:
            agent = make_model_agent(a.model_id, a.base_url, a.api_key_env, temp, a.max_tokens, a.max_tokens_param, a.obs_chars,
                                     extra_body=extra, model=claude)
    else:
        agent = {"null": agent_null, "oracle": agent_oracle}[a.agent]
        if h1cfg:
            from .h1 import wrap_control
            agent = wrap_control(agent, h1cfg)
    outp = Path(a.out) if a.out else None
    if a.resume:
        rid = a.resume
        print(f"resuming run {rid}")
    else:
        body = {"name": a.name or f"{a.agent} {time.strftime('%Y-%m-%d %H:%M')}", "seeds": a.seeds, "trials": a.trials,
                "labels": {"agent": a.agent, "model": a.model_id, "harness": h1cfg.label if h1cfg else ("h0-tools" if a.tools else "h0"),
                           "prompt": (TOOLS_PROMPT_VERSION if a.tools else PROMPT_VERSION) if not h1cfg else PROMPT_VERSION + "+h1",
                           "obs_chars": a.obs_chars if a.agent == "model" else None},
                "config": {"max_steps": a.max_steps, "task_seconds": a.task_seconds, "max_checks": a.max_checks,
                           "isolation": a.isolation}}
        if a.scenarios_file:
            a.scenarios = read_scenario_ids(Path(a.scenarios_file))
        if a.scenarios:
            body["scenarios"] = a.scenarios
        else:
            body["scenarios"] = [s["id"] for s in client.scenarios()][: a.limit]
        run = client.create_run(**body)
        rid = run["id"]
        print(f"run {rid}: {run['progress']['total']} task(s)")
    res = work(client, rid, agent, out=outp, resume=bool(a.resume))
    print(json.dumps(res["summary"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
