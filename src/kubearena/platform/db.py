"""Database models (SQLAlchemy 2). SQLite by default; nothing here is SQLite specific."""
from __future__ import annotations

import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

from sqlalchemy import (Boolean, DateTime, Float, ForeignKey, Integer, String, Text, create_engine)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker
from sqlalchemy.pool import StaticPool


def utcnow() -> datetime:
    """Naive UTC: every timestamp in the database is UTC without tzinfo."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso(dt: datetime | None) -> str | None:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def new_id() -> str:
    return str(uuid.uuid4())


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    username: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    subject: Mapped[str | None] = mapped_column(String(200), nullable=True)
    email: Mapped[str] = mapped_column(String(320), default="")
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    # administration (set by an admin; the identity provider keeps the credentials, the platform keeps these)
    roles: Mapped[str] = mapped_column(String(200), default="")                  # extra roles, comma separated (instructor, editor); admin is is_admin
    cohort: Mapped[str] = mapped_column(String(64), default="", index=True)       # class or group label
    note: Mapped[str] = mapped_column(String(500), default="")
    access_until: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)  # account stops working after this
    blocked: Mapped[bool] = mapped_column(Boolean, default=False)


class AdminAudit(Base):
    """Who did what in the admin area (accounts, sessions, exams)."""
    __tablename__ = "admin_audit"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    actor: Mapped[str] = mapped_column(String(200))
    action: Mapped[str] = mapped_column(String(64))
    target: Mapped[str] = mapped_column(String(200), default="")
    detail: Mapped[str] = mapped_column(Text, default="")


class SessionRow(Base):
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    type: Mapped[str] = mapped_column(String(16))
    state: Mapped[str] = mapped_column(String(16), index=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    rev: Mapped[int] = mapped_column(Integer, default=0)           # bumped on every change (SSE)
    scenario_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    params_json: Mapped[str] = mapped_column(Text, default="{}")
    reset_mode: Mapped[str | None] = mapped_column(String(8), nullable=True)
    workers: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    extensions: Mapped[int] = mapped_column(Integer, default=0)
    attempt: Mapped[int] = mapped_column(Integer, default=0)
    attempt_mark: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    hints_read_json: Mapped[str] = mapped_column(Text, default="[]")
    solution_viewed: Mapped[bool] = mapped_column(Boolean, default=False)
    last_check_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    sandbox_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    ready_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)     # first time the session was ACTIVE (provisioning latency)
    baselines_json: Mapped[str] = mapped_column(Text, default="{}")    # verifier guard digests
    pristine_json: Mapped[str | None] = mapped_column(Text, nullable=True)   # api-reset baseline


class SessionEvent(Base):
    __tablename__ = "session_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    line: Mapped[str] = mapped_column(Text)


class CheckRow(Base):
    __tablename__ = "checks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.id"), index=True)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    scenario_id: Mapped[str] = mapped_column(String(200))
    attempt: Mapped[int] = mapped_column(Integer)
    outcome: Mapped[str] = mapped_column(String(8))
    criteria_json: Mapped[str] = mapped_column(Text)
    required_passed: Mapped[int] = mapped_column(Integer)
    required_total: Mapped[int] = mapped_column(Integer)
    seconds: Mapped[float] = mapped_column(Float)
    solution_viewed: Mapped[bool] = mapped_column(Boolean, default=False)
    hints_used: Mapped[int] = mapped_column(Integer, default=0)
    checked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ProgressRow(Base):
    __tablename__ = "progress"
    user_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    scenario_id: Mapped[str] = mapped_column(String(200), primary_key=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    checks: Mapped[int] = mapped_column(Integer, default=0)
    solved_clean: Mapped[bool] = mapped_column(Boolean, default=False)
    solved_assisted: Mapped[bool] = mapped_column(Boolean, default=False)
    best_outcome: Mapped[str | None] = mapped_column(String(8), nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    seconds_spent: Mapped[int] = mapped_column(Integer, default=0)


class TutorUsage(Base):
    """One tutor message per row: the hourly rate limit and the usage numbers."""
    __tablename__ = "tutor_usage"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    prompt_chars: Mapped[int] = mapped_column(Integer, default=0)
    completion_chars: Mapped[int] = mapped_column(Integer, default=0)


class PasswordRequest(Base):
    """A forgotten-password request from the public page. An administrator handles it: there is no e-mail server."""
    __tablename__ = "password_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(200), index=True)      # what the person typed: user name or e-mail
    note: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)
    handled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    handled_by: Mapped[str | None] = mapped_column(String(200), nullable=True)


class Class(Base):
    """A class (cohort) with an owner: the group an instructor teaches. Admins see all classes."""
    __tablename__ = "classes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    owner_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)   # null: owned by the administrators
    code: Mapped[str] = mapped_column(String(16), unique=True)                             # students join with it
    join_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)


class ClassMember(Base):
    __tablename__ = "class_members"
    class_id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), primary_key=True, index=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ClassExam(Base):
    """A mock-exam template assigned to a class for a time window."""
    __tablename__ = "class_exams"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    class_id: Mapped[int] = mapped_column(Integer, index=True)
    template: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(200), default="")
    opens_at: Mapped[datetime] = mapped_column(DateTime)
    closes_at: Mapped[datetime] = mapped_column(DateTime)
    created_by: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ContentState(Base):
    """Admin switches on a scenario of the catalogue (the scenario itself stays code in git)."""
    __tablename__ = "content_state"
    scenario_id: Mapped[str] = mapped_column(String(200), primary_key=True)
    hidden: Mapped[bool] = mapped_column(Boolean, default=False)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    exam_excluded: Mapped[bool] = mapped_column(Boolean, default=False)
    changed_by: Mapped[str] = mapped_column(String(200), default="")
    changed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class LessonDone(Base):
    """A lesson the user marked as finished (lessons with graded practice also finish by solving the practice)."""
    __tablename__ = "lesson_done"
    user_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    lesson_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    completed_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AgentToken(Base):
    """Bearer credential of a benchmark agent. Only the SHA-256 of the token is stored; the token itself is shown once."""
    __tablename__ = "agent_tokens"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(63), unique=True, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)   # the service user the agent acts as
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


class AgentRun(Base):
    """One benchmark run: an ordered list of (scenario, seed, trial) items worked one after another by one agent."""
    __tablename__ = "agent_runs"
    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    token_id: Mapped[str] = mapped_column(String(36), index=True)
    user_id: Mapped[str] = mapped_column(String(36), index=True)
    name: Mapped[str] = mapped_column(String(200))
    label_json: Mapped[str] = mapped_column(Text, default="{}")      # agent / model / harness / prompt version, free-form
    config_json: Mapped[str] = mapped_column(Text, default="{}")     # effective budgets and policy
    status: Mapped[str] = mapped_column(String(12), default="open", index=True)   # open | done | aborted
    session_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class AgentRunItem(Base):
    __tablename__ = "agent_run_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("agent_runs.id"), index=True)
    idx: Mapped[int] = mapped_column(Integer)
    scenario_id: Mapped[str] = mapped_column(String(200))
    seed: Mapped[int] = mapped_column(Integer)
    trial: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(12), default="queued")   # queued | starting | active | done
    session_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)   # when the task became ACTIVE
    deadline: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    steps: Mapped[int] = mapped_column(Integer, default=0)
    checks: Mapped[int] = mapped_column(Integer, default=0)
    outcome: Mapped[str | None] = mapped_column(String(8), nullable=True)       # PASS | FAIL | INVALID
    termination: Mapped[str | None] = mapped_column(String(20), nullable=True)  # submitted | budget_steps | ...
    claim: Mapped[str | None] = mapped_column(Text, nullable=True)              # the agent's own summary
    result_json: Mapped[str | None] = mapped_column(Text, nullable=True)        # final verifier result


class AgentStep(Base):
    """The trace: every command, check and submit of an item, including rejected ones."""
    __tablename__ = "agent_steps"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("agent_run_items.id"), index=True)
    n: Mapped[int] = mapped_column(Integer)
    ts: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    kind: Mapped[str] = mapped_column(String(8))                    # exec | check | submit
    target: Mapped[str | None] = mapped_column(String(16), nullable=True)
    command: Mapped[str | None] = mapped_column(Text, nullable=True)
    exit_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    stdout: Mapped[str] = mapped_column(Text, default="")
    stderr: Mapped[str] = mapped_column(Text, default="")
    truncated: Mapped[bool] = mapped_column(Boolean, default=False)
    timed_out: Mapped[bool] = mapped_column(Boolean, default=False)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    detail_json: Mapped[str | None] = mapped_column(Text, nullable=True)   # check / submit result


class ExamRow(Base):
    """A Mock Exam: a timed set of tasks worked on one or more sandboxes (the `exam_unit` sessions)."""
    __tablename__ = "exams"
    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    template: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(String(200))
    profile: Mapped[str] = mapped_column(String(8))
    # PROVISIONING -> PREPARING -> READY -> RUNNING <-> INFRA_BLOCKED -> GRADING -> FINISHED | ABORTED | INVALID
    state: Mapped[str] = mapped_column(String(16), index=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    rev: Mapped[int] = mapped_column(Integer, default=0)
    seed: Mapped[int] = mapped_column(Integer)
    minutes: Mapped[int] = mapped_column(Integer)
    pass_pct: Mapped[int] = mapped_column(Integer, default=66)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    started_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    deadline: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)    # moves later by every pause
    paused_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    paused_seconds: Mapped[int] = mapped_column(Integer, default=0)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    submit_reason: Mapped[str | None] = mapped_column(String(16), nullable=True)  # candidate | time | admin
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    result_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    integrity_json: Mapped[str] = mapped_column(Text, default="{}")                 # focus / paste events, informational
    class_exam_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)   # set when the exam was assigned to a class


class ExamQuestion(Base):
    __tablename__ = "exam_questions"
    exam_id: Mapped[str] = mapped_column(ForeignKey("exams.id"), primary_key=True)
    idx: Mapped[int] = mapped_column(Integer, primary_key=True)                      # 1-based position in the exam
    scenario_id: Mapped[str] = mapped_column(String(200))
    seed: Mapped[int] = mapped_column(Integer)
    params_json: Mapped[str] = mapped_column(Text, default="{}")
    unit_id: Mapped[str | None] = mapped_column(ForeignKey("sessions.id"), nullable=True)
    weight: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(10), default="pending")               # pending | ready | dropped
    drop_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    baselines_json: Mapped[str] = mapped_column(Text, default="{}")
    result_json: Mapped[str | None] = mapped_column(Text, nullable=True)


class Database:
    def __init__(self, url: str):
        kw: dict = {"future": True, "pool_pre_ping": True}
        if url.startswith("sqlite"):
            kw["connect_args"] = {"check_same_thread": False, "timeout": 30}
            if ":memory:" in url or url in ("sqlite://", "sqlite:///"):
                kw["poolclass"] = StaticPool
        self.engine = create_engine(url, **kw)
        self._factory = sessionmaker(self.engine, expire_on_commit=False)
        Base.metadata.create_all(self.engine)
        self._add_missing_columns()

    def _add_missing_columns(self) -> None:
        """create_all never alters an existing table: add the columns a newer release introduced (nullable or with a
        default, so existing rows stay valid)."""
        from sqlalchemy import inspect, text
        insp = inspect(self.engine)
        with self.engine.begin() as conn:
            for table in Base.metadata.sorted_tables:
                if not insp.has_table(table.name):
                    continue
                have = {c["name"] for c in insp.get_columns(table.name)}
                for col in table.columns:
                    if col.name in have:
                        continue
                    ddl = col.type.compile(self.engine.dialect)
                    default = ""
                    if not col.nullable or col.default is not None:
                        v = col.default.arg if col.default is not None and not callable(col.default.arg) else None
                        default = " DEFAULT " + ("''" if isinstance(v, str) else "0" if v in (None, False, 0) else str(int(bool(v))))
                    conn.execute(text(f'ALTER TABLE {table.name} ADD COLUMN {col.name} {ddl}{default}'))

    @contextmanager
    def session(self):
        s = self._factory()
        try:
            yield s
        finally:
            s.close()
