"""Operator actions on sessions for the Admin Console: inspect, terminate, force reset, retry provisioning, clean up orphans.

Each action checks that the session is in a state that allows it and answers 409 (`bad_state`) otherwise, so a double click
or a stale table can never do harm. The callers (admin_console.py) write the audit entry.
"""
from __future__ import annotations

import json
import time
from datetime import timedelta

from sqlalchemy import func, select, update

from .db import SessionEvent, SessionRow, User, iso, utcnow
from .errors import ApiError
from .service import BUILDING, EXAM_UNIT, OPEN, TERMINAL, WARM, SessionService

RESETTABLE = OPEN | {"RESETTING", "SETUP", "CONFIRMING"}      # a sandbox exists and can be rebuilt
RETRYABLE = {"INVALID"}


def _row(svc: SessionService, sid: str) -> SessionRow:
    with svc.db.session() as s:
        row = s.get(SessionRow, sid)
    if row is None:
        raise ApiError("not_found", "no such session")
    return row


def provisioning_seconds(row: SessionRow) -> int | None:
    """created_at -> first ACTIVE (`ready_at`); None while the session never became active."""
    return int((row.ready_at - row.created_at).total_seconds()) if row.ready_at else None


def list_sessions(svc: SessionService, state: str | None = None) -> list[dict]:
    now = utcnow()
    with svc.db.session() as s:
        q = select(SessionRow, User.username).outerjoin(User, User.id == SessionRow.user_id)
        if state:
            q = q.where(SessionRow.state == state)
        rows = s.execute(q).all()
    rows.sort(key=lambda r: (r[0].state in TERMINAL, -r[0].created_at.timestamp()))
    out = []
    for r, owner in rows[:500]:
        entry = svc.catalog.get(r.scenario_id) if r.scenario_id else None
        sb = svc._sandboxes.get(r.id)
        out.append({"id": r.id, "owner": owner or "(deleted user)", "type": r.type, "state": r.state, "message": r.message,
                    "scenario_id": r.scenario_id, "task": entry.title if entry else None,
                    "sandbox_id": r.sandbox_id, "vms": len(sb.targets()) if sb and r.state not in TERMINAL else None,
                    "workers": r.workers, "created_at": iso(r.created_at), "expires_at": iso(r.expires_at),
                    "age_seconds": int(((r.ended_at or now) - r.created_at).total_seconds()),
                    "provisioning_seconds": provisioning_seconds(r), "attempt": r.attempt,
                    "actions": {"terminate": r.state not in TERMINAL, "force_reset": can_force_reset(r),
                                "retry": can_retry(r)}})
    return out


def can_force_reset(row: SessionRow) -> bool:
    return row.type == "practice" and bool(row.scenario_id) and row.state in RESETTABLE


def can_retry(row: SessionRow) -> bool:
    return row.state in RETRYABLE and row.type in ("practice", "playground")


def inspect(svc: SessionService, sid: str, tail: int = 100) -> dict:
    row = _row(svc, sid)
    with svc.db.session() as s:
        owner = s.get(User, row.user_id)
        events = s.scalars(select(SessionEvent).where(SessionEvent.session_id == sid)
                           .order_by(SessionEvent.id.desc()).limit(tail)).all()
    sb = svc._sandboxes.get(sid)
    try:
        targets = [{"name": t.name, "role": t.role} for t in sb.targets()] if sb and row.state not in TERMINAL else []
    except Exception:
        targets = []
    return {"id": row.id, "owner": owner.username if owner else "(deleted user)", "type": row.type, "state": row.state,
            "message": row.message, "scenario_id": row.scenario_id, "seed": row.seed, "sandbox_id": row.sandbox_id,
            "workers": row.workers, "reset_mode": row.reset_mode, "attempt": row.attempt, "extensions": row.extensions,
            "created_at": iso(row.created_at), "expires_at": iso(row.expires_at), "ended_at": iso(row.ended_at),
            "ready_at": iso(row.ready_at), "provisioning_seconds": provisioning_seconds(row),
            "targets": targets, "log": [{"ts": iso(e.ts), "line": e.line} for e in reversed(events)],
            "actions": {"terminate": row.state not in TERMINAL, "force_reset": can_force_reset(row), "retry": can_retry(row)}}


def terminate(svc: SessionService, sid: str) -> dict:
    row = _row(svc, sid)
    if row.state in TERMINAL:
        raise ApiError("bad_state", f"the session is already {row.state}")
    svc.end(sid)
    return {"id": sid, "state": "ENDED"}


def force_reset(svc: SessionService, sid: str) -> dict:
    """Rebuild the cluster of a practice session from scratch (the API reset is skipped on purpose: this is the
    way out of a session whose cluster is broken or whose reset is stuck), keeping the task and the seed."""
    row = _row(svc, sid)
    if not can_force_reset(row):
        raise ApiError("bad_state", f"cannot reset a {row.type} session that is {row.state}")
    entry = svc.catalog.get(row.scenario_id or "")
    if entry is None:
        raise ApiError("bad_state", "the task of this session is no longer in the catalogue")
    with svc.db.session() as s:      # compare-and-set: nobody else (a CHECK, the owner's own reset) may be mid-flight
        res = s.execute(update(SessionRow).where(SessionRow.id == sid, SessionRow.state.in_(RESETTABLE))
                        .values(state="RESETTING", message="reset by an administrator", rev=SessionRow.rev + 1))
        s.commit()
    if res.rowcount != 1:
        raise ApiError("bad_state", f"cannot reset while the session is {svc.state_of(sid)}")
    svc.log(sid, "forced reset by an administrator: the cluster will be recreated")
    try:
        svc._sandbox(row)          # re-attach after a platform restart
    except ApiError:
        pass                       # the reset flow then fails the session cleanly if the sandbox is really gone
    svc._finish_attempt(sid)
    svc._pool.submit(svc._reset_flow, sid, entry, None, row.seed)    # old_mode None: recreate, no API reset
    return {"id": sid, "state": "RESETTING"}


def retry_provisioning(svc: SessionService, sid: str) -> dict:
    """Give a failed (INVALID) session another go: the same row goes back to REQUESTED and is provisioned again.
    Refused when the owner has another live session or there is no room (409 / 503), so a retry never steals capacity."""
    row = _row(svc, sid)
    if not can_retry(row):
        raise ApiError("bad_state", f"only a failed session can be retried, this one is {row.state} ({row.type})")
    with svc._lock:
        with svc.db.session() as s:
            other = s.scalar(select(func.count()).select_from(SessionRow).where(
                SessionRow.user_id == row.user_id, SessionRow.state.not_in(TERMINAL))) or 0
        if other >= svc.cfg.sessions_per_user:
            raise ApiError("quota_exceeded", "the owner already has an active session")
        _, maxs, active = svc._capacity()
        if active >= maxs and not svc._evict_warm():
            raise ApiError("capacity_exceeded", "no capacity right now, try again later")
        ttl = svc.cfg.practice_ttl_minutes if row.type == "practice" else svc.cfg.playground_ttl_minutes
        with svc.db.session() as s:
            res = s.execute(update(SessionRow).where(SessionRow.id == sid, SessionRow.state == "INVALID").values(
                state="REQUESTED", message=None, sandbox_id=None, ready_at=None, attempt=0, attempt_mark=None,
                pristine_json=None, last_check_json=None, expires_at=utcnow() + timedelta(minutes=ttl),
                rev=SessionRow.rev + 1))
            s.commit()
        if res.rowcount != 1:
            raise ApiError("bad_state", "the session changed meanwhile")
    with svc.db.session() as s:
        owner = s.get(User, row.user_id)
    svc.log(sid, "provisioning retried by an administrator")
    svc._pool.submit(svc._provision_flow, sid, owner.username if owner else "unknown")
    return {"id": sid, "state": "REQUESTED"}


def orphans(svc: SessionService) -> list[dict]:
    """Sandboxes on the provider that no live session owns (the sweeper's rule, without touching the warm pool)."""
    try:
        refs = svc.provider.list_owned()
    except Exception as e:
        raise ApiError("provider_error", f"cannot list sandboxes: {type(e).__name__}")
    now = time.time()
    out = []
    for ref in refs:
        if ref.session_id.startswith((WARM, BUILDING)):
            continue
        with svc.db.session() as s:
            row = s.get(SessionRow, ref.session_id)
        if row is None or row.state in TERMINAL or row.sandbox_id not in (None, ref.sandbox_id):
            out.append({"sandbox_id": ref.sandbox_id, "session_id": ref.session_id, "owner": ref.owner,
                        "age_seconds": int(now - ref.created_at) if ref.created_at else None,
                        "session_state": row.state if row else None})
    return out


def orphans_safe(svc: SessionService) -> list[dict]:
    """`orphans`, or an empty list when the provider cannot be asked (the table still has to render)."""
    try:
        return orphans(svc)
    except ApiError:
        return []


def cleanup_orphans(svc: SessionService) -> dict:
    found = orphans(svc)
    for o in found:
        svc._pool.submit(svc._destroy_box, o["sandbox_id"])
        if o["session_state"] == "ENDED":
            svc.transition(o["session_id"], "DESTROYED")
    return {"removed": [o["sandbox_id"] for o in found], "count": len(found)}
