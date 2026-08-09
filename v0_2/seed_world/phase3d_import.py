"""Import the five formally selected ``f_self`` checkpoints from the closed campaign.

The online random-walk bridge closed on 2026-08-08 and selected one ``v02_binocular``
checkpoint per replicate. Those weights live outside this repository (they are ~4.3 MB each
and arrive as export archives). This module is the **only** sanctioned way in.

It is deliberately narrow. It does not scan for ``.pt`` files, it does not walk unrelated
directories, and it does not accept whatever it happens to find. It takes an explicit list of
archives, extracts exactly the ``v02_binocular`` checkpoints and their small JSON provenance,
and then refuses the import unless *every* one of the following agrees:

* the canonical model-state hash equals the value in :data:`FORMAL_CHECKPOINT_SHA256` **and**
  the value the campaign's own ``online_selection_records.json`` recorded;
* the selection record says ``arm = v02_binocular``, ``mode = formal``, ``kind = formal``,
  ``run_status = complete``, and the selected update matches the closing record;
* the campaign manifest's encoder ``param_sha256`` is the committed frozen-encoder value;
* the campaign manifest's protocol SHA-256 matches the protocol document on disk;
* the campaign's runner commit is an ancestor of the current HEAD;
* the morphology manifest hash recorded by the campaign equals the one this repository
  computes today.

**Engineering-smoke weights are refused by name and by shape.** The smoke ran eight optimizer
updates; substituting one for a formal checkpoint would silently replace the science with a
warm-up artifact. :data:`REJECTED_ARCHIVES` names the archives that must never be imported,
and the selected-update and hash checks would catch a substitution even if the name changed.

**Two hashes, kept apart** (``phase3d_checkpoints.HASH_SEMANTICS``). ``file_sha256`` is the
serialized ``.pt`` bytes; ``checkpoint_sha256`` is the model state. Both are recorded; only
the second is an identity.
"""

from __future__ import annotations

import glob
import json
import os
import pathlib
import subprocess
import zipfile
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import torch

from seed_world import phase3d_checkpoints as CK
from seed_world import phase3d_config as cfg
from seed_world import stage_b_model as M
from seed_world.encoder_guard import COMMITTED_ENCODER_PARAM_SHA256
from seed_world.manifest import build_morphology_manifest
from seed_world.morphology import PRIMARY_MORPHOLOGY
from seed_world.pipeline import build_perception_pipeline_manifest
from seed_world.provenance import sha256_of

_V0_2_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_REPO_ROOT = os.path.dirname(_V0_2_ROOT)

#: Where imported artifacts land. Git-ignored: the checkpoints are heavy and regenerable from
#: the campaign export, and only their manifests and hashes belong in version control.
LOCAL_ARTIFACT_DIR = os.path.join(
    _V0_2_ROOT, "experiments", cfg.EXPERIMENT_ID, "_local_artifacts")

#: The canonical model-state hashes of the five selected ``v02_binocular`` checkpoints, keyed
#: by the campaign's replicate index. Transcribed from the campaign's selection records and
#: re-verified against them at import; a disagreement is a hard failure, not a warning.
FORMAL_CHECKPOINT_SHA256: Dict[int, str] = {
    0: "fa87740f0ec984de65031182048f45cf6eb9c4ed6a0ebed508b05984d73aaa7b",
    1: "c669425883c767e9ada1ac4c0cca23e4725e767b1ccd9e532cdec06c3b74a713",
    2: "8a863d785f149ad6a95fe1b637020e267f4434fb3cdf96175f72536d8c0a727e",
    3: "30cf3cc04c1dec5a50f6d47d5f6c2b42a46c26b71cf17bb36d4ddcbd7c09743d",
    4: "bcf9d5dddfa880a9b8469842ca349695b19d19d7ff49a38577f22f01ce08ce62",
}

#: The protocol document the campaign ran under, and its frozen hash.
BRIDGE_PROTOCOL_DOC: str = "docs/V0_2_ONLINE_RANDOM_WALK_PROTOCOL.md"
BRIDGE_PROTOCOL_SHA256: str = (
    "44f83b0f39f0284501b2f8aebbc7d8f3436958d36204035dd3f70f836f5f5f21")
BRIDGE_RUNNER_COMMIT: str = "08f47632b1129cbb864012d847f4da37881d3151"

#: Archives that must never be imported, and why. Named so a future operator cannot reach for
#: one by accident when an import fails.
REJECTED_ARCHIVES: Dict[str, str] = {
    "engineering_smoke.zip": ("non-scientific eight-update smoke weights; substituting one "
                              "for a formal checkpoint would replace the science with a "
                              "warm-up artifact"),
    "replicate-0_1(1).zip": "truncated or corrupt duplicate; superseded by the intact copy",
    "replicate-2_3(1).zip": "truncated or corrupt duplicate; superseded by the intact copy",
}

#: Members worth extracting: the binocular checkpoints and their small JSON provenance. The
#: 50 MB per-replicate diagnostics NPZ files and the figures are deliberately left behind.
def _wanted_member(name: str) -> bool:
    if name.endswith("/"):
        return False
    if "/diagnostics/" in name or "/figures/" in name:
        return False
    if name.startswith("replicate-") and "/v01_derived/" in name:
        return False
    return name.endswith((".pt", ".json"))


class ImportError_(RuntimeError):
    """The formal checkpoint import failed verification. Never downgraded to a warning."""


@dataclass(frozen=True)
class ImportedCheckpoint:
    """One verified formal checkpoint, with everything needed to justify trusting it."""

    formal_replicate: int
    selected_update: int
    checkpoint_sha256: str
    file_sha256: str
    absolute_path: str
    relative_path: str
    bytes: int
    parameter_count: int
    attempt_dir: str
    selection_record_sha256: str
    experiment_manifest_sha256: str
    morphology_manifest_sha256: str
    encoder_param_sha256: str
    boundary_censored: bool

    def as_record(self) -> Dict[str, Any]:
        return {k: getattr(self, k) for k in (
            "formal_replicate", "selected_update", "checkpoint_sha256", "file_sha256",
            "relative_path", "bytes", "parameter_count", "attempt_dir",
            "selection_record_sha256", "experiment_manifest_sha256",
            "morphology_manifest_sha256", "encoder_param_sha256", "boundary_censored")}


# ---------------------------------------------------------------------------
# Extraction.
# ---------------------------------------------------------------------------

def extract_archives(archives: Dict[str, str], dest: str = LOCAL_ARTIFACT_DIR
                     ) -> Dict[str, Any]:
    """Extract only the wanted members of an explicit, named archive list.

    ``archives`` maps a label to an absolute path. Anything in :data:`REJECTED_ARCHIVES` is
    refused by basename before it is opened, and every archive's integrity is tested first —
    a truncated zip must fail here rather than halfway through a scientific run.
    """
    os.makedirs(dest, exist_ok=True)
    report: Dict[str, Any] = {}
    for label, path in archives.items():
        base = os.path.basename(path)
        if base in REJECTED_ARCHIVES:
            raise ImportError_(
                f"refusing {base}: {REJECTED_ARCHIVES[base]}")
        if not os.path.isfile(path):
            raise ImportError_(f"archive not found: {path}")
        # A truncated archive is the documented failure mode of the superseded "(1)" exports,
        # so it must surface as an import refusal — not as a raw BadZipFile from deep inside
        # the stdlib, which reads like a bug in the tool rather than a bad input.
        try:
            with zipfile.ZipFile(path) as z:
                bad = z.testzip()
                if bad is not None:
                    raise ImportError_(f"{base} is corrupt; first bad member: {bad}")
                members = [n for n in z.namelist() if _wanted_member(n)]
                out = os.path.join(dest, label)
                for n in members:
                    z.extract(n, out)
        except (zipfile.BadZipFile, zipfile.LargeZipFile, EOFError, OSError) as exc:
            raise ImportError_(
                f"{base} could not be read as a zip archive ({type(exc).__name__}: {exc}); it "
                "is truncated, corrupt, or not an archive. Use the intact export — never a "
                "superseded duplicate.") from exc
        report[label] = {"archive": base, "archive_bytes": os.path.getsize(path),
                         "extracted_members": len(members)}
    return report


# ---------------------------------------------------------------------------
# Campaign-level provenance.
# ---------------------------------------------------------------------------

def _read_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def verify_campaign_identity(root: str = LOCAL_ARTIFACT_DIR,
                             repo_root: str = _REPO_ROOT) -> Dict[str, Any]:
    """Verify the campaign the checkpoints came from is the one this repository knows.

    Four independent anchors, because any one of them alone could be satisfied by a
    coincidence or a copied file: the encoder weights, the protocol document, the code that
    ran, and the body the predictor was trained in.
    """
    manifest_path = os.path.join(root, "campaign", "campaign_manifest.json")
    if not os.path.isfile(manifest_path):
        raise ImportError_(f"campaign manifest not found at {manifest_path}")
    manifest = _read_json(manifest_path)
    identity = manifest.get("identity", manifest)
    problems: List[str] = []

    if identity.get("encoder_param_sha256") != COMMITTED_ENCODER_PARAM_SHA256:
        problems.append(
            f"encoder param_sha256 {identity.get('encoder_param_sha256')} != committed "
            f"{COMMITTED_ENCODER_PARAM_SHA256}")
    if identity.get("protocol_sha256") != BRIDGE_PROTOCOL_SHA256:
        problems.append(f"campaign protocol hash {identity.get('protocol_sha256')} != "
                        f"{BRIDGE_PROTOCOL_SHA256}")
    if identity.get("experiment_id") != cfg.BRIDGE_EXPERIMENT_ID:
        problems.append(f"experiment_id {identity.get('experiment_id')!r}")
    if identity.get("protocol_version") != cfg.BRIDGE_PROTOCOL_VERSION:
        problems.append(f"protocol_version {identity.get('protocol_version')!r}")

    doc = os.path.join(repo_root, BRIDGE_PROTOCOL_DOC)
    on_disk = CK.file_sha256(doc) if os.path.isfile(doc) else None
    if on_disk != BRIDGE_PROTOCOL_SHA256:
        problems.append(f"{BRIDGE_PROTOCOL_DOC} on disk hashes {on_disk}, expected "
                        f"{BRIDGE_PROTOCOL_SHA256}")

    runner = identity.get("runner_commit")
    ancestor = _commit_in_history(runner, repo_root)
    if runner != BRIDGE_RUNNER_COMMIT:
        problems.append(f"runner_commit {runner} != {BRIDGE_RUNNER_COMMIT}")
    if not ancestor:
        problems.append(f"runner commit {runner} is not an ancestor of HEAD")

    if problems:
        raise ImportError_("campaign identity verification failed:\n  - "
                           + "\n  - ".join(problems))
    return {
        "campaign_manifest_sha256": sha256_of(manifest),
        "identity": identity,
        "protocol_document": BRIDGE_PROTOCOL_DOC,
        "protocol_sha256_on_disk": on_disk,
        "runner_commit_in_history": True,
        "encoder_param_sha256": COMMITTED_ENCODER_PARAM_SHA256,
        "anchors_checked": ["encoder weights", "protocol document", "runner commit",
                            "experiment and protocol identity"],
    }


def _commit_in_history(commit: Optional[str], repo_root: str) -> bool:
    if not commit:
        return False
    try:
        out = subprocess.run(["git", "merge-base", "--is-ancestor", commit, "HEAD"],
                             cwd=repo_root, capture_output=True, text=True)
        return out.returncode == 0
    except Exception:                                # noqa: BLE001 - provenance, not logic
        return False


# ---------------------------------------------------------------------------
# Per-checkpoint verification.
# ---------------------------------------------------------------------------

def discover_binocular_checkpoints(root: str = LOCAL_ARTIFACT_DIR) -> Dict[int, str]:
    """Locate exactly the ``v02_binocular`` checkpoints, keyed by campaign replicate.

    Refuses to proceed if a replicate resolves to more than one file: a duplicate would mean
    two attempt directories survived, and choosing between them silently is exactly the kind
    of decision that must not be made by a glob.
    """
    found: Dict[int, List[str]] = {}
    pattern = os.path.join(root, "**", "v02_binocular", "**", "checkpoints", "*.pt")
    for path in sorted(glob.glob(pattern, recursive=True)):
        stem = pathlib.Path(path).stem
        if not stem.startswith("v02_binocular_replicate"):
            continue
        rep = int(stem.replace("v02_binocular_replicate", ""))
        found.setdefault(rep, []).append(path)
    duplicates = {r: p for r, p in found.items() if len(p) > 1}
    if duplicates:
        raise ImportError_(
            f"more than one checkpoint per replicate; refusing to choose: {duplicates}")
    return {r: p[0] for r, p in found.items()}


def verify_checkpoint(path: str, replicate: int) -> ImportedCheckpoint:
    """Verify one checkpoint against its own attempt directory and the expected identity."""
    attempt = pathlib.Path(path).parents[1]
    sel_path = attempt / "online_selection_records.json"
    exp_path = attempt / "online_experiment_manifest.json"
    for p in (sel_path, exp_path):
        if not p.is_file():
            raise ImportError_(f"replicate {replicate}: missing provenance file {p.name}")

    selection = _read_json(str(sel_path))
    runs = selection.get("runs", [])
    if len(runs) != 1:
        raise ImportError_(
            f"replicate {replicate}: selection record holds {len(runs)} runs, expected 1")
    record = runs[0]["content"]

    problems: List[str] = []
    if record.get("arm") != cfg.ARM:
        problems.append(f"arm {record.get('arm')!r} != {cfg.ARM!r}")
    if int(record.get("replicate", -1)) != replicate:
        problems.append(f"record replicate {record.get('replicate')} != {replicate}")
    if record.get("mode") != "formal" or record.get("kind") != "formal":
        problems.append(
            f"mode/kind = {record.get('mode')!r}/{record.get('kind')!r}; engineering-smoke "
            "or non-formal weights are never admissible as f_self")
    if record.get("run_status") != "complete":
        problems.append(f"run_status {record.get('run_status')!r} != 'complete'")

    expected_update = cfg.BRIDGE_SELECTED_UPDATES[cfg.ARM][replicate]
    if int(record.get("selected_step", -1)) != int(expected_update):
        problems.append(
            f"selected_step {record.get('selected_step')} != closing record {expected_update}")

    state = torch.load(path, map_location="cpu", weights_only=True)
    canonical = M.state_dict_sha256(state)
    n_params = int(sum(v.numel() for v in state.values()))
    if canonical != FORMAL_CHECKPOINT_SHA256[replicate]:
        problems.append(f"model-state hash {canonical} != expected "
                        f"{FORMAL_CHECKPOINT_SHA256[replicate]}")
    if record.get("checkpoint_sha256") != canonical:
        problems.append(
            f"the campaign's own record says {record.get('checkpoint_sha256')} but the file "
            f"hashes to {canonical}")
    from seed_world.online_arms import V02BinocularArm
    if n_params != V02BinocularArm.parameter_count:
        problems.append(f"parameter count {n_params} != registered "
                        f"{V02BinocularArm.parameter_count}")

    experiment = _read_json(str(exp_path))["content"]
    morph_now = build_morphology_manifest(PRIMARY_MORPHOLOGY)["manifest_sha256"]
    if experiment.get("morphology_manifest_sha256") != morph_now:
        problems.append(
            f"morphology manifest {experiment.get('morphology_manifest_sha256')} != this "
            f"repository's {morph_now}; the body changed and the checkpoint is not comparable")
    enc = (experiment.get("encoder") or {}).get("param_sha256")
    if enc != COMMITTED_ENCODER_PARAM_SHA256:
        problems.append(f"run encoder param_sha256 {enc} != committed")

    if problems:
        raise ImportError_(
            f"formal checkpoint verification FAILED for replicate {replicate} "
            f"(selected update {expected_update}, expected model-state hash "
            f"{FORMAL_CHECKPOINT_SHA256[replicate]}):\n  - " + "\n  - ".join(problems))

    return ImportedCheckpoint(
        formal_replicate=replicate,
        selected_update=int(record["selected_step"]),
        checkpoint_sha256=canonical,
        file_sha256=CK.file_sha256(path),
        absolute_path=os.path.abspath(path),
        relative_path=os.path.relpath(path, LOCAL_ARTIFACT_DIR).replace("\\", "/"),
        bytes=os.path.getsize(path),
        parameter_count=n_params,
        attempt_dir=attempt.name,
        selection_record_sha256=CK.file_sha256(str(sel_path)),
        experiment_manifest_sha256=_read_json(str(exp_path))["manifest_sha256"],
        morphology_manifest_sha256=morph_now,
        encoder_param_sha256=COMMITTED_ENCODER_PARAM_SHA256,
        boundary_censored=bool(record["selection"]["selection_boundary_censored"]))


def verify_all(root: str = LOCAL_ARTIFACT_DIR) -> List[ImportedCheckpoint]:
    """Verify all five, in replicate order. A single failure stops the import."""
    found = discover_binocular_checkpoints(root)
    missing = sorted(set(FORMAL_CHECKPOINT_SHA256) - set(found))
    if missing:
        raise ImportError_(
            f"missing formal checkpoints for replicate(s) {missing}; a partial import is not "
            "a smaller problem than none, because the checkpoint block is the replicate unit")
    return [verify_checkpoint(found[r], r) for r in sorted(FORMAL_CHECKPOINT_SHA256)]


# ---------------------------------------------------------------------------
# The Phase 3-D checkpoint manifest.
# ---------------------------------------------------------------------------

def to_entries(imported: Sequence[ImportedCheckpoint]) -> List[CK.CheckpointEntry]:
    """Turn verified imports into the manifest-ordered entries the loader consumes."""
    percep = build_perception_pipeline_manifest()["manifest_sha256"]
    return [
        CK.CheckpointEntry(
            block_index=i,
            formal_replicate=c.formal_replicate,
            selected_update=c.selected_update,
            relative_path=c.relative_path,
            checkpoint_sha256=c.checkpoint_sha256,
            file_sha256=c.file_sha256,
            availability=CK.AVAILABILITY_PRESENT,
            encoder_param_sha256=c.encoder_param_sha256,
            morphology_manifest_sha256=c.morphology_manifest_sha256,
            perception_pipeline_manifest_sha256=percep,
            training_manifest_sha256=c.experiment_manifest_sha256,
            selection_record_sha256=c.selection_record_sha256)
        for i, c in enumerate(imported)]


def import_formal_checkpoints(archives: Optional[Dict[str, str]] = None, *,
                              root: str = LOCAL_ARTIFACT_DIR,
                              repo_root: str = _REPO_ROOT,
                              source_commit: str = "UNRECORDED",
                              timestamp: str = "UNRECORDED") -> Dict[str, Any]:
    """The one entry point: extract (optionally), verify everything, emit the manifest."""
    extraction = extract_archives(archives, root) if archives else {}
    campaign = verify_campaign_identity(root, repo_root)
    imported = verify_all(root)
    entries = to_entries(imported)
    CK.assert_provenance_complete(entries)

    manifest = CK.build_checkpoint_manifest(
        entries, source_commit=source_commit, creation_timestamp=timestamp)
    manifest["content"]["import"] = {
        "extraction": extraction,
        "campaign_identity": campaign,
        "imported": [c.as_record() for c in imported],
        "rejected_archives": REJECTED_ARCHIVES,
        "hash_semantics": CK.HASH_SEMANTICS,
        "artifact_root": os.path.relpath(root, _V0_2_ROOT).replace("\\", "/"),
        "artifact_root_is_git_ignored": True,
        "note": ("checkpoint binaries stay out of version control; this manifest plus the "
                 "campaign export archives are sufficient to reproduce the import"),
    }
    manifest["manifest_sha256"] = sha256_of(manifest["content"])
    return {"manifest": manifest, "entries": entries, "imported": imported,
            "campaign": campaign}


__all__ = [
    "LOCAL_ARTIFACT_DIR", "FORMAL_CHECKPOINT_SHA256", "BRIDGE_PROTOCOL_DOC",
    "BRIDGE_PROTOCOL_SHA256", "BRIDGE_RUNNER_COMMIT", "REJECTED_ARCHIVES", "ImportError_",
    "ImportedCheckpoint", "extract_archives", "verify_campaign_identity",
    "discover_binocular_checkpoints", "verify_checkpoint", "verify_all", "to_entries",
    "import_formal_checkpoints",
]
