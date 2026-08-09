"""Phase 3-D campaign artifacts: the tree, the index, the packages, and the one validator.

This module is the **evidence layer** of Phase 3-D. It owns nothing scientific: it decides
where a file lives, what its logical identity is, which export package carries it, and how a
third party — with no access to this machine, this drive, or this session — can reconstruct
the campaign and prove it is the same campaign, byte for byte.

Four commitments shape every function here.

**One logical file, one package.** Heavy per-checkpoint discovery output is separated by
replicate *from the beginning* (``discovery/replicate-NN/`` -> ``discovery_replicate-NN``),
and everything an auditor needs to read the campaign without downloading a single heavy
package — provenance, the engineering smoke, the summaries, the manifest and status — goes to
``audit_bundle``. A file that appeared in two packages would make "the" campaign ambiguous:
two extractions could disagree and both would look authoritative. :func:`package_plan`
asserts disjointness and :func:`reconstruct_campaign` refuses to write the same member twice,
so the invariant is enforced at both ends of the wire.

**Two size checks, on purpose.** The estimate (:func:`estimate_package_bytes`) is cheap,
conservative and runs *before* a single byte is written, so an oversized package is normally
refused without doing any work. The staged check is authoritative: the ZIP is written to a
``.zip.partial`` name, its real on-disk size is measured, and only then is it ``os.replace``-d
into place. The estimate can be wrong in either direction (deflate shrinks payloads; per-member
headers and the package manifest add overhead), so neither check subsumes the other, and
failing either one leaves **no** file behind under the final name.

**Nothing self-referential is indexed.** ``CAMPAIGN_INDEX.json`` cannot list its own hash and
``SHA256SUMS.txt`` is derived from the index, so neither is an index entry — but both are
*carried* inside ``audit_bundle`` as package members, because a reconstructed campaign with no
index is a directory of files nobody can check. Likewise ``PACKAGE_MANIFEST.json`` is written
*into* each ZIP so a package is self-describing, and is deliberately absent from the campaign
index: it is a property of the packaging, not a logical artifact of the campaign.
:func:`reconstruct_campaign` drops it on the way out. ``export/`` is never indexed at all —
packages are derived from the tree, and indexing them would hash a hash of the tree.

**No absolute path ever reaches an artifact.** Every path written into an index, a checksum
file or a package manifest is POSIX-separated and relative to the campaign root, and
:func:`assert_no_secrets` scans the indexed text artifacts for the leaks that would otherwise
travel with an export: drive letters, home directories, and credential-shaped assignments.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import uuid
import zipfile
from dataclasses import dataclass
from typing import Any, Dict, Iterator, List, Optional, Tuple

from seed_world import phase3d_config as cfg
from seed_world.online_campaign import read_json, write_json_atomic
from seed_world.online_records import file_sha256
from seed_world.provenance import sha256_of

# ---------------------------------------------------------------------------
# Fixed names. Every one of them is a constant so no caller ever spells one by hand.
# ---------------------------------------------------------------------------

CAMPAIGN_INDEX_NAME: str = "CAMPAIGN_INDEX.json"
CAMPAIGN_MANIFEST_NAME: str = "campaign_manifest.json"
CAMPAIGN_STATUS_NAME: str = "campaign_status.json"
SHA256SUMS_NAME: str = "SHA256SUMS.txt"

PROVENANCE_DIR: str = "provenance"
ENGINEERING_DIR: str = "engineering"
DISCOVERY_DIR: str = "discovery"
SUMMARIES_DIR: str = "summaries"
EXPORT_DIR: str = "export"

#: One directory per kind of provenance, so a missing kind is visible as an empty directory
#: rather than as an absence nobody notices.
PROVENANCE_SUBDIRS: Tuple[str, ...] = ("protocol", "code_identity", "environment", "encoder",
                                       "morphology", "f_self_checkpoints", "world_dynamics")

SMOKE_SUBDIR: str = "smoke"
FIGURES_SUBDIR: str = "figures"

#: Summary artifacts. The integrity report is JSON; the rest are long-format CSVs so a reader
#: can filter by checkpoint identity, condition and split without re-deriving anything.
INTEGRITY_REPORT_NAME: str = "integrity_report.json"
METRICS_LONG_CSV: str = "metrics_long.csv"
FACTORIAL_CELLS_CSV: str = "factorial_cells.csv"
FACTORIAL_COMPARISON_CSV: str = "factorial_comparison.csv"
CHECKPOINT_BY_CONDITION_CSV: str = "checkpoint_by_condition.csv"
EXPOSURE_AND_COVERAGE_CSV: str = "exposure_and_coverage.csv"
RESETS_CSV: str = "resets.csv"
SUMMARY_CSV_NAMES: Tuple[str, ...] = (METRICS_LONG_CSV, FACTORIAL_CELLS_CSV,
                                      FACTORIAL_COMPARISON_CSV, CHECKPOINT_BY_CONDITION_CSV,
                                      EXPOSURE_AND_COVERAGE_CSV, RESETS_CSV)

#: Written into every ZIP, never into the campaign index (see the module docstring).
PACKAGE_MANIFEST_NAME: str = "PACKAGE_MANIFEST.json"
PACKAGE_SUFFIX: str = ".zip"
PARTIAL_SUFFIX: str = ".partial"

#: The two files that describe the tree and therefore cannot be entries *of* the tree. They
#: still travel inside ``audit_bundle`` as carried members.
SELF_REFERENTIAL_NAMES: Tuple[str, ...] = (CAMPAIGN_INDEX_NAME, SHA256SUMS_NAME)

#: Extensions worth scanning for leaked paths and credentials. Binary artifacts (``.npz``,
#: ``.pt``, ``.png``) are excluded: a regex over compressed bytes reports noise, not secrets.
TEXT_EXTENSIONS: Tuple[str, ...] = (".json", ".csv", ".txt", ".md")

#: A conservative allowance for the package-internal manifest, used by the cheap estimate.
#: Overestimating is safe (it can only refuse early); underestimating is caught by the
#: authoritative staged check.
MANIFEST_ALLOWANCE_BYTES: int = 1024
MANIFEST_ALLOWANCE_PER_MEMBER: int = 256

#: A fixed DOS timestamp for every ZIP member. Without it two packages built from identical
#: bytes would differ by mtime and their SHA-256s would be useless as identity.
ZIP_EPOCH: Tuple[int, int, int, int, int, int] = (1980, 1, 1, 0, 0, 0)


# ---------------------------------------------------------------------------
# Refusals.
# ---------------------------------------------------------------------------

class SecretLeak(RuntimeError):
    """An indexed text artifact carries a machine path or a credential-shaped assignment."""


class ExportTooLarge(RuntimeError):
    """A package would exceed the configured ceiling. Nothing was left under its final name."""


class PackagingError(RuntimeError):
    """Packaging or reconstruction was refused: bad limit, collision, overwrite, traversal."""


class ValidationError(RuntimeError):
    """A campaign failed validation. The full report is attached as ``.report``."""

    def __init__(self, message: str, report: Dict[str, Any]):
        super().__init__(message)
        self.report = report


# ---------------------------------------------------------------------------
# The directory tree.
# ---------------------------------------------------------------------------

def replicate_dir_name(block_index: int) -> str:
    """``replicate-NN`` — zero-padded so lexicographic order is numeric order."""
    return f"replicate-{int(block_index):02d}"


def _schema_version(schema_id: str) -> str:
    """``phase3d-campaign-index-1.0`` -> ``1.0``. The version is derived, never retyped."""
    return schema_id.rsplit("-", 1)[-1]


def create_campaign_tree(root: str, *, n_blocks: int = cfg.CANDIDATE_N_CHECKPOINT_BLOCKS
                         ) -> Dict[str, str]:
    """Create the whole campaign directory structure and return ``logical key -> abs path``.

    The replicate count is the *candidate* checkpoint-block count. It shapes directories only:
    creating a directory commits nothing scientific, and a block that is never run simply
    leaves an empty directory, which is exactly the kind of absence an auditor should see.
    """
    root = os.path.abspath(root)
    layout: Dict[str, str] = {"root": root}

    def add(rel: str) -> None:
        path = os.path.join(root, *rel.split("/"))
        os.makedirs(path, exist_ok=True)
        layout[rel] = path

    os.makedirs(root, exist_ok=True)
    add(PROVENANCE_DIR)
    for sub in PROVENANCE_SUBDIRS:
        add(f"{PROVENANCE_DIR}/{sub}")
    add(ENGINEERING_DIR)
    add(f"{ENGINEERING_DIR}/{SMOKE_SUBDIR}")
    add(DISCOVERY_DIR)
    for block in range(int(n_blocks)):
        rep = replicate_dir_name(block)
        add(f"{DISCOVERY_DIR}/{rep}")
        for branch in cfg.BRANCHES:
            add(f"{DISCOVERY_DIR}/{rep}/{branch}")
    add(SUMMARIES_DIR)
    add(f"{SUMMARIES_DIR}/{FIGURES_SUBDIR}")
    add(EXPORT_DIR)
    return layout


# ---------------------------------------------------------------------------
# Walking and classifying.
# ---------------------------------------------------------------------------

_REPLICATE_RE = re.compile(rf"^{DISCOVERY_DIR}/(replicate-\d{{2}})(?:/|$)")


def iter_campaign_files(root: str, *, include_export: bool = False) -> Iterator[str]:
    """Yield every file under ``root`` as a POSIX path relative to it, ``export/`` pruned.

    Directory entries are sorted so a caller that does not re-sort still gets a stable order.
    """
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        rel_dir = os.path.relpath(dirpath, root).replace(os.sep, "/")
        rel_dir = "" if rel_dir == "." else rel_dir
        if not include_export and (rel_dir == EXPORT_DIR
                                   or rel_dir.startswith(EXPORT_DIR + "/")):
            dirnames[:] = []          # derived packages are not part of the logical campaign
            continue
        for name in sorted(filenames):
            yield f"{rel_dir}/{name}" if rel_dir else name


def classify(relative_path: str) -> Tuple[str, Optional[str], str]:
    """``relative_path`` -> ``(logical_role, replicate, package)``.

    The package split is deliberately coarse and structural: anything under
    ``discovery/replicate-NN/`` is heavy per-checkpoint output and rides in its own package;
    **everything else** — root files, provenance, the engineering smoke, the summaries — rides
    in ``audit_bundle``, so the whole audit path is one download.

    The logical role is the *semantic* identity of the file, independent of where a future
    refactor might move it: the provenance kind for provenance, the file stem for discovery
    output, and the medium for summaries (``summary/csv``, ``summary/json``, ``summary/figure``).
    """
    rel = relative_path.replace("\\", "/").strip("/")
    parts = rel.split("/")
    stem = os.path.splitext(parts[-1])[0]
    ext = os.path.splitext(parts[-1])[1].lower()

    match = _REPLICATE_RE.match(rel)
    if match:
        replicate = match.group(1)
        package = f"{cfg.PACKAGE_REPLICATE_PREFIX}-{replicate.split('-')[1]}"
        return f"{DISCOVERY_DIR}/{stem}", replicate, package

    package = cfg.PACKAGE_AUDIT_BUNDLE
    if len(parts) == 1:
        return f"campaign/{stem}", None, package
    head = parts[0]
    if head == PROVENANCE_DIR:
        return f"{PROVENANCE_DIR}/{parts[1] if len(parts) > 2 else stem}", None, package
    if head == ENGINEERING_DIR:
        return f"{ENGINEERING_DIR}/{parts[1] if len(parts) > 2 else stem}", None, package
    if head == DISCOVERY_DIR:
        # Discovery output that is not under a replicate directory is light by construction.
        return f"{DISCOVERY_DIR}/{stem}", None, package
    if head == SUMMARIES_DIR:
        if len(parts) > 2 and parts[1] == FIGURES_SUBDIR:
            return "summary/figure", None, package
        kind = {".csv": "csv", ".json": "json"}.get(ext, "file")
        return f"summary/{kind}", None, package
    return f"other/{head}", None, package


# ---------------------------------------------------------------------------
# The index.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class IndexEntry:
    """One logical artifact: what it is, where it is, what it hashes to, and who carries it."""

    logical_role: str
    relative_path: str
    bytes: int
    sha256: str
    replicate: Optional[str]
    checkpoint_identity: Optional[Dict[str, Any]]
    split: Optional[str]
    package: str

    def as_record(self) -> Dict[str, Any]:
        """A plain, sorted-key dict — the exact shape that is hashed and written."""
        return dict(sorted({
            "logical_role": self.logical_role,
            "relative_path": self.relative_path,
            "bytes": int(self.bytes),
            "sha256": self.sha256,
            "replicate": self.replicate,
            "checkpoint_identity": self.checkpoint_identity,
            "split": self.split,
            "package": self.package,
        }.items()))


def index_digest(index: Dict[str, Any]) -> str:
    """The recomputable identity of an index: entries plus their per-package counts.

    Deliberately excludes anything session-scoped. Two runs that produce the same files must
    produce the same digest, otherwise the digest could not detect tampering — it would only
    detect *time passing*.
    """
    return sha256_of({
        "schema": index.get("schema"),
        "experiment_id": index.get("experiment_id"),
        "n_entries": index.get("n_entries"),
        "packages": index.get("packages"),
        "entries": index.get("entries"),
    })


def build_campaign_index(root: str, *,
                         checkpoint_identities: Optional[Dict[str, Dict[str, Any]]] = None,
                         splits: Optional[Dict[str, str]] = None,
                         session_id: Optional[str] = None) -> Dict[str, Any]:
    """Enumerate every logical artifact under ``root`` into the campaign index.

    ``checkpoint_identities`` and ``splits`` are optional ``{relative_path: value}`` overlays:
    the file system knows where a file is, but only the producer knows which formally selected
    ``f_self`` checkpoint and which layout split it belongs to, and that identity must stay
    attached to the artifact rather than living in someone's notes.

    A ``split`` naming the sealed confirmatory reserve is refused outright. Phase 3-D may not
    open it, so an artifact claiming it is a bug, not a label.
    """
    root = os.path.abspath(root)
    identities = dict(checkpoint_identities or {})
    split_map = dict(splits or {})

    entries: List[IndexEntry] = []
    for rel in iter_campaign_files(root):
        if rel in SELF_REFERENTIAL_NAMES:
            continue
        abspath = os.path.join(root, *rel.split("/"))
        role, replicate, package = classify(rel)
        split = split_map.get(rel)
        if split is not None:
            if split not in cfg.SPLITS:
                raise ValueError(f"{rel}: unknown split {split!r}; expected one of {cfg.SPLITS}")
            if split in cfg.SEALED_SPLITS:
                raise ValueError(
                    f"{rel}: the {split!r} split is sealed and Phase 3-D may not open it; "
                    "refusing to index an artifact that claims it")
        entries.append(IndexEntry(
            logical_role=role, relative_path=rel, bytes=os.path.getsize(abspath),
            sha256=file_sha256(abspath), replicate=replicate,
            checkpoint_identity=identities.get(rel), split=split, package=package))

    entries.sort(key=lambda e: e.relative_path)
    records = [e.as_record() for e in entries]

    packages: Dict[str, Dict[str, int]] = {}
    for entry in entries:
        bucket = packages.setdefault(entry.package, {"n_entries": 0, "bytes": 0})
        bucket["n_entries"] += 1
        bucket["bytes"] += int(entry.bytes)

    index: Dict[str, Any] = {
        "schema": cfg.SCHEMA_CAMPAIGN_INDEX,
        "schema_version": _schema_version(cfg.SCHEMA_CAMPAIGN_INDEX),
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_status": cfg.PROTOCOL_STATUS,
        "session_id": session_id,
        "n_entries": len(records),
        "packages": dict(sorted(packages.items())),
        "entries": records,
        "not_indexed": {
            "paths": [EXPORT_DIR + "/", *SELF_REFERENTIAL_NAMES, PACKAGE_MANIFEST_NAME],
            "why": ("export packages are derived from this index; the index cannot list its "
                    "own hash; SHA256SUMS.txt is derived from the index; PACKAGE_MANIFEST.json "
                    "is a property of a package, not of the campaign"),
        },
        "paths_are": "POSIX-separated and relative to the campaign root; never absolute",
    }
    index["index_sha256"] = index_digest(index)
    return index


def write_campaign_index(root: str, index: Dict[str, Any]) -> str:
    """Write ``CAMPAIGN_INDEX.json`` deterministically and atomically."""
    return write_json_atomic(os.path.join(os.path.abspath(root), CAMPAIGN_INDEX_NAME), index)


def _write_text_atomic(path: str, text: str) -> str:
    """The ``write_json_atomic`` idiom for plain text: temp file, fsync, ``os.replace``."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = f"{path}.tmp-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)
    return path


def write_sha256sums(root: str, index: Dict[str, Any]) -> str:
    """Write ``SHA256SUMS.txt`` in the standard two-space format, sorted, LF, UTF-8.

    The format is the one ``sha256sum -c`` reads, so verification does not require this
    repository — an auditor with coreutils can check the campaign without running our code.
    """
    lines = [f"{rec['sha256']}  {rec['relative_path']}\n"
             for rec in sorted(index.get("entries", []),
                               key=lambda r: r["relative_path"])]
    return _write_text_atomic(os.path.join(os.path.abspath(root), SHA256SUMS_NAME),
                              "".join(lines))


def parse_sha256sums(path: str) -> Dict[str, str]:
    """Parse a ``SHA256SUMS.txt`` into ``{relative_path: sha256}``.

    Splits on the first double space, which is the format's own separator; campaign paths never
    contain a double space, and a path that did would be rejected as a mismatch rather than
    silently mis-parsed.
    """
    sums: Dict[str, str] = {}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.rstrip("\n")
            if not line:
                continue
            digest, sep, rel = line.partition("  ")
            if not sep:
                raise ValueError(f"malformed SHA256SUMS line: {line!r}")
            sums[rel] = digest
    return sums


# ---------------------------------------------------------------------------
# Secret / private-path scanning.
# ---------------------------------------------------------------------------

#: Ordered ``(name, pattern)`` pairs. Two choices are worth stating explicitly.
#:
#: *Drive letters* require a non-alphanumeric character before them, otherwise every ``https://``
#: in a URL would match ``s:/`` and the scanner would cry wolf on prose.
#:
#: *Credential keys* require an assignment context — the key, then ``:`` or ``=``, then a
#: **non-empty** value. The bare word "secret" in prose ("the confirmatory reserve stays
#: secret") is not a leak and must not be reported as one, or the check gets disabled by the
#: first person it annoys. ``"password": ""`` is likewise not reported: an empty value carries
#: nothing.
SECRET_PATTERNS: Tuple[Tuple[str, "re.Pattern[str]"], ...] = (
    ("windows_absolute_path", re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]")),
    ("posix_home_path", re.compile(r"/home/[^/\s\"',]+/|/Users/[^/\s\"',]+/|/root/")),
    ("credential_assignment", re.compile(
        r"(?i)\b(api[_-]?key|access[_-]?token|secret|password|authorization)\b\"?\s*[:=]\s*"
        r"\"?[^\"\s,}\]]+")),
    ("bearer_token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]+")),
    ("aws_access_key_id", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("private_key_block", re.compile(r"-----BEGIN[A-Za-z ]*PRIVATE KEY")),
)


def assert_no_secrets(root: str, index: Dict[str, Any]) -> Dict[str, Any]:
    """Scan the indexed text artifacts (plus the carried index and checksums) for leaks.

    Raises :class:`SecretLeak` naming the file, the pattern and the offending line as soon as
    one matches: a partial scan that reports the first leak is more useful than a full scan
    nobody reads, and any leak is enough to stop an export.
    """
    root = os.path.abspath(root)
    candidates = [rec["relative_path"] for rec in index.get("entries", [])]
    candidates.extend(SELF_REFERENTIAL_NAMES)

    scanned = 0
    scanned_bytes = 0
    for rel in sorted(set(candidates)):
        if not rel.lower().endswith(TEXT_EXTENSIONS):
            continue
        path = os.path.join(root, *rel.split("/"))
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
        scanned += 1
        scanned_bytes += len(text)
        for name, pattern in SECRET_PATTERNS:
            found = pattern.search(text)
            if found is None:
                continue
            start = text.rfind("\n", 0, found.start()) + 1
            end = text.find("\n", found.end())
            line = text[start:end if end != -1 else len(text)].strip()
            raise SecretLeak(
                f"{rel}: matched {name} ({found.group(0)!r}) in line {line[:200]!r}; "
                "campaign artifacts must carry no machine path and no credential")
    return {
        "ok": True,
        "n_files_scanned": scanned,
        "n_chars_scanned": scanned_bytes,
        "patterns": [name for name, _ in SECRET_PATTERNS],
        "extensions": list(TEXT_EXTENSIONS),
        "note": ("binary artifacts are not scanned; a regex over compressed bytes reports "
                 "noise rather than secrets"),
    }


# ---------------------------------------------------------------------------
# Packaging.
# ---------------------------------------------------------------------------

def package_plan(root: str, index: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """The package assignment: ``package -> {members, carried, n_members, uncompressed_bytes}``.

    ``members`` are indexed logical artifacts. ``carried`` are the two self-referential files
    that ride in ``audit_bundle`` without being index entries. Disjointness across packages is
    asserted here, before any I/O, because a duplicate is a design error and not a runtime
    condition to recover from.
    """
    root = os.path.abspath(root)
    plan: Dict[str, Dict[str, Any]] = {}

    for rec in index.get("entries", []):
        name = rec["package"]
        spec = plan.setdefault(name, {"package": name, "replicate": rec.get("replicate"),
                                      "members": [], "carried": [], "uncompressed_bytes": 0})
        spec["members"].append(rec["relative_path"])
        spec["uncompressed_bytes"] += int(rec["bytes"])

    carried = [name for name in SELF_REFERENTIAL_NAMES
               if os.path.isfile(os.path.join(root, name))]
    if carried:
        audit = plan.setdefault(cfg.PACKAGE_AUDIT_BUNDLE,
                                {"package": cfg.PACKAGE_AUDIT_BUNDLE, "replicate": None,
                                 "members": [], "carried": [], "uncompressed_bytes": 0})
        for name in carried:
            audit["carried"].append(name)
            audit["uncompressed_bytes"] += os.path.getsize(os.path.join(root, name))

    for spec in plan.values():
        spec["members"].sort()
        spec["carried"].sort()
        spec["n_members"] = len(spec["members"]) + len(spec["carried"])
        spec["uncompressed_bytes"] += (MANIFEST_ALLOWANCE_BYTES
                                       + MANIFEST_ALLOWANCE_PER_MEMBER * spec["n_members"])

    _assert_packages_disjoint(plan)
    return dict(sorted(plan.items()))


def _assert_packages_disjoint(plan: Dict[str, Dict[str, Any]]) -> None:
    """No logical artifact may appear in more than one package."""
    owner: Dict[str, str] = {}
    for name, spec in sorted(plan.items()):
        for rel in list(spec["members"]) + list(spec["carried"]):
            if rel in owner:
                raise PackagingError(
                    f"{rel} is assigned to both {owner[rel]!r} and {name!r}; a logical artifact "
                    "must belong to exactly one package or 'the' campaign is ambiguous")
            owner[rel] = name


def estimate_package_bytes(root: str, index: Dict[str, Any]) -> Dict[str, int]:
    """Cheap, conservative uncompressed size per package — the pre-write ceiling check."""
    return {name: int(spec["uncompressed_bytes"])
            for name, spec in package_plan(root, index).items()}


def _zip_info(arcname: str, compresslevel: int) -> zipfile.ZipInfo:
    """A member header with a fixed timestamp, so identical bytes give an identical archive.

    ``compresslevel`` is set on the header because the streaming write path
    (``ZipFile.open(zinfo, "w")``) reads it from the member, not from the archive.
    """
    info = zipfile.ZipInfo(arcname, date_time=ZIP_EPOCH)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    info._compresslevel = compresslevel     # noqa: SLF001 - see docstring
    return info


def _add_file(archive: zipfile.ZipFile, root: str, rel: str, compresslevel: int) -> None:
    source = os.path.join(root, *rel.split("/"))
    with open(source, "rb") as src, archive.open(_zip_info(rel, compresslevel), "w") as dst:
        shutil.copyfileobj(src, dst, 1 << 20)


def _member_records(root: str, index: Dict[str, Any], spec: Dict[str, Any]
                    ) -> List[Dict[str, Any]]:
    """Size and hash for every member, reusing the index where it already knows them."""
    by_path = {rec["relative_path"]: rec for rec in index.get("entries", [])}
    records: List[Dict[str, Any]] = []
    for rel in spec["members"]:
        rec = by_path[rel]
        records.append({"path": rel, "bytes": int(rec["bytes"]), "sha256": rec["sha256"],
                        "carried": False})
    for rel in spec["carried"]:
        path = os.path.join(root, *rel.split("/"))
        records.append({"path": rel, "bytes": os.path.getsize(path),
                        "sha256": file_sha256(path), "carried": True})
    records.sort(key=lambda r: r["path"])
    return records


def build_package_manifest(root: str, index: Dict[str, Any], name: str,
                           spec: Dict[str, Any]) -> Dict[str, Any]:
    """The package-internal manifest that makes a ZIP self-describing.

    It is written *inside* the archive and is never an entry of ``CAMPAIGN_INDEX.json``: it
    describes the packaging, so indexing it would make the index depend on its own packaging.
    """
    members = _member_records(root, index, spec)
    return {
        "schema": "phase3d-package-manifest-1.0",
        "schema_version": "1.0",
        "experiment_id": cfg.EXPERIMENT_ID,
        "package": name,
        "replicate": spec.get("replicate"),
        "campaign_index_sha256": index.get("index_sha256"),
        "n_members": len(members),
        "members": members,
        "carried_note": ("carried members are the campaign index and checksum file; they "
                         "describe the tree and so are not entries of it"),
        "paths_are": "POSIX-separated and relative to the campaign root; never absolute",
    }


def build_packages(root: str, *, index: Optional[Dict[str, Any]] = None,
                   max_bytes: int = cfg.EXPORT_MAX_BYTES_DEFAULT,
                   compresslevel: int = 6, overwrite: bool = False,
                   allow_out_of_band: bool = False) -> Dict[str, Any]:
    """Write ``export/<package>.zip`` for every package, refusing anything oversized.

    ``max_bytes`` must lie in the registered ``[EXPORT_MAX_BYTES_MIN, EXPORT_MAX_BYTES_MAX]``
    band unless ``allow_out_of_band=True`` is passed explicitly. Tests need a tiny ceiling to
    exercise the failure path; production must never reach a tiny ceiling by accident — a typo
    that silently shrank the limit would quietly split or refuse a real campaign.

    Both ceiling checks run: the cheap estimate over uncompressed bytes *before* writing, and
    the authoritative measurement of the staged ``.zip.partial`` *after*. Failing either leaves
    no file under the final name.
    """
    root = os.path.abspath(root)
    max_bytes = int(max_bytes)
    if not allow_out_of_band and not (cfg.EXPORT_MAX_BYTES_MIN <= max_bytes
                                      <= cfg.EXPORT_MAX_BYTES_MAX):
        raise PackagingError(
            f"max_bytes={max_bytes} is outside the registered band "
            f"[{cfg.EXPORT_MAX_BYTES_MIN}, {cfg.EXPORT_MAX_BYTES_MAX}]; pass "
            "allow_out_of_band=True to mean it")

    if index is None:
        index = read_json(os.path.join(root, CAMPAIGN_INDEX_NAME)) or build_campaign_index(root)

    plan = package_plan(root, index)
    if not plan:
        raise PackagingError(f"nothing to package under {os.path.basename(root)!r}")

    export_dir = os.path.join(root, EXPORT_DIR)
    os.makedirs(export_dir, exist_ok=True)

    # Preflight every package before writing any of them, so a refusal that is knowable up
    # front never leaves a half-exported directory behind.
    estimates = estimate_package_bytes(root, index)
    for name, spec in plan.items():
        target = os.path.join(export_dir, f"{name}{PACKAGE_SUFFIX}")
        if os.path.exists(target) and not overwrite:
            raise PackagingError(
                f"{name}{PACKAGE_SUFFIX} already exists in {EXPORT_DIR}/; pass overwrite=True "
                "to replace it. A suffixed duplicate is never invented: two packages with "
                "confusable names are worse than a refusal")
        estimated = int(estimates.get(name, spec["uncompressed_bytes"]))
        if estimated > max_bytes:
            raise ExportTooLarge(
                f"package {name!r} is an estimated {estimated} bytes uncompressed, over the "
                f"{max_bytes}-byte limit; nothing was written")

    results: Dict[str, Dict[str, Any]] = {}
    for name, spec in plan.items():
        results[name] = _write_one_package(root, export_dir, name, spec, index,
                                           max_bytes=max_bytes, compresslevel=compresslevel)

    return {
        "packages": results,
        "max_bytes": max_bytes,
        "total_bytes": sum(r["bytes"] for r in results.values()),
        "n_packages": len(results),
        "index_sha256": index.get("index_sha256"),
    }


def _write_one_package(root: str, export_dir: str, name: str, spec: Dict[str, Any],
                       index: Dict[str, Any], *, max_bytes: int,
                       compresslevel: int) -> Dict[str, Any]:
    """Stage one ZIP, measure it, and only then move it into place."""
    target = os.path.join(export_dir, f"{name}{PACKAGE_SUFFIX}")
    partial = target + PARTIAL_SUFFIX
    manifest = build_package_manifest(root, index, name, spec)

    try:
        with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED,
                             compresslevel=compresslevel) as archive:
            for rel in spec["members"]:
                _add_file(archive, root, rel, compresslevel)
            for rel in spec["carried"]:
                _add_file(archive, root, rel, compresslevel)
            archive.writestr(_zip_info(PACKAGE_MANIFEST_NAME, compresslevel),
                             _manifest_bytes(manifest))
        staged = os.path.getsize(partial)
        if staged > max_bytes:
            raise ExportTooLarge(
                f"package {name!r} measured {staged} bytes on disk, over the {max_bytes}-byte "
                "limit; the staged partial was deleted and no package was written")
        os.replace(partial, target)
    except BaseException:
        # A partial is evidence of nothing: it is neither a valid package nor a readable
        # campaign. Removing it is what keeps "the file exists" a usable signal.
        if os.path.exists(partial):
            os.remove(partial)
        raise

    return {"path": f"{EXPORT_DIR}/{name}{PACKAGE_SUFFIX}", "bytes": os.path.getsize(target),
            "n_members": int(spec["n_members"]), "sha256": file_sha256(target)}


def _manifest_bytes(manifest: Dict[str, Any]) -> bytes:
    """Deterministic bytes for the package manifest — the ``write_json_atomic`` formatting."""
    return (json.dumps(manifest, indent=1, sort_keys=True) + "\n").encode("utf-8")


# ---------------------------------------------------------------------------
# Reconstruction.
# ---------------------------------------------------------------------------

def _assert_safe_member(member: str, package: str) -> str:
    """Refuse absolute members and traversal. A package is untrusted input, always."""
    norm = member.replace("\\", "/")
    parts = norm.split("/")
    unsafe = (norm.startswith("/")
              or re.match(r"^[A-Za-z]:", norm) is not None
              or any(part in ("", ".", "..") for part in parts))
    if unsafe:
        raise PackagingError(
            f"{package}: member {member!r} escapes the destination directory; refusing to "
            "extract a package that writes outside the campaign root")
    return norm


def reconstruct_campaign(export_dir: str, dest: str) -> Dict[str, Any]:
    """Extract every ``*.zip`` in ``export_dir`` into ``dest`` and report what came from where.

    The package-internal ``PACKAGE_MANIFEST.json`` is dropped: it describes a package, and the
    reconstructed tree is a campaign, not a package. A member that appears in two packages is
    refused rather than silently resolved — two packages disagreeing about one file is exactly
    the ambiguity the one-file-one-package rule exists to prevent.
    """
    export_dir = os.path.abspath(export_dir)
    dest = os.path.abspath(dest)
    if not os.path.isdir(export_dir):
        raise PackagingError(f"no export directory at {os.path.basename(export_dir)!r}")
    names = sorted(n for n in os.listdir(export_dir) if n.endswith(PACKAGE_SUFFIX))
    if not names:
        raise PackagingError(f"no {PACKAGE_SUFFIX} packages in {os.path.basename(export_dir)!r}")

    os.makedirs(dest, exist_ok=True)
    seen: Dict[str, str] = {}
    packages: Dict[str, Dict[str, Any]] = {}
    dropped: List[str] = []

    for zip_name in names:
        package = zip_name[: -len(PACKAGE_SUFFIX)]
        written: List[str] = []
        with zipfile.ZipFile(os.path.join(export_dir, zip_name)) as archive:
            for member in archive.namelist():
                if member.endswith("/"):
                    continue
                rel = _assert_safe_member(member, package)
                if rel == PACKAGE_MANIFEST_NAME:
                    dropped.append(f"{package}/{rel}")
                    continue
                if rel in seen:
                    raise PackagingError(
                        f"{rel} is present in both {seen[rel]!r} and {package!r}; a logical "
                        "artifact must be carried by exactly one package")
                seen[rel] = package
                out_path = os.path.join(dest, *rel.split("/"))
                os.makedirs(os.path.dirname(out_path), exist_ok=True)
                with archive.open(member) as src, open(out_path, "wb") as dst:
                    shutil.copyfileobj(src, dst, 1 << 20)
                written.append(rel)
        packages[package] = {"n_members": len(written), "members": sorted(written)}

    return {
        "n_packages": len(packages),
        "n_files": len(seen),
        "packages": packages,
        "dropped_package_manifests": sorted(dropped),
        "note": ("package manifests are dropped: they describe a package, not the campaign"),
    }


# ---------------------------------------------------------------------------
# The one-command validator.
# ---------------------------------------------------------------------------

def validate_campaign(root: str, *, strict: bool = True) -> Dict[str, Any]:
    """Check a campaign directory against its own index. One command, typed errors.

    Detects, and reports separately: a missing or unreadable index; an index whose
    ``index_sha256`` does not recompute; duplicate entries and duplicate package assignments;
    missing artifacts; byte-size mismatches; SHA-256 mismatches; files present on disk but
    absent from the index; and a ``SHA256SUMS.txt`` that disagrees with the index.

    Every kind is reported rather than the first one raised, because "what is wrong with this
    campaign" is the question an auditor asks, not "what is the first thing that is wrong".
    """
    root = os.path.abspath(root)
    errors: List[Dict[str, Any]] = []
    index = read_json(os.path.join(root, CAMPAIGN_INDEX_NAME))
    if index is None:
        return _finish_validation(
            [{"kind": "index_missing", "path": CAMPAIGN_INDEX_NAME,
              "detail": "the campaign index is absent or unreadable"}],
            n_entries=0, checked={"index_present": False}, strict=strict)

    entries = index.get("entries") or []
    by_path: Dict[str, Dict[str, Any]] = {}
    for rec in entries:
        rel = rec.get("relative_path")
        previous = by_path.get(rel)
        if previous is None:
            by_path[rel] = rec
            continue
        if previous.get("package") != rec.get("package"):
            errors.append({"kind": "duplicate_package", "path": rel,
                           "detail": (f"assigned to both {previous.get('package')!r} and "
                                      f"{rec.get('package')!r}")})
        else:
            errors.append({"kind": "duplicate_entry", "path": rel,
                           "detail": "the same relative path is indexed more than once"})

    bytes_indexed = 0
    for rel, rec in sorted(by_path.items()):
        path = os.path.join(root, *rel.split("/"))
        if not os.path.isfile(path):
            errors.append({"kind": "missing", "path": rel,
                           "detail": "indexed artifact is not present on disk"})
            continue
        size = os.path.getsize(path)
        bytes_indexed += size
        if size != int(rec.get("bytes", -1)):
            errors.append({"kind": "size_mismatch", "path": rel,
                           "detail": f"indexed {rec.get('bytes')} bytes, found {size}"})
        digest = file_sha256(path)
        if digest != rec.get("sha256"):
            errors.append({"kind": "modified", "path": rel,
                           "detail": (f"sha256 {digest[:16]}... does not match indexed "
                                      f"{str(rec.get('sha256'))[:16]}...")})

    on_disk = [rel for rel in iter_campaign_files(root) if rel not in SELF_REFERENTIAL_NAMES]
    for rel in on_disk:
        if rel not in by_path:
            errors.append({"kind": "unindexed", "path": rel,
                           "detail": "file present on disk but absent from the campaign index"})

    recomputed = index_digest(index)
    index_ok = recomputed == index.get("index_sha256")
    if not index_ok:
        errors.append({"kind": "index_sha256_mismatch", "path": CAMPAIGN_INDEX_NAME,
                       "detail": (f"recomputed {recomputed[:16]}... but the index records "
                                  f"{str(index.get('index_sha256'))[:16]}...")})

    sums_path = os.path.join(root, SHA256SUMS_NAME)
    sums_ok = True
    if not os.path.isfile(sums_path):
        sums_ok = False
        errors.append({"kind": "sha256sums_missing", "path": SHA256SUMS_NAME,
                       "detail": "the checksum file that mirrors the index is absent"})
    else:
        try:
            sums = parse_sha256sums(sums_path)
        except (OSError, ValueError) as exc:
            sums, sums_ok = {}, False
            errors.append({"kind": "sha256sums_mismatch", "path": SHA256SUMS_NAME,
                           "detail": f"unreadable checksum file: {exc}"})
        for rel, rec in sorted(by_path.items()):
            if rel not in sums:
                sums_ok = False
                errors.append({"kind": "sha256sums_mismatch", "path": rel,
                               "detail": "indexed artifact is absent from SHA256SUMS.txt"})
            elif sums[rel] != rec.get("sha256"):
                sums_ok = False
                errors.append({"kind": "sha256sums_mismatch", "path": rel,
                               "detail": "SHA256SUMS.txt disagrees with the index"})
        for rel in sorted(set(sums) - set(by_path)):
            sums_ok = False
            errors.append({"kind": "sha256sums_mismatch", "path": rel,
                           "detail": "SHA256SUMS.txt lists a path the index does not"})

    checked = {
        "index_present": True,
        "index_sha256_ok": index_ok,
        "sha256sums_ok": sums_ok,
        "n_indexed": len(by_path),
        "n_index_records": len(entries),
        "n_files_on_disk": len(on_disk),
        "bytes_indexed": bytes_indexed,
        "packages": index.get("packages", {}),
        "excluded_from_disk_scan": [EXPORT_DIR + "/", *SELF_REFERENTIAL_NAMES],
    }
    return _finish_validation(errors, n_entries=len(by_path), checked=checked, strict=strict)


def _finish_validation(errors: List[Dict[str, Any]], *, n_entries: int,
                       checked: Dict[str, Any], strict: bool) -> Dict[str, Any]:
    errors.sort(key=lambda e: (e["kind"], str(e["path"])))
    report = {
        "schema": cfg.SCHEMA_INTEGRITY_REPORT,
        "schema_version": _schema_version(cfg.SCHEMA_INTEGRITY_REPORT),
        "experiment_id": cfg.EXPERIMENT_ID,
        "ok": not errors,
        "n_entries": int(n_entries),
        "n_errors": len(errors),
        "errors": errors,
        "error_kinds": sorted({e["kind"] for e in errors}),
        "checked": checked,
    }
    if strict and errors:
        kinds = ", ".join(report["error_kinds"])
        raise ValidationError(
            f"campaign validation failed with {len(errors)} problem(s) [{kinds}]", report)
    return report


def validate_reconstructed(export_dir: str, dest: str, *, strict: bool = True) -> Dict[str, Any]:
    """Reconstruct a campaign from its packages and validate the result in one call.

    This is the check a third party runs: it proves the *packages* are sufficient, which is a
    stronger statement than proving the original directory is intact.
    """
    reconstruction = reconstruct_campaign(export_dir, dest)
    report = validate_campaign(dest, strict=False)
    report["reconstruction"] = reconstruction
    if strict and not report["ok"]:
        kinds = ", ".join(report["error_kinds"])
        raise ValidationError(
            f"reconstructed campaign failed validation with {report['n_errors']} problem(s) "
            f"[{kinds}]", report)
    return report


__all__ = [
    "CAMPAIGN_INDEX_NAME", "CAMPAIGN_MANIFEST_NAME", "CAMPAIGN_STATUS_NAME", "SHA256SUMS_NAME",
    "PROVENANCE_DIR", "ENGINEERING_DIR", "DISCOVERY_DIR", "SUMMARIES_DIR", "EXPORT_DIR",
    "PROVENANCE_SUBDIRS", "SMOKE_SUBDIR", "FIGURES_SUBDIR",
    "INTEGRITY_REPORT_NAME", "METRICS_LONG_CSV", "FACTORIAL_CELLS_CSV",
    "FACTORIAL_COMPARISON_CSV", "CHECKPOINT_BY_CONDITION_CSV", "EXPOSURE_AND_COVERAGE_CSV",
    "RESETS_CSV", "SUMMARY_CSV_NAMES",
    "PACKAGE_MANIFEST_NAME", "PACKAGE_SUFFIX", "PARTIAL_SUFFIX", "SELF_REFERENTIAL_NAMES",
    "TEXT_EXTENSIONS", "SECRET_PATTERNS", "ZIP_EPOCH",
    "SecretLeak", "ExportTooLarge", "PackagingError", "ValidationError",
    "replicate_dir_name", "create_campaign_tree", "iter_campaign_files", "classify",
    "IndexEntry", "index_digest", "build_campaign_index", "write_campaign_index",
    "write_sha256sums", "parse_sha256sums", "assert_no_secrets",
    "package_plan", "estimate_package_bytes", "build_package_manifest", "build_packages",
    "reconstruct_campaign", "validate_campaign", "validate_reconstructed",
]
