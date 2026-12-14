"""Find the v0.1 preregistration, protocol and archived README.

The version-specific claims live in docs/HISTORY_V0_1.md. The root README
describes the current research release. These helpers only read documents.
"""

from __future__ import annotations

import pathlib
from typing import Tuple

#: Repository root (``experiment/tests/`` -> ``experiment/`` -> repo root).
REPO_ROOT: pathlib.Path = pathlib.Path(__file__).resolve().parents[2]

#: Where a frozen historical document may live, in search order.
_SEARCH_DIRS: Tuple[pathlib.Path, ...] = (REPO_ROOT, REPO_ROOT / "docs")


def doc_path(name: str) -> pathlib.Path:
    """Return the canonical path of historical document ``name``.

    Raises ``FileNotFoundError`` naming every location searched, so a genuine disappearance
    is reported clearly rather than as an opaque path error.
    """
    for base in _SEARCH_DIRS:
        candidate = base / name
        if candidate.is_file():
            return candidate
    searched = ", ".join(str(base / name) for base in _SEARCH_DIRS)
    raise FileNotFoundError(f"historical document {name!r} not found; searched: {searched}")


def read_doc(name: str) -> str:
    """Read historical document ``name`` from its canonical path (UTF-8)."""
    return doc_path(name).read_text(encoding="utf-8")


__all__ = ["REPO_ROOT", "doc_path", "read_doc"]
