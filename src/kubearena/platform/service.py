"""Session service: lifecycle, quota, capacity, check, hints, reset, expiry, sweeper."""
from __future__ import annotations

import json
import logging
import random
import secrets
import shutil
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

from sqlalchemy import func, select, update

from ..providers.base import SandboxSpec
from ..reset import Baseline, Reset
from ..runner import InvalidTrial, _confirm_setup
from ..scenario import Scenario, load_scenario
from ..verifier import Verifier
from . import progress as prog
from .catalog import Catalog, Entry
from .db import CheckRow, Database, SessionEvent, SessionRow, User, iso, utcnow
from .errors import ApiError
from .settings import Settings

log = logging.getLogger("kubearena.service")

TERMINAL = {"ENDED", "DESTROYED", "INVALID"}      # no longer counts against the quota
GONE = {"ENDED", "DESTROYED"}
EXAM_UNIT = "exam_unit"                           # a sandbox that belongs to a Mock Exam (see exam.py)
OPEN = {"ACTIVE", "CHECKING"}
WARM, BUILDING = "warm-", "pool-"                 # session-id prefixes of idle pool sandboxes (ready / being built)
FILL_BACKOFF = 120.0                              # seconds to wait after a failed pool fill


def _default_verifier(sandbox, criteria, settle):
    return Verifier(sandbox, criteria, settle)


def run_scenario_setup(sb, scn: Scenario) -> None:
    """Render the scenario fixtures and run its setup script on the sandbox (raises on failure)."""
    tmp = Path(tempfile.mkdtemp(prefix="kubearena-fixtures-"))
    try:
        for f in sorted((scn.dir / "fixtures").glob("*")):
            (tmp / f.name).write_text(scn.text(f"fixtures/{f.name}"))
        env = {f"KA_P_{k.upper()}": str(v) for k, v in scn.params.items()} | {"KA_FIXTURES": str(tmp)}
        sb.run_setup(scn.dir / scn.raw["setup"]["script"], env)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


class SessionService:
    def __init__(self, settings: Settings, db: Database, provider, catalog: Catalog,
                 verifier_factory=_default_verifier):
        self.cfg, self.db, self.provider, self.catalog = settings, db, provider, catalog
        self.verifier_factory = verifier_factory
        self._pool = ThreadPoolExecutor(max_workers=8, thread_name_prefix="kubearena-bg")
        self._sandboxes: dict = {}
        self._lock = threading.Lock()
        self._destroying: set[str] = set()
        self._scn_cache: dict[tuple, Scenario] = {}
        # warm pool: sandbox id -> (sandbox, baseline json or None); in memory, rebuilt from the provider on restart
        self._warm: dict[str, tuple] = {}
        self._claimed: dict[str, tuple] = {}
        self._unit_cps: dict[str, int] = {}     # control planes wanted by exam clusters (not stored in the DB)
        self._filling = 0
        self._fill_failed = float("-inf")
        self._warm_lock = threading.Lock()
        self._fill_exec = ThreadPoolExecutor(max_workers=1, thread_name_prefix="kubearena-fill")

    def shutdown(self) -> None:
        self._pool.shutdown(wait=False, cancel_futures=True)
        self._fill_exec.shutdown(wait=False, cancel_futures=True)

    # -- small DB helpers ------------------------------------------------------------------
    def _row(self, s, sid: str) -> SessionRow:
        row = s.get(SessionRow, sid)
        if row is None:
            raise ApiError("not_found", "no such session")
        return row

    def update(self, sid: str, **fields) -> None:
        with self.db.session() as s:
            row = self._row(s, sid)
            for k, v in fields.items():
                setattr(row, k, v)
            row.rev += 1
            s.commit()

    def transition(self, sid: str, state: str, message: str | None = None, *, only_from=None) -> bool:
        """Change state unless the session was already ended; False if refused."""
        with self.db.session() as s:
            row = self._row(s, sid)
            if row.state in GONE and state != "DESTROYED":
                return False
            if only_from and row.state not in only_from:
                return False
            row.state, row.message = state, message
            if state == "ACTIVE" and row.ready_at is None:
                row.ready_at = utcnow()
            row.rev += 1
            s.commit()
        return True

    def log(self, sid: str, line: str) -> None:
        with self.db.session() as s:
            s.add(SessionEvent(session_id=sid, line=line[:2000]))
            s.commit()

    def state_of(self, sid: str) -> str | None:
        with self.db.session() as s:
            row = s.get(SessionRow, sid)
            return row.state if row else None

    def scenario(self, entry: Entry, seed: int) -> Scenario:
        key = (entry.id, seed)
        if key not in self._scn_cache:
            if len(self._scn_cache) > 256:
                self._scn_cache.clear()
            self._scn_cache[key] = load_scenario(entry.dir, seed)
        return self._scn_cache[key]

    # -- views -----------------------------------------------------------------------------
    def to_json(self, row: SessionRow, owner: str) -> dict:
        task = None
        entry = self.catalog.get(row.scenario_id) if row.scenario_id else None
        if row.type == "practice" and entry:
            scn = self.scenario(entry, row.seed or 1)
            prof = "cka" if "cka" in entry.profiles else next(iter(entry.profiles), None)
            task = {"title": scn.raw["title"], "text_md": scn.text(scn.raw["task"]["statement_file"]),
                    "domain": entry.profiles.get(prof, {}).get("domain") if prof else None,
                    "difficulty": entry.difficulty}
        sb = self._sandboxes.get(row.id)
        targets = [{"name": t.name, "role": t.role} for t in sb.targets()] if sb and row.state in (
            OPEN | {"RESETTING", "SETUP", "CONFIRMING"}) else []
        return {"id": row.id, "type": row.type, "state": row.state, "owner": owner,
                "created_at": iso(row.created_at), "expires_at": iso(row.expires_at),
                "extensions": row.extensions, "scenario_id": row.scenario_id, "task": task,
                "targets": targets, "hints_used": len(json.loads(row.hints_read_json)),
                "solution_viewed": row.solution_viewed, "attempt": row.attempt,
                "last_check": json.loads(row.last_check_json) if row.last_check_json else None,
                "reset": row.reset_mode, "message": row.message}

    def get(self, user: User, sid: str) -> SessionRow:
        with self.db.session() as s:
            row = s.get(SessionRow, sid)
        if row is None or (row.user_id != user.id and not user.is_admin):
            raise ApiError("not_found", "no such session")
        return row

    def view(self, user: User, sid: str) -> dict:
        row = self.get(user, sid)
        return self.to_json(row, self._username(row.user_id))

    def _username(self, user_id: str) -> str:
        with self.db.session() as s:
            u = s.get(User, user_id)
            return u.username if u else "(deleted user)"

    def list_for(self, user: User, all_users: bool = False) -> list[dict]:
        with self.db.session() as s:
            q = select(SessionRow, User.username).join(User, User.id == SessionRow.user_id)
            if not all_users:
                q = q.where(SessionRow.user_id == user.id, SessionRow.type != EXAM_UNIT)   # the exam owns its clusters
            rows = s.execute(q).all()
        rows.sort(key=lambda r: (r[0].state in TERMINAL, -r[0].created_at.timestamp()))
        return [self.to_json(r, name) for r, name in rows]

    # -- create ----------------------------------------------------------------------------
    def _capacity(self):
        try:
            cap = self.provider.capacity()
        except Exception as e:
            raise ApiError("provider_error", f"capacity query failed: {e}")
        limits = [x for x in (cap.max_sessions, self.cfg.max_sessions) if x and x > 0]
        with self.db.session() as s:
            mine = s.scalar(select(func.count()).select_from(SessionRow).where(
                SessionRow.state.not_in(TERMINAL))) or 0
        return cap, (min(limits) if limits else 10 ** 9), max(cap.active_sessions, mine)

    def create(self, user: User, typ: str, scenario_id: str | None, seed: int | None) -> dict:
        entry = None
        if typ == "practice":
            entry = self.catalog.get(scenario_id or "")
            if entry is None:
                raise ApiError("invalid_request", f"unknown scenario {scenario_id!r}")
            if not entry.available:
                raise ApiError("invalid_request", f"scenario not available: {entry.note}")
            if not (entry.learner_visible or user.is_admin):      # hidden or archived by an admin; admins may test it
                raise ApiError("invalid_request", "scenario not available: withdrawn by an administrator")
        elif typ == "playground":
            if not self.cfg.features.get("playground", True):
                raise ApiError("invalid_request", "playground is disabled")
        else:
            raise ApiError("invalid_request", "type must be practice or playground")
        scn, workers, cps = None, 1, 1
        if entry:
            seed = int(seed) if seed is not None else random.randrange(1, 2 ** 31)
            scn = self.scenario(entry, seed)
            workers = scn.raw["backend"]["topology"]["workers"]
            cps = scn.raw["backend"]["topology"].get("control_planes", 1)
        with self._lock:
            with self.db.session() as s:
                n = s.scalar(select(func.count()).select_from(SessionRow).where(
                    SessionRow.user_id == user.id, SessionRow.state.not_in(TERMINAL))) or 0
            if n >= self.cfg.sessions_per_user:
                raise ApiError("quota_exceeded", "you already have an active session")
            sid = "s_" + secrets.token_hex(4)
            warm = self._take_warm(sid) if (typ == "practice" and workers == 0 and cps == 1) else None
            if warm is None:
                _, maxs, active = self._capacity()
                if active >= maxs and not self._evict_warm():   # an idle pool sandbox yields its room to a session
                    raise ApiError("capacity_exceeded", "no capacity right now, try again later")
            ttl = self.cfg.practice_ttl_minutes if typ == "practice" else self.cfg.playground_ttl_minutes
            row = SessionRow(id=sid, user_id=user.id, type=typ, state="REQUESTED",
                             expires_at=utcnow() + timedelta(minutes=ttl))
            row.workers = workers
            if entry:
                row.scenario_id, row.seed, row.params_json = entry.id, seed, json.dumps(scn.params)
                row.reset_mode = entry.reset
            with self.db.session() as s:
                s.add(row)
                s.commit()
        self._pool.submit(self._provision_flow, sid, user.username)
        return self.to_json(row, user.username)

    def create_units(self, user: User, topologies: list[tuple[int, int]], ttl_minutes: int) -> list[str]:
        """Rows (and background provisioning) for the clusters of a Mock Exam, all or none: the user must have no
        other live session and the room for every cluster must exist now. Returns the session ids."""
        ids: list[str] = []
        with self._lock:
            with self.db.session() as s:
                n = s.scalar(select(func.count()).select_from(SessionRow).where(
                    SessionRow.user_id == user.id, SessionRow.state.not_in(TERMINAL))) or 0
            if n:
                raise ApiError("quota_exceeded", "you already have an active session; end it before starting an exam")
            _, maxs, active = self._capacity()
            while active + len(topologies) > maxs and self._evict_warm():
                active -= 1
            if active + len(topologies) > maxs:
                raise ApiError("capacity_exceeded", f"the exam needs {len(topologies)} cluster(s) and there is no room now")
            rows = []
            for workers, cps in topologies:
                sid = "s_" + secrets.token_hex(4)
                rows.append(SessionRow(id=sid, user_id=user.id, type=EXAM_UNIT, state="REQUESTED", workers=workers,
                                       expires_at=utcnow() + timedelta(minutes=ttl_minutes)))
                ids.append(sid)
                self._unit_cps[sid] = cps
            with self.db.session() as s:
                s.add_all(rows)
                s.commit()
        for sid in ids:
            self._pool.submit(self._provision_flow, sid, user.username)
        return ids

    def sandbox_of(self, sid: str):
        """The live sandbox of a session by id (re-attached after a restart), for the exam service."""
        with self.db.session() as s:
            row = self._row(s, sid)
        return self._sandbox(row)

    # -- background flows ------------------------------------------------------------------
    def _provision_flow(self, sid: str, owner: str) -> None:
        try:
            if not self.transition(sid, "PROVISIONING", only_from={"REQUESTED"}):
                return
            with self.db.session() as s:
                row = self._row(s, sid)
                entry = self.catalog.get(row.scenario_id or "")
                cps = (self.scenario(entry, row.seed or 1).raw["backend"]["topology"].get("control_planes", 1)
                       if entry else self._unit_cps.pop(sid, 1))   # not stored in the DB: read from the scenario
                spec = SandboxSpec(session_id=sid, owner=owner, workers=row.workers, control_planes=cps,
                                   ttl_seconds=int((row.expires_at - utcnow()).total_seconds()),
                                   labels={"kubearena-session": sid, "kubearena-owner": owner})
                typ, entry = row.type, self.catalog.get(row.scenario_id or "")
            sb = self._adopt_warm(sid, owner, spec.ttl_seconds) if sid in self._claimed else None
            if sb is None:
                self.log(sid, "provisioning sandbox")
                sb = self.provider.provision(spec, lambda line: self.log(sid, line))
            self._sandboxes[sid] = sb
            self.update(sid, sandbox_id=sb.id)
            if self.state_of(sid) in GONE:
                self._destroy(sid)
                return
            if typ in ("playground", EXAM_UNIT):
                self.update(sid, attempt=1)
                self.transition(sid, "ACTIVE")
                self.log(sid, "playground ready" if typ == "playground" else "exam cluster ready")
                return
            self.update(sid, attempt=1)
            self._setup_flow(sid, entry)
        except Exception as e:
            self._invalid(sid, f"provisioning failed: {_short(e)}")
        finally:
            self._claimed.pop(sid, None)
            self._fill_exec.submit(self.refill)

    # -- warm pool ---------------------------------------------------------------------------
    def _take_warm(self, sid: str):
        """Reserve an idle pool sandbox for session `sid` (None if there is none)."""
        with self._warm_lock:
            if not self._warm:
                return None
            box, entry = self._warm.popitem()
            self._claimed[sid] = entry
            return entry

    def _evict_warm(self) -> bool:
        with self._warm_lock:
            if not self._warm:
                return False
            box, _ = self._warm.popitem()
        log.info("evicting idle pool sandbox %s to make room", box)
        self._pool.submit(self._destroy_box, box)
        return True

    def _adopt_warm(self, sid: str, owner: str, ttl_seconds: int):
        """Make a reserved pool sandbox the session's own; None means: provision a fresh one instead."""
        old, pristine = self._claimed[sid]
        try:
            if old.kubectl("get", "--raw", "/readyz", timeout=20).returncode:
                raise RuntimeError("the idle cluster is not healthy")
            self.log(sid, "using a pre-provisioned cluster")
            sb = self.provider.adopt(old.id, sid, owner, ttl_seconds)
        except Exception as e:
            log.warning("pool sandbox %s unusable (%s); provisioning a new one", old.id, e)
            self._pool.submit(self._destroy_box, old.id)
            return None
        if pristine:
            self.update(sid, pristine_json=pristine)
        return sb

    def refill(self) -> None:
        """Start building a pool sandbox if the pool is below its target and there is room (one at a time)."""
        n = self.cfg.warm_pool_size
        if n <= 0 or time.monotonic() - self._fill_failed < FILL_BACKOFF:
            return
        with self._warm_lock:
            if self._filling or len(self._warm) >= n:
                return
            self._filling += 1
        try:
            _, maxs, active = self._capacity()
            if active >= maxs:
                raise ApiError("capacity_exceeded", "no room for a pool sandbox")
        except Exception:
            with self._warm_lock:
                self._filling -= 1
            return
        self._fill_exec.submit(self._fill_one)

    def _fill_one(self) -> None:
        pid = BUILDING + secrets.token_hex(4)
        box = None
        try:
            spec = SandboxSpec(session_id=pid, owner="pool", workers=0, ttl_seconds=10 ** 7)
            sb = self.provider.provision(spec, lambda line: log.info("pool %s: %s", pid, line))
            box = sb.id
            baseline = Reset(sb).capture_baseline().to_json()
            sb = self.provider.adopt(sb.id, WARM + pid[len(BUILDING):], "pool", 10 ** 7)
            with self._warm_lock:
                self._warm[sb.id] = (sb, baseline)
            log.info("pool sandbox %s ready", sb.id)
        except Exception as e:
            log.warning("pool fill failed: %s", _short(e))
            self._fill_failed = time.monotonic()
            if box:
                self._destroy_box(box)
        finally:
            with self._warm_lock:
                self._filling -= 1
        self.refill()

    def pool_status(self) -> dict:
        with self._warm_lock:
            return {"target": self.cfg.warm_pool_size, "ready": len(self._warm), "filling": self._filling}

    def _setup_flow(self, sid: str, entry: Entry) -> None:
        """SETUP -> CONFIRMING -> ACTIVE for the scenario currently stored on the session."""
        try:
            with self.db.session() as s:
                row = self._row(s, sid)
                seed, user_id, pristine = row.seed or 1, row.user_id, row.pristine_json
            sb = self._sandboxes[sid]
            scn = self.scenario(entry, seed)
            if entry.reset == "api" and not pristine:
                self.log(sid, "capturing cluster baseline")
                self.update(sid, pristine_json=Reset(sb).capture_baseline().to_json())
            if not self.transition(sid, "SETUP"):
                return self._destroy(sid)
            self.log(sid, f"preparing scenario {entry.id}")
            run_scenario_setup(sb, scn)
            if not self.transition(sid, "CONFIRMING"):
                return self._destroy(sid)
            self.log(sid, "confirming the initial state")
            ver = self.verifier_factory(sb, scn.criteria(), scn.raw["verification"].get("settle"))
            ver.capture_baselines()
            _confirm_setup(scn, ver)
            baselines = {k[1]: v for k, v in ver.ctx.items() if isinstance(k, tuple)}
            self.update(sid, baselines_json=json.dumps(baselines), attempt_mark=utcnow())
            if self.transition(sid, "ACTIVE", only_from={"CONFIRMING"}):
                prog.record_attempt(self.db, user_id, entry.id)
                self.log(sid, "ready")
            else:
                self._destroy(sid)
        except InvalidTrial as e:
            self._invalid(sid, f"setup confirmation failed: {e.reason}: {e.detail}"[:500])
        except Exception as e:
            self._invalid(sid, f"setup failed: {_short(e)}")

    def _invalid(self, sid: str, message: str) -> None:
        log.warning("session %s INVALID: %s", sid, message)
        self.log(sid, message)
        if self.transition(sid, "INVALID", message):
            self._release(sid)
        else:
            self._destroy(sid)

    def _release(self, sid: str) -> None:
        """Destroy the sandbox of a session whose state is already final."""
        with self.db.session() as s:
            row = s.get(SessionRow, sid)
            box = row.sandbox_id if row else None
        self._sandboxes.pop(sid, None)
        if box:
            self._destroy_box(box)

    def _destroy_box(self, box: str) -> None:
        with self._lock:
            if box in self._destroying:
                return
            self._destroying.add(box)
        try:
            self.provider.destroy(box)
        except Exception as e:
            log.warning("destroy %s failed: %s", box, e)
        finally:
            self._destroying.discard(box)

    def _destroy(self, sid: str) -> None:
        self._release(sid)
        self.transition(sid, "DESTROYED")

    # -- finishing an attempt ---------------------------------------------------------------
    def _finish_attempt(self, sid: str) -> None:
        with self.db.session() as s:
            row = self._row(s, sid)
            if not (row.type == "practice" and row.scenario_id and row.attempt_mark):
                return
            delta = int((utcnow() - row.attempt_mark).total_seconds())
            uid, scn, viewed = row.user_id, row.scenario_id, row.solution_viewed
            row.attempt_mark = None
            s.commit()
        prog.record_finish(self.db, uid, scn, viewed, delta)

    def end(self, sid: str) -> None:
        """ENDED now, sandbox destroyed in the background."""
        self._finish_attempt(sid)
        with self.db.session() as s:
            if self._row(s, sid).state in TERMINAL:
                return
        if self.transition(sid, "ENDED"):
            self.update(sid, ended_at=utcnow())
            self._pool.submit(self._destroy, sid)

    def delete(self, user: User, sid: str) -> None:
        row = self.get(user, sid)
        if row.type == EXAM_UNIT and not user.is_admin:
            raise ApiError("bad_state", "this cluster belongs to a mock exam; abort the exam instead")
        if row.state in TERMINAL:
            if row.state == "ENDED":
                self._pool.submit(self._destroy, sid)
            return
        self.end(sid)

    # -- check, hints, solution -----------------------------------------------------------
    def _sandbox(self, row: SessionRow):
        sb = self._sandboxes.get(row.id)
        if sb is None and row.sandbox_id:
            try:
                sb = self.provider.attach(row.sandbox_id)
            except Exception as e:
                raise ApiError("provider_error", f"cannot reach the sandbox: {_short(e)}")
            self._sandboxes[row.id] = sb
        if sb is None:
            raise ApiError("bad_state", "the session has no sandbox yet")
        return sb

    def _practice(self, user: User, sid: str) -> tuple[SessionRow, Entry]:
        row = self.get(user, sid)
        entry = self.catalog.get(row.scenario_id or "") if row.type == "practice" else None
        if entry is None:
            raise ApiError("bad_state", "this session is not a practice session")
        return row, entry

    def check(self, user: User, sid: str, wait: bool) -> dict:
        row, entry = self._practice(user, sid)
        with self.db.session() as s:     # compare-and-set ACTIVE -> CHECKING
            res = s.execute(update(SessionRow).where(SessionRow.id == sid, SessionRow.state == "ACTIVE")
                            .values(state="CHECKING", rev=SessionRow.rev + 1))
            s.commit()
        if res.rowcount != 1:
            raise ApiError("bad_state", f"cannot check while the session is {self.state_of(sid)}")
        t0 = time.monotonic()
        try:
            sb = self._sandbox(row)
            scn = self.scenario(entry, row.seed or 1)
            ver = self.verifier_factory(sb, scn.criteria(), scn.raw["verification"].get("settle"))
            for cid, dg in json.loads(row.baselines_json).items():
                ver.ctx[("baseline", cid)] = dg
            results = ver.evaluate(settle=wait)
            outcome = Verifier.outcome(results)
        except ApiError:
            self.transition(sid, "ACTIVE", only_from={"CHECKING"})
            raise
        except Exception as e:
            results, outcome = [], "INVALID"
            log.warning("check failed on %s: %s", sid, e)
        seconds = round(time.monotonic() - t0, 1)
        crit = [{"id": r.id, "required": r.required, "status": r.status, "evidence": r.evidence}
                for r in results]
        req = [r for r in results if r.required]
        out = {"outcome": outcome, "criteria": crit,
               "required_passed": sum(1 for r in req if r.status == "pass"),
               "required_total": len(req), "checked_at": iso(utcnow()), "seconds": seconds}
        with self.db.session() as s:
            cur = self._row(s, sid)
            delta = int((utcnow() - cur.attempt_mark).total_seconds()) if cur.attempt_mark else 0
            s.add(CheckRow(session_id=sid, user_id=cur.user_id, scenario_id=entry.id, attempt=cur.attempt,
                           outcome=outcome, criteria_json=json.dumps(crit),
                           required_passed=out["required_passed"], required_total=out["required_total"],
                           seconds=seconds, solution_viewed=cur.solution_viewed,
                           hints_used=len(json.loads(cur.hints_read_json))))
            cur.last_check_json = json.dumps(out)
            cur.attempt_mark = utcnow()
            viewed = cur.solution_viewed
            s.commit()
        if outcome != "INVALID":
            prog.record_check(self.db, cur.user_id, entry.id, outcome, viewed, delta)
        self.transition(sid, "ACTIVE", only_from={"CHECKING"})
        return out

    def hint(self, user: User, sid: str, n: int) -> dict:
        row, entry = self._practice(user, sid)
        if row.state not in OPEN:
            raise ApiError("bad_state", "hints are available while the task is active")
        hints = self.catalog.hints(entry, json.loads(row.params_json))
        if not 1 <= n <= len(hints):
            raise ApiError("not_found", "no such hint")
        with self.db.session() as s:
            cur = self._row(s, sid)
            read = json.loads(cur.hints_read_json)
            if n not in read:
                cur.hints_read_json = json.dumps(sorted(read + [n]))
                cur.rev += 1
                s.commit()
        return {"n": n, "text_md": hints[n - 1]}

    def solution(self, user: User, sid: str) -> dict:
        row, entry = self._practice(user, sid)
        if row.state not in OPEN:
            raise ApiError("bad_state", "the solution is available while the task is active")
        self.update(sid, solution_viewed=True)
        return {"explanation_md": self.catalog.explanation(entry, json.loads(row.params_json))}

    # -- next / restart / extend -----------------------------------------------------------
    def next(self, user: User, sid: str, scenario_id: str | None, seed: int | None = None) -> dict:
        row, cur = self._practice(user, sid)
        entry = cur if scenario_id is None else self.catalog.get(scenario_id)   # restart: same scenario
        if entry is None:
            raise ApiError("invalid_request", f"unknown scenario {scenario_id!r}")
        if not entry.available:
            raise ApiError("invalid_request", f"scenario not available: {entry.note}")
        if not (entry.learner_visible or user.is_admin):
            raise ApiError("invalid_request", "scenario not available: withdrawn by an administrator")
        with self.db.session() as s:   # compare-and-set ACTIVE -> RESETTING
            res = s.execute(update(SessionRow).where(SessionRow.id == sid, SessionRow.state == "ACTIVE")
                            .values(state="RESETTING", message=None, rev=SessionRow.rev + 1))
            s.commit()
        if res.rowcount != 1:
            raise ApiError("bad_state", f"cannot switch tasks while the session is {self.state_of(sid)}")
        self._finish_attempt(sid)
        if scenario_id is None:
            seed = row.seed
        self._pool.submit(self._reset_flow, sid, entry, row.reset_mode, seed)
        return self.view(user, sid)

    def _reset_flow(self, sid: str, entry: Entry, old_mode: str | None, seed: int | None) -> None:
        try:
            seed = int(seed) if seed is not None else random.randrange(1, 2 ** 31)
            with self.db.session() as s:
                pristine = self._row(s, sid).pristine_json
            sb = self._sandboxes[sid]
            done = False
            # a task with another topology (workers, control planes) cannot run on this sandbox: neither the API reset nor
            # a recreate changes the number of VMs, so the setup would fail ("unknown host w-1"). Build a fitting sandbox.
            scn = self.scenario(entry, seed)
            topo = scn.raw["backend"]["topology"]
            want = (topo["workers"], topo.get("control_planes", 1))
            with self.db.session() as s:
                row = self._row(s, sid)
                old_entry = self.catalog.get(row.scenario_id or "")
                old_cps = (self.scenario(old_entry, row.seed or 1).raw["backend"]["topology"].get("control_planes", 1)
                           if old_entry else 1)
                have, old_box, owner_id, ttl = (row.workers, old_cps), row.sandbox_id, row.user_id, \
                    int((row.expires_at - utcnow()).total_seconds())
            if want != have:
                self.log(sid, f"the next task needs {want[0]} worker(s) and {want[1]} control plane(s), the sandbox has "
                              f"{have[0]} and {have[1]}: replacing the sandbox")
                self._sandboxes.pop(sid, None)
                if old_box:
                    self._destroy_box(old_box)           # frees the room before the new sandbox is built
                owner = self._username(owner_id)
                spec = SandboxSpec(session_id=sid, owner=owner, workers=want[0], control_planes=want[1],
                                   ttl_seconds=max(ttl, 600), labels={"kubearena-session": sid, "kubearena-owner": owner})
                sb = self.provider.provision(spec, lambda line: self.log(sid, line))
                self._sandboxes[sid] = sb
                self.update(sid, sandbox_id=sb.id, workers=want[0], pristine_json=None)
                pristine, done = None, True
            if not done and old_mode == "api" and entry.reset == "api" and pristine:
                self.log(sid, "resetting the cluster state through the API")
                base = Baseline.from_json(pristine)
                done = Reset(sb).wait_restored(base, self.cfg.reset_timeout_seconds,
                                               self.cfg.reset_poll_seconds)
                if not done:
                    self.log(sid, "API reset did not reach the baseline; recreating the cluster")
            if not done:
                self.log(sid, "recreating the cluster")
                sb = self.provider.recreate(sb, lambda line: self.log(sid, line))
                self._sandboxes[sid] = sb
                self.update(sid, sandbox_id=sb.id, pristine_json=None)
            with self.db.session() as s:
                cur = self._row(s, sid)
                cur.scenario_id, cur.seed, cur.params_json = entry.id, seed, json.dumps(scn.params)
                cur.reset_mode, cur.attempt = entry.reset, cur.attempt + 1
                cur.hints_read_json, cur.solution_viewed, cur.last_check_json = "[]", False, None
                cur.rev += 1
                s.commit()
            if self.state_of(sid) in GONE:
                return self._destroy(sid)
            self._setup_flow(sid, entry)
        except Exception as e:
            self._invalid(sid, f"reset failed: {_short(e)}")

    def extend(self, user: User, sid: str) -> dict:
        row = self.get(user, sid)
        if row.state not in OPEN:
            raise ApiError("bad_state", "only an active session can be extended")
        if row.extensions >= self.cfg.max_extensions:
            raise ApiError("quota_exceeded", "no extensions left")
        ttl = self.cfg.practice_ttl_minutes if row.type == "practice" else self.cfg.playground_ttl_minutes
        self.update(sid, extensions=row.extensions + 1, expires_at=row.expires_at + timedelta(minutes=ttl))
        return self.view(user, sid)

    # -- sweeper, recovery, admin -----------------------------------------------------------
    def sweep(self) -> dict:
        """Expire overdue sessions; destroy sandboxes with no live session."""
        expired = orphans = 0
        with self.db.session() as s:
            overdue = s.scalars(select(SessionRow.id).where(
                SessionRow.state.not_in(TERMINAL), SessionRow.expires_at < utcnow())).all()
        for sid in overdue:
            self.end(sid)
            expired += 1
        try:
            refs = self.provider.list_owned()
        except Exception as e:
            log.warning("sweeper cannot list sandboxes: %s", e)
            return {"expired": expired, "orphans": 0}
        for ref in refs:
            if ref.session_id.startswith((WARM, BUILDING)):   # the pool owns these
                continue
            with self.db.session() as s:
                row = s.get(SessionRow, ref.session_id)
                dead = row is None or row.state in TERMINAL or row.sandbox_id not in (None, ref.sandbox_id)
            if dead:
                log.info("sweeper destroys orphan sandbox %s", ref.sandbox_id)
                self._destroy_box(ref.sandbox_id)
                orphans += 1
                if row is not None and row.state == "ENDED":
                    self.transition(row.id, "DESTROYED")
        self.refill()
        return {"expired": expired, "orphans": orphans}

    def orphan_count(self) -> int:
        try:
            refs = self.provider.list_owned()
        except Exception:
            return 0
        n = 0
        for ref in refs:
            if ref.session_id.startswith((WARM, BUILDING)):
                continue
            with self.db.session() as s:
                row = s.get(SessionRow, ref.session_id)
            if row is None or row.state in TERMINAL:
                n += 1
        return n

    def recover(self) -> None:
        """After a restart: re-attach live sessions, fail the ones caught mid-transition."""
        try:    # pool sandboxes: idle ones are re-attached, half-built ones are removed
            for ref in self.provider.list_owned():
                if ref.session_id.startswith(WARM):
                    self._warm[ref.sandbox_id] = (self.provider.attach(ref.sandbox_id), None)
                elif ref.session_id.startswith(BUILDING):
                    self._destroy_box(ref.sandbox_id)
        except Exception as e:
            log.warning("could not recover the warm pool: %s", e)
        with self.db.session() as s:
            rows = s.scalars(select(SessionRow).where(SessionRow.state.not_in(TERMINAL))).all()
        for row in rows:
            if row.state in OPEN:
                try:
                    self._sandboxes[row.id] = self.provider.attach(row.sandbox_id or "")
                    self.transition(row.id, "ACTIVE", only_from={"CHECKING"})
                except Exception as e:
                    self._invalid(row.id, f"sandbox lost during platform restart: {_short(e)}")
            else:
                self._invalid(row.id, f"platform restarted while the session was {row.state}")

    def forget_sessions(self, username: str) -> int:
        """End every live session of a user (blocked, disabled or removed accounts)."""
        with self.db.session() as s:
            u = s.scalar(select(User).where(User.username == username))
            ids = [r.id for r in s.scalars(select(SessionRow).where(SessionRow.user_id == u.id, SessionRow.state.not_in(TERMINAL)))] if u else []
        for sid in ids:
            self.end(sid)
        return len(ids)

    def forget_user(self, username: str) -> bool:
        """End the user's sessions and remove the user and their progress from the platform database.
        Session rows stay as anonymous history (the owner shows as "(deleted user)")."""
        with self.db.session() as s:
            u = s.scalar(select(User).where(User.username == username))
            if u is None:
                return False
            uid = u.id
            active = [r.id for r in s.scalars(select(SessionRow).where(SessionRow.user_id == uid, SessionRow.state.not_in(TERMINAL)))]
        for sid in active:
            self.end(sid)
        prog.reset(self.db, uid)
        with self.db.session() as s:
            u = s.get(User, uid)
            if u:
                s.delete(u)
                s.commit()
        return True

    def admin_users(self) -> list[dict]:
        with self.db.session() as s:
            users = s.scalars(select(User).order_by(User.created_at)).all()
            out = []
            for u in users:
                rows = s.scalars(select(SessionRow).where(SessionRow.user_id == u.id)).all()
                act = next((r.id for r in rows if r.state not in TERMINAL), None)
                solved = s.scalar(select(func.count()).select_from(prog.ProgressRow).where(
                    prog.ProgressRow.user_id == u.id, (prog.ProgressRow.solved_clean | prog.ProgressRow.solved_assisted))) or 0
                out.append({"id": u.id, "username": u.username, "email": u.email,
                            "created_at": iso(u.created_at), "last_seen_at": iso(u.last_seen_at),
                            "active_session": act, "sessions_total": len(rows), "solved": solved,
                            "is_admin": bool(u.is_admin or u.username in self.cfg.admin_users),
                            "roles": [r for r in (u.roles or "").split(",") if r],
                            "cohort": u.cohort, "note": u.note, "access_until": iso(u.access_until), "blocked": u.blocked})
        return out

    def admin_capacity(self) -> dict:
        cap, _, active = self._capacity()
        return {"provider": self.provider.name, "max_sessions": cap.max_sessions,
                "active_sessions": active, "nodes": cap.nodes, "orphans": self.orphan_count(),
                "warm_pool": self.pool_status()}


def _short(e: Exception) -> str:
    return f"{type(e).__name__}: {str(e)[:300]}"
