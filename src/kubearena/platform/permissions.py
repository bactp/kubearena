"""Roles and permissions: who may do what, defined in one place (docs: progress_tracking/platform-roles-and-admin-proposal.md).

Roles: `admin` (platform operator), `instructor` (runs classes and class exams), `editor` (reserved), `learner` (everyone).
An admin has every permission. A permission that is granted to `instructor` is *scoped*: the route must also check that the
student or class belongs to the instructor (see classes.py: owned_class_ids, student_ids, can_manage_class).
"""
from __future__ import annotations

from fastapi import Depends

from .auth import current_user
from .db import User
from .errors import ApiError

ROLES = ("admin", "instructor", "editor", "learner")
ASSIGNABLE = ("instructor",)            # roles an admin can give to an account (admin has its own switch; editor comes later)

# permission -> roles that have it besides admin
PERMISSIONS: dict[str, set[str]] = {
    "admin.console": set(),
    "users.manage": set(),
    "users.roles": set(),
    "users.reset_password.class": {"instructor"},      # scoped to the students of the instructor's classes
    "sessions.inspect_any": set(),
    "sessions.assist_class": {"instructor"},           # scoped
    "classes.manage": {"instructor"},                  # scoped: own classes
    "class_exams.assign": {"instructor"},              # scoped
    "results.view_class": {"instructor"},              # scoped
    "results.export": {"instructor"},                  # scoped
    "content.manage": set(),
    "content.view": {"instructor"},
    "infra.view": set(),
    "infra.status": {"instructor"},                    # limited: status badge and free slots
    "settings.view": set(),
    "audit.view": set(),
    "audit.view_own": {"instructor"},
    "exams.templates.view": {"instructor"},
}


def user_roles(user: User) -> set[str]:
    roles = {"learner"} | {r for r in (user.roles or "").split(",") if r}
    if user.is_admin:
        roles.add("admin")
    return roles & set(ROLES)


def has(user: User, permission: str) -> bool:
    roles = user_roles(user)
    return "admin" in roles or bool(roles & PERMISSIONS.get(permission, set()))


def require(permission: str):
    """FastAPI dependency: the authenticated user if they hold the permission, else 403 (and the denial is audited)."""
    if permission not in PERMISSIONS:
        raise KeyError(f"unknown permission {permission!r}")

    def dep(user: User = Depends(current_user)) -> User:
        if not has(user, permission):
            from .admin_routes import record      # lazy: admin_routes imports this module
            try:
                from .app_state import current_db
                db = current_db()
                if db is not None:
                    record(db, user.username, "permission.denied", permission)
            except Exception:
                pass
            raise ApiError("forbidden", f"your role does not allow this ({permission})")
        return user
    return dep
