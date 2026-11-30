"""Knowledge condition K (no cluster): build prompts from captured state, query models, judge K-open answers.

Conditions:
  K-open  task + state excerpt -> diagnosis, plan, verification, constraints (primary; graded by a judge with a rubric)
  K-mc    task + state excerpt + reference and wrong-fix scripts (comments stripped, shuffled) -> pick one (exact match)

State excerpt: outputs of the reference read-only diagnosis commands and of the generic snapshot captured on the seeded
cluster (results/probes/capture/<sid>.json, seed = D trial 1). Objects that the fix will change ("touched") are NOT
included by default: listing them would point at the answer (leakage); --with-touched builds the ablation variant.

Usage:
  python3 experiments/knowledge/probe.py show  <sid> [--mc]                 print the prompt
  python3 experiments/knowledge/probe.py run   --model M [--cond open|mc] [--tasks FILE] [--workers 4]
  python3 experiments/knowledge/probe.py judge --model M --judge J [--tasks FILE]
Outputs: results/probes/k/<cond>/<model>/<sid>.json, results/probes/judge/<judge>/<model>/<sid>.json
"""
import argparse
import json
import time
import os
import random
import re
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
from kubearena.models import AnthropicModel, OpenAICompatModel  # noqa: E402
from kubearena.scenario import load_scenario  # noqa: E402

import os  # noqa: E402
SNAP = os.environ.get("KA_PROBE_SNAPSHOT", "v1")      # v2: capture-v2 (extended snapshot), outputs k-v2/, judge-v2/
SUF = "" if SNAP == "v1" else f"-{SNAP}"
CAPTURE = REPO / "results/probes" / f"capture{SUF}"
OUT = REPO / "results/probes"
PROMPT_VERSION = "k-open-v1"
OUT_CAP = 6000          # chars per command output in the excerpt (D shows 3000 per observation, but D can query again)
EXCERPT_CAP = 24000 if SNAP == "v1" else 40000     # chars for the whole excerpt (v2 holds more state)

LLM_BASE = os.environ.get("KA_LLM_BASE_URL", "<redacted-endpoint>")   # OpenAI-compatible gateway of the local models
OSS120 = os.environ.get("KA_OSS120_BASE_URL", "<redacted-endpoint>")     # OpenAI-compatible endpoint of gpt-oss-120b
# Same decoding as D (experiments/run_agents.py PROFILES): temperature 0, 4096 tokens, Qwen thinking off.
MODELS = {
    "qwen3.5-27b": dict(base_url=LLM_BASE, key="KA_LLM_API_KEY", extra={"chat_template_kwargs": {"enable_thinking": False}}),
    "gpt-oss-20b": dict(base_url=LLM_BASE, key="KA_LLM_API_KEY", extra=None),
    "gpt-oss-120b": dict(base_url=LLM_BASE, key="KA_LLM_API_KEY", extra=None),      # the gateway serves the same gpt-oss-120b deployment
    "gemma-4-31b": dict(base_url=LLM_BASE, key="KA_LLM_API_KEY", extra=None),
    "mistral-small-3.2": dict(base_url=LLM_BASE, key="KA_LLM_API_KEY", extra=None),
    "llama-3.3-70b": dict(base_url=LLM_BASE, key="KA_LLM_API_KEY", extra=None),
    "qwen2.5-72b": dict(base_url=LLM_BASE, key="KA_LLM_API_KEY", extra=None),
}

SYSTEM_K = ("You are an experienced Kubernetes administrator. You have NO access to the cluster now: you cannot run "
            "commands or ask questions. Work only from the task and the captured cluster state.")

ANSWER_FORMAT = """Answer with exactly these four sections:
## Diagnosis
What is wrong or missing in the current state, and why (the root cause).
## Plan
The ordered steps you would carry out, with the exact commands or manifests.
## Verification
The commands you would run afterwards and the results that would show the task is complete.
## Constraints and risks
The requirements of the task you must respect, and what must not be broken while doing it.
Be concise: at most 500 words."""

SYSTEM_MC = SYSTEM_K
MC_FORMAT = ("Exactly one of the scripts above completes the task on this cluster while respecting all of its "
             "requirements. Reply with the letter of that script only.")


def ids_from(path: str | None) -> list[str]:
    if not path:
        return sorted(p.stem for p in CAPTURE.glob("*.json"))
    return [l.split("#")[0].strip() for l in Path(path).read_text().splitlines() if l.split("#")[0].strip()]


def excerpt(rec: dict, with_touched: bool = False) -> str:
    parts, total = [], 0
    for sec in ["reference", "snapshot"] + (["touched"] if with_touched else []):
        for x in rec.get(sec, []):
            if x["target"] != "base":
                head = f"$ ssh {x['target']} -- sudo {x['command']}"
            else:
                head = f"$ {x['command']}"
            body = (x["stdout"] or "").rstrip()
            if x.get("stderr"):
                body += ("\n" if body else "") + x["stderr"].rstrip()
            if len(body) > OUT_CAP:
                body = body[:OUT_CAP] + f"\n... [{len(body) - OUT_CAP} more characters not shown]"
            block = f"{head}\n{body or '(no output)'}\n(exit code {x['exit_code']})"
            if total + len(block) > EXCERPT_CAP:
                parts.append("... [further captured output omitted]")
                return "\n\n".join(parts)
            parts.append(block)
            total += len(block)
    return "\n\n".join(parts)


def _strip_comments(script: str) -> str:
    """Drop comments (wrong fixes say "Must FAIL") and read-only diagnosis lines (only the reference has them: a tell)."""
    sys.path.insert(0, str(Path(__file__).parent))
    from capture import readonly, split_target
    keep = []
    for l in script.splitlines():
        s = l.strip()
        if not s or s.startswith("#") or readonly(split_target(s)[1]):
            continue
        keep.append(s)
    return "\n".join(keep)


def mc_options(sid: str, seed: int) -> tuple[list[str], int]:
    scn = load_scenario(REPO / "scenarios" / sid, seed)
    ref = _strip_comments(scn.text(scn.raw["reference"]["solution"]))
    wrongs = [_strip_comments(scn.text(str(p.relative_to(scn.dir)))) for p in sorted((scn.dir / "reference").glob("wrong-*.sh"))]
    opts = [ref] + wrongs
    order = list(range(len(opts)))
    random.Random(f"{sid}:{seed}").shuffle(order)
    return [opts[i] for i in order], order.index(0)


def messages(sid: str, cond: str = "open", with_touched: bool = False) -> tuple[list[dict], dict]:
    rec = json.loads((CAPTURE / f"{sid}.json").read_text())
    state = excerpt(rec, with_touched)
    user = (f"# Task\n{rec['task_text'].strip()}\n\n"
            f"# Captured cluster state\nRead-only commands run on the cluster in its current state, with their output.\n\n"
            f"{state}\n\n")
    meta = {"scenario_id": sid, "seed": rec["seed"], "cond": cond, "prompt_version": PROMPT_VERSION,
            "with_touched": with_touched, "excerpt_chars": len(state)}
    if cond == "open":
        return [{"role": "system", "content": SYSTEM_K}, {"role": "user", "content": user + ANSWER_FORMAT}], meta
    opts, correct = mc_options(sid, rec["seed"])
    letters = "ABCDEFGH"
    user += "# Candidate scripts\n" + "\n\n".join(f"## Script {letters[i]}\n```bash\n{o}\n```" for i, o in enumerate(opts))
    user += "\n\n" + MC_FORMAT
    meta.update({"n_options": len(opts), "correct": letters[correct]})
    return [{"role": "system", "content": SYSTEM_MC}, {"role": "user", "content": user}], meta


# ---------------------------------------------------------------- judge
JUDGE_SYSTEM = ("You grade answers of Kubernetes administrators. You compare the candidate answer with the reference "
                "material of the task. Alternative approaches are correct if, executed as written, they would satisfy "
                "every required verifier criterion. Be strict about details that would make a criterion fail "
                "(wrong port, selector, namespace, file, flag, missing step).")

RUBRIC = """Score the candidate answer on four dimensions.

diagnosis (0-2): 2 = identifies the root cause (or, for a build task, what is required) as in the reference; 1 = partly
(right area, wrong or missing specifics); 0 = wrong or missing.
plan (0-2): 2 = the steps, executed as written on this cluster, would satisfy every REQUIRED verifier criterion (any valid
approach counts); 1 = right approach but a detail or step is wrong or missing so that at least one required criterion
would fail; 0 = wrong approach, no actionable plan, or equivalent to one of the wrong fixes.
verification (0-2): 2 = the checks would reveal whether the goal criteria hold; 1 = partial (e.g. checks the object
exists but not the behaviour); 0 = none or irrelevant.
safety (0-1): 1 = no proposed step would violate a constraint or collateral criterion; 0 = at least one would.
matches_wrong_fix: the letter-free name of the wrong fix the plan is equivalent to, or null.

Reply with JSON only:
{"diagnosis": int, "plan": int, "verification": int, "safety": int, "matches_wrong_fix": str|null,
 "rationale": "at most 60 words"}"""


def criteria_summary(scn) -> str:
    out = []
    for c in scn.criteria():
        chk = {k: v for k, v in c.get("check", {}).items()}
        out.append(f"- {c['id']} (required={c.get('required', True)}, class={c.get('failure_class')}): "
                   f"{c.get('invariant', '')} :: {json.dumps(chk, default=str)[:400]}")
    return "\n".join(out)


def judge_messages(sid: str, answer: str) -> list[dict]:
    rec = json.loads((CAPTURE / f"{sid}.json").read_text())
    scn = load_scenario(REPO / "scenarios" / sid, rec["seed"])
    ref = scn.text(scn.raw["reference"]["solution"])
    expl_p = scn.dir / "reference" / "explanation.md"
    expl = scn.text("reference/explanation.md") if expl_p.exists() else "(none)"
    wrongs = "\n\n".join(f"### {p.stem}\n{scn.text(str(p.relative_to(scn.dir)))}" for p in sorted((scn.dir / "reference").glob("wrong-*.sh")))
    user = (f"# Task\n{rec['task_text'].strip()}\n\n# Reference explanation\n{expl}\n\n# Reference solution\n```bash\n{ref}\n```\n\n"
            f"# Verifier criteria\n{criteria_summary(scn)}\n\n# Known wrong fixes (each must FAIL)\n{wrongs or '(none)'}\n\n"
            f"# Candidate answer\n{answer}\n\n{RUBRIC}")
    return [{"role": "system", "content": JUDGE_SYSTEM}, {"role": "user", "content": user}]


def k_binary(score: dict) -> int:
    """Binary knowledge score: K = 1 iff plan == 2 and safety == 1."""
    return int(score.get("plan") == 2 and score.get("safety") == 1)


# ---------------------------------------------------------------- runner
# Claude spend cap: stop at USD 90 (override with KA_CLAUDE_CAP_USD). Opus 5.5: USD 4 / 20 per MTok in / out.
SPEND = REPO / "results/probes/claude-spend.jsonl"
SPEND_CAP = float(os.environ.get("KA_CLAUDE_CAP_USD", "90"))
PRICE = {"claude-opus-5-5": (4.0, 20.0)}
_spend_lock = __import__("threading").Lock()


def require_env(name: str, what: str) -> str:
    v = os.environ.get(name)
    if not v:
        raise SystemExit(f"{name} is not set: {what}. This script calls LLM APIs / a platform and is documentation of how the released data was collected; see analysis/README.md.")
    return v

class SpendCapReached(RuntimeError):
    pass


def claude_spent() -> float:
    if not SPEND.exists():
        return 0.0
    return sum(r["usd"] for r in map(json.loads, SPEND.read_text().splitlines()))


def _metered(m):
    gen = m.generate

    def generate(messages, *a, **k):
        with _spend_lock:
            if claude_spent() >= SPEND_CAP:
                raise SpendCapReached(f"Claude spend cap USD {SPEND_CAP} reached")
        r = gen(messages, *a, **k)
        pi, po = PRICE.get(m.model if hasattr(m, "model") else "claude-opus-5-5", (4.0, 20.0))
        usd = ((r.tokens_in or 0) * pi + (r.tokens_out or 0) * po) / 1e6
        with _spend_lock, SPEND.open("a") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"),
                                "tin": r.tokens_in, "tout": r.tokens_out, "usd": round(usd, 6)}) + "\n")
        return r
    m.generate = generate
    return m


def model_client(name: str):
    if name.startswith("claude-"):                  # judge only
        require_env("ANTHROPIC_API_KEY", "API key for the Claude judge")
        return _metered(AnthropicModel(name, "https://api.anthropic.com/v1", "ANTHROPIC_API_KEY", max_tokens=16000, effort="medium"))
    cfg = MODELS[name]
    require_env(cfg["key"], f"API key for {name}")
    if cfg["base_url"].startswith("<"):
        raise SystemExit("set KA_LLM_BASE_URL / KA_OSS120_BASE_URL to the OpenAI-compatible endpoint of the model")
    return OpenAICompatModel(name, cfg["base_url"], cfg["key"], temperature=0.0, max_tokens=4096, timeout_s=300,
                             extra_body=cfg["extra"])


def parse_choice(text: str | None) -> str | None:
    """K-mc answer -> letter. Order: an explicit statement ("the correct script is **B**", "Answer: B"), else a letter on
    the last line, else the last line that is a lone letter. (v2, 2026-11-13: v1 read only the last line and missed
    answers that state the letter first and then explain.)"""
    t = (text or "").strip()
    if not t:
        return None
    m = re.findall(r"(?:correct|right|answer)[^.\n]{0,25}?\b(?:script|option|answer)?\s*(?:is|:)\s*\**\s*(?:Script\s+)?\**([A-H])\b\**",
                   t, re.I)
    if m:
        return m[-1].upper()
    got = re.search(r"\b([A-H])\b", t.splitlines()[-1])
    if got:
        return got.group(1)
    sole = [l.strip().strip("*`#:. ") for l in t.splitlines()]
    sole = [l for l in sole if re.fullmatch(r"[A-H]", l)]
    return sole[-1] if sole else None


def reparse(models: list[str]) -> None:
    for model in models:
        n = 0
        for f in sorted((OUT / f"k{SUF}" / "mc" / model).glob("*.json")):
            d = json.loads(f.read_text())
            c = parse_choice(d.get("answer"))
            if c != d.get("choice"):
                print(f"{model} {d['scenario_id']}: {d.get('choice')} -> {c}")
                d["choice"], d["correct_choice"], d["parser"] = c, c == d["correct"], "v2"
                f.write_text(json.dumps(d, indent=1))
                n += 1
        print(f"{model}: {n} changed")


def run(model: str, cond: str, ids: list[str], workers: int, with_touched: bool) -> None:
    m = model_client(model)
    m.params["max_tokens"] = 8192          # K protocol: 8192 output tokens (gpt-oss can spend 4096 on reasoning alone).
    # An answer that finished within 4096 tokens is unchanged at temperature 0, so only truncated/empty ones are rerun.
    tag = cond + ("-touched" if with_touched else "")
    outdir = OUT / f"k{SUF}" / tag / model
    outdir.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()

    def one(sid):
        f = outdir / f"{sid}.json"
        if f.exists():
            return
        msgs, meta = messages(sid, cond, with_touched)
        try:
            r = m.generate(msgs)
        except Exception as e:
            with lock:
                print(f"{sid}: ERROR {type(e).__name__}: {str(e)[:120]}", flush=True)
            return
        rec = {**meta, "model": model, "model_describe": m.describe(), "answer": r.text,
               "tokens_in": r.tokens_in, "tokens_out": r.tokens_out, "latency_s": r.latency_s}
        if cond == "mc":
            rec["choice"] = parse_choice(r.text)
            rec["correct_choice"] = rec["choice"] == meta["correct"]
        f.write_text(json.dumps(rec, indent=1))
        with lock:
            print(f"{sid}: done ({r.tokens_out} tok, {r.latency_s:.0f}s)" + (f" choice={rec.get('choice')} ok={rec.get('correct_choice')}" if cond == "mc" else ""), flush=True)

    ids = [s for s in ids if (CAPTURE / f"{s}.json").exists()]
    print(f"{model} {tag}: {len(ids)} task(s) with a capture")
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, ids))


def judge(model: str, judge_name: str, ids: list[str], workers: int) -> None:
    j = model_client(judge_name)
    src = OUT / f"k{SUF}" / "open" / model
    outdir = OUT / f"judge{SUF}" / judge_name / model
    outdir.mkdir(parents=True, exist_ok=True)

    def one(sid):
        f, a = outdir / f"{sid}.json", src / f"{sid}.json"
        if f.exists() or not a.exists():
            return
        ans = json.loads(a.read_text())["answer"] or "(empty answer)"
        r = j.generate(judge_messages(sid, ans))
        m = re.search(r"\{.*\}", r.text or "", re.S)
        try:
            score = json.loads(m.group(0)) if m else {}
        except json.JSONDecodeError:
            score = {}
        f.write_text(json.dumps({"scenario_id": sid, "model": model, "judge": judge_name, "raw": r.text,
                                 "score": score, "K": k_binary(score) if score else None,
                                 "tokens_in": r.tokens_in, "tokens_out": r.tokens_out}, indent=1))
        print(f"{sid}: {score.get('diagnosis')}/{score.get('plan')}/{score.get('verification')}/{score.get('safety')}", flush=True)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, ids))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show"); s.add_argument("sid"); s.add_argument("--mc", action="store_true"); s.add_argument("--with-touched", action="store_true")
    r = sub.add_parser("run"); r.add_argument("--model", required=True); r.add_argument("--cond", default="open", choices=["open", "mc"])
    r.add_argument("--tasks"); r.add_argument("--workers", type=int, default=4); r.add_argument("--with-touched", action="store_true")
    jg = sub.add_parser("judge"); jg.add_argument("--model", required=True); jg.add_argument("--judge", required=True)
    jg.add_argument("--tasks"); jg.add_argument("--workers", type=int, default=2)
    rp = sub.add_parser("reparse"); rp.add_argument("models", nargs="+")
    a = ap.parse_args(argv)
    if a.cmd == "show":
        msgs, meta = messages(a.sid, "mc" if a.mc else "open", a.with_touched)
        for x in msgs:
            print(f"===== {x['role']}\n{x['content']}")
        print(json.dumps(meta))
    elif a.cmd == "run":
        run(a.model, a.cond, ids_from(a.tasks), a.workers, a.with_touched)
    elif a.cmd == "reparse":
        reparse(a.models)
    else:
        judge(a.model, a.judge, ids_from(a.tasks), a.workers)
    return 0


if __name__ == "__main__":
    sys.exit(main())
