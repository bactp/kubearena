"""Application factory."""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from . import admin_routes, agent_routes, app_state, auth, classes, errors, exam_routes, instructor_routes, routes, tutor_routes
from .agent import AgentService
from .catalog import Catalog
from .exam import ExamService
from .learning import Learning
from .db import Database
from .service import SessionService
from .tutor import TutorService, build_retriever
from .settings import VERSION, Settings

log = logging.getLogger("kubearena.app")
_DEFAULT_CATALOG = Path(__file__).resolve().parents[3] / "catalog" / "available.txt"


def make_catalog(settings: Settings, provider_name: str) -> Catalog:
    """available.txt applies to real providers; kind/fake run everything unless a file is set."""
    if settings.catalog_file:
        avail = Path(settings.catalog_file)
    elif provider_name in ("kind", "fake"):
        avail = None
    else:
        avail = _DEFAULT_CATALOG
    return Catalog(settings.scenarios_dir, avail).load()


class WebFiles(StaticFiles):
    """Dashboard files. `no-cache` makes browsers revalidate (ETag) on every load, so an upgrade never mixes
    new and stale ES modules, which leaves the page stuck at "Loading KubeArena…"."""

    async def get_response(self, path, scope):
        resp = await super().get_response(path, scope)
        resp.headers["Cache-Control"] = "no-cache"
        return resp


def create_app(settings: Settings, provider, verifier_factory=None, tutor_backend=None) -> FastAPI:
    if settings.auth_mode == "dev-header" and not settings.allow_dev_auth:
        raise RuntimeError("KA_AUTH_MODE=dev-header requires KA_ALLOW_DEV_AUTH=1")
    db = Database(settings.db_url)
    app_state.set_db(db)
    classes.migrate_cohorts(db)
    catalog = make_catalog(settings, provider.name).apply_states(db)      # plus the admin switches (hide, archive, exam-exclude)
    kw = {"verifier_factory": verifier_factory} if verifier_factory else {}
    service = SessionService(settings, db, provider, catalog, **kw)
    agents = AgentService(service)
    exams = ExamService(service, settings)

    async def sweeper():
        while True:
            await asyncio.sleep(settings.sweep_interval_seconds)
            try:
                await asyncio.to_thread(service.sweep)
                await asyncio.to_thread(agents.sweep)
                await asyncio.to_thread(exams.sweep)
            except Exception:
                log.exception("sweeper pass failed")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        await asyncio.to_thread(service.recover)
        await asyncio.to_thread(exams.recover)
        await asyncio.to_thread(service.refill)
        task = asyncio.create_task(sweeper()) if settings.sweep_interval_seconds > 0 else None
        yield
        if task:
            task.cancel()
        exams.shutdown()
        service.shutdown()

    app = FastAPI(title="KubeArena platform", version=VERSION, lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings, app.state.db, app.state.provider = settings, db, provider
    app.state.catalog, app.state.service, app.state.oauth = catalog, service, None
    app.state.agents = agents
    app.state.exams = exams
    app.state.learning = Learning(settings.learning_file).load()
    mirror = getattr(settings, "docs_mirror_dir", None)
    app.state.tutor = TutorService(settings, db, catalog, app.state.learning,
                                   build_retriever(app.state.learning, mirror / "search-index.json" if mirror else None), tutor_backend)
    app.state.idp = None
    if settings.idp_admin_client_secret and settings.oidc_issuer:
        from .idp import KeycloakAdmin
        app.state.idp = KeycloakAdmin(settings.oidc_issuer, settings.idp_admin_client_id,
                                      settings.idp_admin_client_secret, settings.oidc_admin_role, instructor_role=settings.oidc_instructor_role)
    app.add_middleware(SessionMiddleware, secret_key=settings.session_secret, same_site="lax",
                       https_only=settings.oidc_redirect_uri.startswith("https://"),
                       max_age=14 * 24 * 3600, session_cookie="ka_session")
    errors.install(app)
    app.include_router(admin_routes.public_router())
    app.include_router(admin_routes.router())    # before routes.router(): /api/admin/users/bulk must win over /users/{username}
    app.include_router(routes.router())
    app.include_router(agent_routes.router())
    app.include_router(exam_routes.router())
    app.include_router(instructor_routes.router())
    app.include_router(tutor_routes.router())
    app.include_router(routes.health_router())
    app.include_router(auth.router())
    if settings.docs_mirror_dir.is_dir():       # offline Kubernetes documentation, same origin as the dashboard
        app.mount("/docs-mirror", WebFiles(directory=settings.docs_mirror_dir, html=True), name="docs-mirror")
    if settings.web_dir.is_dir():     # mounted last so it never shadows the API
        app.mount("/", WebFiles(directory=settings.web_dir, html=True), name="web")
    return app
