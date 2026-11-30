"""Admin area beyond the basics in routes.py: account attributes (cohort, note, access period, blocked), bulk
provisioning, overview counters and the audit trail."""
from __future__ import annotations

import re
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import func, select

from . import progress as prog
from .auth import require_admin
from .db import AdminAudit, Database, ExamRow, PasswordRequest, ProgressRow, SessionRow, User, iso, utcnow
from .errors import ApiError
from .service import TERMINAL

USERNAME_RE = r"^[a-z0-9][a-z0-9._-]{1,62}$"
MAX_BULK = 200
_ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def record(db: Database, actor: str, action: str, target: str = "", detail: str = "") -> None:
    with db.session() as s:
        s.add(AdminAudit(actor=actor, action=action, target=target[:200], detail=detail[:1000]))
        s.commit()


def gen_password(n: int = 12) -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(n))


def _date(v: str | None) -> datetime | None:
    if not v:
        return None
    try:
        return datetime.fromisoformat(v.replace("Z", "")).replace(tzinfo=None)
    except ValueError:
        raise ApiError("invalid_request", "access_until must be an ISO date, e.g. 2026-12-31")


def _row(s, username: str) -> User:
    """The platform row of a user; an account that exists only in the identity provider gets one on first touch."""
    u = s.scalar(select(User).where(User.username == username))
    if u is None:
        u = User(username=username, email="")
        s.add(u)
        s.flush()
    return u


class UserPatch(BaseModel):
    cohort: str | None = None
    note: str | None = None
    access_until: str | None = None       # "" clears it
    blocked: bool | None = None


class BulkUser(BaseModel):
    username: str
    email: str | None = None
    cohort: str | None = None


class BulkBody(BaseModel):
    users: list[BulkUser]
    cohort: str = ""
    access_until: str | None = None


class EnabledBody(BaseModel):
    enabled: bool


class ForgotBody(BaseModel):
    username: str
    note: str = ""


class ResolveBody(BaseModel):
    reset: bool = True


_forgot_hits: dict[str, deque] = defaultdict(deque)      # client address -> times of recent requests
FORGOT_PER_HOUR = 5


def public_router() -> APIRouter:
    """No login: a person who forgot the password cannot have one. Nothing here reveals whether an account exists."""
    r = APIRouter(prefix="/api/public")

    @r.post("/forgot", status_code=202)
    def forgot(request: Request, body: ForgotBody):
        who = body.username.strip()[:200]
        if not who:
            raise ApiError("invalid_request", "enter your user name or e-mail")
        ip = request.client.host if request.client else "?"
        hits = _forgot_hits[ip]
        now = time.time()
        while hits and now - hits[0] > 3600:
            hits.popleft()
        if len(hits) >= FORGOT_PER_HOUR:
            raise ApiError("quota_exceeded", "too many requests; try again later")
        hits.append(now)
        db = request.app.state.db
        with db.session() as s:
            dup = s.scalar(select(func.count()).select_from(PasswordRequest).where(
                PasswordRequest.username == who, PasswordRequest.handled_at.is_(None)))
            total = s.scalar(select(func.count()).select_from(PasswordRequest).where(PasswordRequest.handled_at.is_(None))) or 0
            if not dup and total < 500:
                s.add(PasswordRequest(username=who, note=body.note.strip()[:500]))
                s.commit()
        return {"status": "received", "detail": "if the account exists, an administrator will contact you"}

    return r


def router() -> APIRouter:
    r = APIRouter(prefix="/api/admin")
    adm = Depends(require_admin)
    from . import admin_console
    r.include_router(admin_console.router())       # the Admin Console modules, each route behind require("<permission>")

    def idp(request: Request):
        i = getattr(request.app.state, "idp", None)
        if i is None:
            raise ApiError("bad_state", "user management is not configured (KA_IDP_ADMIN_CLIENT_SECRET)")
        return i

    @r.patch("/users/{username}")
    def patch_user(request: Request, username: str, body: UserPatch, admin: User = adm):
        db = request.app.state.db
        if body.blocked and username == admin.username:
            raise ApiError("invalid_request", "you cannot block your own account")
        changed = []
        with db.session() as s:
            u = _row(s, username)
            if body.cohort is not None:
                u.cohort = body.cohort.strip()[:64]
                changed.append(f"cohort={u.cohort or '-'}")
            if body.note is not None:
                u.note = body.note.strip()[:500]
                changed.append("note")
            if body.access_until is not None:
                u.access_until = _date(body.access_until)
                changed.append(f"access_until={iso(u.access_until) or '-'}")
            if body.blocked is not None:
                u.blocked = body.blocked
                changed.append(f"blocked={body.blocked}")
            s.commit()
            out = {"username": username, "cohort": u.cohort, "note": u.note, "access_until": iso(u.access_until),
                   "blocked": u.blocked}
        if body.blocked:                                     # a blocked user's live session is ended too
            request.app.state.service.forget_sessions(username)
        record(db, admin.username, "user.update", username, ", ".join(changed))
        return out

    @r.put("/users/{username}/enabled")
    def set_enabled(request: Request, username: str, body: EnabledBody, admin: User = adm):
        if username == admin.username and not body.enabled:
            raise ApiError("invalid_request", "you cannot disable your own account")
        idp(request).set_enabled(username, body.enabled)
        if not body.enabled:
            request.app.state.service.forget_sessions(username)
        record(request.app.state.db, admin.username, "user.enable" if body.enabled else "user.disable", username)
        return {"username": username, "enabled": body.enabled}

    @r.post("/users/bulk", status_code=201)
    def bulk(request: Request, body: BulkBody, admin: User = adm):
        """Create many accounts at once with generated temporary passwords. The passwords are in this response only."""
        if not body.users:
            raise ApiError("invalid_request", "no users given")
        if len(body.users) > MAX_BULK:
            raise ApiError("invalid_request", f"at most {MAX_BULK} accounts at a time")
        i = idp(request)
        until = _date(body.access_until)
        created, failed, seen = [], [], set()
        for u in body.users:
            name = u.username.strip().lower()
            if not re.fullmatch(USERNAME_RE, name) or name in seen:
                failed.append({"username": name, "error": "invalid or repeated username"})
                continue
            seen.add(name)
            pw = gen_password()
            try:
                i.create_user(name, (u.email or "").strip() or None, pw, False)
            except ApiError as e:
                failed.append({"username": name, "error": e.detail if hasattr(e, "detail") else str(e)})
                continue
            cohort = (u.cohort or body.cohort or "").strip()[:64]
            with request.app.state.db.session() as s:
                row = _row(s, name)
                row.cohort, row.access_until = cohort, until
                if u.email:
                    row.email = u.email.strip()
                s.commit()
            created.append({"username": name, "email": (u.email or "").strip(), "cohort": cohort, "password": pw})
        record(request.app.state.db, admin.username, "user.bulk_create", f"{len(created)} accounts",
               f"cohort={body.cohort or '-'} failed={len(failed)}")
        return {"created": created, "failed": failed,
                "note": "the passwords are temporary and shown only now; each user must change theirs at the first login"}

    @r.get("/audit")
    def audit(request: Request, limit: int = 100, admin: User = adm):
        with request.app.state.db.session() as s:
            rows = s.scalars(select(AdminAudit).order_by(AdminAudit.id.desc()).limit(max(1, min(limit, 500)))).all()
        return [{"ts": iso(a.ts), "actor": a.actor, "action": a.action, "target": a.target, "detail": a.detail} for a in rows]

    def _resolve_username(request: Request, who: str) -> str | None:
        """The typed text is a user name or an e-mail; the identity provider knows both."""
        i = getattr(request.app.state, "idp", None)
        if i is None:
            return who
        low = who.lower()
        for u in i.list_users():
            if u["username"].lower() == low or (u.get("email") or "").lower() == low:
                return u["username"]
        return None

    @r.get("/password-requests")
    def password_requests(request: Request, admin: User = adm):
        with request.app.state.db.session() as s:
            rows = s.scalars(select(PasswordRequest).where(PasswordRequest.handled_at.is_(None)).order_by(PasswordRequest.id)).all()
        out = []
        for x in rows:
            try:
                account = _resolve_username(request, x.username)
            except ApiError:
                account = None
            out.append({"id": x.id, "typed": x.username, "note": x.note, "created_at": iso(x.created_at), "account": account})
        return out

    @r.post("/password-requests/{rid}/resolve")
    def resolve_request(request: Request, rid: int, body: ResolveBody, admin: User = adm):
        """reset=true: set a temporary password (shown once, the user must change it at the next login); false: dismiss."""
        db = request.app.state.db
        with db.session() as s:
            row = s.get(PasswordRequest, rid)
            if row is None or row.handled_at is not None:
                raise ApiError("not_found", "no such open request")
            typed = row.username
        result: dict = {"id": rid, "reset": False}
        if body.reset:
            account = _resolve_username(request, typed)
            if account is None:
                raise ApiError("not_found", f"no account matches {typed!r}; dismiss the request or check the spelling")
            pw = gen_password()
            idp(request).reset_password(account, pw)
            result |= {"reset": True, "username": account, "password": pw}
        with db.session() as s:
            row = s.get(PasswordRequest, rid)
            row.handled_at, row.handled_by = utcnow(), admin.username
            s.commit()
        record(db, admin.username, "password.request_reset" if body.reset else "password.request_dismiss", result.get("username", typed))
        return result

    @r.get("/overview")
    def overview(request: Request, admin: User = adm):
        db = request.app.state.db
        now = utcnow()
        with db.session() as s:
            users = s.scalars(select(User)).all()
            live = s.execute(select(SessionRow.type, func.count()).where(SessionRow.state.not_in(TERMINAL))
                             .group_by(SessionRow.type)).all()
            exams = dict(s.execute(select(ExamRow.state, func.count()).group_by(ExamRow.state)).all())
            solved = dict(s.execute(select(ProgressRow.user_id, func.count()).where(
                ProgressRow.solved_clean | ProgressRow.solved_assisted).group_by(ProgressRow.user_id)).all())
        cohorts: dict[str, dict] = {}
        for u in users:
            c = cohorts.setdefault(u.cohort or "", {"name": u.cohort or "", "users": 0, "solved": 0, "active_7d": 0})
            c["users"] += 1
            c["solved"] += solved.get(u.id, 0)
            c["active_7d"] += bool(u.last_seen_at and u.last_seen_at > now - timedelta(days=7))
        with db.session() as s2:
            pending_pw = s2.scalar(select(func.count()).select_from(PasswordRequest).where(PasswordRequest.handled_at.is_(None))) or 0
        return {"password_requests": pending_pw, "users": {"total": len(users), "blocked": sum(1 for u in users if u.blocked),
                          "active_7d": sum(1 for u in users if u.last_seen_at and u.last_seen_at > now - timedelta(days=7)),
                          "expiring_14d": sum(1 for u in users if u.access_until and now < u.access_until < now + timedelta(days=14)),
                          "expired": sum(1 for u in users if u.access_until and u.access_until < now)},
                "sessions_live": {t: n for t, n in live},
                "exams": {"running": exams.get("RUNNING", 0) + exams.get("INFRA_BLOCKED", 0),
                          "preparing": exams.get("PROVISIONING", 0) + exams.get("PREPARING", 0) + exams.get("READY", 0),
                          "finished": exams.get("FINISHED", 0)},
                "cohorts": sorted(cohorts.values(), key=lambda c: c["name"])}

    return r
