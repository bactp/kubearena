"""Context retrieval: keyword (BM25) search over the general notes in kb/, and compaction of a long history."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

KB_DIR = Path(__file__).parent / "kb"
_WORD = re.compile(r"[a-z][a-z0-9-]+")
_STOP = set("the a an and or of to in on for is are be it this that with by as at from your you must not no use "
            "into its can all any each when then than only one two task cluster kubernetes namespace".split())


def words(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if w not in _STOP and len(w) > 2]


@dataclass
class Note:
    title: str
    tags: list[str]
    body: str

    def render(self) -> str:
        return f"### {self.title}\n{self.body.strip()}"


def load_notes(kb_dir: Path = KB_DIR) -> list[Note]:
    notes = []
    for f in sorted(kb_dir.glob("*.md")):
        for chunk in re.split(r"^## ", f.read_text(), flags=re.M)[1:]:
            title, _, rest = chunk.partition("\n")
            m = re.match(r"tags:\s*(.*)\n", rest)
            tags = m.group(1).split() if m else []
            notes.append(Note(title.strip(), tags, rest[m.end():] if m else rest))
    return notes


class Retriever:
    """BM25 over title + tags (weighted x3) + body."""

    def __init__(self, notes: list[Note] | None = None, k1: float = 1.2, b: float = 0.75):
        self.notes = notes if notes is not None else load_notes()
        self.docs = [words(n.title + " " + " ".join(n.tags)) * 3 + words(n.body) for n in self.notes]
        self.avg = sum(map(len, self.docs)) / max(1, len(self.docs))
        self.k1, self.b = k1, b
        df: dict[str, int] = {}
        for d in self.docs:
            for w in set(d):
                df[w] = df.get(w, 0) + 1
        n = len(self.docs)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}

    def search(self, query: str, k: int = 3, exclude: set[str] = frozenset()) -> list[Note]:
        q = set(words(query))
        scored = []
        for note, d in zip(self.notes, self.docs):
            if note.title in exclude:
                continue
            tf: dict[str, int] = {}
            for w in d:
                if w in q:
                    tf[w] = tf.get(w, 0) + 1
            s = sum(self.idf[w] * c * (self.k1 + 1) / (c + self.k1 * (1 - self.b + self.b * len(d) / self.avg))
                    for w, c in tf.items())
            if s > 0:
                scored.append((s, note))
        scored.sort(key=lambda x: -x[0])
        return [n for _, n in scored[:k]]


def compact(history: list[dict], keep_last: int = 8, head_chars: int = 400) -> int:
    """Shorten old tool observations in place (system, task and the last `keep_last` messages stay whole).
    Returns how many messages were shortened."""
    n = 0
    for m in history[2:max(2, len(history) - keep_last)]:
        c = m["content"]
        if m["role"] == "user" and len(c) > head_chars + 80 and not c.endswith("[older output compacted]"):
            m["content"] = c[:head_chars] + "\n... [older output compacted]"
            n += 1
    return n
