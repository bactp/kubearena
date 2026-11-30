"""POST /api/tutor/chat: a streamed answer (server-sent events) of the learning tutor."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, Request
from fastapi.concurrency import iterate_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from .auth import current_user
from .db import User


class Msg(BaseModel):
    role: str
    content: str


class ChatBody(BaseModel):
    messages: list[Msg]
    lesson_id: str | None = None
    session_id: str | None = None
    lang: str = "en"


def router() -> APIRouter:
    r = APIRouter(prefix="/api/tutor")

    @r.post("/chat")
    async def chat(request: Request, body: ChatBody, user: User = Depends(current_user)):
        tutor = request.app.state.tutor
        messages, sources = tutor.prepare(user, [m.model_dump() for m in body.messages],
                                          {"lesson_id": body.lesson_id, "session_id": body.session_id}, body.lang)

        async def events():
            async for ev in iterate_in_threadpool(tutor.stream(user, messages, sources)):
                yield f"data: {json.dumps(ev)}\n\n"

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    return r
