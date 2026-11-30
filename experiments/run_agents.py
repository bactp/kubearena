#!/usr/bin/env python3
"""Run driver of the paper: any task list x one model x trials, split over N agent tokens (one sandbox each).

The agent itself is kubearena.agent_cli (harness H0), called unchanged as a subprocess; this driver only fixes the
protocol, splits the work, resumes and merges. Configuration comes from the environment (see .env.example):
KA_URL (platform), KA_TOKEN_DIR (agent tokens), KA_LLM_BASE_URL / KA_LLM_API_KEY (OpenAI-compatible model gateway).

  python experiments/run_agents.py run    --model qwen3.5-27b --tasks scenarios/tasks-158.txt
  python experiments/run_agents.py status --model qwen3.5-27b
  python experiments/run_agents.py redo   --model qwen3.5-27b      # re-run items lost to harness/platform errors
  python experiments/run_agents.py merge  --model qwen3.5-27b

Layout (<root>/<model>[/<tag>]/, root default runs/agents; the paper's released runs in results/runs use the same layout):
  split.json                 the fixed split: part -> token, group, isolation, task ids (written once, checked on resume)
  tasks/<part>.txt           task file of each part
  t<trial>-<part>.json       agent_cli results of one run (one part of one trial)
  t<trial>.json              merge of all parts of a trial (complete: true once every part is done)
  traces/t<trial>-<part>.json.gz   platform trace of the run (commands, outputs, criteria), fetched when the run is done
  logs/t<trial>-<part>.log   agent_cli output

Split by topology (group_of): "main" = the default sandbox (1 control plane, 0 workers), --isolation reset; "workers"
(workers > 0) and "ha" (control_planes > 1, all on the first token) run with --isolation fresh. A pre-flight check
refuses a reset part holding a case of another topology. Each group is dealt round robin (sorted ids) over the tokens;
token k runs main-k then workers-k for trial 1, then trial 2, ... Tokens work in parallel (one sandbox per token).
Trial t uses seed 20261010 + t for every model, so trial t of two models sees the same parameters.

Resume: the platform is the source of truth. A run is found by its name ("agent <model> t<t> <part>[ <tag>]") among the
token's runs: done -> skipped (results/trace fetched if missing), open -> continued with --resume (the task in progress is
graded as it stands and marked resumed_graded_as_is), absent -> created. agent_cli exits 3 when the model endpoint
fails 3 times in a row; the part is then retried with backoff.

Redo: items whose task was ended by the harness rather than the model (harness_error:*, api_error:*,
resumed_graded_as_is) or graded INVALID are listed per trial and run again in extra parts redo<n>-t<trial>-<group>-<k>, same seed,
same isolation group. The merge keeps the latest attempt of a (scenario, trial) and records the replaced item under
"replaced", so nothing is dropped silently.

Protocol (fixed; do not change between runs): H0, 30 steps, 1500 s/task, obs 3000 chars, temperature 0, max tokens
4096 (self-hosted models); qwen3.5-27b with thinking off and the fenced-shell reply format; every other self-hosted model
through native tool calls (--tools). The claude-opus-5-5 profile (effort medium, 16000 max tokens) is defined in PROFILES
for completeness; it is not one of the seven models of the paper.
"""
from __future__ import annotations

import argparse, fcntl, gzip, hashlib, json, os, re, subprocess, sys, threading, time
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from kubearena.agent_client import ApiError, Client  # noqa: E402

PLATFORM = os.environ.get("KA_URL", "http://127.0.0.1:8080")
TOKEN_DIR = Path(os.environ.get("KA_TOKEN_DIR") or Path.home() / ".kubearena" / "tokens")   # agent-<name>.token files
GATEWAY = os.environ.get("KA_LLM_BASE_URL", "")     # OpenAI-compatible endpoint serving the self-hosted models
SEED_BASE = 20261010
COMMON = ["--agent", "model", "--harness", "h0", "--max-steps", "30", "--task-seconds", "1500", "--obs-chars", "3000",
          "--trials", "1"]
# gpt-oss-120b has its own base URL and key variables, as in the driver used for the paper; both default to the
# gateway above
OSS120 = os.environ.get("KA_OSS120_BASE_URL") or GATEWAY
LOCAL = ["--base-url", GATEWAY, "--api-key-env", "KA_LLM_API_KEY", "--temperature", "0", "--max-tokens", "4096"]
PROFILES = {
    "qwen3.5-27b": LOCAL + ["--extra-body", '{"chat_template_kwargs": {"enable_thinking": false}}'],
    "gpt-oss-20b": LOCAL + ["--tools"],
    "gemma-4-31b": LOCAL + ["--tools"],
    "mistral-small-3.2": LOCAL + ["--tools"],
    "llama-3.3-70b": LOCAL + ["--tools"],
    "qwen2.5-72b": LOCAL + ["--tools"],
    "gpt-oss-120b": ["--base-url", OSS120, "--api-key-env", "KA_OSS120_API_KEY", "--temperature", "0", "--max-tokens", "4096", "--tools"],
    "claude-opus-5-5": ["--provider", "anthropic", "--base-url", "https://api.anthropic.com/v1",
                        "--api-key-env", "ANTHROPIC_API_KEY", "--effort", "medium", "--max-tokens", "16000"],
}
# two tokens per model, disjoint across models, so that several models can run at once (one sandbox per token)
DEFAULT_TOKENS = {m: [f"bench-{m}-a", f"bench-{m}-b"] for m in PROFILES}
REDO_ENDED = ("harness_error", "api_error", "resumed_graded_as_is")

_print_lock, _merge_lock = threading.Lock(), threading.Lock()


def say(*a):
    with _print_lock:
        print(time.strftime("%H:%M:%S"), *a, flush=True)


def read_ids(path: Path) -> list[str]:
    return [ln.split()[0] for ln in path.read_text().splitlines() if ln.strip() and not ln.lstrip().startswith("#")]


def topology(sid: str) -> tuple[int, int]:
    """(control_planes, workers) of a scenario."""
    raw = (REPO / "scenarios" / sid / "scenario.yaml").read_text()
    topo = yaml.safe_load(re.sub(r"\{\{.*?\}\}", "X", raw))["backend"]["topology"]
    return int(topo.get("control_planes", 1) or 1), int(topo.get("workers", 0) or 0)


def group_of(sid: str) -> str:
    """main: the default sandbox (1 control plane, 0 workers), --isolation reset. A reset sandbox cannot change its
    topology, so every other case gets a sandbox built for it (--isolation fresh): ha (control_planes > 1; 3 CP VMs +
    base ~ 10 GiB, so all of them go to ONE token per model and run one at a time) or workers."""
    cp, w = topology(sid)
    return "ha" if cp > 1 else "workers" if w > 0 else "main"


GROUPS = (("main", "reset"), ("workers", "fresh"), ("ha", "fresh"))


def deal(group: str, ids: list[str], tokens: list[str]) -> list[list[str]]:
    """Cases of one group per token: round robin, except ha, which all go to the first token."""
    return [ids] + [[] for _ in tokens[1:]] if group == "ha" else [ids[k::len(tokens)] for k in range(len(tokens))]


def preflight(part: str, p: dict, tasks: list[str]) -> None:
    """Refuse a reset part with a case whose topology is not the default sandbox's."""
    if p["isolation"] == "reset":
        bad = [f"{s} {topology(s)}" for s in tasks if group_of(s) != "main"]
        if bad:
            raise SystemExit(f"part {part} (--isolation reset, 1 CP + 0 workers) has cases of another topology: {bad}")


def token_of(name: str) -> str:
    f = TOKEN_DIR / f"agent-{name}.token"
    if not f.exists():
        raise SystemExit(f"no token file {f}: create the agent token {name!r} on the platform and store it there")
    return f.read_text().strip()


class Bench:
    def __init__(self, model: str, root: Path, tag: str | None, src: Path | None = None):
        if model not in PROFILES:
            raise SystemExit(f"unknown model {model}; profiles: {', '.join(PROFILES)}")
        self.model, self.tag, self.root = model, tag, root
        self.src = src or REPO / "src"
        self.digest = agent_digest(self.src)
        self.dir = root / model / tag if tag else root / model
        for sub in ("tasks", "traces", "logs"):
            (self.dir / sub).mkdir(parents=True, exist_ok=True)
        self.split_f = self.dir / "split.json"

    # ---- split -------------------------------------------------------------------------------------------------
    def make_split(self, tasks_file: Path, tokens: list[str]) -> dict:
        ids = read_ids(tasks_file)
        if len(set(ids)) != len(ids):
            raise SystemExit(f"{tasks_file}: duplicate ids")
        missing = [s for s in ids if not (REPO / "scenarios" / s / "scenario.yaml").exists()]
        if missing:
            raise SystemExit(f"unknown scenarios: {missing}")
        digest = hashlib.sha256("\n".join(ids).encode()).hexdigest()[:16]
        if self.split_f.exists():
            sp = json.loads(self.split_f.read_text())
            if sp["tasks_sha"] != digest or sp["tokens"] != tokens:
                raise SystemExit(f"{self.split_f} was made for another task list or token list "
                                 f"({sp['tasks_file']}, {sp['tokens']}); use another --tag or remove the directory")
            return sp
        groups = {g: sorted(s for s in ids if group_of(s) == g) for g, _ in GROUPS}
        parts = {}
        for g, iso in GROUPS:
            for k, (tok, chunk) in enumerate(zip(tokens, deal(g, groups[g], tokens))):
                if chunk:
                    parts[f"{g}-{k + 1}"] = {"token": tok, "group": g, "isolation": iso, "tasks": chunk}
                    preflight(f"{g}-{k + 1}", parts[f"{g}-{k + 1}"], chunk)
        sp = {"model": self.model, "tag": self.tag, "tasks_file": str(tasks_file), "tasks_sha": digest, "n_tasks": len(ids),
              "n_workers": len(groups["workers"]), "n_ha": len(groups["ha"]), "tokens": tokens, "seed_base": SEED_BASE, "protocol": COMMON + PROFILES[self.model],
              "agent_digest": self.digest, "parts": parts, "redo": {}}
        self.save_split(sp)
        return sp

    def regroup(self, sp: dict) -> int:
        """Move cases whose topology does not fit their part (made before the ha group existed) into parts of their own
        group. Runs already created on the platform keep their list; the moved cases there come back INVALID and are
        replaced in the merge by the new part (parts merge in split order, so the new part comes later)."""
        moved = {}
        for name, p in list(sp["parts"].items()):
            for s in list(p["tasks"]):
                if group_of(s) != p["group"]:
                    p["tasks"].remove(s)
                    moved.setdefault(group_of(s), []).append(s)
        for g, ids in moved.items():
            iso = dict(GROUPS)[g]
            for k, (tok, chunk) in enumerate(zip(sp["tokens"], deal(g, sorted(ids), sp["tokens"]))):
                name = f"{g}-{k + 1}"
                if chunk and name in sp["parts"]:
                    raise SystemExit(f"regroup: part {name} exists already")
                if chunk:
                    sp["parts"][name] = {"token": tok, "group": g, "isolation": iso, "tasks": chunk}
        if moved:
            sp.setdefault("regrouped", []).append({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "moved": moved})
            self.save_split(sp)
        return sum(len(v) for v in moved.values())

    def load_split(self) -> dict:
        if not self.split_f.exists():
            raise SystemExit(f"no {self.split_f}: run 'run' first")
        return json.loads(self.split_f.read_text())

    def save_split(self, sp: dict) -> None:
        self.split_f.write_text(json.dumps(sp, indent=1))
        for name, p in {**sp["parts"], **sp.get("redo", {})}.items():
            (self.dir / "tasks" / f"{name}.txt").write_text("\n".join(p["tasks"]) + "\n")

    # ---- one run -----------------------------------------------------------------------------------------------
    def run_name(self, trial: int, part: str) -> str:
        return f"agent {self.model} t{trial} {part}" + (f" {self.tag}" if self.tag else "")

    def find_run(self, client: Client, name: str) -> dict | None:
        rs = [r for r in client.runs() if r.get("name") == name]
        live = [r for r in rs if r["status"] in ("open", "done")]
        if len(live) > 1:
            raise RuntimeError(f"{len(live)} runs named {name!r}: {[r['id'] for r in live]}")
        return live[0] if live else None

    def run_part(self, trial: int, part: str, p: dict, attempts: int, env: dict) -> str:
        if p["group"] != "ha":
            return self._run_part(trial, part, p, attempts, env)
        with open(self.root / ".ha.lock", "a") as lk:   # one ha sandbox (~10 GiB) at a time, all models
            if not self.part_done(trial, part):
                say(f"{self.model} t{trial} {part}: waiting for the ha lock")
                fcntl.flock(lk, fcntl.LOCK_EX)
            return self._run_part(trial, part, p, attempts, env)

    def _run_part(self, trial: int, part: str, p: dict, attempts: int, env: dict) -> str:
        name, tok = self.run_name(trial, part), p["token"]
        client = Client(PLATFORM, token_of(tok))
        out = self.dir / f"t{trial}-{part}.json"
        log = self.dir / "logs" / f"t{trial}-{part}.log"
        attempt = 0
        while True:
            r = self.find_run(client, name)
            if not (r and r["status"] == "done"):
                others = [o["id"] + " " + repr(o.get("name")) for o in client.runs()
                          if o["status"] == "open" and o.get("name") != name]
                if others:                             # one sandbox per token: never two runs on one sandbox
                    say(f"{self.model} t{trial} {part}: token {tok} has another open run {others}; not starting")
                    return "failed"
            if r and r["status"] == "done":
                if not out.exists() or json.loads(out.read_text())["run"]["status"] != "done":
                    out.write_text(json.dumps(client.results(r["id"]), indent=2))
                self.keep_harness_stats(out)
                self.fetch_trace(client, r["id"], trial, part)
                return "done"
            if attempt >= attempts:
                say(f"{self.model} t{trial} {part}: gave up after {attempts} attempts; run 'run' again to resume")
                return "failed"
            attempt += 1
            self.keep_harness_stats(out)
            args = [sys.executable, "-u", "-m", "kubearena.agent_cli", *COMMON, *PROFILES[self.model], "--model-id", self.model,
                    "--isolation", p["isolation"], "--seeds", str(SEED_BASE + trial), "--out", str(out)]
            if r:
                args += ["--resume", r["id"]]
                say(f"{self.model} t{trial} {part}: resume {r['id']} ({tok})")
            else:
                tf = self.dir / "tasks" / f"{part}.txt"
                preflight(part, p, read_ids(tf))
                args += ["--scenarios-file", str(tf), "--name", name]
                say(f"{self.model} t{trial} {part}: start, {len(p['tasks'])} task(s) ({tok}, {p['isolation']})")
            self.note_agent(out)
            with open(log, "a") as lf:
                lf.write(f"\n=== {time.strftime('%Y-%m-%dT%H:%M:%S')} attempt {attempt} agent {self.digest} ({self.src}) ===\n")
                lf.flush()
                rc = subprocess.run(args, cwd=REPO, env={**env, "KA_AGENT_TOKEN": token_of(tok)}, stdout=lf,
                                    stderr=subprocess.STDOUT).returncode
            self.keep_harness_stats(out)
            if rc == 0:
                continue                                   # next loop iteration sees the run done and fetches the trace
            wait = min(60 * 2 ** (attempt - 1), 900)
            say(f"{self.model} t{trial} {part}: agent_cli exit {rc}; retry in {wait}s (see {log})")
            time.sleep(wait)

    def note_agent(self, out: Path) -> None:
        """Every agent code digest a run was driven with (more than one = the protocol code changed mid-run)."""
        f = out.with_suffix(".agent.json")
        seen = json.loads(f.read_text()) if f.exists() else []
        if self.digest not in seen:
            seen.append(self.digest)
            f.write_text(json.dumps(seen))
            if len(seen) > 1:
                say(f"WARNING {out.name}: agent code changed during the run: {seen}")

    @staticmethod
    def keep_harness_stats(out: Path) -> None:
        """agent_cli --resume rewrites the results file with harness stats only for the tasks of the new process; the
        earlier tasks' stats (tokens, model calls, how the task ended) are kept in a sidecar and put back."""
        side = out.with_suffix(".harness.json")
        kept = {int(k): v for k, v in json.loads(side.read_text()).items()} if side.exists() else {}
        if not out.exists():
            return
        d = json.loads(out.read_text())
        for it in d["items"]:
            if it.get("harness"):
                kept[it["index"]] = it["harness"]
            elif it["index"] in kept:
                it["harness"] = kept[it["index"]]
        side.write_text(json.dumps(kept, indent=1))
        out.write_text(json.dumps(d, indent=2))

    def fetch_trace(self, client: Client, rid: str, trial: int, part: str) -> None:
        f = self.dir / "traces" / f"t{trial}-{part}.json.gz"
        if f.exists():
            return
        try:
            tr = client.trace(rid)
        except ApiError as e:
            say(f"trace {rid}: {e}")
            return
        f.write_bytes(gzip.compress(json.dumps(tr).encode()))

    def run_all(self, sp: dict, trials: list[int], attempts: int, which: str = "parts", redo_rounds: int = 0) -> dict:
        """parts: trial by trial; within a trial each token runs its parts in order (main, workers, ha) in parallel with
        the other tokens. With redo_rounds > 0, when every token is done with trial t, up to that many redo rounds of
        trial t run before trial t+1 starts (trial t complete first). redo: the planned redo parts of `trials`."""
        env = child_env(self.model, self.src)
        status: dict = {}
        if which == "redo":
            self._parallel([(p["trial"], n, p) for n, p in sp["redo"].items() if p["trial"] in trials], attempts, env, status, sp)
            return status
        for t in trials:
            self._parallel([(t, n, p) for n, p in sp["parts"].items()], attempts, env, status, sp)
            if not all(self.part_done(t, n) for n in sp["parts"]):
                say(f"{self.model} t{t}: some parts are not done; stopping before redo and later trials (run 'run' again)")
                self.merge(sp, t)
                return status
            for _ in range(redo_rounds):
                if self.plan_redo(sp, [t]) == 0:
                    break
                self._parallel([(p["trial"], n, p) for n, p in sp["redo"].items() if p["trial"] == t
                                and not self.part_done(t, n)], attempts, env, status, sp)
            self.merge(sp, t)
        return status

    def _parallel(self, jobs: list, attempts: int, env: dict, status: dict, sp: dict) -> None:
        by_token: dict[str, list] = {}
        for t, part, p in jobs:
            by_token.setdefault(p["token"], []).append((t, part, p))

        def worker(jobs):
            for t, part, p in jobs:
                try:
                    status[(t, part)] = self.run_part(t, part, p, attempts, env)
                except Exception as e:             # platform unreachable etc.: leave it for the next invocation
                    say(f"{self.model} t{t} {part}: {type(e).__name__}: {e}")
                    status[(t, part)] = "failed"
                try:
                    self.merge(sp, t, quiet=True)
                except Exception as e:             # never let a merge kill the token's thread (its later parts)
                    say(f"merge t{t}: {type(e).__name__}: {e}")

        ths = [threading.Thread(target=worker, args=(jobs,), daemon=True) for jobs in by_token.values()]
        for th in ths:
            th.start()
        for th in ths:
            th.join()

    # ---- redo and merge ------------------------------------------------------------------------------------------
    def items_of(self, sp: dict, trial: int) -> tuple[dict, list, bool]:
        """(scenario -> item) keeping the latest attempt, the replaced items, complete?"""
        best, replaced, complete, digests = {}, [], True, set()
        order = [(n, p) for n, p in sp["parts"].items()] + \
                sorted(((n, p) for n, p in sp.get("redo", {}).items() if p["trial"] == trial), key=lambda x: x[1]["round"])
        for name, p in order:
            f = self.dir / f"t{trial}-{name}.json"
            if not f.exists():
                complete = False
                continue
            d = read_json(f)
            if d is None:                              # being written by agent_cli right now
                complete = False
                continue
            ag = f.with_suffix(".agent.json")
            digests.update(json.loads(ag.read_text()) if ag.exists() else ["unknown"])
            if d["run"]["status"] != "done":
                complete = False
            for it in d["items"]:
                if it.get("status") != "done":
                    continue
                it = {**it, "part": name, "run_id": d["run"]["id"], "isolation": p["isolation"]}
                if it["scenario_id"] in best:
                    replaced.append(best[it["scenario_id"]])
                best[it["scenario_id"]] = it
        want = {s for p in sp["parts"].values() for s in p["tasks"]}
        complete = complete and want <= set(best)
        self.digests = sorted(digests)
        return best, replaced, complete

    def part_done(self, trial: int, part: str) -> bool:
        f = self.dir / f"t{trial}-{part}.json"
        d = read_json(f) if f.exists() else None
        return bool(d) and d["run"]["status"] == "done"

    def merge(self, sp: dict, trial: int, quiet: bool = False) -> dict:
        with _merge_lock:                               # the token threads merge after every part
            return self._merge(sp, trial, quiet)

    def _merge(self, sp: dict, trial: int, quiet: bool) -> dict:
        best, replaced, complete = self.items_of(sp, trial)
        if not best:
            return {}
        merged = {"model": self.model, "tag": self.tag, "trial": trial, "seed": SEED_BASE + trial, "complete": complete,
                  "tasks_file": sp["tasks_file"], "tasks_sha": sp["tasks_sha"], "protocol": sp["protocol"],
                  "repo_head": git_head(), "agent_digests": self.digests, "items": sorted(best.values(), key=lambda i: i["scenario_id"]),
                  "replaced": replaced}
        (self.dir / f"t{trial}.json").write_text(json.dumps(merged, indent=1))
        if not quiet:
            n = len(best); ok = sum(i["outcome"] == "PASS" for i in best.values())
            say(f"t{trial}.json: {n}/{sp['n_tasks']} items, {ok} PASS, complete={complete}, {len(replaced)} replaced")
        return merged

    def plan_redo(self, sp: dict, trials: list[int]) -> int:
        """Plan a new redo round, unless redo parts of these trials are still unfinished (those are run first)."""
        pending = [n for n, p in sp.get("redo", {}).items() if p["trial"] in trials and not self.part_done(p["trial"], n)]
        if pending:
            say(f"unfinished redo parts are run first: {', '.join(pending)}")
            return len(pending)
        rnd = 1 + max((p["round"] for p in sp.get("redo", {}).values()), default=0)
        free = [tok for tok in sp["tokens"]                # tokens holding another open run (e.g. a later trial's part)
                if not any(o["status"] == "open" for o in Client(PLATFORM, token_of(tok)).runs())] or sp["tokens"]
        n = 0
        for t in trials:
            best, _, _ = self.items_of(sp, t)
            bad = sorted(s for s, it in best.items() if needs_redo(it))
            for g, iso in GROUPS:                    # routed by topology, not by the part the item came from
                chunk = [s for s in bad if group_of(s) == g]
                for k, (tok, sub) in enumerate(zip(free, deal(g, chunk, free))):
                    if sub:
                        sp.setdefault("redo", {})[f"redo{rnd}-t{t}-{g}-{k + 1}"] = {"token": tok, "group": g, "isolation": iso,
                                                                                "tasks": sub, "trial": t, "round": rnd}
                        n += len(sub)
            say(f"t{t}: {len(bad)} item(s) to redo: {', '.join(bad) or '-'}")
        self.save_split(sp)
        return n


CANI_UNUSABLE = re.compile(r"^auth can-i unusable: rc=\d+ (yes|no)\b")


def read_json(f: Path, tries: int = 5):
    """A results file that agent_cli may be rewriting at this moment: retry a partial read, None if it stays partial."""
    for _ in range(tries):
        try:
            return json.loads(f.read_text())
        except json.JSONDecodeError:
            time.sleep(1)
    return None


def needs_redo(it: dict) -> bool:
    """Ended by the harness/platform, or INVALID -- except an INVALID whose only errors are k8s.can_i answers the old
    verifier could not read (a rerun would reproduce it; analysis/lib/runs.py regrades it instead)."""
    ended = str((it.get("harness") or {}).get("ended", ""))
    if ended == "api_error:invalid_request":
        return False                # the API refused the model's command (empty, too long, unknown target): model failure
    if ended.startswith(REDO_ENDED):
        return True
    if not it.get("harness") and it.get("outcome") in ("PASS", "FAIL"):
        return True                 # no agent stats: closed by the platform (deadline) while no agent drove it
    if it.get("outcome") != "INVALID":
        return False
    errs = [c for c in (it.get("result") or {}).get("criteria", []) if c.get("status") == "error"]
    return not (errs and all(CANI_UNUSABLE.match(str(c.get("evidence", ""))) for c in errs))


def git_head() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    except OSError:
        return ""


AGENT_FILES = ("agent_cli.py", "agent_client.py", "models.py")


def agent_src(ref: str | None, root: Path) -> Path:
    """src/ of the agent: the working tree, or `git archive <ref> src` unpacked once under <root>/.agent-src/ so that
    edits made to the tree during a long run cannot change the protocol (needs a git checkout)."""
    if not ref:
        return REPO / "src"
    sha = subprocess.run(["git", "rev-parse", "--verify", f"{ref}^{{commit}}"], cwd=REPO, capture_output=True,
                         text=True).stdout.strip()
    if not sha:
        raise SystemExit(f"unknown git ref {ref} (--agent-ref needs a git checkout of the repository)")
    dst = root / ".agent-src" / sha[:12]
    if not (dst / "src" / "kubearena" / "agent_cli.py").exists():
        dst.mkdir(parents=True, exist_ok=True)
        arc = subprocess.run(["git", "archive", sha, "src"], cwd=REPO, capture_output=True, check=True).stdout
        subprocess.run(["tar", "-x", "-C", str(dst)], input=arc, check=True)
    return dst / "src"


def agent_digest(src: Path) -> str:
    h = hashlib.sha256()
    for f in AGENT_FILES:
        h.update((src / "kubearena" / f).read_bytes())
    return h.hexdigest()[:16]


def child_env(model: str, src: Path) -> dict:
    """Environment of agent_cli. Keys are passed by variable name only (--api-key-env); never printed or logged.
    A gateway with a private CA: set SSL_CERT_FILE to its CA bundle."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(src) + os.pathsep + env.get("PYTHONPATH", "")
    env["KA_URL"] = PLATFORM
    if model == "claude-opus-5-5":
        if not env.get("ANTHROPIC_API_KEY"):
            raise SystemExit("set ANTHROPIC_API_KEY")
        return env
    if model == "gpt-oss-120b":
        if not OSS120:
            raise SystemExit("set KA_LLM_BASE_URL (or KA_OSS120_BASE_URL) to the endpoint that serves gpt-oss-120b")
        if not (env.get("KA_OSS120_API_KEY") or env.get("KA_LLM_API_KEY")):
            raise SystemExit("set KA_LLM_API_KEY (or KA_OSS120_API_KEY)")
        if not env.get("KA_OSS120_API_KEY"):
            env["KA_OSS120_API_KEY"] = env["KA_LLM_API_KEY"]
        return env
    if not GATEWAY:
        raise SystemExit("set KA_LLM_BASE_URL to the OpenAI-compatible endpoint that serves the model")
    if not env.get("KA_LLM_API_KEY"):
        raise SystemExit("set KA_LLM_API_KEY")
    return env


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=["run", "redo", "merge", "status", "split", "regroup"])
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", type=Path, help="task list (one id per line); required the first time")
    ap.add_argument("--trials", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--tokens", nargs="+", help="agent token names ($KA_TOKEN_DIR/agent-<name>.token; default "
                    "bench-<model>-a and bench-<model>-b)")
    ap.add_argument("--root", type=Path, default=REPO / "runs" / "agents",
                    help="output root (default runs/agents; the released runs of the paper are in results/runs, same layout)")
    ap.add_argument("--tag", help="sub-directory and run-name suffix, e.g. smoke")
    ap.add_argument("--agent-ref", help="run the agent code of this git ref instead of the working tree (git checkout only)")
    ap.add_argument("--redo-rounds", type=int, default=2, help="run: redo rounds after each trial, before the next")
    ap.add_argument("--attempts", type=int, default=6, help="tries per part when agent_cli fails (endpoint down)")
    a = ap.parse_args(argv)
    b = Bench(a.model, a.root, a.tag, agent_src(a.agent_ref, a.root))
    if a.cmd in ("run", "split"):
        sp = b.load_split() if b.split_f.exists() and not a.tasks else \
            b.make_split(a.tasks or ap.error("--tasks is required the first time"), a.tokens or DEFAULT_TOKENS[a.model])
        for name, p in sp["parts"].items():
            say(f"{name}: {len(p['tasks'])} task(s), token {p['token']}, isolation {p['isolation']}")
        if a.cmd == "split":
            return 0
        st = b.run_all(sp, a.trials, a.attempts, redo_rounds=a.redo_rounds)
    elif a.cmd == "regroup":
        sp = b.load_split()
        say(f"regroup: {b.regroup(sp)} case(s) moved")
        for name, p in sp["parts"].items():
            say(f"{name}: {len(p['tasks'])} task(s), token {p['token']}, isolation {p['isolation']}")
        return 0
    elif a.cmd == "redo":
        sp = b.load_split()
        if b.plan_redo(sp, a.trials) == 0:
            return 0
        st = b.run_all(sp, a.trials, a.attempts, which="redo")
    else:
        sp = b.load_split()
        st = {}
    for t in a.trials:
        b.merge(sp, t)
    if a.cmd == "status":
        for t in a.trials:
            for part in list(sp["parts"]) + [n for n, p in sp.get("redo", {}).items() if p["trial"] == t]:
                f = b.dir / f"t{t}-{part}.json"
                d = json.loads(f.read_text()) if f.exists() else None
                pr = d["run"]["progress"] if d else {}
                print(f"t{t} {part:22s} {d['run']['status'] if d else '-':5s} {pr.get('done', 0)}/{pr.get('total', '?')} "
                      f"pass {pr.get('passed', 0)}")
    return 1 if any(v != "done" for v in st.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
