"""Platform health and slot accounting, shared by the Admin Console (full detail) and the Instructor Studio (badge only).

The status rule (`platform_status`): the platform is **healthy** when all four hold, otherwise **degraded** with the
failing checks as `reasons` (stable codes the dashboard translates):

1. `provider`   the sandbox provider answers a capacity query,
2. `database`   the database answers a trivial query,
3. `failures`   fewer than FAILED_THRESHOLD sessions failed (state INVALID) in the last hour,
4. `slots`      at least one free slot (slots used < slot limit).

One definition of a slot: a slot is a sandbox that exists on the provider or a session row that is not final, whichever
count is higher (`SessionService._capacity`). It therefore **includes** the idle warm-pool sandboxes (they occupy real
memory) and the clusters of mock exams. The Admin Console shows Running, Provisioning, Resetting, Warm pool and
"Slots used / limit" as separate numbers so nothing is hidden inside another.
"""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select, text

from .db import SessionEvent, SessionRow, utcnow

FAILED_THRESHOLD = 3          # this many failed sessions within FAILED_WINDOW_MINUTES makes the platform degraded
FAILED_WINDOW_MINUTES = 60

RUNNING = ("ACTIVE", "CHECKING")
PROVISIONING = ("REQUESTED", "PROVISIONING", "SETUP", "CONFIRMING")
RESETTING = ("RESETTING",)
FAILED = ("INVALID",)


def failed_recent(db, minutes: int = FAILED_WINDOW_MINUTES) -> int:
    """Sessions that failed (INVALID) within the window, judged by their last log line (rows have no end time for failures)."""
    cutoff = utcnow() - timedelta(minutes=minutes)
    with db.session() as s:
        rows = s.execute(select(SessionRow.id, SessionRow.created_at, func.max(SessionEvent.ts))
                         .outerjoin(SessionEvent, SessionEvent.session_id == SessionRow.id)
                         .where(SessionRow.state.in_(FAILED)).group_by(SessionRow.id, SessionRow.created_at)).all()
    return sum(1 for _id, created, last in rows if (last or created) >= cutoff)


def session_counts(db) -> dict:
    """Sessions by group: running, provisioning, resetting, failed (INVALID, all time kept in the table)."""
    with db.session() as s:
        by_state = dict(s.execute(select(SessionRow.state, func.count()).group_by(SessionRow.state)).all())
    n = lambda names: sum(by_state.get(x, 0) for x in names)
    return {"running": n(RUNNING), "provisioning": n(PROVISIONING), "resetting": n(RESETTING), "failed": n(FAILED),
            "failed_1h": failed_recent(db), "by_state": by_state}


def slots(app) -> dict:
    """{used, limit, free, provider_active, provider_max, ok}: `ok` is False when the provider cannot be asked."""
    svc, cfg = app.state.service, app.state.settings
    try:
        cap, limit, used = svc._capacity()
    except Exception:
        return {"used": None, "limit": None, "free": None, "provider_active": None, "provider_max": None, "ok": False}
    limit = None if limit >= 10 ** 9 else limit
    return {"used": used, "limit": limit, "free": None if limit is None else max(0, limit - used),
            "provider_active": cap.active_sessions, "provider_max": cap.max_sessions, "ok": True}


def platform_status(app) -> dict:
    """{"state": "healthy"|"degraded", "reasons": [codes], "checks": {...}, "failed_1h", "slots": {...}} (see the module doc)."""
    reasons: list[str] = []
    db_ok = True
    try:
        with app.state.db.session() as s:
            s.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
        reasons.append("database")
    sl = slots(app)
    if not sl["ok"]:
        reasons.append("provider")
    elif sl["free"] is not None and sl["free"] < 1:
        reasons.append("slots")
    failed = failed_recent(app.state.db) if db_ok else 0
    if failed >= FAILED_THRESHOLD:
        reasons.append("failures")
    return {"state": "degraded" if reasons else "healthy", "reasons": reasons,
            "checks": {"provider": sl["ok"], "database": db_ok, "failures": failed < FAILED_THRESHOLD,
                       "slots": sl["ok"] and (sl["free"] is None or sl["free"] >= 1)},
            "failed_1h": failed, "failed_threshold": FAILED_THRESHOLD, "slots": sl}
