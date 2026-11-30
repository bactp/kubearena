"""Platform settings, read from the environment."""
from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

from .. import config

VERSION = "0.1.0"


def _csv(v: str | None) -> list[str]:
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def _flag(v: str | None) -> bool:
    return (v or "").strip().lower() in ("1", "true", "yes", "on")


@dataclass
class Settings:
    db_url: str = "sqlite:///./kubearena.db"
    provider: str = "kubevirt"
    session_secret: str = ""
    oidc_issuer: str = ""
    oidc_client_id: str = ""
    oidc_client_secret: str = ""            # empty: public client with PKCE
    oidc_redirect_uri: str = ""
    admin_users: list[str] = field(default_factory=list)
    oidc_admin_role: str = ""
    oidc_instructor_role: str = "kubearena-instructor"
    idp_admin_client_id: str = "kubearena-admin-api"
    idp_admin_client_secret: str = ""      # empty: user management in the dashboard is off
    max_sessions: int = 0                   # 0: whatever the provider reports
    sessions_per_user: int = 1
    warm_pool_size: int = 0                 # ready-made single-node clusters kept idle for practice sessions
    practice_ttl_minutes: int = 120
    playground_ttl_minutes: int = 120
    max_extensions: int = 2
    scenarios_dir: Path = config.SCENARIOS_DIR
    learning_file: Path = config.LEARNING_FILE
    catalog_file: str | None = None         # None: catalog/available.txt, enforced for real providers only
    web_dir: Path = config.ROOT / "web"
    docs_mirror_dir: Path = config.ROOT / "docs-mirror"   # offline Kubernetes docs (scripts/build_docs_mirror.py), served at /docs-mirror
    allow_dev_auth: bool = False
    auth_mode: str = "oidc"                 # oidc | dev-header
    sweep_interval_seconds: float = 30.0    # 0 disables the background sweeper
    sse_poll_seconds: float = 0.5
    reset_timeout_seconds: float = 120.0
    reset_poll_seconds: float = 2.0
    agent_default_max_steps: int = 40       # agent API: per-task budgets a run may lower or raise up to the caps
    agent_max_steps_cap: int = 200
    agent_default_task_seconds: int = 900
    agent_task_seconds_cap: int = 3600
    agent_max_checks_cap: int = 20
    tutor_url: str = ""                     # OpenAI-compatible base URL, for example http://localhost:11434/v1
    tutor_model: str = ""
    tutor_api_key: str = ""
    tutor_max_tokens: int = 700
    tutor_max_per_hour: int = 30
    tutor_timeout_seconds: float = 120.0
    exams_file: Path = config.ROOT / "catalog" / "exams.yaml"
    competency_file: Path = config.ROOT / "docs" / "2-benchmark" / "competency-model.yaml"
    exam_provision_timeout_seconds: float = 1500.0   # all clusters of an exam must be ready within this
    exam_poll_seconds: float = 2.0
    exam_max_pause_seconds: int = 600                # platform-fault pause allowance per exam
    exam_grace_minutes: int = 30                     # clusters outlive the deadline by this much (grading)
    exam_max_units: int = 4                          # clusters one exam may use
    class_self_join: bool = True                     # learners may join a class with its code (KA_CLASS_SELF_JOIN); off: instructors add members
    features: dict = field(default_factory=lambda: {"playground": True, "mock_exam": True,
                                                    "docs": None, "editor": False, "agent_api": True})

    def __post_init__(self):
        if not self.session_secret:   # sessions then do not survive a restart
            self.session_secret = secrets.token_urlsafe(32)
        self.features = {**self.features, "class_self_join": bool(self.class_self_join)}   # read-only in /api/config

    @classmethod
    def from_env(cls, env: dict | None = None) -> "Settings":
        e = os.environ if env is None else env
        s = cls(
            db_url=e.get("KA_DB_URL", "sqlite:///./kubearena.db"),
            provider=e.get("KA_PROVIDER", "kubevirt"),
            session_secret=e.get("KA_SESSION_SECRET", ""),
            oidc_issuer=e.get("KA_OIDC_ISSUER", ""),
            oidc_client_id=e.get("KA_OIDC_CLIENT_ID", ""),
            oidc_client_secret=e.get("KA_OIDC_CLIENT_SECRET", ""),
            oidc_redirect_uri=e.get("KA_OIDC_REDIRECT_URI", ""),
            admin_users=_csv(e.get("KA_ADMIN_USERS")),
            oidc_admin_role=e.get("KA_OIDC_ADMIN_ROLE", ""),
            oidc_instructor_role=e.get("KA_OIDC_INSTRUCTOR_ROLE", "kubearena-instructor"),
            idp_admin_client_id=e.get("KA_IDP_ADMIN_CLIENT_ID", "kubearena-admin-api"),
            idp_admin_client_secret=e.get("KA_IDP_ADMIN_CLIENT_SECRET", ""),
            max_sessions=int(e.get("KA_MAX_SESSIONS", "0") or 0),
            sessions_per_user=int(e.get("KA_SESSIONS_PER_USER", "1")),
            warm_pool_size=int(e.get("KA_WARM_POOL_SIZE", "0") or 0),
            practice_ttl_minutes=int(e.get("KA_PRACTICE_TTL_MINUTES", "120")),
            playground_ttl_minutes=int(e.get("KA_PLAYGROUND_TTL_MINUTES", "120")),
            max_extensions=int(e.get("KA_MAX_EXTENSIONS", "2")),
            scenarios_dir=Path(e.get("KA_SCENARIOS_DIR", str(config.SCENARIOS_DIR))),
            catalog_file=e.get("KA_CATALOG_FILE") or None,
            web_dir=Path(e.get("KA_WEB_DIR", str(config.ROOT / "web"))),
            docs_mirror_dir=Path(e.get("KA_DOCS_MIRROR_DIR", str(config.ROOT / "docs-mirror"))),
            allow_dev_auth=_flag(e.get("KA_ALLOW_DEV_AUTH")),
            auth_mode=e.get("KA_AUTH_MODE", "oidc"),
            sweep_interval_seconds=float(e.get("KA_SWEEP_INTERVAL_SECONDS", "30")),
            tutor_url=e.get("KA_TUTOR_URL", ""), tutor_model=e.get("KA_TUTOR_MODEL", ""),
            tutor_api_key=e.get("KA_TUTOR_API_KEY", ""), tutor_max_tokens=int(e.get("KA_TUTOR_MAX_TOKENS", "700")),
            tutor_max_per_hour=int(e.get("KA_TUTOR_MAX_PER_HOUR", "30")),
            exams_file=Path(e.get("KA_EXAMS_FILE", str(config.ROOT / "catalog" / "exams.yaml"))),
            exam_max_units=int(e.get("KA_EXAM_MAX_UNITS", "4")),
            class_self_join=_flag(e.get("KA_CLASS_SELF_JOIN", "1")),
            exam_max_pause_seconds=int(e.get("KA_EXAM_MAX_PAUSE", "600")),
            exam_provision_timeout_seconds=float(e.get("KA_EXAM_PROVISION_TIMEOUT", "1500")),
            agent_default_max_steps=int(e.get("KA_AGENT_DEFAULT_MAX_STEPS", "40")),
            agent_max_steps_cap=int(e.get("KA_AGENT_MAX_STEPS_CAP", "200")),
            agent_default_task_seconds=int(e.get("KA_AGENT_DEFAULT_TASK_SECONDS", "900")),
            agent_task_seconds_cap=int(e.get("KA_AGENT_TASK_SECONDS_CAP", "3600")),
            agent_max_checks_cap=int(e.get("KA_AGENT_MAX_CHECKS_CAP", "20")),
        )
        return s
