"""Scenario catalogue: metadata read from scenarios/*/scenario.yaml, plus provider availability."""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from ..reset import declared_reset
from ..scenario import ScenarioError, render

log = logging.getLogger("kubearena.catalog")
_TOKEN = re.compile(r"\{\{\s*\w+\s*\}\}")
NOT_VALIDATED = "not yet validated on this provider"
GENERIC_EXPLANATION = "No written explanation is available for this task yet."


@dataclass
class Entry:
    id: str
    title: str
    difficulty: int
    tags: list[str]
    profiles: dict[str, dict]
    reset: str
    dir: Path
    hint_count: int = 0
    available: bool = True
    note: str | None = None
    exam: bool = True                       # may a Mock Exam draw it: not in catalog/exam-excluded.txt, not excluded or archived by an admin
    exam_listed: bool = True                # the file-based part of `exam` (catalog/exam-excluded.txt)
    hidden: bool = False                    # admin switch (content_state): not shown to learners, not startable by them
    archived: bool = False                  # admin switch: retired, same effect for learners and out of exam draws
    exam_excluded: bool = False             # admin switch: never drawn into a Mock Exam
    flaky: dict | None = None               # catalog/flaky.txt: {"runs","passes","scenario_failures","infra_errors"}

    @property
    def learner_visible(self) -> bool:
        return not (self.hidden or self.archived)

    def public(self) -> dict:
        return {"id": self.id, "title": self.title, "difficulty": self.difficulty, "tags": self.tags,
                "profiles": self.profiles, "available": self.available,
                "availability_note": self.note, "reset": self.reset, "exam": self.exam,
                "hidden": self.hidden, "archived": self.archived}


def parse_hints(text: str) -> list[str]:
    """Numbered list ('1. text', continuation lines allowed) -> list of hint texts."""
    hints: list[str] = []
    for line in text.splitlines():
        m = re.match(r"\s*(\d+)[.)]\s+(.*)", line)
        if m:
            hints.append(m.group(2).strip())
        elif hints and line.strip() and not line.startswith("#"):
            hints[-1] += "\n" + line.strip()
    return hints


def read_available(path: Path | None) -> set[str] | None:
    """Ids listed in the file; None means everything ('*'). A missing file lists nothing."""
    if path is None or not path.exists():
        return set()
    ids = set()
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            if line == "*":
                return None
            ids.add(line)
    return ids


def read_flaky(path: Path | None) -> dict[str, dict]:
    """catalog/flaky.txt lines: `id runs passes scenario-failures infra-errors`."""
    out: dict[str, dict] = {}
    if path is None or not path.exists():
        return out
    for line in path.read_text().splitlines():
        p = line.split()
        if len(p) == 5 and not line.startswith("#") and all(x.isdigit() for x in p[1:]):
            out[p[0]] = {"runs": int(p[1]), "passes": int(p[2]), "scenario_failures": int(p[3]), "infra_errors": int(p[4])}
    return out


@dataclass
class Catalog:
    scenarios_dir: Path
    available_file: Path | None = None      # None: every scenario is available
    entries: dict[str, Entry] = field(default_factory=dict)
    states: dict[str, dict] = field(default_factory=dict)       # scenario id -> admin switches (content_state), survives reload

    def load(self) -> "Catalog":
        self.entries = {}
        avail = read_available(self.available_file) if self.available_file else None
        # scenarios whose API-level reset was proven by `kubearena selftest-vm` (catalog/reset-api.txt, next to available.txt)
        api_ok = read_available(self.available_file.with_name("reset-api.txt")) if self.available_file and \
            self.available_file.with_name("reset-api.txt").exists() else set()
        excl_file = self.available_file.with_name("exam-excluded.txt") if self.available_file else None
        excluded = read_available(excl_file) if excl_file and excl_file.exists() else set()
        flaky = read_flaky(self.available_file.with_name("flaky.txt")) if self.available_file else {}
        for yml in sorted(self.scenarios_dir.glob("*/scenario.yaml")):
            try:
                raw = yaml.safe_load(_TOKEN.sub("X", yml.read_text()))
                d = yml.parent
                profiles = {k: {"domain": v.get("domain"), "competency": v.get("primary_competency")}
                            for k, v in raw.get("profiles", {}).items() if v.get("enabled")}
                hints = d / "reference" / "hints.md"
                e = Entry(raw["id"], raw["title"], int(raw["difficulty"]["level"]), list(raw.get("tags", [])),
                          profiles, declared_reset(raw), d,
                          len(parse_hints(hints.read_text())) if hints.exists() else 0)
            except Exception as ex:   # a half-written scenario must not take the platform down
                log.warning("skipping %s: %s", yml.parent.name, ex)
                continue
            if e.reset == "vm" and api_ok and e.id in api_ok:
                e.reset = "api"
            e.exam_listed = e.id not in (excluded or set())
            e.flaky = flaky.get(e.id)
            if avail is not None and e.id not in avail:
                e.available, e.note = False, NOT_VALIDATED
            self.entries[e.id] = e
            self._apply(e)
        return self

    # -- admin switches (content_state table) ---------------------------------------------------
    def _apply(self, e: Entry) -> None:
        st = self.states.get(e.id) or {}
        e.hidden, e.archived = bool(st.get("hidden")), bool(st.get("archived"))
        e.exam_excluded = bool(st.get("exam_excluded"))
        # the Mock Exam draw filters on `exam`: an archived scenario is retired, so it is not drawn either
        e.exam = e.exam_listed and not e.exam_excluded and not e.archived

    def set_state(self, sid: str, hidden: bool, archived: bool, exam_excluded: bool) -> None:
        self.states[sid] = {"hidden": hidden, "archived": archived, "exam_excluded": exam_excluded}
        if sid in self.entries:
            self._apply(self.entries[sid])

    def apply_states(self, db) -> "Catalog":
        """Load the admin switches from the database (call once after `load`, with the platform Database)."""
        from sqlalchemy import select
        from .db import ContentState
        with db.session() as s:
            rows = s.scalars(select(ContentState)).all()
        self.states = {r.scenario_id: {"hidden": r.hidden, "archived": r.archived, "exam_excluded": r.exam_excluded} for r in rows}
        for e in self.entries.values():
            self._apply(e)
        return self

    def get(self, sid: str) -> Entry | None:
        return self.entries.get(sid)

    def search(self, profile=None, domain=None, difficulty=None, q=None, include_hidden=False) -> list[Entry]:
        """Matching scenarios; hidden and archived ones only with include_hidden (administrators: Test as Admin)."""
        out = []
        for e in self.entries.values():
            if not include_hidden and not e.learner_visible:
                continue
            profs = [profile] if profile else list(e.profiles)
            if profile and profile not in e.profiles:
                continue
            if domain and not any(e.profiles.get(p, {}).get("domain") == domain for p in profs):
                continue
            if difficulty and e.difficulty != difficulty:
                continue
            if q and q.lower() not in " ".join([e.id, e.title, *e.tags]).lower():
                continue
            out.append(e)
        return out

    # -- content that only the explicit endpoints expose ------------------------------------
    def hints(self, e: Entry, params: dict) -> list[str]:
        p = e.dir / "reference" / "hints.md"
        if not p.exists():
            return []
        return [_render(h, params) for h in parse_hints(p.read_text())]

    def explanation(self, e: Entry, params: dict) -> str:
        p = e.dir / "reference" / "explanation.md"
        return _render(p.read_text(), params) if p.exists() else GENERIC_EXPLANATION


def _render(text: str, params: dict) -> str:
    try:
        return render(text, params)
    except ScenarioError:
        return text
