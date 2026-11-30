"""Escalation from a local agent to a stronger model (AGENT'27 paper; docs/1-research/papers/agent-brief.md).

Nothing here changes H0. The H0 loops in `agent_cli` accept an optional `monitor`; without one they are unchanged.

  Monitor        per-step run-time signals of one actor (local or strong), written into the item's harness record
                 under "signals"; in mode "stop" it ends the actor's loop when a trigger fires or a budget is spent
  evaluate()     the triggers T1-T4 as a pure function of the step log, so thresholds can be re-tuned offline on dev
  decide()       restart policies (P2, P3a): escalate a finished local attempt or not, from its harness record only
  make_continuation_agent()   P3b: local runs until a trigger fires, then the strong model takes over the same task
                 in the same sandbox, with a transcript of what the local agent did

Policies may use run-time signals only: exit codes, malformed replies, repetition, budgets. The verifier's grade
(`outcome`, `result`) is never read here; it is used only to score the runs afterwards.

Triggers (brief §3): T1 repeated invalid actions; T2 repeated execution errors; T3 no progress; T4 budget nearly spent.
Command classes come from the H1 classifier (`h1.agent.is_mutating`, `is_check`): write / read / unknown.
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import asdict, dataclass, field

from .h1.agent import is_check, is_mutating

SIGNALS_VERSION = "esc-signals-0.1"
TRIGGERS = ("T1", "T2", "T3", "T4")


# Input fixes found by an audit of the classifier: the H1 rules read the node name `cp-1` as the `cp`
# verb and `2>/dev/null` as a redirect into a file. Both are rewritten before the H1 classifier sees the script.
_SANITISE = [(re.compile(r"\b(cp|w)-(\d+)\b"), r"node\2"), (re.compile(r"(?:[12&]?>>?)\s*/dev/null"), "")]


def command_class(script: str, sanitise: bool = True) -> str:
    """write | read | unknown, from the H1 classifier (no new rules; `sanitise` only fixes two input confusions)."""
    if sanitise:
        for rx, sub in _SANITISE:
            script = rx.sub(sub, script)
    if is_mutating(script):
        return "write"
    return "read" if is_check(script) else "unknown"


_WS = re.compile(r"\s+")


def _norm(script: str) -> str:
    return _WS.sub(" ", script.strip())


@dataclass
class Thresholds:
    t1_invalid_streak: int = 3        # malformed replies in a row
    t1_invalid_total: int = 5         # malformed replies in the attempt
    # True since 2026-10-28 (dev P0 x2 + live P3b): early bursts of invalid tool calls before any command are common for
    # gpt-oss and the offline score is unchanged (13/15 failures, 7 false at both settings)
    t1_after_exec: bool = True        # the streak rule counts only after the first accepted command (the total rule always)
    t2_error_streak: int = 3          # failed commands (exit != 0 or timeout) in a row
    t2_same_error: int = 2            # the same command failing with the same stderr this many times
    # T3/T4 defaults tuned on a development split of the tasks: the
    # repeat rule and an early T4 only added false escalations on dev (6 -> 2 at the same 7/8 failures caught)
    t3_no_write: int = 16             # commands since the last successful write (or since the start)
    t3_repeat: int = 999              # the same command run this many times (999: off)
    t4_frac: float = 1.0              # steps used >= t4_frac * step budget of the actor
    enabled: tuple[str, ...] = TRIGGERS

    @property
    def label(self) -> str:
        return (f"t1={self.t1_invalid_streak}/{self.t1_invalid_total}{'a' if self.t1_after_exec else ''},t2={self.t2_error_streak}/{self.t2_same_error},"
                f"t3={self.t3_no_write}/{self.t3_repeat},t4={self.t4_frac},on={'+'.join(self.enabled)}")


@dataclass
class Budgets:
    """Separate budgets of an escalation policy (brief §6 A2); all of them go into the run labels."""
    local_step_budget: int = 30
    retry_budget: int = 1             # P2: number of local re-attempts after a reset
    frontier_step_budget: int = 30
    max_frontier_calls: int = 40      # model calls of the strong model per task
    total_wall_time: int = 3000       # seconds per task (platform task_seconds of a continuation run)
    total_cost: int = 2_000_000       # tokens in + out of all models per task (a proxy; USD is computed afterwards)


def scan(events: list[dict], th: Thresholds, step_budget: int | None):
    """Yield (index, state, conditions) for every event: the counters behind T1-T4 and which trigger conditions hold
    there (all four, whatever `th.enabled` says). Pure, so the triggers can be re-evaluated offline."""
    inv_streak = inv_total = err_streak = since_write = steps = 0
    same_err: dict[tuple, int] = {}
    seen: dict[str, int] = {}
    for i, e in enumerate(events):
        cond = []
        if e["kind"] == "invalid":
            inv_streak += 1
            inv_total += 1
            if (inv_streak >= th.t1_invalid_streak and (steps > 0 or not th.t1_after_exec)) or inv_total >= th.t1_invalid_total:
                cond.append("T1")
        elif e["kind"] == "exec":
            inv_streak = 0
            steps += 1
            failed = bool(e.get("failed"))
            err_streak = err_streak + 1 if failed else 0
            n_same = 0
            if failed:
                key = (e.get("cmd_key"), e.get("err_key"))
                n_same = same_err[key] = same_err.get(key, 0) + 1
            since_write = 0 if e.get("cls") == "write" and not failed else since_write + 1
            ck = e.get("cmd_key", "")
            seen[ck] = seen.get(ck, 0) + 1
            if err_streak >= th.t2_error_streak or n_same >= th.t2_same_error:
                cond.append("T2")
            if since_write >= th.t3_no_write or seen[ck] >= th.t3_repeat:
                cond.append("T3")
            if step_budget and steps >= th.t4_frac * step_budget:
                cond.append("T4")
        state = {"inv_streak": inv_streak, "inv_total": inv_total, "err_streak": err_streak,
                 "since_write": since_write, "repeat": seen.get(e.get("cmd_key", ""), 0) if e["kind"] == "exec" else 0,
                 "steps": steps}
        yield i, state, cond


def evaluate(events: list[dict], th: Thresholds, step_budget: int | None) -> tuple[str, int] | None:
    """First enabled trigger that fires over the event log -> (trigger, event index), or None."""
    for i, _, cond in scan(events, th, step_budget):
        for t in cond:
            if t in th.enabled:
                return t, i
    return None


class Monitor:
    """Observer for one actor in an agent_cli H0 loop (the `monitor=` argument).

    mode "log": never stops the loop: the actor behaves exactly as H0 and the signals are recorded (`step_budget` is then
    only the reference for T4). mode "budget": stops when one of the budgets given here is spent (None = no limit).
    mode "stop": stops at the first enabled trigger as well.
    """

    def __init__(self, role: str = "local", th: Thresholds | None = None, mode: str = "log",
                 step_budget: int | None = None, call_budget: int | None = None, token_budget: int | None = None,
                 obs_keep: int = 600, assist=None):
        self.role, self.th, self.mode = role, th or Thresholds(), mode
        self.step_budget, self.call_budget, self.token_budget = step_budget, call_budget, token_budget
        self.obs_keep = obs_keep
        self.events: list[dict] = []
        self.outputs: list[str] = []          # clipped outputs for a continuation transcript; not in the record
        self.calls = self.tokens_in = self.tokens_out = 0
        self.last_call: dict = {}
        self.fired: tuple[str, int] | None = None
        self.stop_reason: str | None = None
        self.t0 = time.monotonic()
        self.assist = assist                  # StrongAssist for the gates T5/T6 (P4, P5, P7); None: no gate
        self.task_text = ""

    # hooks called by agent_cli -------------------------------------------------------------------------------
    def start(self, task: dict, history: list) -> None:
        self.t0 = time.monotonic()
        t = task.get("task") or {}
        self.task_text = f"# {t.get('title', '')}\n\n{t.get('text_md', '')}"

    def gate(self, script: str, target: str) -> dict | None:
        return self.assist.before_command(self, script, target) if self.assist else None

    def gate_submit(self, summary: str) -> str | None:
        return self.assist.before_submit(self, summary) if self.assist else None

    def on_reply(self, reply, kind: str, why: str = "") -> None:
        self.calls += 1
        ti, to = (reply.tokens_in or 0, reply.tokens_out or 0) if reply else (0, 0)
        self.tokens_in += ti
        self.tokens_out += to
        self.last_call = {"call": self.calls, "tokens_in": ti, "tokens_out": to,
                          "latency_s": round(reply.latency_s, 2) if reply else None}
        if kind == "malformed":
            self._add({"kind": "invalid", "why": why[:120], **self.last_call})
        elif kind == "submit":
            self._add({"kind": "submit", **self.last_call})

    def on_exec(self, script: str, target: str, r: dict) -> None:
        if not r.get("accepted", True):
            self._add({"kind": "refused", **self.last_call})
            return
        failed = r.get("exit_code") not in (0, None) or bool(r.get("timed_out"))
        err = (r.get("stderr") or "").strip().splitlines()
        b = r.get("budget") or {}
        self._add({"kind": "exec", **self.last_call, "cls": command_class(script), "target": target,
                   "cmd": script[:400], "cmd_key": f"{target}:{_norm(script)[:300]}",
                   "exit": r.get("exit_code"), "timed_out": bool(r.get("timed_out")), "failed": failed,
                   "err_key": err[-1][:160] if failed and err else "",
                   "steps_left": b.get("steps_left"), "seconds_left": b.get("seconds_left")})
        out = (r.get("stdout") or "") + (("\n[stderr] " + r["stderr"]) if r.get("stderr") else "")
        self.outputs.append(out if len(out) <= self.obs_keep else out[: self.obs_keep] + " ...[clipped]")

    def stop(self) -> str | None:
        if self.stop_reason:
            return self.stop_reason
        if self.mode == "log":
            return None
        steps = sum(1 for e in self.events if e["kind"] == "exec")
        why = None
        if self.mode == "stop" and self.fired:
            why = self.fired[0]
        elif self.step_budget is not None and steps >= self.step_budget:
            why = "step_budget"
        elif self.call_budget is not None and self.calls >= self.call_budget:
            why = "call_budget"
        elif self.token_budget is not None and self.tokens_in + self.tokens_out >= self.token_budget:
            why = "token_budget"
        self.stop_reason = why
        return why

    def finish(self) -> dict:
        steps = [e for e in self.events if e["kind"] == "exec"]
        cls = {c: sum(1 for e in steps if e["cls"] == c) for c in ("read", "write", "unknown")}
        return {"signals": {
            "version": SIGNALS_VERSION, "role": self.role, "mode": self.mode, "thresholds": asdict(self.th),
            "step_budget": self.step_budget, "first_trigger": ({"trigger": self.fired[0], "event": self.fired[1]}
                                                              if self.fired else None),
            "stopped": self.stop_reason, "steps": len(steps), "classes": cls,
            "invalid": sum(1 for e in self.events if e["kind"] == "invalid"),
            "failed": sum(1 for e in steps if e["failed"]), "calls": self.calls,
            "tokens_in": self.tokens_in, "tokens_out": self.tokens_out,
            "seconds": round(time.monotonic() - self.t0, 1), "events": self.events,
            **({"assist": self.assist.summary()} if self.assist else {})}}

    def transcript(self, keep_full: int = 8) -> str:
        """The actor's commands so far, oldest first; the last `keep_full` with their clipped output."""
        execs = [e for e in self.events if e["kind"] == "exec"]
        rows = []
        for j, (e, out) in enumerate(zip(execs, self.outputs)):
            head = f"### step {j + 1} (on {e['target']}, exit code {e['exit']}{', timed out' if e['timed_out'] else ''})"
            body = f"```bash\n{e['cmd']}\n```"
            if j >= len(execs) - keep_full and out.strip():
                body += f"\noutput:\n```\n{out.strip()}\n```"
            rows.append(head + "\n" + body)
        return "\n\n".join(rows) if rows else "(no command yet)"

    # internals -----------------------------------------------------------------------------------------------
    def _add(self, e: dict) -> None:
        e["i"] = len(self.events)
        e["t"] = round(time.monotonic() - self.t0, 1)
        self.events.append(e)
        *_, (i, state, cond) = scan(self.events, self.th, self.step_budget)
        e["state"], e["flags"] = state, cond          # recorded at every event, whether or not the actor stops
        if self.fired is None:
            hit = [t for t in cond if t in self.th.enabled]
            if hit:
                self.fired = (hit[0], i)


def first_trigger(signals: dict, th: Thresholds, step_budget: int | None = None) -> tuple[str, int] | None:
    """Re-evaluate the triggers over a recorded attempt with other thresholds (offline tuning on dev)."""
    return evaluate(signals.get("events") or [], th, step_budget if step_budget is not None else signals.get("step_budget"))


def decide(harness: dict | None, th: Thresholds, step_budget: int) -> dict:
    """Restart policies (P2, P3a): escalate this finished local attempt? Uses the harness record only (signals and how
    the loop ended), never the verifier's grade. Returns {escalate, why, upto}; `upto` = model calls spent up to the
    decision (an attempt stopped at its trigger would have spent these)."""
    h = harness or {}
    sig = h.get("signals") or {}
    hit = first_trigger(sig, th, step_budget)
    if hit:
        ev = sig["events"][hit[1]]
        return {"escalate": True, "why": hit[0], "upto_call": ev.get("call"), "upto_event": hit[1]}
    ended = str(h.get("ended") or "")
    if ended in ("budget", "too_many_malformed_replies") or ended.startswith(("harness_error", "api_error")):
        return {"escalate": True, "why": f"ended:{ended}", "upto_call": sig.get("calls"), "upto_event": None}
    return {"escalate": False, "why": None, "upto_call": sig.get("calls"), "upto_event": None}


def tokens_upto(signals: dict, upto_call: int | None) -> tuple[int, int]:
    """Tokens (in, out) of the model calls up to and including `upto_call` (None: all)."""
    ti = to = 0
    seen = set()
    for e in signals.get("events") or []:
        c = e.get("call")
        if c is None or c in seen or (upto_call is not None and c > upto_call):
            continue
        seen.add(c)
        ti += e.get("tokens_in") or 0
        to += e.get("tokens_out") or 0
    return ti, to


# P3b: continuation cascade ----------------------------------------------------------------------------------

def continuation_task(task: dict, mon: Monitor, reason: str, keep_full: int = 8) -> dict:
    """The task view for the strong model: the original statement plus what the local agent did, oldest first. The
    last `keep_full` commands keep their (clipped) output; earlier ones only the command and exit code."""
    t = dict(task["task"])
    execs = [e for e in mon.events if e["kind"] == "exec"]
    invalid = sum(1 for e in mon.events if e["kind"] == "invalid")
    why = {"T1": "it kept sending invalid replies", "T2": "its commands kept failing", "T3": "it stopped making progress",
           "T4": "it used most of its step budget", "step_budget": "it used its step budget"}.get(reason, reason)
    t["text_md"] = (t["text_md"] + "\n\n## Work so far\n\nAnother agent worked on this task first and was stopped because "
                    f"{why}. It ran {len(execs)} command(s){f' and sent {invalid} invalid replies' if invalid else ''}. "
                    "The cluster is in the state its commands left: do not assume its changes are correct. Continue from "
                    "the current state, fix what is still needed, verify, then submit.\n\n" + mon.transcript(keep_full))
    return {**task, "task": t}


def make_continuation_agent(local_factory, strong_factory, th: Thresholds, budgets: Budgets, log=print):
    """P3b. `local_factory(monitor)` / `strong_factory(monitor)` -> an agent_cli agent function. The platform item must
    allow local_step_budget + frontier_step_budget steps; this wrapper enforces each actor's share."""
    def agent(client, rid: str, task: dict, item: dict) -> dict:
        mon_l = Monitor("local", th, mode="stop", step_budget=budgets.local_step_budget)
        st_l = local_factory(mon_l)(client, rid, task, item) or {}
        out = {"policy": "P3b", "local": st_l, "escalated": False}
        ended = str(st_l.get("ended") or "")
        if not ended.startswith("escalate:"):
            return out | _totals(st_l, None)
        reason = ended.split(":", 1)[1]
        log(f"    escalate ({reason}) after {mon_l.finish()['signals']['steps']} local step(s)")
        out |= {"escalated": True, "trigger": reason}
        used = mon_l.tokens_in + mon_l.tokens_out
        mon_s = Monitor("strong", th, mode="budget", step_budget=budgets.frontier_step_budget,
                        call_budget=budgets.max_frontier_calls, token_budget=max(budgets.total_cost - used, 1))
        st_s = strong_factory(mon_s)(client, rid, continuation_task(task, mon_l, reason), item) or {}
        if str(st_s.get("ended") or "").startswith("escalate:"):     # the strong model's own budget ran out
            client.submit(rid, "harness: the strong model's budget ran out")
        out["strong"] = st_s
        return out | _totals(st_l, st_s)
    return agent


def _totals(st_l: dict, st_s: dict | None) -> dict:
    s = st_s or {}
    return {"ended": (s or st_l).get("ended"), "local_tokens": (st_l.get("tokens_in") or 0) + (st_l.get("tokens_out") or 0),
            "strong_tokens": (s.get("tokens_in") or 0) + (s.get("tokens_out") or 0), "strong_calls": s.get("model_calls") or 0}


# P4, P5, P7: the strong model at a gate before a state-changing command (T5) or before submit (T6) -------------------

_DESTRUCTIVE = re.compile(r"\bkubectl\b[^\n|;&]*\b(delete|drain|cordon|taint|replace\s+--force|rollout\s+undo)\b"
                          r"|\bscale\b[^\n]*--replicas[= ]0\b|\b(rm\s+-|kubeadm|etcdctl|etcdutl|systemctl|swapoff)\b")
_SENSITIVE = re.compile(r"\b(clusterroles?|clusterrolebindings?|roles?|rolebindings?|networkpolic(y|ies)|netpol|nodes?|"
                        r"persistentvolumes?|pv|storageclass(es)?|sc|crds?|customresourcedefinitions?|csr|"
                        r"certificatesigningrequests?|namespaces?|ns|validatingwebhookconfigurations?|"
                        r"mutatingwebhookconfigurations?|priorityclass(es)?)\b|/etc/kubernetes|/var/lib/kubelet|"
                        r"kind:\s*(ClusterRole|ClusterRoleBinding|Role|RoleBinding|NetworkPolicy|PersistentVolume|"
                        r"StorageClass|CustomResourceDefinition|Namespace)\b")
# narrow scope (dev-tuned 2026-10-29): cluster-scoped or node-level objects only. The broad list above also matched every
# NetworkPolicy, Role and namespace write, so P5 reviewed 123 of 155 writes on dev (79%): not selective
_CLUSTER_SCOPE = re.compile(r"\b(clusterroles?|clusterrolebindings?|nodes?|persistentvolumes?|pv|storageclass(es)?|crds?|"
                            r"customresourcedefinitions?|csr|certificatesigningrequests?|validatingwebhookconfigurations?|"
                            r"mutatingwebhookconfigurations?|priorityclass(es)?)\b|/etc/kubernetes|/var/lib/kubelet|"
                            r"kind:\s*(ClusterRole|ClusterRoleBinding|PersistentVolume|StorageClass|CustomResourceDefinition|"
                            r"CertificateSigningRequest|Node)\b|\bdelete\s+(ns|namespaces?)\b")
# APIs newer than most training data (feature, version); extend from docs/2-benchmark as needed
_RECENT = re.compile(r"restartPolicy:\s*Always|\bsidecar\b|ValidatingAdmissionPolicy|gateway\.networking\.k8s\.io|"
                     r"\bclusterTrustBundle|\btrafficDistribution\b|\bsleep:\s*\n|\bmatchLabelKeys\b")


def risk_reasons(script: str, target: str, mon: "Monitor", profile: str = "narrow") -> list[str]:
    """Run-time risk signals of a proposed write (brief §5) for the selective gate (P5, P7-selective).
    profile "broad" = the first version (namespaced sensitive kinds, any recent error); "narrow" = dev-tuned; "action" =
    the action's own risk only (no failure history: on dev, `failed_writes` triggered 43 of P5-narrow's 55 reviews)."""
    why = []
    if _DESTRUCTIVE.search(script):
        why.append("destructive")
    if target != "base" or (_SENSITIVE if profile == "broad" else _CLUSTER_SCOPE).search(script):
        why.append("scope")
    if _RECENT.search(script):
        why.append("recent_api")
    last = next((e for e in reversed(mon.events) if e["kind"] == "exec"), None)
    if profile == "broad" and last and (last["state"]["err_streak"] > 0 or last["state"]["repeat"] >= 2):
        why.append("error_history")
    if profile != "action" and sum(1 for e in mon.events if e["kind"] == "exec" and e["cls"] == "write" and e["failed"]) >= 2:
        why.append("failed_writes")
    return why


REVIEW_PROMPT = """You review one shell command that a Kubernetes administrator agent proposes to run next, before it runs, on a
live cluster (CKA/CKAD-style task). You see the task, the agent's commands so far with their results, and the proposal.
Reply with exactly two lines:
VERDICT: ACCEPT or VERDICT: REJECT
REASON: one or two sentences. If you reject, say what is wrong and what to do instead.
Reject only when the command is wrong for the task, will fail, or does harm. Do not reject a command only because it
could be written differently."""

# v2 (dev, 2026-10-29): qwen v1 rejected 63% of correct construction proposals; v2 makes ACCEPT the default and
# requires a concrete, checkable reason to reject
REVIEW_PROMPT_V2 = """You review one shell command that a Kubernetes administrator agent proposes to run next, before it runs, on a
live cluster (CKA/CKAD-style task). You see the task, the agent's commands so far with their results, and the proposal.
Reply with exactly two lines:
VERDICT: ACCEPT or VERDICT: REJECT
REASON: one or two sentences. If you reject, quote what in the task or in the outputs shown makes the command wrong.
ACCEPT is the default. REJECT only if you can point to a concrete reason that the command contradicts the task, will
fail (for example a syntax error or a missing object visible in the outputs), or does harm beyond the task. Do NOT
reject because you would do it differently, because an output is not shown, because verification is missing, or
because you are unsure whether a flag or API exists: when unsure, ACCEPT."""
REVIEW_PROMPTS = {"v1": None, "v2": REVIEW_PROMPT_V2}          # v1 = REVIEW_PROMPT (defined above)

SUBMIT_PROMPT = """You review a Kubernetes administrator agent that wants to end its task (CKA/CKAD-style) now. You see the task
and its commands so far with their results. Is every requirement of the task met and shown by the outputs?
Reply with exactly two lines:
VERDICT: ACCEPT or VERDICT: REJECT
REASON: one or two sentences; if you reject, name the requirement that is not met or not shown."""

GENERATE_PROMPT = """You are an expert Kubernetes administrator. Another agent works on the task below on a live cluster and
proposes the next command (a state-changing one). Write the command that should run at this step instead: the same one
if it is right, or a better one. Reply with ONE shell script in a fenced ```bash block and nothing else. Put `# on: <host>`
as its first line to run it on another host than `base`. Each command runs in a fresh `bash -lc` with no tty or stdin."""

_HEREDOC = re.compile(r"<<-?\s*'?\"?(\w+)'?\"?[^\n]*\n(.*?)\n\1\b", re.S)
_KVERB = re.compile(r"\bkubectl\b(?P<pre>[^\n|;&]*?)\b(?:patch|replace|delete|scale|label|annotate|edit|set\s+\w+|"
                    r"rollout\s+\w+|autoscale|expose)\s+(?P<kind>[a-z][a-z.]*)(?:/|\s+)(?P<name>[a-z0-9][a-z0-9.-]*)"
                    r"(?P<post>[^\n|;&]*)")
_NS = re.compile(r"(?:-n|--namespace)[ =]([a-z0-9][a-z0-9-]*)")


def targets(script: str, limit: int = 3) -> list[tuple[str, str, str | None]]:
    """(kind, name, namespace) of the objects a write names: here-document manifests and `kubectl <verb> kind name`."""
    import yaml
    out = []
    for m in _HEREDOC.finditer(script):
        try:
            docs = list(yaml.safe_load_all(m.group(2)))
        except yaml.YAMLError:
            continue
        for d in docs:
            if isinstance(d, dict) and d.get("kind") and isinstance(d.get("metadata"), dict) and d["metadata"].get("name"):
                ns = d["metadata"].get("namespace") or (_NS.search(script).group(1) if _NS.search(script) else None)
                out.append((d["kind"], d["metadata"]["name"], ns))
    for m in _KVERB.finditer(script):
        ns = _NS.search(m.group("pre") + " " + m.group("post"))
        out.append((m.group("kind"), m.group("name"), ns.group(1) if ns else None))
    seen, uniq = set(), []
    for t in out:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    return uniq[:limit]


def state_probe_command(objs: list[tuple[str, str, str | None]]) -> str:
    return " ; ".join(f"kubectl get {k} {n}{f' -n {ns}' if ns else ''} -o json 2>&1 ; echo '<<<END>>>'" for k, n, ns in objs)


def render_state(stdout: str, cap: int = 2500) -> str:
    """Objects as JSON without the last-applied annotation, managedFields and bookkeeping fields."""
    out = []
    for chunk in (stdout or "").split("<<<END>>>"):
        chunk = chunk.strip()
        if not chunk:
            continue
        try:
            o = json.loads(chunk)
        except json.JSONDecodeError:
            out.append(chunk[:300])
            continue
        md = o.get("metadata", {})
        for k in ("managedFields", "uid", "resourceVersion", "creationTimestamp", "generation", "selfLink"):
            md.pop(k, None)
        (md.get("annotations") or {}).pop("kubectl.kubernetes.io/last-applied-configuration", None)
        if md.get("annotations") == {}:
            md.pop("annotations")
        out.append(json.dumps(o, indent=1))
    text = "\n".join(out)
    return text if len(text) <= cap else text[:cap] + "\n... [clipped]"


_VERDICT = re.compile(r"VERDICT:\s*(ACCEPT|REJECT)", re.I)
_REASON = re.compile(r"REASON:\s*(.+)", re.I | re.S)


class StrongAssist:
    """The strong model at the gates. role: "review" (accept/reject, the local agent revises) or "generate" (
    the strong model writes this step's command, then control returns to the local agent). when: "all" (every write,
    T5 for P4 / P7) or "selective" (writes with a risk signal, P5 / P7-selective). `t6`: also review before submit.
    Budgets: `max_calls` strong calls per task; after `max_rejects_in_row` rejections in a row the next proposal runs."""

    def __init__(self, model, role: str = "review", when: str = "all", t6: bool = False, max_calls: int = 40,
                 max_rejects_in_row: int = 2, max_submit_rejects: int = 1, risk_profile: str = "narrow",
                 context: str = "history", prompt: str = "v2"):
        assert role in ("review", "generate") and when in ("all", "selective") and context in ("history", "state")
        self.model, self.role, self.when, self.t6 = model, role, when, t6
        self.risk_profile, self.context = risk_profile, context
        self.prompt = prompt
        self.review_prompt = REVIEW_PROMPTS[prompt] or REVIEW_PROMPT
        self.probes = 0
        self.max_calls, self.max_rejects_in_row, self.max_submit_rejects = max_calls, max_rejects_in_row, max_submit_rejects
        self.calls = self.tokens_in = self.tokens_out = 0
        self.seconds = 0.0
        self.rejects_in_row = self.submit_rejects = 0
        self.counts = {"considered": 0, "gated": 0, "accept": 0, "reject": 0, "replace": 0, "same": 0, "skipped_budget": 0,
                       "forced_accept": 0, "submit_accept": 0, "submit_reject": 0, "unparsed": 0}

    def _ask(self, system: str, user: str) -> str:
        r = self.model.generate([{"role": "system", "content": system}, {"role": "user", "content": user}])
        self.calls += 1
        self.tokens_in += r.tokens_in or 0
        self.tokens_out += r.tokens_out or 0
        self.seconds += r.latency_s
        return r.text or ""

    def _context(self, mon: Monitor, objs: list | None = None) -> str:
        s = f"## Task\n\n{mon.task_text}\n\n## Commands so far (oldest first)\n\n{mon.transcript()}"
        if self.context == "state" and objs and getattr(mon, "probe", None):
            r = mon.probe(state_probe_command(objs))          # a harness lookup: not shown to the local agent
            self.probes += 1
            if r is not None:
                s += ("\n\n## Current state of the objects concerned (harness lookup now; the last-applied annotation "
                      "and managedFields are removed)\n\n```json\n" + render_state(r.get("stdout") or r.get("stderr") or "")
                      + "\n```")
        return s

    def _log(self, mon: Monitor, **e) -> None:
        mon.events.append({"kind": "gate", "i": len(mon.events), "t": round(time.monotonic() - mon.t0, 1),
                           "strong_call": self.calls, **e})

    def before_command(self, mon: Monitor, script: str, target: str) -> dict | None:
        if command_class(script) != "write":
            return None
        self.counts["considered"] += 1
        risk = risk_reasons(script, target, mon, self.risk_profile)
        if self.when == "selective" and not risk:
            return None
        if self.calls >= self.max_calls:
            self.counts["skipped_budget"] += 1
            return None
        self.counts["gated"] += 1
        prop = f"## Proposed next command (on {target})\n\n```bash\n{script}\n```"
        if self.role == "generate":
            from .agent_cli import parse_reply
            text = self._ask(GENERATE_PROMPT, self._context(mon) + "\n\n" + prop)
            kind, new, host = parse_reply(text)
            if kind != "command":
                self.counts["unparsed"] += 1
                self._log(mon, point="T5", role="generate", action="keep", risk=risk, orig=script[:400], why="no command")
                return None
            if _norm(new) == _norm(script) and host == target:
                self.counts["same"] += 1
                self._log(mon, point="T5", role="generate", action="same", risk=risk, orig=script[:400])
                return None
            self.counts["replace"] += 1
            self._log(mon, point="T5", role="generate", action="replace", risk=risk, orig=script[:400], new=new[:400],
                      new_target=host)
            return {"action": "replace", "script": new, "target": host,
                    "note": f"[supervisor] Your command was not run. This command ran instead (on {host}):\n```bash\n{new}\n```"}
        text = self._ask(self.review_prompt, self._context(mon, targets(script)) + "\n\n" + prop)
        m = _VERDICT.search(text)
        reason = (_REASON.search(text).group(1).strip() if _REASON.search(text) else text.strip())[:600]
        if not m:
            self.counts["unparsed"] += 1
        if not m or m.group(1).upper() == "ACCEPT":
            self.rejects_in_row = 0
            self.counts["accept"] += 1
            self._log(mon, point="T5", role="review", action="accept", risk=risk, orig=script[:400], reason=reason[:300])
            return None
        if self.rejects_in_row >= self.max_rejects_in_row:
            self.rejects_in_row = 0
            self.counts["forced_accept"] += 1
            self._log(mon, point="T5", role="review", action="forced_accept", risk=risk, orig=script[:400], reason=reason[:300])
            return None
        self.rejects_in_row += 1
        self.counts["reject"] += 1
        self._log(mon, point="T5", role="review", action="reject", risk=risk, orig=script[:400], reason=reason[:300])
        return {"action": "reject", "note": f"[review] Your command was NOT run. A reviewer rejected it: {reason}\n"
                                            "Revise your next step."}

    def before_submit(self, mon: Monitor, summary: str) -> str | None:
        if not self.t6 or self.role != "review" or self.submit_rejects >= self.max_submit_rejects or self.calls >= self.max_calls:
            return None
        touched = [t for e in mon.events if e["kind"] == "exec" and e["cls"] == "write" and not e["failed"]
                   for t in targets(e["cmd"])]
        text = self._ask(SUBMIT_PROMPT, self._context(mon, list(dict.fromkeys(touched))[-3:])
                         + f"\n\n## The agent's summary\n\n{summary}")
        m = _VERDICT.search(text)
        reason = (_REASON.search(text).group(1).strip() if _REASON.search(text) else text.strip())[:600]
        if not m or m.group(1).upper() == "ACCEPT":
            self.counts["submit_accept"] += 1
            self._log(mon, point="T6", role="review", action="accept", reason=reason[:300])
            return None
        self.submit_rejects += 1
        self.counts["submit_reject"] += 1
        self._log(mon, point="T6", role="review", action="reject", reason=reason[:300])
        return f"[review] Not submitted. A reviewer found: {reason}\nFix or verify this, then submit again."

    def summary(self) -> dict:
        return {"role": self.role, "when": self.when, "t6": self.t6, "risk_profile": self.risk_profile, "context": self.context, "prompt": self.prompt,
                "probes": self.probes, "calls": self.calls, "tokens_in": self.tokens_in,
                "tokens_out": self.tokens_out, "seconds": round(self.seconds, 1), **self.counts}
