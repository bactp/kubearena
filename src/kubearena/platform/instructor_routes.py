"""Instructor Studio (docs: progress_tracking/platform-roles-and-admin-proposal.md, section 4).

Every route is SCOPED: a class or a student outside the caller's scope answers 404 (never 403), so ids do not leak. The
scope helpers live in classes.py (owned_class_ids, can_manage_class, can_see_student); admins see and do everything an
instructor can. Every state-changing action goes to the audit trail (record()).
"""
from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime, time as dtime, timedelta, timezone

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import func, select

from . import classes as cls_mod
from . import progress as prog
from .admin_routes import gen_password, record
from .auth import current_user
from .db import (AdminAudit, CheckRow, Class, ClassExam, ClassMember, Database, ExamRow, ProgressRow, SessionEvent,
                 SessionRow, User, iso, utcnow)
from .errors import ApiError
from .permissions import require, user_roles
from .service import EXAM_UNIT, TERMINAL

MAX_MEMBERS_PER_CALL = 500
MAX_WINDOW_DAYS = 366
LOG_LINES = 25
FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


# -- small helpers ---------------------------------------------------------------------------------------
def parse_when(v: str | None, what: str, end_of_day: bool = False) -> datetime | None:
    """ISO date or date-time (Z or an offset allowed) to naive UTC; '' or None is 'not set'."""
    if v is None or str(v).strip() == "":
        return None
    txt = str(v).strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", txt):
            d = datetime.fromisoformat(txt)
            return datetime.combine(d.date(), dtime(23, 59, 59) if end_of_day else dtime(0, 0))
        d = datetime.fromisoformat(txt.replace("Z", "+00:00"))
    except ValueError:
        raise ApiError("invalid_request", f"{what} must be an ISO date or date-time, e.g. 2026-12-31 or 2026-12-31T09:00:00Z")
    if d.tzinfo is not None:
        d = d.astimezone(timezone.utc).replace(tzinfo=None)
    return d


def csv_cell(v) -> str:
    """Spreadsheet formula injection: a text cell that starts with = + - @ (or tab / CR) gets a leading quote."""
    s = "" if v is None else str(v)
    return "'" + s if s.startswith(FORMULA_START) else s


def num(v) -> str:
    return "" if v is None else str(int(v)) if float(v) == int(v) else f"{float(v):.1f}"


def exam_status(ce: ClassExam, now: datetime | None = None) -> str:
    now = now or utcnow()
    return "upcoming" if now < ce.opens_at else "closed" if now >= ce.closes_at else "open"


def _pct(passes: int, total: int) -> int | None:
    return round(100 * passes / total) if total else None


def split_names(text: str) -> list[str]:
    return [x for x in re.split(r"[\s,;]+", text or "") if x]


# -- data access -----------------------------------------------------------------------------------------
class Studio:
    def __init__(self, request: Request):
        self.req = request
        self.db: Database = request.app.state.db

    # scope: 404 for everything outside it
    def klass(self, user: User, cid: int) -> Class:
        if not cls_mod.can_manage_class(self.db, user, cid):
            raise ApiError("not_found", "no such class")
        with self.db.session() as s:
            c = s.get(Class, cid)
        if c is None:
            raise ApiError("not_found", "no such class")
        return c

    def member(self, c: Class, username: str) -> User:
        with self.db.session() as s:
            u = s.scalar(select(User).where(User.username == username))
            ok = u is not None and s.get(ClassMember, (c.id, u.id)) is not None
        if not ok:
            raise ApiError("not_found", "no such student in this class")
        return u

    def class_exam(self, c: Class, xid: int) -> ClassExam:
        with self.db.session() as s:
            ce = s.get(ClassExam, xid)
        if ce is None or ce.class_id != c.id:
            raise ApiError("not_found", "no such class exam")
        return ce

    def owner_names(self, ids: set) -> dict:
        with self.db.session() as s:
            return {u.id: u.username for u in s.scalars(select(User).where(User.id.in_(ids)))} if ids else {}

    def class_json(self, c: Class, owners: dict, counts: dict | None = None) -> dict:
        now = utcnow()
        out = {"id": c.id, "name": c.name, "owner": owners.get(c.owner_id) if c.owner_id else None, "code": c.code,
               "join_enabled": c.join_enabled, "archived": c.archived, "created_at": iso(c.created_at), "ends_at": iso(c.ends_at),
               "ended": bool(c.ends_at and c.ends_at < now)}
        return out | (counts or {})

    def counts(self, ids: set[int]) -> dict[int, dict]:
        res = {i: {"members": 0, "exams": 0, "live": 0} for i in ids}
        if not ids:
            return res
        with self.db.session() as s:
            for cid, n in s.execute(select(ClassMember.class_id, func.count()).where(ClassMember.class_id.in_(ids)).group_by(ClassMember.class_id)):
                res[cid]["members"] = n
            for cid, n in s.execute(select(ClassExam.class_id, func.count()).where(ClassExam.class_id.in_(ids)).group_by(ClassExam.class_id)):
                res[cid]["exams"] = n
            live = s.execute(select(ClassMember.class_id, func.count(func.distinct(SessionRow.user_id))).join(
                SessionRow, SessionRow.user_id == ClassMember.user_id).where(
                ClassMember.class_id.in_(ids), SessionRow.type != EXAM_UNIT, SessionRow.state.not_in(TERMINAL)).group_by(ClassMember.class_id))
            for cid, n in live:
                res[cid]["live"] = n
        return res

    def member_users(self, cid: int) -> list[User]:
        with self.db.session() as s:
            return list(s.scalars(select(User).join(ClassMember, ClassMember.user_id == User.id).where(ClassMember.class_id == cid).order_by(User.username)))

    def student_rows(self, users: list[User], class_exam_ids: list[int]) -> list[dict]:
        ids = [u.id for u in users]
        if not ids:
            return []
        since = utcnow() - timedelta(days=30)
        with self.db.session() as s:
            solved = dict(s.execute(select(ProgressRow.user_id, func.count()).where(
                ProgressRow.user_id.in_(ids), (ProgressRow.solved_clean | ProgressRow.solved_assisted)).group_by(ProgressRow.user_id)).all())
            spent = dict(s.execute(select(ProgressRow.user_id, func.coalesce(func.sum(ProgressRow.seconds_spent), 0)).where(
                ProgressRow.user_id.in_(ids)).group_by(ProgressRow.user_id)).all())
            checks: dict[str, list[int]] = {}
            for uid, outcome in s.execute(select(CheckRow.user_id, CheckRow.outcome).where(CheckRow.user_id.in_(ids), CheckRow.checked_at >= since)):
                if outcome != "INVALID":
                    c = checks.setdefault(uid, [0, 0])
                    c[0] += outcome == "PASS"
                    c[1] += 1
            live = set(s.scalars(select(SessionRow.user_id).where(SessionRow.user_id.in_(ids), SessionRow.type != EXAM_UNIT, SessionRow.state.not_in(TERMINAL))))
            exams: dict[str, list[ExamRow]] = {}
            for e in s.scalars(select(ExamRow).where(ExamRow.user_id.in_(ids), ExamRow.state == "FINISHED").order_by(ExamRow.created_at)):
                exams.setdefault(e.user_id, []).append(e)
        out = []
        for u in users:
            scores = [(json.loads(e.result_json) or {}).get("score_pct") for e in exams.get(u.id, []) if e.result_json]
            scores = [x for x in scores if x is not None]
            c = checks.get(u.id, [0, 0])
            out.append({"username": u.username, "last_seen_at": iso(u.last_seen_at), "solved": solved.get(u.id, 0),
                        "pass_rate": _pct(*c), "checks_30d": c[1], "seconds_spent": int(spent.get(u.id, 0)),
                        "exam_best": max(scores) if scores else None, "exam_latest": scores[-1] if scores else None,
                        "exams": len(scores), "live_session": u.id in live})
        return out


class ClassBody(BaseModel):
    name: str
    ends_at: str | None = None
    owner: str | None = None


class ClassPatch(BaseModel):
    name: str | None = None
    ends_at: str | None = None          # "" clears it
    archived: bool | None = None
    join_enabled: bool | None = None
    new_code: bool = False


class MembersBody(BaseModel):
    users: list[str] = []
    text: str = ""


class JoinBody(BaseModel):
    code: str


class ClassExamBody(BaseModel):
    template: str
    opens_at: str
    closes_at: str


class ClassExamPatch(BaseModel):
    opens_at: str | None = None
    closes_at: str | None = None


def router() -> APIRouter:
    r = APIRouter(prefix="/api")
    me = Depends(current_user)
    manage = Depends(require("classes.manage"))
    view_class = Depends(require("results.view_class"))
    assist = Depends(require("sessions.assist_class"))

    def name_of(raw: str) -> str:
        name = " ".join((raw or "").split())
        if not 1 <= len(name) <= 100:
            raise ApiError("invalid_request", "the class name needs 1 to 100 characters")
        return name

    def unique_name(db: Database, name: str, except_id: int | None = None) -> None:
        with db.session() as s:
            other = s.scalar(select(Class.id).where(func.lower(Class.name) == name.lower()))
        if other is not None and other != except_id:
            raise ApiError("conflict", "a class with this name already exists")

    # -- my classes ----------------------------------------------------------------------------------
    @r.get("/classes")
    def list_classes(request: Request, user: User = manage):
        st = Studio(request)
        ids = cls_mod.owned_class_ids(st.db, user)
        with st.db.session() as s:
            rows = list(s.scalars(select(Class).where(Class.id.in_(ids)).order_by(Class.archived, Class.name))) if ids else []
        owners, counts = st.owner_names({c.owner_id for c in rows if c.owner_id}), st.counts(ids)
        return [st.class_json(c, owners, counts[c.id]) for c in rows]

    @r.post("/classes", status_code=201)
    def create_class(request: Request, body: ClassBody, user: User = manage):
        st = Studio(request)
        name = name_of(body.name)
        ends = parse_when(body.ends_at, "ends_at", end_of_day=True)
        owner_id = user.id
        if body.owner and body.owner != user.username:
            if "admin" not in user_roles(user):
                raise ApiError("forbidden", "only an administrator can create a class for someone else")
            with st.db.session() as s:
                o = s.scalar(select(User).where(User.username == body.owner))
            if o is None or not ({"admin", "instructor"} & user_roles(o)):
                raise ApiError("invalid_request", "the owner must be an existing instructor or administrator")
            owner_id = o.id
        unique_name(st.db, name)
        with st.db.session() as s:
            c = Class(name=name, owner_id=owner_id, code=cls_mod.new_code(), ends_at=ends)
            s.add(c)
            s.commit()
        record(st.db, user.username, "class.create", f"class:{c.id}", name)
        return st.class_json(c, st.owner_names({owner_id}), {"members": 0, "exams": 0, "live": 0})

    @r.get("/classes/{cid}")
    def get_class(request: Request, cid: int, user: User = manage):
        st = Studio(request)
        c = st.klass(user, cid)
        return st.class_json(c, st.owner_names({c.owner_id} if c.owner_id else set()), st.counts({cid})[cid])

    @r.patch("/classes/{cid}")
    def patch_class(request: Request, cid: int, body: ClassPatch, user: User = manage):
        st = Studio(request)
        c = st.klass(user, cid)
        changes = []
        with st.db.session() as s:
            row = s.get(Class, cid)
            if body.name is not None:
                name = name_of(body.name)
                unique_name(st.db, name, cid)
                if name != row.name:
                    changes.append(f"name {row.name!r} -> {name!r}")
                row.name = name
            if body.ends_at is not None:
                row.ends_at = parse_when(body.ends_at, "ends_at", end_of_day=True)
                changes.append(f"ends_at {iso(row.ends_at)}")
            if body.archived is not None and body.archived != row.archived:
                row.archived = body.archived
                changes.append("archived" if body.archived else "restored")
            if body.join_enabled is not None and body.join_enabled != row.join_enabled:
                row.join_enabled = body.join_enabled
                changes.append(f"join {'on' if body.join_enabled else 'off'}")
            if body.new_code:
                row.code = cls_mod.new_code()
                changes.append("new code")
            s.commit()
            c = row
        action = "class.archive" if "archived" in changes else "class.update"
        record(st.db, user.username, action, f"class:{cid}", "; ".join(changes))
        return st.class_json(c, st.owner_names({c.owner_id} if c.owner_id else set()), st.counts({cid})[cid])

    # -- members -------------------------------------------------------------------------------------
    @r.get("/classes/{cid}/members")
    def members(request: Request, cid: int, user: User = manage):
        st = Studio(request)
        st.klass(user, cid)
        with st.db.session() as s:
            rows = s.execute(select(User.username, User.email, ClassMember.joined_at).join(ClassMember, ClassMember.user_id == User.id).where(
                ClassMember.class_id == cid).order_by(User.username)).all()
        return [{"username": n, "email": e, "joined_at": iso(j)} for n, e, j in rows]

    @r.post("/classes/{cid}/members")
    def add_members(request: Request, cid: int, body: MembersBody, user: User = manage):
        st = Studio(request)
        c = st.klass(user, cid)
        if c.archived:
            raise ApiError("bad_state", "this class is archived")
        names = list(dict.fromkeys([n.strip() for n in body.users if n.strip()] + split_names(body.text)))
        if not names:
            raise ApiError("invalid_request", "give at least one user name")
        if len(names) > MAX_MEMBERS_PER_CALL:
            raise ApiError("invalid_request", f"at most {MAX_MEMBERS_PER_CALL} names at once")
        idp = getattr(request.app.state, "idp", None)
        added, already, unknown = [], [], []
        with st.db.session() as s:
            for n in names:
                u = s.scalar(select(User).where(User.username == n)) or s.scalar(select(User).where(User.username == n.lower()))
                if u is None and idp is not None and hasattr(idp, "user_exists"):
                    try:
                        if idp.user_exists(n.lower()):         # an account that never signed in yet: the platform row follows
                            u = User(username=n.lower(), email="")
                            s.add(u)
                            s.flush()
                    except Exception:
                        u = None
                if u is None:
                    unknown.append(n)
                elif s.get(ClassMember, (cid, u.id)) is not None:
                    already.append(u.username)
                else:
                    s.add(ClassMember(class_id=cid, user_id=u.id))
                    added.append(u.username)
            s.commit()
        if added:
            record(st.db, user.username, "class.member_add", f"class:{cid}", ", ".join(added))
        return {"added": added, "already": already, "unknown": unknown}

    @r.delete("/classes/{cid}/members/{username}")
    def remove_member(request: Request, cid: int, username: str, user: User = manage):
        st = Studio(request)
        c = st.klass(user, cid)
        u = st.member(c, username)
        with st.db.session() as s:
            s.delete(s.get(ClassMember, (cid, u.id)))
            s.commit()
        record(st.db, user.username, "class.member_remove", f"class:{cid}", username)
        return {"removed": username}

    # -- learner side: join and own classes ----------------------------------------------------------
    @r.post("/classes/join")
    def join(request: Request, body: JoinBody, user: User = me):
        st = Studio(request)
        if not request.app.state.settings.class_self_join:
            raise ApiError("forbidden", "joining a class with a code is switched off; ask your instructor to add you")
        code = (body.code or "").strip().upper()
        now = utcnow()
        with st.db.session() as s:
            c = s.scalar(select(Class).where(Class.code == code)) if code else None
            if c is None or not c.join_enabled or c.archived or (c.ends_at and c.ends_at < now):
                raise ApiError("not_found", "no open class has this code")      # one answer for every reason: codes are not probed
            if s.get(ClassMember, (c.id, user.id)) is not None:
                return {"joined": False, "id": c.id, "name": c.name}
            s.add(ClassMember(class_id=c.id, user_id=user.id))
            s.commit()
            cid, cname = c.id, c.name
        record(st.db, user.username, "class.join", f"class:{cid}", cname)
        return {"joined": True, "id": cid, "name": cname}

    @r.get("/me/classes")
    def my_classes(request: Request, user: User = me):
        st = Studio(request)
        now = utcnow()
        with st.db.session() as s:
            rows = s.execute(select(Class, ClassMember.joined_at).join(ClassMember, ClassMember.class_id == Class.id).where(
                ClassMember.user_id == user.id, Class.archived.is_(False)).order_by(Class.name)).all()
        owners = st.owner_names({c.owner_id for c, _ in rows if c.owner_id})
        return [{"id": c.id, "name": c.name, "owner": owners.get(c.owner_id), "ends_at": iso(c.ends_at),
                 "ended": bool(c.ends_at and c.ends_at < now), "joined_at": iso(j)} for c, j in rows]

    @r.get("/me/class-exams")
    def my_class_exams(request: Request, user: User = me):
        """Exams assigned to the learner's classes, with the window and the learner's own attempt."""
        st = Studio(request)
        now = utcnow()
        with st.db.session() as s:
            rows = s.execute(select(ClassExam, Class).join(Class, Class.id == ClassExam.class_id).join(
                ClassMember, ClassMember.class_id == Class.id).where(
                ClassMember.user_id == user.id, Class.archived.is_(False)).order_by(ClassExam.opens_at)).all()
            attempts: dict[int, ExamRow] = {}
            for e in s.scalars(select(ExamRow).where(ExamRow.user_id == user.id, ExamRow.class_exam_id.is_not(None),
                                                     ExamRow.state.not_in(("ABORTED", "INVALID"))).order_by(ExamRow.created_at)):
                attempts[e.class_exam_id] = e
        tpls = {t["id"]: t for t in request.app.state.exams.list_templates()}
        out = []
        for ce, c in rows:
            a = attempts.get(ce.id)
            res = json.loads(a.result_json) if a and a.result_json else None
            status = exam_status(ce, now)
            ended = bool(c.ends_at and c.ends_at < now)
            tp = tpls.get(ce.template, {})
            out.append({"id": ce.id, "class": c.name, "template": ce.template, "title": ce.title or tp.get("title", ce.template),
                        "minutes": tp.get("minutes"), "opens_at": iso(ce.opens_at), "closes_at": iso(ce.closes_at), "status": status,
                        "can_start": status == "open" and a is None and not ended,
                        "attempt": {"id": a.id, "state": a.state, "score_pct": res.get("score_pct") if res else None} if a else None})
        return out

    # -- students ------------------------------------------------------------------------------------
    @r.get("/classes/{cid}/students")
    def students(request: Request, cid: int, user: User = view_class):
        st = Studio(request)
        st.klass(user, cid)
        with st.db.session() as s:
            xids = list(s.scalars(select(ClassExam.id).where(ClassExam.class_id == cid)))
        return st.student_rows(st.member_users(cid), xids)

    @r.get("/classes/{cid}/students/{username}")
    def student_detail(request: Request, cid: int, username: str, user: User = view_class):
        st = Studio(request)
        c = st.klass(user, cid)
        u = st.member(c, username)
        report = prog.report(st.db, request.app.state.catalog, u.id)
        titles = {e.id: e.title for e in request.app.state.catalog.entries.values()}
        with st.db.session() as s:
            exams = list(s.scalars(select(ExamRow).where(ExamRow.user_id == u.id).order_by(ExamRow.created_at.desc()).limit(30)))
            checks = list(s.scalars(select(CheckRow).where(CheckRow.user_id == u.id).order_by(CheckRow.checked_at.desc()).limit(20)))
            class_exam_ids = set(s.scalars(select(ClassExam.id).where(ClassExam.class_id == cid)))
        for sc in report["scenarios"]:
            sc["title"] = titles.get(sc["scenario_id"], sc["scenario_id"])
        return {"username": u.username, "email": u.email, "last_seen_at": iso(u.last_seen_at), "created_at": iso(u.created_at),
                "scenarios": report["scenarios"], "summary": report["summary"], "activity": report["activity"],
                "stats": st.student_rows([u], [])[0],
                "exams": [{"id": e.id, "title": e.title, "state": e.state, "created_at": iso(e.created_at),
                           "score_pct": (json.loads(e.result_json) or {}).get("score_pct") if e.result_json else None,
                           "passed": (json.loads(e.result_json) or {}).get("passed") if e.result_json else None,
                           "class_exam_id": e.class_exam_id if e.class_exam_id in class_exam_ids else None} for e in exams],
                "checks": [{"scenario_id": k.scenario_id, "title": titles.get(k.scenario_id, k.scenario_id), "outcome": k.outcome,
                            "required_passed": k.required_passed, "required_total": k.required_total,
                            "hints_used": k.hints_used, "solution_viewed": k.solution_viewed, "checked_at": iso(k.checked_at)} for k in checks]}

    # -- assist --------------------------------------------------------------------------------------
    def live_session(db: Database, uid: str) -> SessionRow | None:
        with db.session() as s:
            return s.scalar(select(SessionRow).where(SessionRow.user_id == uid, SessionRow.type != EXAM_UNIT,
                                                     SessionRow.state.not_in(TERMINAL)).order_by(SessionRow.created_at.desc()))

    @r.get("/classes/{cid}/students/{username}/session")
    def student_session(request: Request, cid: int, username: str, user: User = assist):
        """Read-only view of the student's live session: no terminal, no solution text."""
        st = Studio(request)
        u = st.member(st.klass(user, cid), username)
        row = live_session(st.db, u.id)
        if row is None:
            return {"session": None}
        j = request.app.state.service.to_json(row, u.username)
        with st.db.session() as s:
            lines = list(s.scalars(select(SessionEvent.line).where(SessionEvent.session_id == row.id).order_by(SessionEvent.id.desc()).limit(LOG_LINES)))
        last = j["last_check"]
        if isinstance(last, dict):                    # the outcome and the criteria evidence, never more
            last = {k: last[k] for k in ("outcome", "criteria", "required_passed", "required_total", "checked_at") if k in last} or last
        task = j["task"] or {}
        return {"session": {"id": row.id, "type": row.type, "state": row.state, "message": row.message,
                            "created_at": j["created_at"], "expires_at": j["expires_at"], "attempt": row.attempt,
                            "scenario_id": row.scenario_id, "title": task.get("title"), "text_md": task.get("text_md"),
                            "hints_used": j["hints_used"], "solution_viewed": j["solution_viewed"],
                            "last_check": last, "log": list(reversed(lines))}}

    @r.post("/classes/{cid}/students/{username}/session/terminate")
    def terminate_session(request: Request, cid: int, username: str, user: User = assist):
        st = Studio(request)
        u = st.member(st.klass(user, cid), username)
        row = live_session(st.db, u.id)
        if row is None:
            raise ApiError("not_found", "this student has no live session")
        request.app.state.service.end(row.id)
        record(st.db, user.username, "assist.terminate", f"class:{cid}", f"{username} session {row.id}")
        return {"id": row.id, "state": "ENDED"}

    @r.post("/classes/{cid}/students/{username}/reset-progress")
    def reset_progress(request: Request, cid: int, username: str, user: User = assist):
        st = Studio(request)
        u = st.member(st.klass(user, cid), username)
        res = prog.reset(st.db, u.id)
        record(st.db, user.username, "assist.reset_progress", f"class:{cid}", username)
        return res

    @r.post("/classes/{cid}/students/{username}/password")
    def temp_password(request: Request, cid: int, username: str, user: User = Depends(require("users.reset_password.class"))):
        """A temporary password (the student must change it at the next sign-in), shown once and never stored."""
        st = Studio(request)
        u = st.member(st.klass(user, cid), username)
        idp = getattr(request.app.state, "idp", None)
        if idp is None:
            raise ApiError("bad_state", "user management is not configured on this platform, so no password can be set here")
        pw = gen_password()
        idp.reset_password(u.username, pw)
        record(st.db, user.username, "assist.password", f"class:{cid}", username)
        return {"username": u.username, "password": pw, "temporary": True}

    # -- class exams ---------------------------------------------------------------------------------
    @r.get("/instructor/exam-templates")
    def templates(request: Request, user: User = Depends(require("exams.templates.view"))):
        return request.app.state.exams.list_templates()

    def window(opens: datetime | None, closes: datetime | None) -> None:
        if opens is None or closes is None:
            raise ApiError("invalid_request", "opens_at and closes_at are required")
        if closes <= opens:
            raise ApiError("invalid_request", "the window must close after it opens")
        if closes <= utcnow():
            raise ApiError("invalid_request", "the window must close in the future")
        if closes - opens > timedelta(days=MAX_WINDOW_DAYS):
            raise ApiError("invalid_request", "the window is longer than a year")

    def attempts_of(db: Database, xid: int) -> list[tuple[ExamRow, str]]:
        with db.session() as s:
            return list(s.execute(select(ExamRow, User.username).join(User, User.id == ExamRow.user_id).where(
                ExamRow.class_exam_id == xid).order_by(User.username, ExamRow.created_at)).all())

    def class_exam_json(db: Database, ce: ClassExam, tpls: dict, n_members: int) -> dict:
        att = attempts_of(db, ce.id)
        scores = [json.loads(a.result_json).get("score_pct") for a, _ in att if a.state == "FINISHED" and a.result_json]
        scores = [x for x in scores if x is not None]
        t = tpls.get(ce.template, {})
        return {"id": ce.id, "class_id": ce.class_id, "template": ce.template, "title": ce.title or t.get("title", ce.template),
                "minutes": t.get("minutes"), "opens_at": iso(ce.opens_at), "closes_at": iso(ce.closes_at), "status": exam_status(ce),
                "created_by": ce.created_by, "attempts": len(att), "finished": len(scores), "members": n_members,
                "avg_score": round(sum(scores) / len(scores)) if scores else None}

    @r.get("/classes/{cid}/exams")
    def class_exams(request: Request, cid: int, user: User = Depends(require("class_exams.assign"))):
        st = Studio(request)
        st.klass(user, cid)
        tpls = {t["id"]: t for t in request.app.state.exams.list_templates()}
        with st.db.session() as s:
            rows = list(s.scalars(select(ClassExam).where(ClassExam.class_id == cid).order_by(ClassExam.opens_at.desc())))
            n = s.scalar(select(func.count()).select_from(ClassMember).where(ClassMember.class_id == cid)) or 0
        return [class_exam_json(st.db, ce, tpls, n) for ce in rows]

    @r.post("/classes/{cid}/exams", status_code=201)
    def assign_exam(request: Request, cid: int, body: ClassExamBody, user: User = Depends(require("class_exams.assign"))):
        st = Studio(request)
        c = st.klass(user, cid)
        if c.archived:
            raise ApiError("bad_state", "this class is archived")
        tpls = {t["id"]: t for t in request.app.state.exams.list_templates()}
        if body.template not in tpls:
            raise ApiError("invalid_request", f"unknown exam template {body.template!r}")
        opens, closes = parse_when(body.opens_at, "opens_at"), parse_when(body.closes_at, "closes_at")
        window(opens, closes)
        with st.db.session() as s:
            ce = ClassExam(class_id=cid, template=body.template, title=tpls[body.template]["title"], opens_at=opens,
                           closes_at=closes, created_by=user.username)
            s.add(ce)
            s.commit()
        record(st.db, user.username, "class_exam.create", f"class:{cid}", f"{body.template} {iso(opens)} - {iso(closes)}")
        return class_exam_json(st.db, ce, tpls, len(st.member_users(cid)))

    @r.patch("/classes/{cid}/exams/{xid}")
    def edit_exam(request: Request, cid: int, xid: int, body: ClassExamPatch, user: User = Depends(require("class_exams.assign"))):
        st = Studio(request)
        ce = st.class_exam(st.klass(user, cid), xid)
        opens = parse_when(body.opens_at, "opens_at") if body.opens_at is not None else ce.opens_at
        closes = parse_when(body.closes_at, "closes_at") if body.closes_at is not None else ce.closes_at
        window(opens, closes)
        with st.db.session() as s:
            row = s.get(ClassExam, xid)
            row.opens_at, row.closes_at = opens, closes
            s.commit()
            ce = row
        record(st.db, user.username, "class_exam.update", f"class:{cid}", f"exam {xid}: {iso(opens)} - {iso(closes)}")
        tpls = {t["id"]: t for t in request.app.state.exams.list_templates()}
        return class_exam_json(st.db, ce, tpls, len(st.member_users(cid)))

    @r.delete("/classes/{cid}/exams/{xid}")
    def delete_exam(request: Request, cid: int, xid: int, user: User = Depends(require("class_exams.assign"))):
        st = Studio(request)
        ce = st.class_exam(st.klass(user, cid), xid)
        if attempts_of(st.db, xid):
            raise ApiError("conflict", "students already started this exam; it can no longer be deleted (close the window instead)")
        with st.db.session() as s:
            s.delete(s.get(ClassExam, xid))
            s.commit()
        record(st.db, user.username, "class_exam.delete", f"class:{cid}", f"exam {xid} {ce.template}")
        return {"deleted": xid}

    @r.get("/classes/{cid}/exams/{xid}/attempts")
    def exam_attempts(request: Request, cid: int, xid: int, user: User = view_class):
        st = Studio(request)
        c = st.klass(user, cid)
        ce = st.class_exam(c, xid)
        out = []
        started = set()
        for a, name in attempts_of(st.db, xid):
            res = json.loads(a.result_json) if a.result_json else None
            started.add(name)
            out.append({"id": a.id, "username": name, "state": a.state, "created_at": iso(a.created_at), "started_at": iso(a.started_at),
                        "score_pct": res.get("score_pct") if res else None, "passed": res.get("passed") if res else None,
                        "tasks_passed": res.get("tasks_passed") if res else None,
                        "tasks_total": (res["tasks_total"] - res.get("tasks_invalid", 0)) if res and "tasks_total" in res else None})
        not_started = [u.username for u in st.member_users(cid) if u.username not in started]
        return {"exam": {"id": ce.id, "title": ce.title, "opens_at": iso(ce.opens_at), "closes_at": iso(ce.closes_at), "status": exam_status(ce)},
                "attempts": out, "not_started": not_started}

    @r.get("/classes/{cid}/exams/{xid}/attempts/{eid}")
    def exam_report(request: Request, cid: int, xid: int, eid: str, user: User = view_class):
        st = Studio(request)
        st.class_exam(st.klass(user, cid), xid)
        with st.db.session() as s:
            row = s.get(ExamRow, eid)
        if row is None or row.class_exam_id != xid:
            raise ApiError("not_found", "no such attempt")
        return request.app.state.exams.review(eid)

    # -- export --------------------------------------------------------------------------------------
    @r.get("/classes/{cid}/export.csv")
    def export(request: Request, cid: int, user: User = Depends(require("results.export"))):
        st = Studio(request)
        c = st.klass(user, cid)
        with st.db.session() as s:
            ces = list(s.scalars(select(ClassExam).where(ClassExam.class_id == cid).order_by(ClassExam.opens_at)))
        stats = st.student_rows(st.member_users(cid), [])
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\r\n")
        w.writerow(["user", "solved", "pass_rate_30d_pct", "time_minutes", "exam_title", "score_pct", "passed"])
        by_user: dict[tuple[str, int], tuple[ExamRow, dict | None]] = {}
        for ce in ces:
            for a, name in attempts_of(st.db, ce.id):
                if a.state != "FINISHED":
                    continue
                res = json.loads(a.result_json) if a.result_json else None
                old = by_user.get((name, ce.id))
                if old is None or (res or {}).get("score_pct", -1) >= ((old[1] or {}).get("score_pct", -1)):
                    by_user[(name, ce.id)] = (a, res)
        for row in stats:
            base = [row["username"], row["solved"], "" if row["pass_rate"] is None else row["pass_rate"], round(row["seconds_spent"] / 60)]
            lines = []
            for ce in ces:
                hit = by_user.get((row["username"], ce.id))
                res = hit[1] if hit else None
                lines.append([ce.title or ce.template, num(res.get("score_pct")) if res else "", ("yes" if res.get("passed") else "no") if res else ""])
            for tail in lines or [["", "", ""]]:
                w.writerow([csv_cell(x) for x in base + tail])
        record(st.db, user.username, "class.export", f"class:{cid}", c.name)
        safe = re.sub(r"[^A-Za-z0-9._-]+", "_", c.name).strip("_") or f"class-{cid}"
        return Response(buf.getvalue(), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": f'attachment; filename="{safe}-results.csv"', "Cache-Control": "no-store"})

    # -- status badge and own audit ------------------------------------------------------------------
    @r.get("/instructor/status")
    def status(request: Request, user: User = Depends(require("infra.status"))):
        """Is the lab healthy and are there free slots: no node details."""
        healthy, max_s, free = True, 0, 0
        try:
            with request.app.state.db.session() as s:
                active = s.scalar(select(func.count()).select_from(SessionRow).where(SessionRow.state.not_in(TERMINAL))) or 0
            cap = request.app.state.service.admin_capacity()
            limits = [x for x in (cap.get("max_sessions"), request.app.state.settings.max_sessions) if x and x > 0]
            max_s = min(limits) if limits else 0
            used = max(int(cap.get("active_sessions") or 0), active)
            free = max(0, max_s - used) if max_s else 0
        except Exception:
            healthy = False
        return {"healthy": healthy, "free_slots": free, "max_sessions": max_s, "unlimited": healthy and max_s == 0}

    @r.get("/instructor/audit")
    def own_audit(request: Request, limit: int = 100, user: User = Depends(require("audit.view_own"))):
        with request.app.state.db.session() as s:
            rows = s.scalars(select(AdminAudit).where(AdminAudit.actor == user.username).order_by(AdminAudit.id.desc()).limit(max(1, min(limit, 500)))).all()
        return [{"ts": iso(a.ts), "action": a.action, "target": a.target, "detail": a.detail} for a in rows]

    return r
