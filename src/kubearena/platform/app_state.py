"""The running application's database, for code that has no Request at hand (the denial audit in permissions.py)."""
from __future__ import annotations

_db = None


def set_db(db) -> None:
    global _db
    _db = db


def current_db():
    return _db
