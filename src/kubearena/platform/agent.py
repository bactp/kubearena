"""Agent benchmark API (v0.6): the same sandboxes and the same verifier as the human Practice mode, driven by a program.

Pull-based, like SREGym's conductor: the platform never calls the agent. An agent (any runtime, any model) holds a
bearer token, creates a *run* (an ordered list of scenario/seed/trial items), and then repeats
    next -> wait until the task is ACTIVE -> exec ... exec (-> check) -> submit
until the run is done. Every command and check goes into a trace; the grade is the verifier's, never the agent's claim.

Agents never see hints, the solution, the terminal or the verifier internals.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import secrets
import signal
import subprocess
import threading
import time
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import func, select
from starlette.requests import HTTPConnection

from .db import (AgentRun, AgentRunItem, AgentStep, AgentToken, Database, SessionRow, User, iso, utcnow)
from .errors import ApiError
from .service import GONE, OPEN, SessionService

log = logging.getLogger("kubearena.agent")

TOKEN_PREFIX = "ka_"
NAME_RE = r"^[a-z0-9][a-z0-9._-]{1,40}$"
MAX_ITEMS = 1000
MAX_COMMAND = 60000
OUTPUT_CAP = 12000            # characters kept per stream of one command (head and tail, the middle is cut)


# -- tokens ----------------------------------------------------------------------------------------
def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_token(db: Database, name: str) -> tuple[AgentToken, str]:
    """A new agent identity: a service user `agent-<name>` plus a token (returned once, stored only as a hash)."""
    name = name.strip().lower()
    if not re.fullmatch(NAME_RE, name):
        raise ApiError("invalid_request", "agent name: 2 to 41 characters, lowercase letters, digits, '.', '_' or '-'")
    token = TOKEN_PREFIX + secrets.token_urlsafe(32)
    with db.session() as s:
        if s.scalar(select(AgentToken).where(AgentToken.name == name, AgentToken.revoked.is_(False))):
            raise ApiError("conflict", f"an active token named {name!r} exists; revoke it first")
        username = f"agent-{name}"
        u = s.scalar(select(User).where(User.username == username))
        if u is None:
            u = User(username=username, email=f"{username}@agents.local", is_admin=False)
            s.add(u)
            s.flush()
        old = s.scalar(select(AgentToken).where(AgentToken.name == name))   # revoked one: reuse the row (unique name)
        if old is not None:
            old.token_hash, old.revoked, old.last_used_at, old.created_at = _hash(token), False, None, utcnow()
            row = old
        else:
            row = AgentToken(name=name, token_hash=_hash(token), user_id=u.id)
            s.add(row)
        s.commit()
        return row, token


def revoke_token(db: Database, name: str) -> bool:
    with db.session() as s:
        row = s.scalar(select(AgentToken).where(AgentToken.name == name.strip().lower(), AgentToken.revoked.is_(False)))
        if row is None:
            return False
        row.revoked = True
        s.commit()
        return True


def list_tokens(db: Database) -> list[dict]:
    with db.session() as s:
        rows = s.scalars(select(AgentToken).order_by(AgentToken.created_at)).all()
        out = []
        for r in rows:
            runs = s.scalar(select(func.count()).select_from(AgentRun).where(AgentRun.token_id == r.id)) or 0
            out.append({"name": r.name, "created_at": iso(r.created_at), "last_used_at": iso(r.last_used_at),
                        "revoked": r.revoked, "runs": runs})
        return out


@dataclass
class Agent:
    """The authenticated caller of the agent API."""
    token_id: str
    name: str
    user: User


def current_agent(conn: HTTPConnection) -> Agent:
    """FastAPI dependency: `Authorization: Bearer ka_...`. Browser sessions and dev headers do NOT authenticate here."""
    auth = conn.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        raise ApiError("unauthenticated", "send 'Authorization: Bearer <agent token>'")
    token = auth[7:].strip()
    if not token.startswith(TOKEN_PREFIX):
        raise ApiError("unauthenticated", "invalid token")
    db: Database = conn.app.state.db
    with db.session() as s:
        row = s.scalar(select(AgentToken).where(AgentToken.token_hash == _hash(token)))
        if row is None or row.revoked:
            raise ApiError("unauthenticated", "invalid or revoked token")
        user = s.get(User, row.user_id)
        if user is None:
            raise ApiError("unauthenticated", "invalid token")
        row.last_used_at = utcnow()
        s.commit()
        return Agent(row.id, row.name, user)


# -- command execution -----------------------------------------------------------------------------
def clip(text: str, cap: int = OUTPUT_CAP) -> tuple[str, bool]:
    if len(text) <= cap:
        return text, False
    head, tail = cap * 2 // 3, cap // 3
    return text[:head] + f"\n... [{len(text) - cap} characters cut] ...\n" + text[-tail:], True


def run_argv(argv: list[str], timeout: int) -> tuple[int, str, str, bool]:
    """-> (exit code, stdout, stderr, timed_out). No stdin, no tty, scrubbed environment, whole process group killed."""
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": os.environ.get("HOME", "/tmp"), "LANG": "C.UTF-8"}
    p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env,
                         start_new_session=True)
    try:
        out, err = p.communicate(timeout=timeout)
        return p.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace"), False
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, err = p.communicate()
        return 124, out.decode("utf-8", "replace"), err.decode("utf-8", "replace") + f"\n[killed: timed out after {timeout}s]", True


# -- service ---------------------------------------------------------------------------------------
class AgentService:
    def __init__(self, svc: SessionService):
        self.svc, self.db, self.cfg = svc, svc.db, svc.cfg
        self._locks: dict[str, threading.Lock] = {}
        self._glock = threading.Lock()

    # config -----------------------------------------------------------------------------------------
    def effective_config(self, given: dict | None) -> dict:
        c, g = self.cfg, given or {}

        def num(key, default, cap, lo=0):
            v = g.get(key, default)
            try:
                v = int(v)
            except (TypeError, ValueError):
                raise ApiError("invalid_request", f"config.{key} must be an integer")
            if not lo <= v <= cap:
                raise ApiError("invalid_request", f"config.{key} must be between {lo} and {cap}")
            return v
        out = {"max_steps": num("max_steps", c.agent_default_max_steps, c.agent_max_steps_cap, 1),
               "task_seconds": num("task_seconds", c.agent_default_task_seconds, c.agent_task_seconds_cap, 30),
               "max_checks": num("max_checks", 0, c.agent_max_checks_cap),
               "exec_timeout": num("exec_timeout", 60, 300, 1),
               "isolation": g.get("isolation", "reset"), "check_feedback": g.get("check_feedback", "full")}
        if out["isolation"] not in ("reset", "fresh"):
            raise ApiError("invalid_request", "config.isolation must be 'reset' or 'fresh'")
        if out["check_feedback"] not in ("full", "outcome"):
            raise ApiError("invalid_request", "config.check_feedback must be 'full' or 'outcome'")
        return out

    def _lock(self, rid: str) -> threading.Lock:
        with self._glock:
            return self._locks.setdefault(rid, threading.Lock())

    # runs -------------------------------------------------------------------------------------------
    def create_run(self, agent: Agent, body: dict) -> dict:
        cat = self.svc.catalog
        ids = body.get("scenarios")
        if ids:
            ids = list(ids)
        else:
            sel = body.get("select") or {}
            ids = [e.id for e in cat.search(sel.get("profile"), sel.get("domain"), sel.get("difficulty"), sel.get("q"))
                   if e.available]
            ids.sort()
            if sel.get("limit"):
                ids = ids[:int(sel["limit"])]
        bad = [i for i in ids if cat.get(i) is None or not cat.get(i).available]
        if bad:
            raise ApiError("invalid_request", f"unknown or unavailable scenarios: {bad[:5]}")
        if not ids:
            raise ApiError("invalid_request", "no scenarios selected")
        seeds = [int(x) for x in (body.get("seeds") or [1])]
        trials = int(body.get("trials") or 1)
        if not 1 <= trials <= 20:
            raise ApiError("invalid_request", "trials must be between 1 and 20")
        if len(ids) * len(seeds) * trials > MAX_ITEMS:
            raise ApiError("invalid_request", f"a run holds at most {MAX_ITEMS} items")
        config = self.effective_config(body.get("config"))
        labels = body.get("labels") or {}
        if not isinstance(labels, dict) or len(json.dumps(labels)) > 4000:
            raise ApiError("invalid_request", "labels must be a small JSON object")
        rid = "r_" + secrets.token_hex(4)
        with self.db.session() as s:
            s.add(AgentRun(id=rid, token_id=agent.token_id, user_id=agent.user.id, name=(body.get("name") or rid)[:200],
                           label_json=json.dumps(labels), config_json=json.dumps(config)))
            idx = 0
            for sid in ids:
                for seed in seeds:
                    for t in range(1, trials + 1):
                        s.add(AgentRunItem(run_id=rid, idx=idx, scenario_id=sid, seed=seed, trial=t))
                        idx += 1
            s.commit()
        return self.run_view(agent, rid)

    def _run(self, s, agent: Agent, rid: str) -> AgentRun:
        run = s.get(AgentRun, rid)
        if run is None or run.token_id != agent.token_id:
            raise ApiError("not_found", "no such run")
        return run

    def run_view(self, agent: Agent, rid: str) -> dict:
        with self.db.session() as s:
            run = self._run(s, agent, rid)
            items = s.scalars(select(AgentRunItem).where(AgentRunItem.run_id == rid).order_by(AgentRunItem.idx)).all()
            return self._run_json(run, items)

    def _run_json(self, run: AgentRun, items: list[AgentRunItem]) -> dict:
        done = [i for i in items if i.status == "done"]
        return {"id": run.id, "name": run.name, "status": run.status, "labels": json.loads(run.label_json),
                "config": json.loads(run.config_json), "created_at": iso(run.created_at),
                "finished_at": iso(run.finished_at),
                "progress": {"total": len(items), "done": len(done),
                             "passed": sum(1 for i in done if i.outcome == "PASS"),
                             "failed": sum(1 for i in done if i.outcome == "FAIL"),
                             "invalid": sum(1 for i in done if i.outcome == "INVALID")}}

    def list_runs(self, agent: Agent) -> list[dict]:
        with self.db.session() as s:
            runs = s.scalars(select(AgentRun).where(AgentRun.token_id == agent.token_id)
                             .order_by(AgentRun.created_at.desc())).all()
            return [self._run_json(r, s.scalars(select(AgentRunItem).where(AgentRunItem.run_id == r.id)).all())
                    for r in runs]

    # the current item -------------------------------------------------------------------------------
    def _active_item(self, s, rid: str) -> AgentRunItem | None:
        return s.scalar(select(AgentRunItem).where(AgentRunItem.run_id == rid, AgentRunItem.status.in_(("starting", "active")))
                        .order_by(AgentRunItem.idx))

    def _session_state(self, sid: str | None) -> tuple[str | None, str | None]:
        if not sid:
            return None, None
        with self.db.session() as s:
            row = s.get(SessionRow, sid)
            return (row.state, row.message) if row else (None, None)

    def _close_item(self, item_id: int, outcome: str | None, termination: str, claim: str | None = None,
                    result: dict | None = None) -> None:
        with self.db.session() as s:
            it = s.get(AgentRunItem, item_id)
            if it.status == "done":
                return
            it.status, it.outcome, it.termination, it.ended_at = "done", outcome, termination, utcnow()
            if claim is not None:
                it.claim = claim[:2000]
            if result is not None:
                it.result_json = json.dumps(result)
            s.commit()

    def _sync_item(self, agent: Agent, rid: str) -> AgentRunItem | None:
        """The item being worked on, after noticing a session that failed to start or was lost."""
        with self.db.session() as s:
            it = self._active_item(s, rid)
        if it is None:
            return None
        state, msg = self._session_state(it.session_id)
        if state == "INVALID":
            self._close_item(it.id, "INVALID", "invalid_setup", result={"message": msg})
            return None
        if state in GONE or state is None:
            self._close_item(it.id, "INVALID", "session_lost", result={"state": state})
            return None
        if state in OPEN and it.status == "starting":
            with self.db.session() as s:
                it = s.get(AgentRunItem, it.id)
                it.status, it.started_at = "active", utcnow()
                it.deadline = it.started_at + _task_td(json.loads(s.get(AgentRun, rid).config_json))
                s.commit()
        with self.db.session() as s:
            return s.get(AgentRunItem, it.id)

    def next_task(self, agent: Agent, rid: str, wait: int = 0) -> dict:
        with self._lock(rid):
            with self.db.session() as s:
                run = self._run(s, agent, rid)
                if run.status == "done":       # the last task was already graded: nothing left to start
                    return {"done": True, "run": self.run_view(agent, rid)}
                if run.status != "open":
                    raise ApiError("bad_state", f"the run is {run.status}")
                config = json.loads(run.config_json)
            cur = self._sync_item(agent, rid)
            if cur is not None:
                if cur.status == "active":
                    raise ApiError("bad_state", "the current task is not finished: submit it first")
                return self.current(agent, rid, wait, _locked=True)        # still starting: idempotent
            with self.db.session() as s:
                it = s.scalar(select(AgentRunItem).where(AgentRunItem.run_id == rid, AgentRunItem.status == "queued")
                              .order_by(AgentRunItem.idx))
                run = s.get(AgentRun, rid)
                sid = run.session_id
            if it is None:
                self._finish_run(rid, "done")
                return {"done": True, "run": self.run_view(agent, rid)}
            sid = self._start_item(agent, rid, it, sid, config)
            with self.db.session() as s:
                row = s.get(AgentRunItem, it.id)
                row.status, row.session_id = "starting", sid
                s.get(AgentRun, rid).session_id = sid
                s.commit()
        return self.current(agent, rid, wait)

    def _start_item(self, agent: Agent, rid: str, it: AgentRunItem, sid: str | None, config: dict) -> str:
        state, _ = self._session_state(sid)
        if sid and state == "ACTIVE" and config["isolation"] == "reset":
            self.svc.next(agent.user, sid, it.scenario_id, it.seed)       # api or vm reset, whichever the scenario allows
            return sid
        if sid and state not in (None, "ENDED", "DESTROYED", "INVALID"):
            self.svc.end(sid)
        return self.svc.create(agent.user, "practice", it.scenario_id, it.seed)["id"]

    def current(self, agent: Agent, rid: str, wait: int = 0, _locked: bool = False) -> dict:
        deadline = time.monotonic() + min(max(wait, 0), 120)
        while True:
            it = self._sync_item(agent, rid)
            state = self._session_state(it.session_id)[0] if it else None
            if it is None or it.status == "active" or time.monotonic() >= deadline:
                break
            time.sleep(0.5)
        with self.db.session() as s:
            run = self._run(s, agent, rid)
            config = json.loads(run.config_json)
            last = s.scalar(select(AgentRunItem).where(AgentRunItem.run_id == rid, AgentRunItem.status == "done")
                            .order_by(AgentRunItem.idx.desc()))
            queued = s.scalar(select(func.count()).select_from(AgentRunItem).where(
                AgentRunItem.run_id == rid, AgentRunItem.status == "queued")) or 0
            status = run.status
        if it is None:
            return {"run_status": status, "item": None, "queued": queued, "state": "NO_TASK",
                    "last": self._item_json(last, with_result=False) if last else None,
                    "hint": "call POST next to start the next task" if queued else "no tasks left: POST next finishes the run"}
        out = {"run_status": status, "item": self._item_json(it, with_result=False), "queued": queued,
               "state": state, "task": None, "environment": None, "budget": None}
        if it.status == "active" and state in OPEN:
            view = self.svc.view(agent.user, it.session_id)
            out["task"] = view["task"]
            out["environment"] = self._environment(view)
            out["budget"] = self._budget(it, config)
        return out

    @staticmethod
    def _environment(view: dict) -> dict:
        return {"targets": view["targets"],
                "how": ("POST exec {target, command}: runs `bash -lc <command>` as the exam user on the target, with no tty "
                        "and no stdin. `base` is the entry host with kubectl configured; the other hosts (cp-1, w-N) are "
                        "reached through it and allow sudo. Interactive programs (vim, `kubectl edit`, `less`) cannot "
                        "work: use patch, sed, tee and here-documents instead.")}

    def _budget(self, it: AgentRunItem, config: dict) -> dict:
        left = (it.deadline - utcnow()).total_seconds() if it.deadline else config["task_seconds"]
        return {"steps_used": it.steps, "steps_left": max(config["max_steps"] - it.steps, 0),
                "seconds_left": max(int(left), 0), "checks_used": it.checks,
                "checks_left": max(config["max_checks"] - it.checks, 0), "exec_timeout": config["exec_timeout"]}

    def _item_json(self, it: AgentRunItem, with_result: bool = True) -> dict:
        out = {"index": it.idx, "scenario_id": it.scenario_id, "seed": it.seed, "trial": it.trial, "status": it.status,
               "session_id": it.session_id, "started_at": iso(it.started_at), "ended_at": iso(it.ended_at),
               "steps": it.steps, "checks": it.checks, "outcome": it.outcome, "termination": it.termination,
               "seconds": round((it.ended_at - it.started_at).total_seconds(), 1) if it.ended_at and it.started_at else None}
        if with_result:
            out["claim"] = it.claim
            out["result"] = json.loads(it.result_json) if it.result_json else None
        return out

    # exec / check / submit --------------------------------------------------------------------------
    def _working(self, agent: Agent, rid: str) -> tuple[AgentRunItem, dict, SessionRow]:
        with self.db.session() as s:
            run = self._run(s, agent, rid)
            if run.status != "open":
                raise ApiError("bad_state", f"the run is {run.status}")
            config = json.loads(run.config_json)
        it = self._sync_item(agent, rid)
        if it is None:
            raise ApiError("bad_state", "no active task: call POST next")
        if it.status != "active":
            raise ApiError("bad_state", f"the task is not ready yet (session {self._session_state(it.session_id)[0]}): "
                                        "poll GET current until its state is ACTIVE")
        with self.db.session() as s:
            row = s.get(SessionRow, it.session_id)
        return it, config, row

    def _record(self, item_id: int, kind: str, **f) -> int:
        with self.db.session() as s:
            it = s.get(AgentRunItem, item_id)
            n = (s.scalar(select(func.count()).select_from(AgentStep).where(AgentStep.item_id == item_id)) or 0) + 1
            s.add(AgentStep(item_id=item_id, n=n, kind=kind, **f))
            if kind == "exec":
                it.steps += 1
            elif kind == "check":
                it.checks += 1
            s.commit()
            return n

    def exec(self, agent: Agent, rid: str, target: str, command: str, timeout: int | None) -> dict:
        if not isinstance(command, str) or not command.strip():
            raise ApiError("invalid_request", "command is empty")
        if len(command) > MAX_COMMAND:
            raise ApiError("invalid_request", f"command longer than {MAX_COMMAND} characters")
        with self._lock(rid):
            it, config, row = self._working(agent, rid)
            if utcnow() >= it.deadline:
                return self._budget_stop(agent, rid, it, "budget_seconds")
            if it.steps >= config["max_steps"]:
                return self._budget_stop(agent, rid, it, "budget_steps")
            sb = self.svc._sandbox(row)
            if target not in [t.name for t in sb.targets()]:
                raise ApiError("invalid_request", f"unknown target {target!r}; use one of "
                                                  f"{[t.name for t in sb.targets()]}")
            t = min(int(timeout or config["exec_timeout"]), config["exec_timeout"])
            t0 = time.monotonic()
            try:
                code, out, err, timed_out = run_argv(sb.exec_argv(target, command), t)
            except Exception as e:      # the sandbox host is unreachable: report it, it is not the agent's fault
                code, out, err, timed_out = 255, "", f"platform could not run the command: {type(e).__name__}: {e}"[:300], False
            ms = int((time.monotonic() - t0) * 1000)
            out, c1 = clip(out)
            err, c2 = clip(err)
            n = self._record(it.id, "exec", target=target, command=command, exit_code=code, stdout=out, stderr=err,
                             truncated=c1 or c2, timed_out=timed_out, duration_ms=ms)
            with self.db.session() as s:
                it = s.get(AgentRunItem, it.id)
            return {"accepted": True, "step": n, "exit_code": code, "stdout": out, "stderr": err,
                    "truncated": c1 or c2, "timed_out": timed_out, "duration_ms": ms, "budget": self._budget(it, config)}

    def check(self, agent: Agent, rid: str, wait: bool) -> dict:
        with self._lock(rid):
            it, config, row = self._working(agent, rid)
            if it.checks >= config["max_checks"]:
                raise ApiError("forbidden", f"this run allows {config['max_checks']} intermediate check(s); "
                                            "use submit to be graded")
            res = self.svc.check(agent.user, row.id, wait)
            self._record(it.id, "check", detail_json=json.dumps(res))
            with self.db.session() as s:
                it = s.get(AgentRunItem, it.id)
            out = {"outcome": res["outcome"], "required_passed": res["required_passed"],
                   "required_total": res["required_total"], "budget": self._budget(it, config)}
            if config["check_feedback"] == "full":
                out["criteria"] = res["criteria"]
            return out

    def submit(self, agent: Agent, rid: str, summary: str | None) -> dict:
        with self._lock(rid):
            it, config, row = self._working(agent, rid)
            return self._grade(agent, rid, it, "submitted", summary)

    def _budget_stop(self, agent: Agent, rid: str, it: AgentRunItem, why: str) -> dict:
        res = self._grade(agent, rid, it, why, None)
        return {"accepted": False, "reason": why} | res

    def _grade(self, agent: Agent, rid: str, it: AgentRunItem, termination: str, claim: str | None) -> dict:
        """Final grading: the verifier decides. Then the item is closed and, when the run is complete, the sandbox freed."""
        try:
            res = self.svc.check(agent.user, it.session_id, True)
            outcome = res["outcome"]
        except ApiError as e:
            res, outcome = {"outcome": "INVALID", "criteria": [], "message": e.detail}, "INVALID"
        self._record(it.id, "submit", detail_json=json.dumps(res | {"termination": termination}))
        self._close_item(it.id, outcome, termination, claim, res)
        with self.db.session() as s:
            config = json.loads(s.get(AgentRun, rid).config_json)
            left = s.scalar(select(func.count()).select_from(AgentRunItem).where(
                AgentRunItem.run_id == rid, AgentRunItem.status == "queued")) or 0
        if left == 0:
            self._finish_run(rid, "done")
        elif config["isolation"] == "fresh":
            self.svc.end(it.session_id)
        return {"finished": True, "termination": termination, "outcome": outcome,
                "required_passed": res.get("required_passed"), "required_total": res.get("required_total"),
                "queued": left, "next": "POST next for the next task" if left else "the run is complete"}

    def _finish_run(self, rid: str, status: str) -> None:
        with self.db.session() as s:
            run = s.get(AgentRun, rid)
            if run.status != "open":
                return
            sid = run.session_id
            run.status, run.finished_at, run.session_id = status, utcnow(), None
            s.commit()
        if sid:
            self.svc.end(sid)

    def abort(self, agent: Agent, rid: str) -> dict:
        with self._lock(rid):
            with self.db.session() as s:
                run = self._run(s, agent, rid)
                if run.status != "open":
                    return self.run_view(agent, rid)
                cur = self._active_item(s, rid)
                cid = cur.id if cur else None
                queued = s.scalars(select(AgentRunItem).where(AgentRunItem.run_id == rid,
                                                               AgentRunItem.status == "queued")).all()
                for q in queued:
                    q.status, q.termination, q.ended_at = "done", "aborted", utcnow()
                s.commit()
            if cid:
                self._close_item(cid, None, "aborted")
            self._finish_run(rid, "aborted")
        return self.run_view(agent, rid)

    # trace and results ------------------------------------------------------------------------------
    def trace(self, agent: Agent, rid: str, index: int | None) -> list[dict]:
        with self.db.session() as s:
            self._run(s, agent, rid)
            q = select(AgentRunItem).where(AgentRunItem.run_id == rid).order_by(AgentRunItem.idx)
            if index is not None:
                q = q.where(AgentRunItem.idx == index)
            out = []
            for it in s.scalars(q).all():
                steps = s.scalars(select(AgentStep).where(AgentStep.item_id == it.id).order_by(AgentStep.n)).all()
                out.append(self._item_json(it) | {"trace": [{
                    "n": st.n, "ts": iso(st.ts), "kind": st.kind, "target": st.target, "command": st.command,
                    "exit_code": st.exit_code, "stdout": st.stdout, "stderr": st.stderr, "truncated": st.truncated,
                    "timed_out": st.timed_out, "duration_ms": st.duration_ms,
                    "detail": json.loads(st.detail_json) if st.detail_json else None} for st in steps]})
            return out

    def results(self, agent: Agent, rid: str) -> dict:
        with self.db.session() as s:
            run = self._run(s, agent, rid)
            items = s.scalars(select(AgentRunItem).where(AgentRunItem.run_id == rid).order_by(AgentRunItem.idx)).all()
            view = self._run_json(run, items)
        rows = [self._item_json(i) for i in items]
        for r in rows:
            e = self.svc.catalog.get(r["scenario_id"])
            r["domain"] = next(iter(e.profiles.values()), {}).get("domain") if e and e.profiles else None
            r["difficulty"] = e.difficulty if e else None
        graded = [r for r in rows if r["status"] == "done" and r["outcome"] in ("PASS", "FAIL")]

        def rate(rs):
            return {"n": len(rs), "pass": sum(1 for r in rs if r["outcome"] == "PASS"),
                    "pass_rate": round(sum(1 for r in rs if r["outcome"] == "PASS") / len(rs), 4) if rs else None}
        by: dict = {"domain": {}, "difficulty": {}, "termination": {}}
        for r in graded:
            by["domain"].setdefault(r["domain"] or "?", []).append(r)
            by["difficulty"].setdefault(str(r["difficulty"]), []).append(r)
        for r in rows:
            if r["termination"]:
                by["termination"][r["termination"]] = by["termination"].get(r["termination"], 0) + 1
        secs = [r["seconds"] for r in graded if r["seconds"] is not None]
        summary = {"overall": rate(graded), "invalid": sum(1 for r in rows if r["outcome"] == "INVALID"),
                   "by_domain": {k: rate(v) for k, v in sorted(by["domain"].items())},
                   "by_difficulty": {k: rate(v) for k, v in sorted(by["difficulty"].items())},
                   "termination": by["termination"],
                   "mean_steps": round(sum(r["steps"] for r in graded) / len(graded), 2) if graded else None,
                   "mean_seconds": round(sum(secs) / len(secs), 1) if secs else None}
        return {"run": view, "summary": summary, "items": rows}

    # sweeper hook -----------------------------------------------------------------------------------
    def sweep(self) -> int:
        """Grade items whose wall clock ran out while the agent was silent, and close items whose session is gone."""
        n = 0
        with self.db.session() as s:
            open_items = s.execute(select(AgentRunItem, AgentRun).join(AgentRun, AgentRun.id == AgentRunItem.run_id).where(
                AgentRunItem.status.in_(("starting", "active")), AgentRun.status == "open")).all()
        for it, run in open_items:
            with self.db.session() as s:
                u = s.get(User, run.user_id)
            if u is None:
                continue
            ag = Agent(run.token_id, "", u)
            lock = self._lock(run.id)
            if not lock.acquire(blocking=False):
                continue
            try:
                cur = self._sync_item(ag, run.id)
                if cur is not None and cur.status == "active" and cur.deadline and utcnow() >= cur.deadline + _GRACE:
                    self._grade(ag, run.id, cur, "budget_seconds", None)
                    n += 1
            except Exception:
                log.exception("agent sweep failed for run %s", run.id)
            finally:
                lock.release()
        return n


_GRACE = timedelta(seconds=30)


def _task_td(config: dict) -> timedelta:
    return timedelta(seconds=config["task_seconds"])
