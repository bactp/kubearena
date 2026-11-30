"""Routes of the Admin Console (`/api/admin/console/...`). Every route uses `require("<permission>")` from permissions.py;
the older `/api/admin/...` routes stay as they are. Behaviour lives in health.py and admin_ops.py, this file is the thin HTTP layer."""
from __future__ import annotations

import json
import re
from datetime import timedelta

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel
from sqlalchemy import func, or_, select

from . import admin_ops, health
from .db import (AdminAudit, CheckRow, ContentState, ExamQuestion, ExamRow, PasswordRequest, ProgressRow, SessionRow, User, iso,
                 utcnow)
from .errors import ApiError
from .exam import domain_weights, largest_remainder
from .permissions import require, user_roles


class ContentPatch(BaseModel):
    hidden: bool | None = None
    archived: bool | None = None
    exam_excluded: bool | None = None


def slot_estimate(provider, nodes: list[dict], sl: dict, cfg) -> dict | None:
    """How many more sessions the workers can hold, from free memory (the binding resource of the KubeVirt provider).

    One session is a single-node practice cluster: a base VM and a control-plane VM, each with the VM overhead. Free memory of a
    node is 95 % of what it can allocate minus what its pods already request (the same rule as the provider). Sessions are
    packed per node, so the sum of whole sessions per node is the honest number, not total free memory divided by one session."""
    vcfg = getattr(provider, "cfg", None)
    if not nodes or vcfg is None or not hasattr(vcfg, "base"):
        return None
    mem = lambda q: int(re.sub(r"\D", "", q)) * (1024 if q.endswith("Gi") else 1)
    per = sum(mem(m) + vcfg.vm_overhead_mib for _, m in (vcfg.base, vcfg.cp))
    rows, more = [], 0
    for n in nodes:
        free = max(0, int(n["memory_allocatable_mib"] * 0.95) - n["memory_requested_mib"])
        fits = free // per
        more += fits
        cpu_pct = round(100 * n["cpu_requested_m"] / n["cpu_allocatable_m"]) if n.get("cpu_allocatable_m") else None
        rows.append({"name": n["name"], "free_mib": free, "fits": fits, "cpu_pct": cpu_pct})
    used = sl.get("provider_active") or 0
    total = used + more
    return {"per_session_mib": per, "nodes": rows, "more": more, "total": total,
            "recommended": max(1, total - 1) if total else 0,      # keep one session of headroom for the platform's own pods and bursts
            "exam_units": cfg.exam_max_units, "limit": cfg.max_sessions or None,
            "cpu_hot": any((r["cpu_pct"] or 0) >= 85 for r in rows)}


def _record(request: Request, actor: User, action: str, target: str = "", detail: str = "") -> None:
    from .admin_routes import record
    record(request.app.state.db, actor.username, action, target, detail)


def router() -> APIRouter:
    r = APIRouter(prefix="/console")

    # -- status: the badge (admins: everything; instructors: only state and free slots) ----------------
    @r.get("/status")
    def status(request: Request, user: User = Depends(require("infra.status"))):
        st = health.platform_status(request.app)
        if "admin" in user_roles(user):
            return st
        return {"state": st["state"], "slots": {"free": st["slots"]["free"]}}

    # -- overview -------------------------------------------------------------------------------------
    @r.get("/overview")
    def overview(request: Request, user: User = Depends(require("admin.console"))):
        app, db = request.app, request.app.state.db
        now = utcnow()
        svc = app.state.service
        with db.session() as s:
            users = s.scalars(select(User)).all()
            pending_pw = s.scalar(select(func.count()).select_from(PasswordRequest).where(PasswordRequest.handled_at.is_(None))) or 0
        counts = health.session_counts(db)
        status = health.platform_status(app)
        try:
            orphans = len(admin_ops.orphans(svc))
        except ApiError:
            orphans = 0
        try:
            cap = svc.provider.capacity()
            nodes = cap.nodes
        except Exception:
            nodes = []
        pool = svc.pool_status()
        week = now - timedelta(days=7)
        expired = sum(1 for u in users if u.access_until and u.access_until < now)
        expiring = sum(1 for u in users if u.access_until and now < u.access_until < now + timedelta(days=14))
        return {
            "status": status,
            "accounts": {"total": len(users), "active_7d": sum(1 for u in users if u.last_seen_at and u.last_seen_at > week),
                         "blocked": sum(1 for u in users if u.blocked), "admins": sum(1 for u in users if "admin" in user_roles(u)),
                         "instructors": sum(1 for u in users if "instructor" in user_roles(u))},
            "sessions": {k: counts[k] for k in ("running", "provisioning", "resetting", "failed", "failed_1h")},
            "warm_pool": {"ready": pool["ready"], "target": pool["target"], "filling": pool["filling"]},
            "slots": status["slots"],
            "capacity": {"provider": svc.provider.name, "nodes": nodes},
            "attention": {"password_requests": pending_pw, "expired": expired, "expiring_14d": expiring,
                          "failed_sessions": counts["failed_1h"], "orphans": orphans},
        }

    # -- users: detail of one account ------------------------------------------------------------------
    @r.get("/users/{username}")
    def user_detail(request: Request, username: str, admin: User = Depends(require("users.manage"))):
        db = request.app.state.db
        with db.session() as s:
            u = s.scalar(select(User).where(User.username == username))
            if u is None:
                raise ApiError("not_found", "this account has not used the platform yet")
            sessions = s.execute(select(SessionRow).where(SessionRow.user_id == u.id).order_by(SessionRow.created_at.desc()).limit(25)).scalars().all()
            exams = s.scalars(select(ExamRow).where(ExamRow.user_id == u.id).order_by(ExamRow.created_at.desc()).limit(25)).all()
            audit = s.scalars(select(AdminAudit).where(or_(AdminAudit.target == username, AdminAudit.actor == username))
                              .order_by(AdminAudit.id.desc()).limit(30)).all()
            solved = s.scalar(select(func.count()).select_from(ProgressRow).where(
                ProgressRow.user_id == u.id, ProgressRow.solved_clean | ProgressRow.solved_assisted)) or 0
            attempted = s.scalar(select(func.count()).select_from(ProgressRow).where(ProgressRow.user_id == u.id)) or 0
        cat = request.app.state.catalog
        out_exams = []
        for e in exams:
            res = json.loads(e.result_json) if e.result_json else None
            out_exams.append({"id": e.id, "template": e.template, "title": e.title, "state": e.state, "created_at": iso(e.created_at),
                              "score_pct": res.get("score_pct") if res else None, "passed": res.get("passed") if res else None})
        return {"username": u.username, "email": u.email, "roles": sorted(user_roles(u)), "cohort": u.cohort, "note": u.note,
                "created_at": iso(u.created_at), "last_seen_at": iso(u.last_seen_at), "access_until": iso(u.access_until),
                "blocked": u.blocked, "solved": solved, "attempted": attempted,
                "sessions": [{"id": x.id, "type": x.type, "state": x.state, "scenario_id": x.scenario_id,
                              "task": (cat.get(x.scenario_id).title if x.scenario_id and cat.get(x.scenario_id) else None),
                              "created_at": iso(x.created_at), "provisioning_seconds": admin_ops.provisioning_seconds(x)} for x in sessions],
                "exams": out_exams,
                "audit": [{"ts": iso(a.ts), "actor": a.actor, "action": a.action, "target": a.target, "detail": a.detail} for a in audit]}

    # -- sessions --------------------------------------------------------------------------------------
    @r.get("/sessions")
    def sessions(request: Request, state: str | None = None, user: User = Depends(require("sessions.inspect_any"))):
        return {"sessions": admin_ops.list_sessions(request.app.state.service, state or None),
                "orphans": admin_ops.orphans_safe(request.app.state.service)}

    @r.get("/sessions/{sid}")
    def session_inspect(request: Request, sid: str, user: User = Depends(require("sessions.inspect_any"))):
        return admin_ops.inspect(request.app.state.service, sid)

    @r.post("/sessions/{sid}/terminate", status_code=202)
    def session_terminate(request: Request, sid: str, user: User = Depends(require("sessions.inspect_any"))):
        out = admin_ops.terminate(request.app.state.service, sid)
        _record(request, user, "session.terminate", sid)
        return out

    @r.post("/sessions/{sid}/force-reset", status_code=202)
    def session_force_reset(request: Request, sid: str, user: User = Depends(require("sessions.inspect_any"))):
        out = admin_ops.force_reset(request.app.state.service, sid)
        _record(request, user, "session.force_reset", sid)
        return out

    @r.post("/sessions/{sid}/retry", status_code=202)
    def session_retry(request: Request, sid: str, user: User = Depends(require("sessions.inspect_any"))):
        out = admin_ops.retry_provisioning(request.app.state.service, sid)
        _record(request, user, "session.retry", sid)
        return out

    @r.post("/orphans/cleanup")
    def orphans_cleanup(request: Request, user: User = Depends(require("sessions.inspect_any"))):
        out = admin_ops.cleanup_orphans(request.app.state.service)
        _record(request, user, "orphans.cleanup", f"{out['count']} sandboxes", ", ".join(out["removed"])[:900])
        return out

    # -- exams -----------------------------------------------------------------------------------------
    @r.get("/exam-templates")
    def exam_templates(request: Request, user: User = Depends(require("admin.console"))):
        ex, cfg, cat = request.app.state.exams, request.app.state.settings, request.app.state.catalog
        out = []
        for t in ex.templates.values():
            eligible = [e for e in cat.entries.values() if e.available and e.exam and t.profile in e.profiles]
            by_dom: dict[str, int] = {}
            for e in eligible:
                d = e.profiles[t.profile].get("domain") or "unknown"
                by_dom[d] = by_dom.get(d, 0) + 1
            weights = {d: w or 1.0 for d, w in {d: domain_weights(cfg.competency_file, t.profile).get(d, 1.0) for d in by_dom}.items()}
            alloc = largest_remainder(weights, t.max_tasks) if weights else {}
            out.append(t.public() | {"eligible_tasks": len(eligible), "eligible_own_cluster": sum(1 for e in eligible if e.reset == "vm"),
                                     "domains": [{"domain": d, "eligible": by_dom[d], "draw": alloc.get(d, 0)} for d in sorted(by_dom)],
                                     "est_minutes": {str(k): v for k, v in ex.est.items()},
                                     "max_units": cfg.exam_max_units})
        return out

    @r.get("/exam-attempts")
    def exam_attempts(request: Request, user: User = Depends(require("admin.console"))):
        ex = request.app.state.exams
        with request.app.state.db.session() as s:
            rows = s.execute(select(ExamRow, User.username).outerjoin(User, User.id == ExamRow.user_id)
                             .order_by(ExamRow.created_at.desc()).limit(300)).all()
            dropped: dict[str, list] = {}
            for q in s.scalars(select(ExamQuestion).where(ExamQuestion.status == "dropped")):
                dropped.setdefault(q.exam_id, []).append({"idx": q.idx, "scenario_id": q.scenario_id, "reason": q.drop_reason})
        out = []
        for e, owner in rows:
            res = json.loads(e.result_json) if e.result_json else None
            out.append({"id": e.id, "owner": owner or "(deleted user)", "template": e.template, "title": e.title, "state": e.state,
                        "created_at": iso(e.created_at), "minutes": e.minutes, "remaining_seconds": ex.remaining(e),
                        "score_pct": res.get("score_pct") if res else None, "passed": res.get("passed") if res else None,
                        "dropped": dropped.get(e.id, []),
                        "error": e.message if e.state in ("INVALID", "GRADING", "INFRA_BLOCKED") or (e.message and e.state == "ABORTED" and e.message != "aborted") else None,
                        "abortable": e.state in ("PROVISIONING", "PREPARING", "READY", "RUNNING", "INFRA_BLOCKED"),
                        "class_exam_id": e.class_exam_id})
        return out

    # -- infrastructure --------------------------------------------------------------------------------
    @r.get("/infrastructure")
    def infrastructure(request: Request, user: User = Depends(require("infra.view"))):
        svc, cfg, db = request.app.state.service, request.app.state.settings, request.app.state.db
        try:
            cap = svc.provider.capacity()
            nodes, error = cap.nodes, None
        except Exception as e:
            nodes, error = [], f"{type(e).__name__}: {str(e)[:200]}"
        rows = admin_ops.list_sessions(svc)
        live = [x for x in rows if x["state"] not in ("ENDED", "DESTROYED", "INVALID")]
        failed = [x for x in rows if x["state"] == "INVALID"][:20]
        pool = svc.pool_status()
        return {"provider": svc.provider.name, "error": error, "nodes": nodes, "slots": health.slots(request.app),
                "estimate": slot_estimate(svc.provider, nodes, health.slots(request.app), cfg),
                "warm_pool": {"ready": pool["ready"], "target": pool["target"], "filling": pool["filling"]},
                "session_limit": cfg.max_sessions or None, "sessions_per_user": cfg.sessions_per_user,
                "vm_total": sum(x["vms"] or 0 for x in live),
                "sessions": [{k: x[k] for k in ("id", "owner", "type", "state", "sandbox_id", "vms", "workers", "age_seconds")} for x in live],
                "failed_provisioning": [{k: x[k] for k in ("id", "owner", "message", "created_at")} for x in failed]}

    # -- content ---------------------------------------------------------------------------------------
    @r.get("/content")
    def content(request: Request, user: User = Depends(require("content.manage"))):
        cat, db = request.app.state.catalog, request.app.state.db
        with db.session() as s:
            checks: dict[str, tuple[int, int]] = {}
            for sid, outcome, n in s.execute(select(CheckRow.scenario_id, CheckRow.outcome, func.count())
                                             .where(CheckRow.outcome != "INVALID").group_by(CheckRow.scenario_id, CheckRow.outcome)).all():
                tot, ok = checks.get(sid, (0, 0))
                checks[sid] = (tot + n, ok + (n if outcome == "PASS" else 0))
            prog: dict[str, tuple[int, int, int]] = {}
            for p in s.scalars(select(ProgressRow)):
                att, learners, solved = prog.get(p.scenario_id, (0, 0, 0))
                prog[p.scenario_id] = (att + (p.attempts or 0), learners + (1 if (p.attempts or p.checks) else 0),
                                       solved + (1 if (p.solved_clean or p.solved_assisted) else 0))
            states = {c.scenario_id: c for c in s.scalars(select(ContentState))}
        out = []
        for e in sorted(cat.entries.values(), key=lambda e: e.id):
            n, ok = checks.get(e.id, (0, 0))
            att, learners, solved = prog.get(e.id, (0, 0, 0))
            st = states.get(e.id)
            out.append({"id": e.id, "title": e.title, "tracks": sorted(e.profiles), "domains": sorted({v.get("domain") for v in e.profiles.values() if v.get("domain")}),
                        "difficulty": e.difficulty, "available": e.available, "availability_note": e.note, "reset": e.reset,
                        "validated": e.available, "flaky": e.flaky, "exam_listed": e.exam_listed,
                        "hidden": e.hidden, "archived": e.archived, "exam_excluded": e.exam_excluded, "exam": e.exam,
                        "changed_by": st.changed_by if st else None, "changed_at": iso(st.changed_at) if st else None,
                        "attempts": att, "learners": learners, "solved": solved, "checks": n,
                        "pass_rate": round(100 * ok / n) if n else None})
        return out

    @r.put("/content/{sid}")
    def content_set(request: Request, sid: str, body: ContentPatch, user: User = Depends(require("content.manage"))):
        cat, db = request.app.state.catalog, request.app.state.db
        e = cat.get(sid)
        if e is None:
            raise ApiError("not_found", "no such scenario")
        with db.session() as s:
            st = s.get(ContentState, sid)
            if st is None:
                st = ContentState(scenario_id=sid)
                s.add(st)
            changed = []
            for k in ("hidden", "archived", "exam_excluded"):
                v = getattr(body, k)
                if v is not None and bool(getattr(st, k)) != v:
                    setattr(st, k, v)
                    changed.append(f"{k}={v}")
            st.hidden, st.archived, st.exam_excluded = bool(st.hidden), bool(st.archived), bool(st.exam_excluded)
            st.changed_by, st.changed_at = user.username, utcnow()
            s.commit()
            hidden, archived, excl = st.hidden, st.archived, st.exam_excluded
        cat.set_state(sid, hidden, archived, excl)
        if changed:
            _record(request, user, "content.update", sid, ", ".join(changed))
        return {"id": sid, "hidden": hidden, "archived": archived, "exam_excluded": excl, "exam": cat.get(sid).exam}

    # -- settings and audit ----------------------------------------------------------------------------
    @r.get("/settings")
    def settings(request: Request, user: User = Depends(require("settings.view"))):
        c, app = request.app.state.settings, request.app
        docs = c.docs_mirror_dir.is_dir() if c.features.get("docs") is None else bool(c.features["docs"])
        return {"provider": app.state.provider.name, "auth_mode": c.auth_mode,
                "sessions": {"limit": c.max_sessions or None, "per_user": c.sessions_per_user, "practice_ttl_minutes": c.practice_ttl_minutes,
                             "playground_ttl_minutes": c.playground_ttl_minutes, "max_extensions": c.max_extensions,
                             "warm_pool_size": c.warm_pool_size, "sweep_interval_seconds": c.sweep_interval_seconds},
                "features": {**{k: v for k, v in c.features.items() if k != "docs"}, "docs": docs,
                             "user_admin": getattr(app.state, "idp", None) is not None},
                "exams": {"max_units": c.exam_max_units, "max_pause_seconds": c.exam_max_pause_seconds,
                          "provision_timeout_seconds": c.exam_provision_timeout_seconds, "grace_minutes": c.exam_grace_minutes,
                          "templates": len(app.state.exams.templates)},
                "tutor": {"enabled": bool(app.state.tutor.enabled), "model": c.tutor_model or None, "max_per_hour": c.tutor_max_per_hour,
                          "max_tokens": c.tutor_max_tokens},
                "agent_api": {"default_max_steps": c.agent_default_max_steps, "max_steps_cap": c.agent_max_steps_cap,
                              "default_task_seconds": c.agent_default_task_seconds, "task_seconds_cap": c.agent_task_seconds_cap},
                "catalog": {"scenarios": len(app.state.catalog.entries), "mode": "available.txt" if app.state.provider.name == "kubevirt" or c.catalog_file else "all"},
                "note": "read-only: these values come from the deployment environment (KA_*) and change with a deployment"}

    @r.get("/audit")
    def audit(request: Request, limit: int = 150, actor: str | None = None, action: str | None = None, q: str | None = None,
              user: User = Depends(require("audit.view"))):
        stmt = select(AdminAudit).order_by(AdminAudit.id.desc())
        if actor:
            stmt = stmt.where(AdminAudit.actor == actor)
        if action:
            stmt = stmt.where(AdminAudit.action.like(action.replace("%", "") + "%"))
        if q:
            like = f"%{q.replace('%', '')}%"
            stmt = stmt.where(or_(AdminAudit.target.like(like), AdminAudit.detail.like(like)))
        with request.app.state.db.session() as s:
            rows = s.scalars(stmt.limit(max(1, min(limit, 500)))).all()
        return [{"ts": iso(a.ts), "actor": a.actor, "action": a.action, "target": a.target, "detail": a.detail} for a in rows]

    return r
