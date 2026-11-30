"""The /api/exams routes (Mock Exam). Thin: behaviour lives in ExamService."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from .auth import current_user, require_admin
from .db import User
from .errors import ApiError
from .exam import ExamService


class CreateExamBody(BaseModel):
    template: str = ""
    seed: int | None = None
    class_exam_id: int | None = None      # start an exam assigned to the learner's class (the window is enforced; template and seed are not the learner's choice)


class FlagBody(BaseModel):
    flagged: bool = True


class EventBody(BaseModel):
    kind: str


def exams(request: Request) -> ExamService:
    if not request.app.state.settings.features.get("mock_exam", False):
        raise ApiError("invalid_request", "the mock exam is disabled")
    return request.app.state.exams


def router() -> APIRouter:
    r = APIRouter(prefix="/api")
    me = Depends(current_user)

    @r.get("/exam-templates")
    def templates(request: Request, user: User = me):
        return exams(request).list_templates()

    @r.post("/exams", status_code=201)
    def create(request: Request, body: CreateExamBody, user: User = me):
        if body.class_exam_id is not None:
            return exams(request).create(user, "", None, body.class_exam_id)
        return exams(request).create(user, body.template, body.seed)

    @r.get("/exams")
    def list_exams(request: Request, user: User = me):
        return exams(request).list_for(user)

    @r.get("/exams/{eid}")
    def get_exam(request: Request, eid: str, user: User = me):
        return exams(request).view(user, eid)

    @r.post("/exams/{eid}/start")
    def start(request: Request, eid: str, user: User = me):
        return exams(request).start(user, eid)

    @r.post("/exams/{eid}/submit")
    def submit(request: Request, eid: str, user: User = me):
        return exams(request).submit(user, eid)

    @r.post("/exams/{eid}/abort")
    def abort(request: Request, eid: str, user: User = me):
        return exams(request).abort(user, eid)

    @r.post("/exams/{eid}/problem")
    def problem(request: Request, eid: str, user: User = me):
        return exams(request).problem(user, eid)

    @r.post("/exams/{eid}/resume")
    def resume(request: Request, eid: str, user: User = me):
        return exams(request).resume(user, eid)

    @r.put("/exams/{eid}/questions/{idx}/flag")
    def flag(request: Request, eid: str, idx: int, body: FlagBody, user: User = me):
        return exams(request).flag(user, eid, idx, body.flagged)

    @r.post("/exams/{eid}/events")
    def event(request: Request, eid: str, body: EventBody, user: User = me):
        return exams(request).event(user, eid, body.kind)

    @r.get("/admin/exams")
    def admin_exams(request: Request, user: User = Depends(require_admin)):
        return exams(request).list_for(user, all_users=True)

    return r
