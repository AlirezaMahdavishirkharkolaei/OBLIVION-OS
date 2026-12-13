"""Tiny local documentation search (offline) over the project's docs/."""
from __future__ import annotations

import re
from pathlib import Path

from ..core import paths

_WORD = re.compile(r"[a-z0-9]{3,}")


def _sections(text: str):
    title, buf = "", []
    for line in text.splitlines():
        if line.startswith("#"):
            if buf:
                yield title, "\n".join(buf).strip()
            title, buf = line.lstrip("# ").strip(), []
        else:
            buf.append(line)
    if buf:
        yield title, "\n".join(buf).strip()


def search(query: str, limit: int = 3, docs_dir: Path | None = None) -> list[dict]:
    terms = set(_WORD.findall(query.lower()))
    if not terms:
        return []
    results = []
    root = docs_dir or paths.DOCS_DIR
    files = list(root.glob("*.md")) + [paths.PROJECT_ROOT / "README.md"]
    for f in files:
        try:
            text = f.read_text(errors="replace")
        except OSError:
            continue
        for title, body in _sections(text):
            words = _WORD.findall((title + " " + body).lower())
            if not words:
                continue
            score = sum(words.count(t) for t in terms) + 3 * sum(t in title.lower() for t in terms)
            if score:
                results.append({"file": f.name, "title": title, "score": score, "excerpt": body[:600]})
    results.sort(key=lambda r: r["score"], reverse=True)
    return results[:limit]
