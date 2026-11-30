"""/api/agent/*: the agent benchmark API. Bearer-token auth only (see agent.py and docs/5-agent/agent-api.md)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from .agent import Agent, AgentService, current_agent
from .settings import VERSION


class RunBody(BaseModel):
    name: str | None = None
    labels: dict | None = None
    scenarios: list[str] | None = None
    select: dict | None = None
    seeds: list[int] | None = None
    trials: int | None = None
    config: dict | None = None


class ExecBody(BaseModel):
    target: str = "base"
    command: str
    timeout: int | None = None


class CheckBody(BaseModel):
    wait: bool = True


class SubmitBody(BaseModel):
    summary: str | None = None


def ag(request: Request) -> AgentService:
    return request.app.state.agents


def router() -> APIRouter:
    r = APIRouter(prefix="/api/agent")
    me = Depends(current_agent)

    @r.get("/me")
    def get_me(request: Request, agent: Agent = me):
        c = request.app.state.settings
        return {"agent": agent.name, "user": agent.user.username, "version": VERSION,
                "limits": {"default_max_steps": c.agent_default_max_steps, "max_steps_cap": c.agent_max_steps_cap,
                           "default_task_seconds": c.agent_default_task_seconds,
                           "task_seconds_cap": c.agent_task_seconds_cap, "max_checks_cap": c.agent_max_checks_cap,
                           "concurrent_sessions": c.sessions_per_user}}

    @r.get("/scenarios")
    def scenarios(request: Request, profile: str | None = None, domain: str | None = None,
                  difficulty: int | None = Query(None, ge=1, le=3), q: str | None = None, agent: Agent = me):
        """The catalogue an agent may select from. No task text, hints or solutions."""
        return [e.public() for e in request.app.state.catalog.search(profile, domain, difficulty, q)
                if e.available]

    @r.post("/runs", status_code=201)
    def create_run(request: Request, body: RunBody, agent: Agent = me):
        return ag(request).create_run(agent, body.model_dump())

    @r.get("/runs")
    def list_runs(request: Request, agent: Agent = me):
        return ag(request).list_runs(agent)

    @r.get("/runs/{rid}")
    def get_run(request: Request, rid: str, agent: Agent = me):
        return ag(request).run_view(agent, rid)

    @r.post("/runs/{rid}/next")
    def next_task(request: Request, rid: str, wait: int = Query(0, ge=0, le=120), agent: Agent = me):
        return ag(request).next_task(agent, rid, wait)

    @r.get("/runs/{rid}/current")
    def current(request: Request, rid: str, wait: int = Query(0, ge=0, le=120), agent: Agent = me):
        return ag(request).current(agent, rid, wait)

    @r.post("/runs/{rid}/exec")
    def exec_(request: Request, rid: str, body: ExecBody, agent: Agent = me):
        return ag(request).exec(agent, rid, body.target, body.command, body.timeout)

    @r.post("/runs/{rid}/check")
    def check(request: Request, rid: str, body: CheckBody | None = None, agent: Agent = me):
        return ag(request).check(agent, rid, body.wait if body else True)

    @r.post("/runs/{rid}/submit")
    def submit(request: Request, rid: str, body: SubmitBody | None = None, agent: Agent = me):
        return ag(request).submit(agent, rid, body.summary if body else None)

    @r.post("/runs/{rid}/abort")
    def abort(request: Request, rid: str, agent: Agent = me):
        return ag(request).abort(agent, rid)

    @r.get("/runs/{rid}/trace")
    def trace(request: Request, rid: str, index: int | None = None, agent: Agent = me):
        return ag(request).trace(agent, rid, index)

    @r.get("/runs/{rid}/results")
    def results(request: Request, rid: str, agent: Agent = me):
        return ag(request).results(agent, rid)

    return r
