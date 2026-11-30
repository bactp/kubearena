"""Classes (cohorts with an owner): scope helpers for instructors and the migration of the old free-text cohort."""
from __future__ import annotations

import secrets

from sqlalchemy import select

from .db import Class, ClassMember, Database, User
from .permissions import user_roles

_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def new_code() -> str:
    return "".join(secrets.choice(_CODE_ALPHABET) for _ in range(8))


def owned_class_ids(db: Database, user: User, include_archived: bool = True) -> set[int]:
    """Classes the user manages: all of them for an admin, the owned ones for an instructor, none for others."""
    roles = user_roles(user)
    with db.session() as s:
        q = select(Class.id)
        if "admin" not in roles:
            if "instructor" not in roles:
                return set()
            q = q.where(Class.owner_id == user.id)
        if not include_archived:
            q = q.where(Class.archived.is_(False))
        return set(s.scalars(q))


def can_manage_class(db: Database, user: User, class_id: int) -> bool:
    return class_id in owned_class_ids(db, user)


def student_ids(db: Database, user: User) -> set[str]:
    """User ids of the students in the classes the user manages (the scope of 'scoped' permissions)."""
    ids = owned_class_ids(db, user)
    if not ids:
        return set()
    with db.session() as s:
        return set(s.scalars(select(ClassMember.user_id).where(ClassMember.class_id.in_(ids))))


def can_see_student(db: Database, user: User, student_id: str) -> bool:
    return student_id in student_ids(db, user)


def migrate_cohorts(db: Database) -> int:
    """One class per distinct non-empty `users.cohort` (owner empty: administrators), members added. Idempotent."""
    made = 0
    with db.session() as s:
        users = s.scalars(select(User).where(User.cohort != "")).all()
        by_name = {c.name: c for c in s.scalars(select(Class))}
        for u in users:
            c = by_name.get(u.cohort)
            if c is None:
                c = Class(name=u.cohort, owner_id=None, code=new_code())
                s.add(c)
                s.flush()
                by_name[u.cohort] = c
                made += 1
            if s.get(ClassMember, (c.id, u.id)) is None:
                s.add(ClassMember(class_id=c.id, user_id=u.id))
        s.commit()
    return made
