"""Canonical locations of the frozen historical v0.1 documents, for the doc tests.

The project documentation was moved under ``docs/`` in commit ``b55d918``
("docs: move project documentation under docs"). ``PREREGISTRATION.md`` and ``PROTOCOL.md``
now live in ``docs/`` while ``README.md`` remained at the repository root. The documentation
tests previously hard-coded the repository root for all three, so they failed at *collection*
time with ``FileNotFoundError`` — an infrastructure defect, not a documentation regression.

This module is the one place that resolves those paths. It searches the repository root and
then ``docs/``, so the tests keep working wherever a frozen historical document lives, and a
future move needs no test edits.

Read-only by construction: it only locates and reads. The historical documents themselves are
frozen and are never modified by any test.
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
