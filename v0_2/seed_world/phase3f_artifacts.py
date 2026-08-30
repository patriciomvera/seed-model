"""Phase 3-F artifact writing, hashing and revalidation.

One convention, inherited from Phase 3-D/3-E: every durable record is a
``{"content": ..., "manifest_sha256": ...}`` envelope over the canonical serialization, so a
later reader can prove the file has not moved without re-running anything.

What stays OUT of these artifacts, and therefore out of Git:

* encoder weights and any heavy checkpoint binary;
* latent arrays (two 384-D vectors per eye per transition adds up fast);
* full per-transition episode trajectories at formal scale.

What goes in: configurations, hashes, identities, counts, per-unit summaries, the ordering
proofs, the accept/reject record and the Emergence Ledger. The rule is the Phase 3-E rule —
enough to recompute the analysis and to audit the run, never enough to need Git LFS.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Iterable, Optional

from seed_world import phase3f_config as cfg
from seed_world.provenance import sha256_of

#: Where Phase 3-F writes, relative to the ``v0_2`` package root.
_V0_2_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_OUT_DIR: str = os.path.join(_V0_2_ROOT, "experiments", cfg.EXPERIMENT_ID)

#: File names, in one place so the runner and the tests cannot disagree.
STEP_ZERO_FILE: str = "step_zero.json"
GUARD_FILE: str = "exposure_guard.json"
ROLE_FILE: str = "role_manifest.json"
FOOD_FILE: str = "food_manifest.json"
HUNGER_FILE: str = "hunger_manifest.json"
MANIFEST_FILE: str = "phase3f_manifest.json"
LEDGER_FILE: str = "emergence_ledger.json"
RESULT_FILE: str = "run_result.json"
SUMMARY_FILE: str = "RESULT_SUMMARY.json"
CAMPAIGN_FILE: str = "campaign.json"
WORKLOAD_FILE: str = "workload.json"

#: Patterns that must never be committed. Checked by a test, not by good intentions.
GIT_EXCLUDED_PATTERNS: tuple = ("*.pt", "*.pth", "*.bin", "*.safetensors", "*.npz", "*.npy")


class ArtifactError(RuntimeError):
    """A durable artifact was missing, malformed, or failed its integrity check."""


def envelope(content: Dict[str, Any]) -> Dict[str, Any]:
    """Wrap content in the standard hashed envelope."""
    return {"content": content, "manifest_sha256": sha256_of(content)}


def write(path: str, record: Dict[str, Any]) -> str:
    """Write a hashed record, creating the directory. Returns its ``manifest_sha256``."""
    if "content" not in record or "manifest_sha256" not in record:
        record = envelope(record)
    if sha256_of(record["content"]) != record["manifest_sha256"]:
        raise ArtifactError(f"refusing to write {path}: content does not match its hash")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return record["manifest_sha256"]


def read(path: str, *, verify: bool = True) -> Dict[str, Any]:
    """Read a hashed record and verify its integrity."""
    if not os.path.isfile(path):
        raise ArtifactError(f"no artifact at {path}")
    with open(path, "r", encoding="utf-8") as fh:
        record = json.load(fh)
    if verify and sha256_of(record["content"]) != record["manifest_sha256"]:
        raise ArtifactError(f"integrity failure: {path} no longer matches its recorded hash")
    return record


def out_dir(mode: str, base: Optional[str] = None,
            identity: Optional[str] = None) -> str:
    """The output directory for one execution mode.

    Smoke output is written to a conspicuously separate ``_smoke`` tree so nothing computed
    there can be mistaken for, or aggregated into, a formal record.

    ``identity`` further keys the smoke tree by the campaign hash it was produced under, so a
    protocol revision cannot overwrite or silently relabel an earlier revision's smoke. Two
    smokes from two designs are two directories, and the directory name says which is which.
    """
    root = base or DEFAULT_OUT_DIR
    if mode == cfg.MODE_SMOKE:
        return (os.path.join(root, "_smoke", f"campaign_{identity[:12]}") if identity
                else os.path.join(root, "_smoke"))
    return os.path.join(root, "formal_v1")


def attempt_dir(root: str, job_id: str, attempt: int) -> str:
    """One job attempt's directory.

    A failed or partial attempt is **never** resumed in place: a retry claims a new attempt
    directory and reruns from the same registered seed, so a half-written record can never be
    completed by a different process state and presented as one run.
    """
    return os.path.join(root, "jobs", job_id, f"attempt_{int(attempt):03d}")


def next_attempt(root: str, job_id: str) -> int:
    """The next unused attempt index for a job."""
    base = os.path.join(root, "jobs", job_id)
    if not os.path.isdir(base):
        return 0
    used = [int(n.rsplit("_", 1)[1]) for n in os.listdir(base)
            if n.startswith("attempt_") and n.rsplit("_", 1)[1].isdigit()]
    return (max(used) + 1) if used else 0


def job_is_complete(root: str, job_id: str) -> Optional[str]:
    """The attempt directory of a completed, revalidated job — or ``None``.

    Completion is proved by re-reading the durable record and re-checking its hash, not by the
    presence of a file. A job whose record fails revalidation counts as not done.
    """
    base = os.path.join(root, "jobs", job_id)
    if not os.path.isdir(base):
        return None
    for name in sorted(os.listdir(base), reverse=True):
        path = os.path.join(base, name, RESULT_FILE)
        if not os.path.isfile(path):
            continue
        try:
            record = read(path)
        except ArtifactError:
            continue
        if record["content"].get("run_status") == cfg.RUN_STATUS_COMPLETE:
            return os.path.join(base, name)
    return None


def is_smoke(record: Dict[str, Any]) -> bool:
    """True if a record is a non-scientific engineering smoke."""
    return record.get("content", record).get("record_kind") == cfg.SMOKE_RECORD_KIND


def assert_not_in_formal_index(records: Iterable[Dict[str, Any]]) -> None:
    """Refuse to aggregate a smoke record into a formal index."""
    for record in records:
        if is_smoke(record):
            raise ArtifactError(
                "a non-scientific smoke record reached a formal index. Smoke output lives "
                f"under _smoke, carries {cfg.SMOKE_RECORD_KIND!r}, and is never aggregated.")


__all__ = [
    "DEFAULT_OUT_DIR", "STEP_ZERO_FILE", "GUARD_FILE", "ROLE_FILE", "FOOD_FILE",
    "HUNGER_FILE", "MANIFEST_FILE", "LEDGER_FILE", "RESULT_FILE", "SUMMARY_FILE",
    "CAMPAIGN_FILE", "WORKLOAD_FILE", "GIT_EXCLUDED_PATTERNS", "ArtifactError", "envelope", "write", "read",
    "out_dir", "attempt_dir", "next_attempt", "job_is_complete", "is_smoke",
    "assert_not_in_formal_index",
]
