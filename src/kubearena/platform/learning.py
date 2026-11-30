"""Learning track: short lessons modelled on kubernetes.io/docs/tasks, each tied to practice scenarios.

The content lives in learning/curriculum.yaml (sections -> lessons). A lesson has a short theory text
written for KubeArena, links to the matching kubernetes.io pages, and the scenario ids to practise with.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

DOCS_ROOT = "https://kubernetes.io"
DONE = {"solved", "solved_assisted"}


@dataclass
class Lesson:
    id: str
    title: str
    section: str
    summary: str
    theory: str
    docs: list[dict] = field(default_factory=list)      # [{"title", "url"}], url absolute
    practice: list[str] = field(default_factory=list)   # scenario ids
    exercises: list[str] = field(default_factory=list)  # free exercises for the Playground (not graded)
    level: str = "core"                                  # beginner | core
    minutes: int = 0
    i18n: dict = field(default_factory=dict)             # {"vi": {"title", "summary", "theory", "exercises"}, "ko": {...}}


@dataclass
class Track:
    id: str
    title: str
    level: str
    summary: str
    stages: list[dict] = field(default_factory=list)    # [{"title", "lessons": [lesson id]}]
    i18n: dict = field(default_factory=dict)


@dataclass
class Section:
    id: str
    title: str
    docs: str
    lessons: list[Lesson] = field(default_factory=list)
    i18n: dict = field(default_factory=dict)             # {"vi": {"title": ...}}


def _abs(url: str) -> str:
    return url if url.startswith("http") else DOCS_ROOT + url


class Learning:
    def __init__(self, path: Path):
        self.path = path
        self.sections: list[Section] = []
        self.lessons: dict[str, Lesson] = {}
        self.tracks: list[Track] = []

    def load(self) -> "Learning":
        if not self.path.exists():
            return self
        raw = yaml.safe_load(self.path.read_text()) or {}
        for s in raw.get("sections", []):
            sec = Section(s["id"], s["title"], _abs(s.get("docs", "/docs/tasks/")))
            for l in s.get("lessons", []):
                lesson = Lesson(l["id"], l["title"], sec.id, l.get("summary", ""), l.get("theory", ""),
                                [{"title": d["title"], "url": _abs(d["url"])} for d in l.get("docs", [])],
                                list(l.get("practice", [])), list(l.get("exercises", [])), l.get("level", "core"),
                                int(l.get("minutes") or 15 + 10 * len(l.get("practice", []))), dict(l.get("i18n") or {}))
                if lesson.id in self.lessons:
                    raise ValueError(f"duplicate lesson id {lesson.id}")
                sec.lessons.append(lesson)
                self.lessons[lesson.id] = lesson
            self.sections.append(sec)
        for t in raw.get("tracks", []):
            stages = [{"title": st["title"], "lessons": list(st["lessons"]), "i18n": dict(st.get("i18n") or {})}
                      for st in t.get("stages", [])]
            for st in stages:
                for lid in st["lessons"]:
                    if lid not in self.lessons:
                        raise ValueError(f"track {t['id']}: unknown lesson {lid}")
            self.tracks.append(Track(t["id"], t["title"], t.get("level", "core"), t.get("summary", ""), stages,
                                     dict(t.get("i18n") or {})))
        self._load_translations()
        return self

    def _load_translations(self) -> None:
        """learning/i18n/<lang>.yaml: {sections: {id: title}, lessons: {id: {title, summary, theory, exercises}},
        tracks: {id: {title, summary, stages: [title, ...]}}}. Missing entries fall back to English."""
        d = self.path.parent / "i18n"
        for f in sorted(d.glob("*.yaml")) if d.is_dir() else []:
            lang, raw = f.stem, yaml.safe_load(f.read_text()) or {}
            for sid, title in (raw.get("sections") or {}).items():
                sec = next((x for x in self.sections if x.id == sid), None)
                if sec:
                    sec.i18n.setdefault(lang, {})["title"] = title
            for lid, tr in (raw.get("lessons") or {}).items():
                if lid in self.lessons:
                    self.lessons[lid].i18n.setdefault(lang, {}).update({k: v for k, v in tr.items() if v})
            for tid, tr in (raw.get("tracks") or {}).items():
                track = next((x for x in self.tracks if x.id == tid), None)
                if not track:
                    continue
                track.i18n.setdefault(lang, {}).update({k: tr[k] for k in ("title", "summary") if tr.get(k)})
                for st, title in zip(track.stages, tr.get("stages") or []):
                    if title:
                        st.setdefault("i18n", {}).setdefault(lang, {})["title"] = title

    @staticmethod
    def _tr(obj, lang: str | None, field_: str, default):
        """Text of `field_` in `lang` when the content has a translation, otherwise the original."""
        if lang and lang != "en":
            v = (obj.i18n.get(lang) or {}).get(field_) if hasattr(obj, "i18n") else None
            if v:
                return v
        return default

    def _lesson_row(self, l: Lesson, statuses, available, completed, lang) -> dict:
        ids = [i for i in l.practice if available is None or i in available]
        done = sum(1 for i in ids if statuses.get(i) in DONE)
        finished = bool((ids and done >= len(ids)) or l.id in completed)
        return {"id": l.id, "title": self._tr(l, lang, "title", l.title), "summary": self._tr(l, lang, "summary", l.summary),
                "practice_total": len(ids), "practice_done": done, "level": l.level, "minutes": l.minutes,
                "exercises": len(l.exercises), "completed": l.id in completed, "done": finished}

    def overview(self, statuses: dict[str, str], available: set[str] | None = None, completed: set[str] | None = None,
                 lang: str | None = None) -> dict:
        completed = completed or set()
        out = []
        for sec in self.sections:
            lessons = [self._lesson_row(l, statuses, available, completed, lang) for l in sec.lessons]
            out.append({"id": sec.id, "title": self._tr(sec, lang, "title", sec.title), "docs_url": sec.docs, "lessons": lessons})
        tracks = []
        for t in self.tracks:
            stages, flat = [], []
            for st in t.stages:
                rows = [self._lesson_row(self.lessons[i], statuses, available, completed, lang) for i in st["lessons"]]
                stages.append({"title": (st.get("i18n", {}).get(lang) or {}).get("title") or st["title"] if lang and lang != "en" else st["title"],
                               "lessons": rows})
                flat += rows
            nxt = next((r["id"] for r in flat if not r["done"]), None)
            tracks.append({"id": t.id, "title": self._tr(t, lang, "title", t.title), "level": t.level,
                           "summary": self._tr(t, lang, "summary", t.summary), "stages": stages,
                           "lessons_total": len(flat), "lessons_done": sum(1 for r in flat if r["done"]),
                           "minutes": sum(r["minutes"] for r in flat), "next": nxt})
        return {"sections": out, "tracks": tracks}

    def detail(self, lid: str, catalog, statuses: dict[str, str], completed: set[str] | None = None,
               lang: str | None = None) -> dict | None:
        l = self.lessons.get(lid)
        if l is None:
            return None
        sec = next(s for s in self.sections if s.id == l.section)
        practice = []
        for sid in l.practice:
            e = catalog.get(sid)
            if e is None:
                continue
            practice.append(e.public() | {"status": statuses.get(sid, "none")})
        return {"id": l.id, "title": self._tr(l, lang, "title", l.title), "section": {"id": sec.id, "title": self._tr(sec, lang, "title", sec.title)},
                "summary": self._tr(l, lang, "summary", l.summary), "theory_md": self._tr(l, lang, "theory", l.theory),
                "docs": l.docs, "practice": practice, "exercises": self._tr(l, lang, "exercises", l.exercises),
                "level": l.level, "minutes": l.minutes, "completed": l.id in (completed or set()),
                "tracks": [t.id for t in self.tracks if any(l.id in st["lessons"] for st in t.stages)]}
