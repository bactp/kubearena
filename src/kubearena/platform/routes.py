"""The /api routes. Thin: validation and ownership here, behaviour in SessionService."""
from __future__ import annotations

import asyncio
import json

import anyio
from fastapi import APIRouter, Depends, Query, Request, WebSocket
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
import re
import time
from datetime import datetime, timezone

from sqlalchemy import select, text

from . import agent as agent_mod
from . import progress as prog
from .auth import current_user, require_admin
from .permissions import ASSIGNABLE, user_roles
from .db import LessonDone, SessionEvent, SessionRow, User, iso
from .admin_routes import record
from .errors import ApiError
from .service import OPEN, SessionService
from .settings import VERSION
from .terminal import serve_terminal


class CreateBody(BaseModel):
    type: str
    scenario_id: str | None = None
    seed: int | None = None


class NewUserBody(BaseModel):
    username: str
    password: str
    email: str | None = None
    admin: bool = False


class PasswordBody(BaseModel):
    password: str


class AdminFlagBody(BaseModel):
    admin: bool


class AgentTokenBody(BaseModel):
    name: str


USERNAME_RE = r"^[a-z0-9][a-z0-9._-]{1,62}$"
MIN_PASSWORD = 6


def _idp(request: Request):
    idp = getattr(request.app.state, "idp", None)
    if idp is None:
        raise ApiError("bad_state", "user management is not configured (KA_IDP_ADMIN_CLIENT_SECRET)")
    return idp


def _check_password(pw: str) -> None:
    if len(pw) < MIN_PASSWORD:
        raise ApiError("invalid_request", f"the password needs at least {MIN_PASSWORD} characters")


class NewPasswordBody(BaseModel):
    new_password: str


class RoleBody(BaseModel):
    role: str
    on: bool = True


class DoneBody(BaseModel):
    done: bool = True


class CheckBody(BaseModel):
    wait: bool = False


class NextBody(BaseModel):
    scenario_id: str


def _reauth_left(request: Request) -> int:
    """Seconds left of the window after a fresh sign-in with the password (0: none)."""
    from .auth import REAUTH_SECONDS
    at = request.session.get("reauth_at") if "session" in request.scope else None
    return max(0, int(REAUTH_SECONDS - (time.time() - at))) if at else 0


def svc(request: Request) -> SessionService:
    return request.app.state.service


def router() -> APIRouter:
    r = APIRouter(prefix="/api")
    me = Depends(current_user)

    @r.get("/me")
    def get_me(request: Request, user: User = me):
        issuer = request.app.state.settings.oidc_issuer.rstrip("/")
        return {"id": user.id, "username": user.username, "email": user.email, "is_admin": user.is_admin,
                "roles": sorted(user_roles(user)),
                "created_at": iso(user.created_at), "last_seen_at": iso(user.last_seen_at), "cohort": user.cohort,
                "access_until": iso(user.access_until),
                "account_url": f"{issuer}/account" if issuer else None}      # the identity provider's own page: password, email

    @r.get("/me/password")
    def password_status(request: Request, user: User = me):
        """Can this user change the password here, and is the last password check recent enough?"""
        idp = getattr(request.app.state, "idp", None)
        fresh = _reauth_left(request)
        return {"available": idp is not None, "fresh_seconds": fresh, "needs_reauth": request.app.state.settings.auth_mode != "dev-header" and fresh <= 0}

    @r.post("/me/password")
    def change_password(request: Request, body: NewPasswordBody, user: User = me):
        idp = _idp(request)
        if request.app.state.settings.auth_mode != "dev-header" and _reauth_left(request) <= 0:
            raise ApiError("forbidden", "confirm your password first (sign in again), then set the new one")
        pw = body.new_password
        if len(pw) < 8 or pw.lower() == user.username.lower():
            raise ApiError("invalid_request", "the new password needs at least 8 characters and must differ from the user name")
        idp.reset_password(user.username, pw, temporary=False)
        if "session" in request.scope:
            request.session.pop("reauth_at", None)
        record(request.app.state.db, user.username, "user.password_change", user.username)
        return {"changed": True}

    @r.get("/config")
    def get_config(request: Request, user: User = me):
        c = request.app.state.settings
        return {"version": VERSION, "provider": request.app.state.provider.name,
                "quotas": {"active_sessions_per_user": c.sessions_per_user,
                           "practice_ttl_minutes": c.practice_ttl_minutes,
                           "playground_ttl_minutes": c.playground_ttl_minutes,
                           "max_extensions": c.max_extensions},
                "features": {**c.features, "user_admin": getattr(request.app.state, "idp", None) is not None,
                             "tutor": request.app.state.tutor.enabled,
                             # unset (default): on exactly when the offline docs mirror is installed; an explicit setting wins
                             "docs": c.docs_mirror_dir.is_dir() if c.features.get("docs") is None else bool(c.features["docs"])}}

    # -- catalogue -------------------------------------------------------------------------
    @r.get("/scenarios")
    def list_scenarios(request: Request, profile: str | None = None, domain: str | None = None,
                       difficulty: int | None = Query(None, ge=1, le=3), q: str | None = None,
                       user: User = me):
        st = prog.statuses(request.app.state.db, user.id)
        cat = request.app.state.catalog
        return [e.public() | {"status": st.get(e.id, "none")}
                for e in cat.search(profile, domain, difficulty, q, include_hidden=user.is_admin)]   # admins: Test as Admin

    @r.get("/scenarios/{sid}")
    def get_scenario(request: Request, sid: str, user: User = me):
        e = request.app.state.catalog.get(sid)
        if e is None or not (e.learner_visible or user.is_admin):
            raise ApiError("not_found", "no such scenario")
        st = prog.statuses(request.app.state.db, user.id)
        return e.public() | {"status": st.get(e.id, "none"), "hint_count": e.hint_count}

    # -- learning --------------------------------------------------------------------------
    def _lang(request: Request, lang: str | None) -> str | None:
        """`?lang=` wins, then the Accept-Language header; only languages with translated content matter."""
        if lang:
            return lang[:2].lower()
        return (request.headers.get("accept-language") or "").split(",")[0][:2].lower() or None

    def _completed(request: Request, user: User) -> set[str]:
        with request.app.state.db.session() as s:
            return set(s.scalars(select(LessonDone.lesson_id).where(LessonDone.user_id == user.id)))

    @r.get("/learning")
    def learning_overview(request: Request, lang: str | None = None, user: User = me):
        cat = request.app.state.catalog
        avail = {e.id for e in cat.entries.values() if e.available and (e.learner_visible or user.is_admin)}
        return request.app.state.learning.overview(prog.statuses(request.app.state.db, user.id), avail,
                                                   _completed(request, user), _lang(request, lang))

    @r.get("/learning/{lid}")
    def learning_lesson(request: Request, lid: str, lang: str | None = None, user: User = me):
        d = request.app.state.learning.detail(lid, request.app.state.catalog, prog.statuses(request.app.state.db, user.id),
                                              _completed(request, user), _lang(request, lang))
        if d is None:
            raise ApiError("not_found", "no such lesson")
        return d

    @r.put("/learning/{lid}/done")
    def learning_mark(request: Request, lid: str, body: DoneBody, user: User = me):
        if lid not in request.app.state.learning.lessons:
            raise ApiError("not_found", "no such lesson")
        with request.app.state.db.session() as s:
            row = s.get(LessonDone, (user.id, lid))
            if body.done and row is None:
                s.add(LessonDone(user_id=user.id, lesson_id=lid))
            elif not body.done and row is not None:
                s.delete(row)
            s.commit()
        return {"id": lid, "completed": body.done}

    # -- sessions --------------------------------------------------------------------------
    @r.post("/sessions", status_code=201)
    def create_session(request: Request, body: CreateBody, user: User = me):
        return svc(request).create(user, body.type, body.scenario_id, body.seed)

    @r.get("/sessions")
    def list_sessions(request: Request, user: User = me):
        return svc(request).list_for(user)

    @r.get("/sessions/{sid}")
    def get_session(request: Request, sid: str, user: User = me):
        return svc(request).view(user, sid)

    @r.post("/sessions/{sid}/check")
    def check(request: Request, sid: str, body: CheckBody | None = None, user: User = me):
        return svc(request).check(user, sid, bool(body and body.wait))

    @r.get("/sessions/{sid}/hints/{n}")
    def hint(request: Request, sid: str, n: int, user: User = me):
        return svc(request).hint(user, sid, n)

    @r.post("/sessions/{sid}/solution")
    def solution(request: Request, sid: str, user: User = me):
        return svc(request).solution(user, sid)

    @r.post("/sessions/{sid}/next")
    def next_task(request: Request, sid: str, body: NextBody, user: User = me):
        return svc(request).next(user, sid, body.scenario_id)

    @r.post("/sessions/{sid}/restart")
    def restart(request: Request, sid: str, user: User = me):
        return svc(request).next(user, sid, None)

    @r.post("/sessions/{sid}/extend")
    def extend(request: Request, sid: str, user: User = me):
        return svc(request).extend(user, sid)

    @r.delete("/sessions/{sid}", status_code=202)
    def delete_session(request: Request, sid: str, user: User = me):
        svc(request).delete(user, sid)
        return {"id": sid, "state": "ENDED"}

    @r.get("/sessions/{sid}/events")
    async def events(request: Request, sid: str, user: User = me):
        service = svc(request)
        service.get(user, sid)      # 404 for strangers, before streaming starts
        poll = request.app.state.settings.sse_poll_seconds

        def snapshot(last_id: int):
            with service.db.session() as s:
                rows = s.scalars(select(SessionEvent).where(SessionEvent.session_id == sid,
                                                            SessionEvent.id > last_id)
                                 .order_by(SessionEvent.id)).all()
                row = s.get(SessionRow, sid)
                logs = [(e.id, {"ts": iso(e.ts), "line": e.line}) for e in rows]
                return logs, service.to_json(row, user.username), row.rev, row.state

        async def stream():
            last_id, last_rev, idle = 0, -1, 0.0
            while True:
                logs, view, rev, state = await anyio.to_thread.run_sync(snapshot, last_id)
                for eid, payload in logs:
                    last_id = eid
                    yield f"event: log\ndata: {json.dumps(payload)}\n\n"
                if rev != last_rev:
                    last_rev = rev
                    yield f"event: state\ndata: {json.dumps(view)}\n\n"
                if state in ("DESTROYED", "INVALID"):
                    return
                idle += poll
                if idle >= 15:
                    idle = 0
                    yield ": keepalive\n\n"
                if await request.is_disconnected():
                    return
                await asyncio.sleep(poll)

        return StreamingResponse(stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @r.websocket("/sessions/{sid}/terminal")
    async def terminal(ws: WebSocket, sid: str, target: str = "base", tab: str = "1"):
        service: SessionService = ws.app.state.service
        try:
            user = current_user(ws)
            row = service.get(user, sid)
            if row.state not in OPEN:
                raise ApiError("bad_state", "session is not active")
            sb = service._sandbox(row)
            if target not in [t.name for t in sb.targets()]:
                raise ApiError("not_found", "no such target")
            argv = sb.terminal_argv(target)
        except ApiError as e:
            await ws.close(code=4401 if e.code == "unauthenticated" else 4404 if e.code == "not_found" else 4409)
            return
        await ws.accept()
        await serve_terminal(ws, argv)

    # -- progress --------------------------------------------------------------------------
    @r.get("/progress")
    def progress(request: Request, user: User = me):
        return prog.report(request.app.state.db, request.app.state.catalog, user.id)

    @r.delete("/progress")
    def reset_my_progress(request: Request, user: User = me):
        return prog.reset(request.app.state.db, user.id)

    # -- admin -----------------------------------------------------------------------------
    @r.get("/admin/sessions")
    def admin_sessions(request: Request, user: User = Depends(require_admin)):
        return svc(request).list_for(user, all_users=True)

    @r.delete("/admin/sessions/{sid}", status_code=202)
    def admin_delete(request: Request, sid: str, user: User = Depends(require_admin)):
        svc(request).delete(user, sid)
        record(request.app.state.db, user.username, "session.delete", sid)
        return {"id": sid, "state": "ENDED"}

    @r.get("/admin/users")
    def admin_users(request: Request, user: User = Depends(require_admin)):
        local = {u["username"]: u for u in svc(request).admin_users()}
        idp = getattr(request.app.state, "idp", None)
        if idp is None:
            return [u | {"in_idp": None, "enabled": True, "must_change_password": False} for u in local.values()]
        out = []
        for k in idp.list_users():
            p = local.pop(k["username"], {})
            created = iso(datetime.fromtimestamp(k["created_at_ms"] / 1000, timezone.utc).replace(tzinfo=None)) \
                if k.get("created_at_ms") else p.get("created_at")
            out.append({"username": k["username"], "email": k["email"] or p.get("email"), "created_at": created,
                        "last_seen_at": p.get("last_seen_at"), "active_session": p.get("active_session"),
                        "sessions_total": p.get("sessions_total", 0), "solved": p.get("solved", 0),
                        "is_admin": k["idp_admin"] or k["username"] in request.app.state.settings.admin_users,
                        "admin_by_config": k["username"] in request.app.state.settings.admin_users,
                        "enabled": k["enabled"], "must_change_password": k["must_change_password"], "in_idp": True,
                        "roles": (["instructor"] if k.get("instructor") else []) + (["admin"] if k["idp_admin"] else []),
                        "cohort": p.get("cohort", ""), "note": p.get("note", ""), "access_until": p.get("access_until"),
                        "blocked": p.get("blocked", False)})
        out += [u | {"in_idp": False, "enabled": False, "must_change_password": False} for u in local.values()]
        return sorted(out, key=lambda u: u["username"])

    @r.post("/admin/users", status_code=201)
    def admin_create_user(request: Request, body: NewUserBody, user: User = Depends(require_admin)):
        name = body.username.strip().lower()
        if not re.fullmatch(USERNAME_RE, name):
            raise ApiError("invalid_request", "username: 2 to 63 characters, lowercase letters, digits, '.', '_' or '-'")
        _check_password(body.password)
        _idp(request).create_user(name, (body.email or "").strip() or None, body.password, body.admin)
        record(request.app.state.db, user.username, "user.create", name, "admin" if body.admin else "")
        return {"username": name, "must_change_password": True}

    @r.delete("/admin/users/{username}", status_code=200)
    def admin_delete_user(request: Request, username: str, user: User = Depends(require_admin)):
        if username == user.username:
            raise ApiError("invalid_request", "you cannot delete your own account")
        idp = getattr(request.app.state, "idp", None)
        if idp is not None:
            try:
                idp.delete_user(username)
            except ApiError as e:
                if e.code != "not_found":
                    raise
        removed = svc(request).forget_user(username)
        record(request.app.state.db, user.username, "user.delete", username)
        return {"username": username, "removed_from_platform": removed}

    @r.post("/admin/users/{username}/password")
    def admin_reset_password(request: Request, username: str, body: PasswordBody, user: User = Depends(require_admin)):
        _check_password(body.password)
        _idp(request).reset_password(username, body.password)
        record(request.app.state.db, user.username, "user.reset_password", username)
        return {"username": username, "must_change_password": True}

    @r.post("/admin/users/{username}/admin")
    def admin_set_admin(request: Request, username: str, body: AdminFlagBody, user: User = Depends(require_admin)):
        if username == user.username and not body.admin:
            raise ApiError("invalid_request", "you cannot remove your own admin role")
        _idp(request).set_admin(username, body.admin)
        record(request.app.state.db, user.username, "user.admin" if body.admin else "user.unadmin", username)
        return {"username": username, "admin": body.admin, "note": "takes effect at the user's next login"}

    @r.post("/admin/users/{username}/role")
    def admin_set_role(request: Request, username: str, body: RoleBody, user: User = Depends(require_admin)):
        """Give or take an assignable role (instructor). The identity provider holds the mapping; the platform row follows at once."""
        if body.role not in ASSIGNABLE:
            raise ApiError("invalid_request", f"role must be one of {', '.join(ASSIGNABLE)}")
        _idp(request).set_role(username, request.app.state.settings.oidc_instructor_role, body.on)
        with request.app.state.db.session() as s:
            u = s.scalar(select(User).where(User.username == username))
            if u is not None:
                have = {r for r in (u.roles or "").split(",") if r}
                (have.add if body.on else have.discard)(body.role)
                u.roles = ",".join(sorted(have))
                s.commit()
        record(request.app.state.db, user.username, "user.role_add" if body.on else "user.role_remove", username, body.role)
        return {"username": username, "role": body.role, "on": body.on, "note": "takes effect at the user's next login"}

    @r.post("/admin/users/{username}/reset-progress")
    def admin_reset_progress(request: Request, username: str, user: User = Depends(require_admin)):
        db = request.app.state.db
        with db.session() as s:
            u = s.scalar(select(User).where(User.username == username))
            uid = u.id if u else None
        record(db, user.username, "user.reset_progress", username)
        if uid is None:
            return {"progress_rows": 0, "checks": 0}
        return prog.reset(db, uid)

    @r.get("/admin/agents")
    def admin_agents(request: Request, user: User = Depends(require_admin)):
        return agent_mod.list_tokens(request.app.state.db)

    @r.post("/admin/agents", status_code=201)
    def admin_create_agent(request: Request, body: AgentTokenBody, user: User = Depends(require_admin)):
        """The token is returned once; only its hash is stored."""
        row, token = agent_mod.create_token(request.app.state.db, body.name)
        return {"name": row.name, "token": token, "note": "store it now: it cannot be shown again"}

    @r.delete("/admin/agents/{name}")
    def admin_revoke_agent(request: Request, name: str, user: User = Depends(require_admin)):
        if not agent_mod.revoke_token(request.app.state.db, name):
            raise ApiError("not_found", "no active token with that name")
        return {"name": name, "revoked": True}

    @r.get("/admin/capacity")
    def admin_capacity(request: Request, user: User = Depends(require_admin)):
        return svc(request).admin_capacity()

    return r


def health_router() -> APIRouter:
    r = APIRouter()

    @r.get("/healthz")
    def healthz():
        return {"status": "ok"}

    @r.get("/readyz")
    def readyz(request: Request):
        try:
            with request.app.state.db.session() as s:
                s.execute(text("SELECT 1"))
            request.app.state.provider.capacity()
        except Exception as e:
            return JSONResponse({"status": "unavailable", "detail": type(e).__name__}, status_code=503)
        return {"status": "ok"}

    return r
