"""H1: the full operational harness over the agent API.

H0 (`agent_cli.make_model_agent`) is a plain loop: the model sends a script, the harness runs it and shows the clipped
output. H1 adds four mechanisms, each of which can be switched off for ablations:

  observe   cluster snapshot at the start of a task; namespace events after a failed command
  context   general Kubernetes notes retrieved for the task (and for unfamiliar errors); old outputs compacted
  feedback  failed commands classified with a hint about the kind of failure; repeated failures pointed out
  verify    after a change the model is reminded to check the effect; a SUBMIT with an unchecked change is
            refused once and the model is asked to verify each requirement first

H1 never calls the platform verifier (`check`): the only grade is the final submit, as in H0.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field

from ..agent_cli import SYSTEM_PROMPT as H0_PROMPT, clip_obs, parse_reply, render_obs
from . import observe as obs
from .feedback import FeedbackState
from .retrieval import Retriever, compact

MECHANISMS = ("observe", "context", "feedback", "verify")
H1_VERSION = "h1-0.1"

# A command changes state if it runs a mutating kubectl verb, writes files, or manages services.
_MUTATING = re.compile(
    r"\bkubectl\b[^\n|;&]*?\b(apply|create|patch|replace|delete|edit|set|scale|label|annotate|expose|run|taint|"
    r"cordon|uncordon|drain|autoscale|rollout\s+(?:undo|restart|resume|pause))\b"
    r"|\bhelm\s+(install|upgrade|uninstall|rollback)\b|\bsed\s+-i\b|\btee\b|>\s*/|\bsystemctl\s+(restart|start|stop|enable|"
    r"disable|daemon-reload)\b|\b(mv|cp|rm|chmod|chown|ln|swapoff|kubeadm|etcdctl|etcdutl|apt-get|apt|crictl\s+rm)\b")
_DRY = re.compile(r"--dry-run(=client|=server)?\b(?!=none)")
_READ = re.compile(r"\bkubectl\b[^\n|;&]*?\b(get|describe|logs|auth\s+can-i|exec|top|events|rollout\s+(?:status|history)|"
                   r"wait)\b|\b(curl|wget|nslookup|dig|systemctl\s+(status|is-active)|journalctl|crictl\s+(ps|logs)|cat|"
                   r"helm\s+(list|get|status))\b")


def is_mutating(script: str) -> bool:
    return any(_MUTATING.search(l) and not _DRY.search(l) for l in script.splitlines()
               if l.strip() and not l.lstrip().startswith("#"))


def is_check(script: str) -> bool:
    return bool(_READ.search(script)) and not is_mutating(script)


PROMPT_ADDENDA = {
    "observe": "- The first message includes a snapshot of the cluster taken just before you start. It may be incomplete.",
    "context": "- Reference notes about Kubernetes may be attached. They are general facts, not the solution: decide yourself what applies.",
    "feedback": "- After a failed command you may get a `[feedback: ...]` line that names the kind of failure.",
    "verify": "- Before `SUBMIT:`, show with read-only commands that every requirement of the task is met.",
}


@dataclass
class H1Config:
    off: set[str] = field(default_factory=set)
    obs_chars: int = 3000
    snapshot_chars: int = 4000
    notes_k: int = 3
    max_event_probes: int = 3
    max_error_retrievals: int = 2
    keep_last: int = 8
    max_gate_refusals: int = 1
    max_malformed: int = 10

    def on(self, m: str) -> bool:
        return m not in self.off

    @property
    def label(self) -> str:
        return "h1-full" if not self.off else "h1-no-" + "-".join(sorted(self.off))

    def prompt(self) -> str:
        return H0_PROMPT + "\n" + "\n".join(PROMPT_ADDENDA[m] for m in MECHANISMS if self.on(m))


class Episode:
    """One task under H1: the history, the counters, and the mechanisms around a policy."""

    def __init__(self, cfg: H1Config, client, rid: str, task: dict, retriever: Retriever | None = None):
        self.cfg, self.client, self.rid = cfg, client, rid
        t = task["task"]
        self.text = f"# {t['title']}\n\n{t['text_md']}"
        self.namespaces = obs.task_namespaces(t["text_md"])
        self.retriever = retriever
        self.fb = FeedbackState()
        self.dirty = False            # a change was made and not checked since
        self.stats = {"harness": H1_VERSION, "config": cfg.label, "probe_steps": 0, "agent_steps": 0, "feedback_hints": 0,
                      "event_probes": 0, "notes_shown": [], "compacted": 0, "gate_refusals": 0, "verify_reminders": 0,
                      "model_calls": 0, "tokens_in": 0, "tokens_out": 0, "model_seconds": 0.0, "malformed": 0, "ended": None}
        self.budget_out = False

    # -- probes --------------------------------------------------------------------------------
    def probe(self, command: str) -> dict | None:
        r = self.client.exec(self.rid, command)
        if not r.get("accepted", True):
            self.budget_out = True
            return None
        self.stats["probe_steps"] += 1
        return r

    def opening(self) -> str:
        parts = [self.text]
        if self.cfg.on("observe"):
            r = self.probe(obs.snapshot_command(self.namespaces))
            if r is not None:
                snap, _ = clip_obs((r["stdout"] or "") + (r["stderr"] or ""), self.cfg.snapshot_chars)
                parts.append("## Cluster snapshot (taken by the harness before you start)\n" + snap.strip())
        if self.cfg.on("context") and self.retriever:
            notes = self.retriever.search(self.text, self.cfg.notes_k)
            if notes:
                self.stats["notes_shown"] += [n.title for n in notes]
                parts.append("## Reference notes (general Kubernetes facts, not the solution)\n" +
                             "\n\n".join(n.render() for n in notes))
        return "\n\n".join(parts)

    # -- one action ----------------------------------------------------------------------------
    def act(self, script: str, target: str) -> str | None:
        """Run the agent's command; return the observation text, or None when the budget ran out."""
        r = self.client.exec(self.rid, script, target=target)
        if not r.get("accepted", True):
            self.budget_out = True
            return None
        self.stats["agent_steps"] += 1
        text = render_obs(r, self.cfg.obs_chars)
        failed = r.get("exit_code") not in (0, None) or r.get("timed_out")
        if is_mutating(script) and not failed:
            self.dirty = True
            if self.cfg.on("verify"):
                self.stats["verify_reminders"] += 1
                text += "\n[verify] You changed the system. Check that the change had the intended effect before going on."
        elif is_check(script) and not failed:
            self.dirty = False
        if failed and self.cfg.on("feedback"):
            note = self.fb.note(script, target, r)
            if note:
                self.stats["feedback_hints"] += 1
                text += "\n" + note
        if failed and self.cfg.on("observe") and self.stats["event_probes"] < self.cfg.max_event_probes and "kubectl" in script:
            ns = obs.namespace_of(script, self.namespaces)
            if ns:
                e = self.probe(obs.events_command(ns))
                if e is None:
                    return None
                self.stats["event_probes"] += 1
                ev = (e.get("stdout") or "").strip()
                if ev:
                    text += f"\n[observe] recent events in namespace {ns}:\n" + clip_obs(ev, 1500)[0]
        if failed and self.cfg.on("context") and self.retriever and self.stats.get("_err_retr", 0) < self.cfg.max_error_retrievals:
            notes = self.retriever.search((r.get("stderr") or "")[:500] + " " + script[:200], 1,
                                          exclude=set(self.stats["notes_shown"]))
            if notes:
                self.stats["_err_retr"] = self.stats.get("_err_retr", 0) + 1
                self.stats["notes_shown"].append(notes[0].title)
                text += "\n[context] A note that may be relevant:\n" + notes[0].render()
        return text

    def gate_submit(self) -> str | None:
        """None = submit accepted; else the message that sends the model back to verify."""
        if not self.cfg.on("verify") or self.stats["gate_refusals"] >= self.cfg.max_gate_refusals:
            return None
        if self.dirty or self.stats["agent_steps"] == 0:
            self.stats["gate_refusals"] += 1
            why = ("you made a change and have not checked its effect since" if self.dirty
                   else "you have not looked at the cluster yet")
            return (f"[verify] Not submitted: {why}. List each requirement of the task, run read-only commands that show "
                    "it is met (or fix it), then send `SUBMIT:` again.")
        return None

    def finish(self) -> dict:
        self.stats["model_seconds"] = round(self.stats["model_seconds"], 1)
        self.stats.pop("_err_retr", None)
        return self.stats


def make_h1_agent(model, cfg: H1Config):
    """An agent function for `agent_cli.work()`; `model` has `generate(messages) -> Reply`."""
    retriever = Retriever() if cfg.on("context") else None

    def agent(client, rid: str, task: dict, item: dict) -> dict:
        ep = Episode(cfg, client, rid, task, retriever)
        history = [{"role": "system", "content": cfg.prompt()}, {"role": "user", "content": ep.opening()}]
        try:
            while not ep.budget_out:
                if cfg.on("context"):
                    ep.stats["compacted"] += compact(history, cfg.keep_last)
                reply = model.generate(history)
                st = ep.stats
                st["model_calls"] += 1
                st["tokens_in"] += reply.tokens_in or 0
                st["tokens_out"] += reply.tokens_out or 0
                st["model_seconds"] += reply.latency_s
                kind, payload, target = parse_reply(reply.text)
                history.append({"role": "assistant", "content": reply.text})
                if kind == "submit":
                    back = ep.gate_submit()
                    if back is None:
                        st["ended"] = "submit"
                        client.submit(rid, payload)
                        break
                    history.append({"role": "user", "content": back})
                    continue
                if kind == "malformed":
                    st["malformed"] += 1
                    if st["malformed"] >= cfg.max_malformed:
                        st["ended"] = "too_many_malformed_replies"
                        client.submit(rid, "harness: the model kept sending replies without a command or SUBMIT")
                        break
                    history.append({"role": "user", "content": f"Reply not understood: {payload}."})
                    continue
                text = ep.act(payload, target)
                if text is None:
                    break
                history.append({"role": "user", "content": text})
            if ep.budget_out and not ep.stats["ended"]:
                ep.stats["ended"] = "budget"
        finally:
            ep.finish()
        return ep.stats
    return agent


def wrap_control(control, cfg: H1Config):
    """Run a control agent (null, oracle) after H1's opening probes: proves the probes do not disturb the task."""
    def agent(client, rid: str, task: dict, item: dict) -> dict:
        ep = Episode(cfg, client, rid, task, Retriever() if cfg.on("context") else None)
        t0 = time.time()
        ep.opening()
        if ep.budget_out:
            return ep.finish() | {"ended": "budget"}
        control(client, rid, task, item)
        return ep.finish() | {"ended": "control", "seconds": round(time.time() - t0, 1)}
    return agent
