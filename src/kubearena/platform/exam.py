"""Mock Exam: a timed set of tasks, drawn by the exam blueprint, worked in clusters that are ready before the timer starts.

Design: docs/3-architecture/simulator-design.md section 3b. In short:
- every cluster of the exam is an ordinary `exam_unit` session (provisioned, capacity-counted, swept by SessionService);
- tasks that reset through the API share one cluster (each in its own namespace); a task that changes nodes or
  kube-system gets a cluster of its own, set up before the timer starts;
- state machine: PROVISIONING -> PREPARING -> READY -> RUNNING <-> INFRA_BLOCKED -> GRADING -> FINISHED
  (ABORTED and INVALID can end it earlier). The timer never runs before READY and starts on the candidate's "start";
- no CHECK, hint or solution during the exam; one grading pass when it is submitted or the time is up;
- focus and paste events are recorded for the report (informational: the platform cannot police the candidate's own machine).
"""
from __future__ import annotations

import json
import logging
import random
import threading
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import yaml
from sqlalchemy import select, update

from ..runner import InvalidTrial, _confirm_setup
from ..verifier import Verifier
from . import progress as prog
from .catalog import Entry
from .db import Class, ClassExam, ClassMember, ExamQuestion, ExamRow, SessionRow, User, iso, utcnow
from .errors import ApiError
from .service import EXAM_UNIT, TERMINAL, SessionService, run_scenario_setup
from .settings import Settings

log = logging.getLogger("kubearena.exam")

FINAL = {"FINISHED", "ABORTED", "INVALID"}
LIVE = {"RUNNING", "INFRA_BLOCKED"}
TEXT_STATES = LIVE | {"GRADING", "FINISHED"}          # task texts are not revealed before the timer starts
EVENT_KINDS = {"blur", "hidden", "paste", "fullscreen_exit", "offline"}
MAX_TIMELINE = 120
BUDGET_FILL = 0.95                                    # the estimated time of the drawn tasks may use this much of the exam


@dataclass
class Template:
    id: str
    title: str
    profile: str
    minutes: int
    max_tasks: int
    own_cluster: int
    pass_pct: int
    kind: str

    def public(self) -> dict:
        return {"id": self.id, "title": self.title, "profile": self.profile, "minutes": self.minutes,
                "max_tasks": self.max_tasks, "own_clusters": self.own_cluster, "pass_pct": self.pass_pct,
                "kind": self.kind}


@dataclass
class Pick:
    entry: Entry
    seed: int
    est: int
    own: bool                                         # needs a cluster of its own


def load_templates(path: Path) -> tuple[dict[str, Template], dict[int, int]]:
    raw = yaml.safe_load(path.read_text()) if path.exists() else {}
    est = {int(k): int(v) for k, v in (raw.get("est_minutes") or {1: 5, 2: 8, 3: 12}).items()}
    tpls = {t["id"]: Template(t["id"], t["title"], t["profile"], int(t["minutes"]), int(t["max_tasks"]),
                              int(t.get("own_cluster", 0)), int(t.get("pass_pct", 66)), t.get("kind", "short"))
            for t in raw.get("templates", [])}
    return tpls, est


def domain_weights(path: Path, profile: str) -> dict[str, float]:
    if not path.exists():
        return {}
    raw = yaml.safe_load(path.read_text()) or {}
    doms = (raw.get("profiles", {}).get(profile) or {}).get("domains", [])
    return {d["id"]: float(d.get("weight_pct", 0)) for d in doms}


def largest_remainder(weights: dict[str, float], n: int) -> dict[str, int]:
    total = sum(weights.values()) or 1.0
    exact = {k: n * v / total for k, v in weights.items()}
    out = {k: int(x) for k, x in exact.items()}
    for k in sorted(exact, key=lambda k: (exact[k] - out[k], weights[k]), reverse=True)[:n - sum(out.values())]:
        out[k] += 1
    return out


def draw(entries: list[Entry], tpl: Template, weights: dict[str, float], est: dict[int, int], rng: random.Random,
         seen: set[str], max_units: int) -> list[Pick]:
    """Choose the tasks of an exam: domains by blueprint weight, own-cluster tasks first, no repeated competency
    where avoidable, tasks the candidate has not solved before preferred, harder tasks less likely, then cut
    to the time budget."""
    by_dom: dict[str, list[Entry]] = defaultdict(list)
    for e in entries:
        if e.available and e.exam and tpl.profile in e.profiles:
            by_dom[e.profiles[tpl.profile].get("domain") or "unknown"].append(e)
    w = {d: weights.get(d, 1.0) or 1.0 for d in by_dom}
    alloc = largest_remainder(w, tpl.max_tasks)
    chosen: list[Entry] = []
    used_comp: set[str] = set()

    def pool(domain: str, own: bool) -> list[Entry]:
        ids = {c.id for c in chosen}
        out = [e for e in by_dom[domain] if e.id not in ids and (e.reset == "vm") == own]
        rng.shuffle(out)
        out.sort(key=lambda e: (e.profiles[tpl.profile].get("competency") in used_comp, e.id in seen,
                                e.difficulty + rng.random() * 1.5))
        return out

    def take(domain: str, own: bool, k: int) -> int:
        got = 0
        for e in pool(domain, own)[:k]:
            chosen.append(e)
            used_comp.add(e.profiles[tpl.profile].get("competency"))
            got += 1
        return got

    own_left = max(0, min(tpl.own_cluster, max_units - 1))
    own_in = defaultdict(int)
    for _ in range(2):                                # one own-cluster task per domain first, then a second round
        for d in sorted(w, key=w.get, reverse=True):
            if own_left and alloc[d] > own_in[d] and len(pool(d, True)) > own_in[d]:
                own_in[d] += 1
                own_left -= 1
    short = 0
    for d in sorted(w, key=w.get, reverse=True):
        got_own = take(d, True, own_in[d])
        got = take(d, False, alloc[d] - own_in[d])
        short += alloc[d] - got_own - got
    for d in sorted(w, key=w.get, reverse=True):      # domains that ran out of tasks: fill from the others
        if short <= 0:
            break
        short -= take(d, False, short)
    picks = [Pick(e, rng.randrange(1, 2 ** 31), est.get(e.difficulty, 8), e.reset == "vm") for e in chosen]
    budget = tpl.minutes * BUDGET_FILL
    while picks and sum(p.est for p in picks) > budget:
        picks.remove(max(picks, key=lambda p: (p.est, p.own)))
    rng.shuffle(picks)
    return picks


def weights_of(ests: list[int]) -> list[int]:
    """Whole-number weights proportional to the estimated effort, summing to 100."""
    if not ests:
        return []
    tot = sum(ests)
    exact = [100 * e / tot for e in ests]
    out = [int(x) for x in exact]
    for i in sorted(range(len(ests)), key=lambda i: exact[i] - out[i], reverse=True)[:100 - sum(out)]:
        out[i] += 1
    return out


class ExamService:
    def __init__(self, svc: SessionService, cfg: Settings):
        self.svc, self.cfg, self.db, self.catalog = svc, cfg, svc.db, svc.catalog
        self.templates, self.est = load_templates(cfg.exams_file)
        self._flows = ThreadPoolExecutor(max_workers=4, thread_name_prefix="kubearena-exam")

    def shutdown(self) -> None:
        self._flows.shutdown(wait=False, cancel_futures=True)

    # -- helpers -----------------------------------------------------------------------------
    def _get(self, user: User, eid: str) -> ExamRow:
        with self.db.session() as s:
            row = s.get(ExamRow, eid)
        if row is None or (row.user_id != user.id and not user.is_admin):
            raise ApiError("not_found", "no such exam")
        return row

    def _cas(self, eid: str, frm: set[str], to: str, message: str | None = None, **fields) -> bool:
        """Change the state only if it is currently one of `frm`."""
        with self.db.session() as s:
            res = s.execute(update(ExamRow).where(ExamRow.id == eid, ExamRow.state.in_(frm)).values(
                state=to, message=message, rev=ExamRow.rev + 1, **fields))
            s.commit()
        return res.rowcount == 1

    def _set(self, eid: str, **fields) -> None:
        with self.db.session() as s:
            s.execute(update(ExamRow).where(ExamRow.id == eid).values(rev=ExamRow.rev + 1, **fields))
            s.commit()

    def _questions(self, eid: str) -> list[ExamQuestion]:
        with self.db.session() as s:
            return list(s.scalars(select(ExamQuestion).where(ExamQuestion.exam_id == eid).order_by(ExamQuestion.idx)))

    def _units(self, eid: str) -> list[str]:
        return sorted({q.unit_id for q in self._questions(eid) if q.unit_id})

    def _end_units(self, eid: str) -> None:
        for u in self._units(eid):
            try:
                self.svc.end(u)
            except Exception as e:
                log.warning("ending exam cluster %s failed: %s", u, e)

    def _invalid(self, eid: str, message: str) -> None:
        log.warning("exam %s INVALID: %s", eid, message)
        if self._cas(eid, {"PROVISIONING", "PREPARING", "READY", "RUNNING", "INFRA_BLOCKED", "GRADING"}, "INVALID", message[:500],
                     finished_at=utcnow()):
            self._end_units(eid)

    # -- catalogue and creation ------------------------------------------------------------------
    def list_templates(self) -> list[dict]:
        return [t.public() for t in self.templates.values()]

    def _class_exam_for(self, user: User, class_exam_id: int) -> ClassExam:
        """The class exam a learner may start now. Rule (shown in the UI): STARTING is allowed only inside the window
        [opens_at, closes_at) and only to members of an active class; an exam that has started keeps its full duration,
        even past closes_at; one attempt per learner (an aborted or invalid attempt does not count)."""
        now = utcnow()
        with self.db.session() as s:
            ce = s.get(ClassExam, class_exam_id)
            cls = s.get(Class, ce.class_id) if ce else None
            member = ce is not None and s.get(ClassMember, (ce.class_id, user.id)) is not None
            used = ce is not None and s.scalar(select(ExamRow.id).where(
                ExamRow.user_id == user.id, ExamRow.class_exam_id == ce.id, ExamRow.state.not_in(("ABORTED", "INVALID"))).limit(1)) is not None
        if ce is None or cls is None or not member:
            raise ApiError("not_found", "no such assigned exam")
        if cls.archived or (cls.ends_at and cls.ends_at < now):
            raise ApiError("bad_state", "the class is closed")
        if now < ce.opens_at:
            raise ApiError("bad_state", "this exam is not open yet")
        if now >= ce.closes_at:
            raise ApiError("bad_state", "the window of this exam has closed")
        if used:
            raise ApiError("conflict", "you have already taken this assigned exam")
        return ce

    def create(self, user: User, template_id: str, seed: int | None = None, class_exam_id: int | None = None) -> dict:
        if class_exam_id is not None:
            template_id = self._class_exam_for(user, class_exam_id).template
        tpl = self.templates.get(template_id)
        if tpl is None:
            raise ApiError("invalid_request", f"unknown exam template {template_id!r}")
        seed = int(seed) if seed is not None else random.randrange(1, 2 ** 31)
        rng = random.Random(seed)
        seen = {sid for sid, st in prog.statuses(self.db, user.id).items() if st in ("solved", "solved_assisted")}
        picks = draw(list(self.catalog.entries.values()), tpl, domain_weights(self.cfg.competency_file, tpl.profile),
                     self.est, rng, seen, self.cfg.exam_max_units)
        if len(picks) < max(1, tpl.max_tasks // 2):
            raise ApiError("invalid_request", "not enough validated tasks in the catalogue for this exam")
        # one shared cluster per topology for the API-reset tasks, one cluster per own-cluster task
        shared: dict[tuple[int, int], int] = {}
        topologies: list[tuple[int, int]] = []
        slot: list[int] = []
        for p in picks:
            topo = self._topology(p.entry, p.seed)
            if p.own or topo not in shared:
                topologies.append(topo)
                if not p.own:
                    shared[topo] = len(topologies) - 1
                slot.append(len(topologies) - 1)
            else:
                slot.append(shared[topo])
        ttl = tpl.minutes + int(self.cfg.exam_provision_timeout_seconds / 60) + self.cfg.exam_grace_minutes
        units = self.svc.create_units(user, topologies, ttl)
        eid = "e_" + "".join(random.SystemRandom().choice("0123456789abcdef") for _ in range(8))
        ws = weights_of([p.est for p in picks])
        with self.db.session() as s:
            s.add(ExamRow(id=eid, user_id=user.id, template=tpl.id, title=tpl.title, profile=tpl.profile,
                          state="PROVISIONING", seed=seed, minutes=tpl.minutes, pass_pct=tpl.pass_pct,
                          class_exam_id=class_exam_id))
            s.flush()
            for i, (p, u, wt) in enumerate(zip(picks, slot, ws), start=1):
                scn = self.svc.scenario(p.entry, p.seed)
                s.add(ExamQuestion(exam_id=eid, idx=i, scenario_id=p.entry.id, seed=p.seed,
                                   params_json=json.dumps(scn.params), unit_id=units[u], weight=wt))
            s.commit()
        self._flows.submit(self._prepare_flow, eid)
        return self.view(user, eid)

    def _topology(self, entry: Entry, seed: int) -> tuple[int, int]:
        t = self.svc.scenario(entry, seed).raw["backend"]["topology"]
        return int(t["workers"]), int(t.get("control_planes", 1))

    # -- provisioning and preparation ------------------------------------------------------------------
    def _prepare_flow(self, eid: str) -> None:
        try:
            units = self._units(eid)
            t0 = time.monotonic()
            while True:
                states = {u: self.svc.state_of(u) for u in units}
                if self._state(eid) in FINAL:
                    return
                bad = [u for u, st in states.items() if st is None or st in TERMINAL]
                if bad:
                    with self.db.session() as s:
                        msg = s.get(SessionRow, bad[0]).message
                    return self._invalid(eid, f"a cluster could not be built: {msg or states[bad[0]]}")
                if all(st == "ACTIVE" for st in states.values()):
                    break
                if time.monotonic() - t0 > self.cfg.exam_provision_timeout_seconds:
                    return self._invalid(eid, "the clusters were not ready in time")
                time.sleep(self.cfg.exam_poll_seconds)
            if not self._cas(eid, {"PROVISIONING"}, "PREPARING"):
                return
            qs = self._questions(eid)
            with ThreadPoolExecutor(max_workers=max(1, len(units))) as pool:
                list(pool.map(lambda u: self._prepare_unit(eid, u, [q for q in qs if q.unit_id == u]), units))
            qs = self._questions(eid)
            ready = [q for q in qs if q.status == "ready"]
            if not ready or len(ready) < max(1, (len(qs) * 6 + 9) // 10):    # fewer than 60 percent survived
                return self._invalid(eid, f"only {len(ready)} of {len(qs)} tasks could be set up")
            ests = [self.est.get(self.catalog.get(q.scenario_id).difficulty, 8) for q in ready]
            with self.db.session() as s:
                for q, w in zip(ready, weights_of(ests)):
                    s.execute(update(ExamQuestion).where(ExamQuestion.exam_id == eid, ExamQuestion.idx == q.idx)
                              .values(weight=w))
                s.commit()
            self._cas(eid, {"PREPARING"}, "READY")
        except Exception as e:
            log.exception("exam %s preparation failed", eid)
            self._invalid(eid, f"preparation failed: {type(e).__name__}: {str(e)[:300]}")

    def _state(self, eid: str) -> str | None:
        with self.db.session() as s:
            row = s.get(ExamRow, eid)
            return row.state if row else None

    def _drop(self, eid: str, idx: int, reason: str) -> None:
        log.warning("exam %s task %s dropped: %s", eid, idx, reason)
        with self.db.session() as s:
            s.execute(update(ExamQuestion).where(ExamQuestion.exam_id == eid, ExamQuestion.idx == idx)
                      .values(status="dropped", drop_reason=reason[:500]))
            s.commit()

    def _verifier(self, sb, scn, baselines: dict):
        ver = self.svc.verifier_factory(sb, scn.criteria(), scn.raw["verification"].get("settle"))
        for cid, dg in baselines.items():
            ver.ctx[("baseline", cid)] = dg
        return ver

    def _prepare_unit(self, eid: str, unit: str, qs: list[ExamQuestion]) -> None:
        """Set up every task of a cluster, then confirm that all of them still start failing and that no task's
        setup disturbed another one (the guards must still hold)."""
        sb = self.svc.sandbox_of(unit)
        ok: list[ExamQuestion] = []
        for q in qs:
            try:
                scn = self.svc.scenario(self.catalog.get(q.scenario_id), q.seed)
                run_scenario_setup(sb, scn)
                ver = self.svc.verifier_factory(sb, scn.criteria(), scn.raw["verification"].get("settle"))
                ver.capture_baselines()
                base = {k[1]: v for k, v in ver.ctx.items() if isinstance(k, tuple)}
                with self.db.session() as s:
                    s.execute(update(ExamQuestion).where(ExamQuestion.exam_id == eid, ExamQuestion.idx == q.idx)
                              .values(baselines_json=json.dumps(base)))
                    s.commit()
                q.baselines_json = json.dumps(base)
                ok.append(q)
            except Exception as e:
                self._drop(eid, q.idx, f"setup failed: {type(e).__name__}: {str(e)[:200]}")
        for q in ok:
            try:
                scn = self.svc.scenario(self.catalog.get(q.scenario_id), q.seed)
                _confirm_setup(scn, self._verifier(sb, scn, json.loads(q.baselines_json)))
                with self.db.session() as s:
                    s.execute(update(ExamQuestion).where(ExamQuestion.exam_id == eid, ExamQuestion.idx == q.idx)
                              .values(status="ready"))
                    s.commit()
            except InvalidTrial as e:
                self._drop(eid, q.idx, f"initial state not as expected: {e.reason}: {e.detail}")
            except Exception as e:
                self._drop(eid, q.idx, f"confirmation failed: {type(e).__name__}: {str(e)[:200]}")

    # -- running ----------------------------------------------------------------------------------------
    def start(self, user: User, eid: str) -> dict:
        row = self._get(user, eid)
        now = utcnow()
        if row.class_exam_id is not None and row.state == "READY":      # the clock may only begin inside the window
            with self.db.session() as s:
                ce = s.get(ClassExam, row.class_exam_id)
            if ce is not None and now >= ce.closes_at:
                self.abort(user, eid)
                raise ApiError("bad_state", "the window of this exam closed before you began; the attempt was cancelled")
        if not self._cas(eid, {"READY"}, "RUNNING", started_at=now, deadline=now + timedelta(minutes=row.minutes)):
            raise ApiError("bad_state", f"the exam cannot start while it is {self._state(eid)}")
        until = now + timedelta(minutes=row.minutes + self.cfg.exam_grace_minutes)
        with self.db.session() as s:      # the clusters must outlive the exam plus grading
            s.execute(update(SessionRow).where(SessionRow.id.in_(self._units(eid))).values(expires_at=until))
            s.commit()
        return self.view(user, eid)

    def flag(self, user: User, eid: str, idx: int, flagged: bool) -> dict:
        self._get(user, eid)
        with self.db.session() as s:
            res = s.execute(update(ExamQuestion).where(ExamQuestion.exam_id == eid, ExamQuestion.idx == idx)
                            .values(flagged=flagged))
            s.commit()
        if res.rowcount != 1:
            raise ApiError("not_found", "no such task")
        return {"idx": idx, "flagged": flagged}

    def event(self, user: User, eid: str, kind: str) -> dict:
        row = self._get(user, eid)
        if kind not in EVENT_KINDS:
            raise ApiError("invalid_request", f"unknown event {kind!r}")
        if row.state != "RUNNING" or not row.started_at:
            return {"recorded": False}
        data = json.loads(row.integrity_json or "{}")
        data.setdefault("counts", {})[kind] = data.get("counts", {}).get(kind, 0) + 1
        tl = data.setdefault("timeline", [])
        if len(tl) < MAX_TIMELINE:
            tl.append({"t": int((utcnow() - row.started_at).total_seconds()), "k": kind})
        with self.db.session() as s:
            s.execute(update(ExamRow).where(ExamRow.id == eid).values(integrity_json=json.dumps(data)))
            s.commit()
        return {"recorded": True}

    def problem(self, user: User, eid: str) -> dict:
        """The candidate reports a platform fault: the timer stops (up to a cap) until the exam is resumed."""
        row = self._get(user, eid)
        if row.paused_seconds >= self.cfg.exam_max_pause_seconds:
            raise ApiError("quota_exceeded", "the pause allowance of this exam is used up; ask an administrator")
        if not self._cas(eid, {"RUNNING"}, "INFRA_BLOCKED", "reported by the candidate: timer paused",
                         paused_at=utcnow()):
            raise ApiError("bad_state", f"cannot pause while the exam is {row.state}")
        self._event_note(eid, "problem")
        return self.view(user, eid)

    def resume(self, user: User, eid: str) -> dict:
        row = self._get(user, eid)
        if row.state != "INFRA_BLOCKED" or not row.paused_at:
            raise ApiError("bad_state", f"nothing to resume: the exam is {row.state}")
        spent = max(0, int((utcnow() - row.paused_at).total_seconds()))
        credit = max(0, min(spent, self.cfg.exam_max_pause_seconds - row.paused_seconds))
        if not self._cas(eid, {"INFRA_BLOCKED"}, "RUNNING", paused_at=None, paused_seconds=row.paused_seconds + credit,
                         deadline=row.deadline + timedelta(seconds=credit)):
            raise ApiError("bad_state", "the exam is no longer paused")
        return self.view(user, eid)

    def _event_note(self, eid: str, kind: str) -> None:
        with self.db.session() as s:
            row = s.get(ExamRow, eid)
            data = json.loads(row.integrity_json or "{}")
            data.setdefault("counts", {})[kind] = data.get("counts", {}).get(kind, 0) + 1
            row.integrity_json = json.dumps(data)
            s.commit()

    # -- finishing --------------------------------------------------------------------------------------
    def submit(self, user: User, eid: str) -> dict:
        row = self._get(user, eid)
        if not self.begin_grading(eid, "admin" if user.id != row.user_id else "candidate"):
            if row.state not in ("GRADING", "FINISHED"):
                raise ApiError("bad_state", f"the exam cannot be submitted while it is {row.state}")
        return self.view(user, eid)

    def begin_grading(self, eid: str, reason: str) -> bool:
        if not self._cas(eid, LIVE, "GRADING", submitted_at=utcnow(), submit_reason=reason, paused_at=None):
            return False
        self._flows.submit(self._grade_flow, eid)
        return True

    def abort(self, user: User, eid: str) -> dict:
        self._get(user, eid)
        if not self._cas(eid, {"PROVISIONING", "PREPARING", "READY", "RUNNING", "INFRA_BLOCKED"}, "ABORTED",
                         "aborted", finished_at=utcnow()):
            raise ApiError("bad_state", "this exam is already over")
        self._end_units(eid)
        return self.view(user, eid)

    def _grade_flow(self, eid: str) -> None:
        try:
            qs = [q for q in self._questions(eid) if q.status == "ready"]
            with ThreadPoolExecutor(max_workers=4) as pool:
                graded = list(pool.map(lambda q: self._grade_question(q), qs))
            for q, res in zip(qs, graded):
                with self.db.session() as s:
                    s.execute(update(ExamQuestion).where(ExamQuestion.exam_id == eid, ExamQuestion.idx == q.idx)
                              .values(result_json=json.dumps(res)))
                    s.commit()
            counted = [(q, r) for q, r in zip(qs, graded) if r["outcome"] != "INVALID"]
            wsum = sum(q.weight for q, _ in counted) or 1
            earned = sum(q.weight * r["fraction"] for q, r in counted)
            score = round(100 * earned / wsum, 1)
            with self.db.session() as s:
                row = s.get(ExamRow, eid)
                uid, pass_pct = row.user_id, row.pass_pct
            result = {"score_pct": score, "pass_pct": pass_pct, "passed": score >= pass_pct,
                      "tasks_total": len(qs), "tasks_passed": sum(1 for _, r in counted if r["outcome"] == "PASS"),
                      "tasks_invalid": len(qs) - len(counted)}
            for q, r in counted:
                prog.record_attempt(self.db, uid, q.scenario_id)
                prog.record_check(self.db, uid, q.scenario_id, r["outcome"], False, 0)
            self._cas(eid, {"GRADING"}, "FINISHED", None, finished_at=utcnow(), result_json=json.dumps(result))
            self._end_units(eid)
        except Exception as e:
            log.exception("grading exam %s failed", eid)
            self._invalid(eid, f"grading failed: {type(e).__name__}: {str(e)[:300]}")

    def _grade_question(self, q: ExamQuestion) -> dict:
        entry = self.catalog.get(q.scenario_id)
        try:
            sb = self.svc.sandbox_of(q.unit_id)
            scn = self.svc.scenario(entry, q.seed)
            ver = self._verifier(sb, scn, json.loads(q.baselines_json))
            results = ver.evaluate(settle=True)
            outcome = Verifier.outcome(results)
        except Exception as e:     # a platform fault is never held against the candidate
            return {"outcome": "INVALID", "fraction": 0.0, "criteria": [], "error": f"{type(e).__name__}: {str(e)[:200]}"}
        # Partial credit counts the goal criteria only (a guard that holds from the start earns nothing), and a broken
        # guard (the candidate damaged something the task said to keep) cancels it.
        goals = set(scn.setup_confirm()["must_fail"])
        req = [r for r in results if r.required]
        goal = [r for r in req if r.invariant in goals] or req
        passed = sum(1 for r in goal if r.status == "pass")
        guards_ok = all(r.status == "pass" for r in req if r not in goal)
        fraction = (passed / len(goal)) if goal and guards_ok else 0.0
        return {"outcome": outcome, "fraction": fraction, "required_passed": sum(1 for r in req if r.status == "pass"),
                "required_total": len(req),
                "criteria": [{"id": r.id, "required": r.required, "status": r.status, "evidence": r.evidence}
                             for r in results]}

    # -- sweeper and recovery ----------------------------------------------------------------------------
    def sweep(self) -> dict:
        with self.db.session() as s:
            due = s.scalars(select(ExamRow.id).where(ExamRow.state == "RUNNING", ExamRow.deadline < utcnow())).all()
            live = [(r.id, r.state) for r in s.scalars(select(ExamRow).where(ExamRow.state.in_(LIVE | {"READY"})))]
        for eid in due:
            self.begin_grading(eid, "time")
        lost = 0
        for eid, _ in live:
            if any(self.svc.state_of(u) in (None, *TERMINAL) for u in self._units(eid)):
                self._invalid(eid, "a cluster of the exam was lost")
                lost += 1
        return {"graded_on_time": len(due), "lost": lost}

    def recover(self) -> None:
        with self.db.session() as s:
            rows = s.scalars(select(ExamRow).where(ExamRow.state.not_in(FINAL))).all()
        for row in rows:
            if row.state in ("PROVISIONING", "PREPARING"):
                self._invalid(row.id, f"platform restarted while the exam was {row.state}")
            elif row.state == "GRADING":
                self._flows.submit(self._grade_flow, row.id)

    # -- views ------------------------------------------------------------------------------------------
    def remaining(self, row: ExamRow) -> int:
        if row.state == "READY":
            return row.minutes * 60
        if row.state == "RUNNING" and row.deadline:
            return max(0, int((row.deadline - utcnow()).total_seconds()))
        if row.state == "INFRA_BLOCKED" and row.deadline and row.paused_at:
            return max(0, int((row.deadline - row.paused_at).total_seconds()))
        return 0

    def view(self, user: User, eid: str) -> dict:
        row = self._get(user, eid)
        if row.state == "RUNNING" and row.deadline and row.deadline < utcnow():    # do not wait for the sweeper
            self.begin_grading(eid, "time")
            row = self._get(user, eid)
        return self._view(row)

    def review(self, eid: str) -> dict | None:
        """The report of any attempt, for a caller that has already checked its scope (instructor routes)."""
        with self.db.session() as s:
            row = s.get(ExamRow, eid)
        return self._view(row) if row else None

    def _view(self, row: ExamRow) -> dict:
        qs = self._questions(row.id)
        show_text = row.state in TEXT_STATES
        done = row.state == "FINISHED"
        units, out = {}, []
        for q in qs:
            if q.status == "dropped" and not done:
                continue
            entry = self.catalog.get(q.scenario_id)
            d = {"idx": q.idx, "weight": q.weight, "flagged": q.flagged, "unit": q.unit_id, "status": q.status}
            if q.unit_id and q.unit_id not in units:
                units[q.unit_id] = self._unit_view(q.unit_id)
            if show_text and q.status == "ready" and entry:
                scn = self.svc.scenario(entry, q.seed)
                d["text_md"] = scn.text(scn.raw["task"]["statement_file"])
            if done and entry:
                d["title"] = entry.title
                d["scenario_id"] = entry.id
                d["domain"] = (entry.profiles.get(row.profile) or {}).get("domain")
                d["result"] = json.loads(q.result_json) if q.result_json else None
                d["drop_reason"] = q.drop_reason
                if q.status == "ready":
                    d["explanation_md"] = self.catalog.explanation(entry, json.loads(q.params_json))
            out.append(d)
        with self.db.session() as s:
            owner = s.get(User, row.user_id)
        return {"id": row.id, "template": row.template, "title": row.title, "profile": row.profile, "state": row.state,
                "message": row.message, "owner": owner.username if owner else "(deleted user)", "minutes": row.minutes,
                "pass_pct": row.pass_pct, "created_at": iso(row.created_at), "started_at": iso(row.started_at),
                "deadline": iso(row.deadline), "remaining_seconds": self.remaining(row),
                "paused_seconds": row.paused_seconds,
                "pause_left_seconds": max(0, self.cfg.exam_max_pause_seconds - row.paused_seconds),
                "class_exam_id": row.class_exam_id,
                "submit_reason": row.submit_reason, "tasks": len([q for q in qs if q.status != "dropped"]),
                "questions": out, "units": list(units.values()), "rev": row.rev,
                "result": json.loads(row.result_json) if row.result_json else None,
                "integrity": json.loads(row.integrity_json or "{}") if (done or row.state in LIVE) else None,
                "provision": self._provision_view(row, qs, units)}

    def _provision_view(self, row: ExamRow, qs: list[ExamQuestion], units: dict) -> dict | None:
        if row.state not in ("PROVISIONING", "PREPARING"):
            return None
        return {"clusters_total": len(units), "clusters_ready": sum(1 for u in units.values() if u["state"] == "ACTIVE"),
                "tasks_total": len(qs), "tasks_ready": sum(1 for q in qs if q.status == "ready")}

    def _unit_view(self, unit: str) -> dict:
        state = self.svc.state_of(unit)
        targets: list[dict] = []
        if state == "ACTIVE":
            try:
                targets = [{"name": t.name, "role": t.role} for t in self.svc.sandbox_of(unit).targets()]
            except Exception:
                targets = []
        return {"id": unit, "state": state, "targets": targets}

    def list_for(self, user: User, all_users: bool = False) -> list[dict]:
        with self.db.session() as s:
            q = select(ExamRow, User.username).join(User, User.id == ExamRow.user_id)
            if not all_users:
                q = q.where(ExamRow.user_id == user.id)
            rows = s.execute(q.order_by(ExamRow.created_at.desc())).all()
        out = []
        for r, name in rows:
            res = json.loads(r.result_json) if r.result_json else None
            out.append({"id": r.id, "template": r.template, "title": r.title, "profile": r.profile, "state": r.state,
                        "owner": name, "created_at": iso(r.created_at), "minutes": r.minutes, "class_exam_id": r.class_exam_id,
                        "remaining_seconds": self.remaining(r), "result": res})
        return out
