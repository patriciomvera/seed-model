"""Phase 3-D artifact layer — tree, index, packaging, reconstruction, validation.

Engineering gates only. Nothing here loads the encoder, torch weights, or any real campaign
data: the artifacts are synthetic text files whose *only* job is to have paths, sizes and
hashes. That is deliberate — this module's contract is about identity and containment, and a
contract that can only be tested with 400 MB of real data is a contract nobody tests.

What these tests protect, in one sentence: an auditor who receives the export packages and
nothing else can rebuild the campaign, prove it is the same campaign, and be told loudly if it
is not.
"""

from __future__ import annotations

import os
import zipfile

import pytest

from seed_world import phase3d_artifacts as A
from seed_world import phase3d_config as cfg

# ======================================================================
# A synthetic campaign
# ======================================================================

N_BLOCKS = 2


def _write_text(root: str, rel: str, text: str) -> str:
    """Write one synthetic artifact at a POSIX-relative path. Returns the relative path."""
    path = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return rel


def build_synthetic_campaign(root: str, *, n_blocks: int = N_BLOCKS):
    """Populate a full campaign tree and return ``(index, discovery_paths)``.

    Every file carries only relative paths and prose, so a clean campaign is genuinely clean
    and :func:`assert_no_secrets` passing means something.
    """
    A.create_campaign_tree(root, n_blocks=n_blocks)

    _write_text(root, A.CAMPAIGN_MANIFEST_NAME,
                '{\n "experiment_id": "%s",\n "note": "the confirmatory reserve stays secret '
                'and sealed until its own protocol is frozen"\n}\n' % cfg.EXPERIMENT_ID)
    _write_text(root, A.CAMPAIGN_STATUS_NAME,
                '{\n "campaign_state": "complete",\n "n_blocks": %d\n}\n' % n_blocks)

    for sub in A.PROVENANCE_SUBDIRS:
        _write_text(root, f"{A.PROVENANCE_DIR}/{sub}/{sub}.json",
                    '{\n "kind": "%s",\n "recorded": true\n}\n' % sub)
    _write_text(root, f"{A.ENGINEERING_DIR}/{A.SMOKE_SUBDIR}/smoke_record.json",
                '{\n "kind": "%s",\n "marker": "%s"\n}\n'
                % (cfg.SMOKE_RECORD_KIND, cfg.SMOKE_MARKER))

    identities = {}
    splits = {f"{A.ENGINEERING_DIR}/{A.SMOKE_SUBDIR}/smoke_record.json": cfg.SPLIT_CALIBRATION}
    discovery_paths = []
    for block in range(n_blocks):
        rep = A.replicate_dir_name(block)
        update = cfg.BRIDGE_SELECTED_UPDATES[cfg.ARM][block]
        identity = {"formal_replicate": block, "selected_update": int(update),
                    "checkpoint_sha256": f"{block:064d}"}
        for branch in cfg.BRANCHES:
            for name, body in (("factorial_cells.csv", "cell,E\nE_SC,0.1\nE_SS,0.2\n"),
                               ("transitions.json", '{\n "n_transitions": %d\n}\n' % (32 + block))):
                rel = f"{A.DISCOVERY_DIR}/{rep}/{branch}/{name}"
                _write_text(root, rel, f"# {rep} {branch}\n{body}")
                identities[rel] = identity
                splits[rel] = cfg.SPLIT_DISCOVERY
                discovery_paths.append(rel)

    _write_text(root, f"{A.SUMMARIES_DIR}/{A.INTEGRITY_REPORT_NAME}",
                '{\n "ok": true\n}\n')
    for name in A.SUMMARY_CSV_NAMES:
        _write_text(root, f"{A.SUMMARIES_DIR}/{name}", f"column_a,column_b\n{name},1\n")
    _write_text(root, f"{A.SUMMARIES_DIR}/{A.FIGURES_SUBDIR}/delta_world.txt",
                "placeholder figure payload\n")

    index = A.build_campaign_index(root, checkpoint_identities=identities, splits=splits,
                                   session_id="pytest")
    A.write_campaign_index(root, index)
    A.write_sha256sums(root, index)
    return index, discovery_paths


@pytest.fixture
def campaign(tmp_path):
    """A populated, indexed, checksummed campaign root. Returns ``(root, index)``."""
    root = str(tmp_path / "campaign")
    index, _ = build_synthetic_campaign(root)
    return root, index


def _export_names(root: str):
    export_dir = os.path.join(root, A.EXPORT_DIR)
    return sorted(os.listdir(export_dir)) if os.path.isdir(export_dir) else []


def _rewrite_index(root: str, index) -> None:
    """Re-seal a hand-edited index so a test can isolate the error it planted."""
    index["index_sha256"] = A.index_digest(index)
    A.write_campaign_index(root, index)
    A.write_sha256sums(root, index)


# ======================================================================
# The directory tree
# ======================================================================

def test_create_campaign_tree_creates_the_whole_required_structure(tmp_path):
    """Protects the fixed layout: a campaign that writes to an ad-hoc directory is unauditable."""
    root = str(tmp_path / "tree")
    layout = A.create_campaign_tree(root)

    expected = [A.PROVENANCE_DIR, A.ENGINEERING_DIR, f"{A.ENGINEERING_DIR}/{A.SMOKE_SUBDIR}",
                A.DISCOVERY_DIR, A.SUMMARIES_DIR, f"{A.SUMMARIES_DIR}/{A.FIGURES_SUBDIR}",
                A.EXPORT_DIR]
    expected += [f"{A.PROVENANCE_DIR}/{sub}" for sub in A.PROVENANCE_SUBDIRS]
    for block in range(cfg.CANDIDATE_N_CHECKPOINT_BLOCKS):
        rep = A.replicate_dir_name(block)
        expected.append(f"{A.DISCOVERY_DIR}/{rep}")
        expected += [f"{A.DISCOVERY_DIR}/{rep}/{branch}" for branch in cfg.BRANCHES]

    for rel in expected:
        assert rel in layout, f"{rel} missing from the returned layout map"
        assert os.path.isdir(os.path.join(root, *rel.split("/"))), f"{rel} was not created"
    assert os.path.isdir(layout["root"])


def test_replicate_dir_name_is_zero_padded(tmp_path):
    """Protects lexicographic order equalling numeric order for ten or more checkpoint blocks."""
    assert A.replicate_dir_name(0) == "replicate-00"
    assert A.replicate_dir_name(11) == "replicate-11"
    names = [A.replicate_dir_name(i) for i in range(12)]
    assert names == sorted(names)


# ======================================================================
# The index
# ======================================================================

def test_index_enumerates_every_logical_file_with_every_field(campaign):
    """Protects the index as the complete inventory: every file, fully identified."""
    root, index = campaign
    on_disk = {rel for rel in A.iter_campaign_files(root)
               if rel not in A.SELF_REFERENTIAL_NAMES}
    indexed = {rec["relative_path"] for rec in index["entries"]}
    assert indexed == on_disk, "the index and the tree must enumerate the same files"
    assert index["n_entries"] == len(index["entries"]) > 0
    assert index["schema"] == cfg.SCHEMA_CAMPAIGN_INDEX
    assert index["experiment_id"] == cfg.EXPERIMENT_ID
    assert index["index_sha256"] == A.index_digest(index)

    for rec in index["entries"]:
        assert rec["logical_role"], rec
        assert "\\" not in rec["relative_path"] and not os.path.isabs(rec["relative_path"])
        assert rec["bytes"] > 0
        assert len(rec["sha256"]) == 64
        assert rec["package"]
        assert rec["split"] in (None, *cfg.SPLITS)

    discovery = [r for r in index["entries"]
                 if r["relative_path"].startswith(f"{A.DISCOVERY_DIR}/replicate-")]
    assert discovery, "the synthetic campaign must exercise heavy per-replicate output"
    for rec in discovery:
        assert rec["replicate"] == rec["relative_path"].split("/")[1]
        assert rec["split"] == cfg.SPLIT_DISCOVERY
        identity = rec["checkpoint_identity"]
        assert identity is not None and set(identity) == {
            "formal_replicate", "selected_update", "checkpoint_sha256"}

    roles = {rec["logical_role"] for rec in index["entries"]}
    assert f"{A.PROVENANCE_DIR}/encoder" in roles
    assert "summary/csv" in roles and "summary/figure" in roles
    assert f"{A.ENGINEERING_DIR}/{A.SMOKE_SUBDIR}" in roles

    packages = index["packages"]
    assert set(packages) == {rec["package"] for rec in index["entries"]}
    assert sum(p["n_entries"] for p in packages.values()) == index["n_entries"]


def test_export_and_self_referential_files_are_never_indexed(campaign):
    """Protects against hashing a hash: packages and the index itself are not logical files."""
    root, _ = campaign
    A.build_packages(root)
    assert any(n.endswith(A.PACKAGE_SUFFIX) for n in _export_names(root))

    reindexed = A.build_campaign_index(root)
    paths = {rec["relative_path"] for rec in reindexed["entries"]}
    assert not any(p.startswith(A.EXPORT_DIR + "/") for p in paths), "export/ must never index"
    assert A.CAMPAIGN_INDEX_NAME not in paths
    assert A.SHA256SUMS_NAME not in paths
    assert A.PACKAGE_MANIFEST_NAME not in {p.split("/")[-1] for p in paths}


def test_classify_routes_heavy_output_by_replicate_and_everything_else_to_the_audit_bundle():
    """Protects the coarse split: one heavy package per checkpoint block, one audit path."""
    role, replicate, package = A.classify("discovery/replicate-01/moving/factorial_cells.csv")
    assert (role, replicate, package) == ("discovery/factorial_cells", "replicate-01",
                                          "discovery_replicate-01")
    for rel in (A.CAMPAIGN_MANIFEST_NAME, "provenance/encoder/encoder_manifest.json",
                "engineering/smoke/smoke_record.json", "summaries/metrics_long.csv",
                "summaries/figures/fig.txt"):
        assert A.classify(rel)[2] == cfg.PACKAGE_AUDIT_BUNDLE, rel
        assert A.classify(rel)[1] is None, rel


def test_index_refuses_an_artifact_that_claims_the_sealed_confirmatory_split(tmp_path):
    """Protects the confirmatory firewall: Phase 3-D may not label output with a sealed split."""
    root = str(tmp_path / "sealed")
    A.create_campaign_tree(root, n_blocks=1)
    rel = _write_text(root, f"{A.SUMMARIES_DIR}/{A.METRICS_LONG_CSV}", "a,b\n1,2\n")
    with pytest.raises(ValueError, match="sealed"):
        A.build_campaign_index(root, splits={rel: cfg.SPLIT_CONFIRMATORY})


# ======================================================================
# Checksums
# ======================================================================

def test_sha256sums_round_trips_and_disagreement_is_detected(campaign):
    """Protects the coreutils-readable checksum file as a real second opinion on the index."""
    root, index = campaign
    sums_path = os.path.join(root, A.SHA256SUMS_NAME)
    with open(sums_path, "rb") as handle:
        raw = handle.read()
    assert b"\r\n" not in raw, "LF newlines only"

    parsed = A.parse_sha256sums(sums_path)
    assert parsed == {rec["relative_path"]: rec["sha256"] for rec in index["entries"]}
    assert list(parsed) == sorted(parsed), "sorted by path"
    assert A.validate_campaign(root, strict=False)["ok"] is True

    victim = index["entries"][0]["relative_path"]
    corrupted = "".join(f"{'0' * 64}  {path}\n" if path == victim else f"{sha}  {path}\n"
                        for path, sha in sorted(parsed.items()))
    with open(sums_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(corrupted)

    report = A.validate_campaign(root, strict=False)
    assert report["ok"] is False
    assert any(e["kind"] == "sha256sums_mismatch" and e["path"] == victim
               for e in report["errors"]), report["errors"]


# ======================================================================
# Secret / private-path scanning
# ======================================================================

def test_assert_no_secrets_passes_on_clean_prose_containing_the_word_secret(campaign):
    """Protects the scanner's usefulness: a check that fires on prose gets switched off."""
    root, index = campaign
    manifest = os.path.join(root, A.CAMPAIGN_MANIFEST_NAME)
    with open(manifest, encoding="utf-8") as handle:
        assert "secret" in handle.read(), "the fixture must actually contain the word"
    summary = A.assert_no_secrets(root, index)
    assert summary["ok"] is True and summary["n_files_scanned"] > 0


def test_assert_no_secrets_raises_on_a_windows_absolute_path(campaign):
    """Protects against exporting a machine path, which is private and unreproducible."""
    root, _ = campaign
    _write_text(root, f"{A.SUMMARIES_DIR}/leak.txt",
                "source drive was C:\\campaigns\\phase3d\\run-1\\out.json\n")
    index = A.build_campaign_index(root)
    with pytest.raises(A.SecretLeak, match="windows_absolute_path"):
        A.assert_no_secrets(root, index)


def test_assert_no_secrets_raises_on_a_credential_assignment(campaign):
    """Protects against a credential riding along inside an exported provenance record."""
    root, _ = campaign
    _write_text(root, f"{A.PROVENANCE_DIR}/environment/creds.json",
                '{\n "api_key": "sk-not-a-real-key-0001"\n}\n')
    index = A.build_campaign_index(root)
    with pytest.raises(A.SecretLeak, match="credential_assignment"):
        A.assert_no_secrets(root, index)


def test_assert_no_secrets_raises_on_a_posix_home_path(campaign):
    """Protects against exporting a user's home directory, which names a person."""
    root, _ = campaign
    _write_text(root, f"{A.SUMMARIES_DIR}/leak2.txt", "wrote /home/someuser/campaign/out.json\n")
    index = A.build_campaign_index(root)
    with pytest.raises(A.SecretLeak, match="posix_home_path"):
        A.assert_no_secrets(root, index)


# ======================================================================
# Packaging
# ======================================================================

def test_no_logical_file_appears_in_more_than_one_package(campaign):
    """Protects the one-file-one-package rule: two copies make 'the' campaign ambiguous."""
    root, index = campaign
    result = A.build_packages(root)
    assert set(result["packages"]) == set(A.package_plan(root, index))

    owner = {}
    for name in result["packages"]:
        with zipfile.ZipFile(os.path.join(root, A.EXPORT_DIR, f"{name}{A.PACKAGE_SUFFIX}")) as zf:
            for member in zf.namelist():
                if member == A.PACKAGE_MANIFEST_NAME:
                    continue
                assert member not in owner, (
                    f"{member} is carried by both {owner.get(member)} and {name}")
                owner[member] = name

    indexed = {rec["relative_path"] for rec in index["entries"]}
    assert indexed <= set(owner), "every indexed artifact must be carried by some package"
    assert set(owner) - indexed == set(A.SELF_REFERENTIAL_NAMES), (
        "only the two self-referential files ride along unindexed")


def test_heavy_artifacts_are_separated_by_replicate_from_the_beginning(campaign):
    """Protects per-checkpoint separation: replicate-01 output lands in its package and nowhere else."""
    root, _ = campaign
    A.build_packages(root)
    export_dir = os.path.join(root, A.EXPORT_DIR)
    target = f"{cfg.PACKAGE_REPLICATE_PREFIX}-01"
    prefix = f"{A.DISCOVERY_DIR}/replicate-01/"

    members = {}
    for name in sorted(os.listdir(export_dir)):
        if not name.endswith(A.PACKAGE_SUFFIX):
            continue
        with zipfile.ZipFile(os.path.join(export_dir, name)) as zf:
            members[name[: -len(A.PACKAGE_SUFFIX)]] = set(zf.namelist())

    assert f"{target}{A.PACKAGE_SUFFIX}" in os.listdir(export_dir)
    heavy = {m for m in members[target] if m.startswith(prefix)}
    assert heavy, "the replicate package must actually carry its own output"
    assert members[target] - {A.PACKAGE_MANIFEST_NAME} == heavy, (
        "a replicate package carries only its own replicate")
    for other, contents in members.items():
        if other == target:
            continue
        assert not any(m.startswith(prefix) for m in contents), (
            f"{other} leaked replicate-01 output")


def test_each_package_carries_a_self_describing_manifest(campaign):
    """Protects a package's ability to be checked without the campaign it came from."""
    import json

    root, index = campaign
    A.build_packages(root)
    for name in A.package_plan(root, index):
        path = os.path.join(root, A.EXPORT_DIR, f"{name}{A.PACKAGE_SUFFIX}")
        with zipfile.ZipFile(path) as zf:
            manifest = json.loads(zf.read(A.PACKAGE_MANIFEST_NAME).decode("utf-8"))
            members = {m for m in zf.namelist() if m != A.PACKAGE_MANIFEST_NAME}
        assert manifest["package"] == name
        assert manifest["campaign_index_sha256"] == index["index_sha256"]
        assert {m["path"] for m in manifest["members"]} == members
        assert manifest["n_members"] == len(members)
        for member in manifest["members"]:
            assert len(member["sha256"]) == 64 and member["bytes"] > 0


def test_export_refuses_and_leaves_nothing_behind_when_a_package_exceeds_the_ceiling(campaign):
    """Protects the pre-write ceiling check: an oversized package is refused before any I/O."""
    root, _ = campaign
    with pytest.raises(A.ExportTooLarge, match=cfg.PACKAGE_AUDIT_BUNDLE):
        A.build_packages(root, max_bytes=1024, allow_out_of_band=True)
    leftovers = _export_names(root)
    assert not [n for n in leftovers if n.endswith(A.PACKAGE_SUFFIX)], leftovers
    assert not [n for n in leftovers if n.endswith(A.PARTIAL_SUFFIX)], leftovers


def test_staged_package_check_deletes_the_partial_when_the_written_zip_is_too_large(
        campaign, monkeypatch):
    """Protects the authoritative on-disk check: the cheap estimate can under-count, the stage cannot.

    The estimate is neutralised so only the staged measurement can fire — that is the whole
    reason both checks exist.
    """
    root, _ = campaign
    monkeypatch.setattr(A, "estimate_package_bytes",
                        lambda root_, index_: {n: 0 for n in A.package_plan(root_, index_)})
    with pytest.raises(A.ExportTooLarge, match="measured"):
        A.build_packages(root, max_bytes=64, allow_out_of_band=True)
    leftovers = _export_names(root)
    assert not [n for n in leftovers if n.endswith(A.PACKAGE_SUFFIX)], leftovers
    assert not [n for n in leftovers if n.endswith(A.PARTIAL_SUFFIX)], leftovers


@pytest.mark.parametrize("max_bytes", [1024, cfg.EXPORT_MAX_BYTES_MIN - 1,
                                       cfg.EXPORT_MAX_BYTES_MAX + 1])
def test_out_of_band_max_bytes_is_refused_without_an_explicit_opt_in(campaign, max_bytes):
    """Protects the registered 400-450 MB band: a shrunken limit must never be reachable by typo."""
    root, _ = campaign
    with pytest.raises(A.PackagingError, match="allow_out_of_band"):
        A.build_packages(root, max_bytes=max_bytes)
    assert not [n for n in _export_names(root) if n.endswith(A.PACKAGE_SUFFIX)]


def test_in_band_max_bytes_is_accepted(campaign):
    """Protects the happy path: the registered band itself needs no opt-in."""
    root, _ = campaign
    result = A.build_packages(root, max_bytes=cfg.EXPORT_MAX_BYTES_MIN)
    assert result["max_bytes"] == cfg.EXPORT_MAX_BYTES_MIN
    assert result["total_bytes"] == sum(p["bytes"] for p in result["packages"].values())


def test_existing_package_is_never_silently_overwritten_or_suffixed(campaign):
    """Protects against two confusable exports: refuse, never invent ``audit_bundle (1).zip``."""
    root, _ = campaign
    first = A.build_packages(root)
    before = _export_names(root)

    with pytest.raises(A.PackagingError, match="overwrite=True"):
        A.build_packages(root)
    after = _export_names(root)
    assert after == before, "a refused export must change nothing"
    assert not [n for n in after if "(1)" in n], after
    assert not [n for n in after if n.endswith(A.PARTIAL_SUFFIX)], after

    again = A.build_packages(root, overwrite=True)
    assert set(again["packages"]) == set(first["packages"])
    assert _export_names(root) == before


# ======================================================================
# Reconstruction
# ======================================================================

def test_reconstruction_reproduces_every_indexed_file_byte_for_byte(campaign, tmp_path):
    """Protects the central promise: the packages alone are enough to rebuild the campaign."""
    root, index = campaign
    A.build_packages(root)
    dest = str(tmp_path / "rebuilt")
    report = A.reconstruct_campaign(os.path.join(root, A.EXPORT_DIR), dest)

    assert report["n_packages"] == len(index["packages"])
    assert report["dropped_package_manifests"], "package manifests are dropped, not extracted"

    for rec in index["entries"]:
        rel = rec["relative_path"]
        original = os.path.join(root, *rel.split("/"))
        rebuilt = os.path.join(dest, *rel.split("/"))
        assert os.path.isfile(rebuilt), f"{rel} missing from the reconstruction"
        with open(original, "rb") as a, open(rebuilt, "rb") as b:
            assert a.read() == b.read(), f"{rel} differs after reconstruction"

    for name in A.SELF_REFERENTIAL_NAMES:
        assert os.path.isfile(os.path.join(dest, name)), f"{name} must ride along"
    assert not os.path.exists(os.path.join(dest, A.PACKAGE_MANIFEST_NAME))


def test_one_command_validation_of_the_reconstructed_campaign_passes(campaign, tmp_path):
    """Protects the one-command audit: reconstruct plus validate in a single call, no errors."""
    root, index = campaign
    A.build_packages(root)
    report = A.validate_reconstructed(os.path.join(root, A.EXPORT_DIR), str(tmp_path / "rc"))
    assert report["ok"] is True, report["errors"]
    assert report["n_entries"] == index["n_entries"]
    assert report["checked"]["index_sha256_ok"] is True
    assert report["checked"]["sha256sums_ok"] is True
    assert report["reconstruction"]["n_files"] >= index["n_entries"]


def test_reconstruction_refuses_path_traversal_members(tmp_path):
    """Protects the extraction target: a package is untrusted input and may not escape ``dest``."""
    export_dir = tmp_path / "export"
    export_dir.mkdir()
    dest = str(tmp_path / "dest")
    for i, evil in enumerate(["../escaped.txt", "/absolute.txt", "C:/drive.txt",
                              "provenance/../../escaped.txt"]):
        path = export_dir / f"evil_{i}{A.PACKAGE_SUFFIX}"
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr(evil, "payload")
        with pytest.raises(A.PackagingError, match="escapes"):
            A.reconstruct_campaign(str(export_dir), dest)
        os.remove(path)
    assert not os.path.exists(str(tmp_path / "escaped.txt"))


def test_reconstruction_refuses_the_same_member_from_two_packages(tmp_path):
    """Protects against a duplicated logical file arriving from two packages with two contents."""
    export_dir = tmp_path / "export"
    export_dir.mkdir()
    for name, payload in (("a", "one"), ("b", "two")):
        with zipfile.ZipFile(export_dir / f"{name}{A.PACKAGE_SUFFIX}", "w") as zf:
            zf.writestr("summaries/metrics_long.csv", payload)
    with pytest.raises(A.PackagingError, match="exactly one package"):
        A.reconstruct_campaign(str(export_dir), str(tmp_path / "dest"))


# ======================================================================
# Validation refusals
# ======================================================================

def test_validation_rejects_a_missing_artifact(campaign):
    """Protects against a silently truncated campaign: an indexed file that is simply gone."""
    root, index = campaign
    victim = index["entries"][0]["relative_path"]
    os.remove(os.path.join(root, *victim.split("/")))

    report = A.validate_campaign(root, strict=False)
    assert report["ok"] is False
    assert any(e["kind"] == "missing" and e["path"] == victim for e in report["errors"])

    with pytest.raises(A.ValidationError) as excinfo:
        A.validate_campaign(root, strict=True)
    assert excinfo.value.report["ok"] is False
    assert "missing" in excinfo.value.report["error_kinds"]


def test_validation_rejects_a_modified_artifact(campaign):
    """Protects against tampering that preserves size: only the hash can see it."""
    root, index = campaign
    victim = next(r for r in index["entries"] if r["relative_path"].endswith(".csv"))
    path = os.path.join(root, *victim["relative_path"].split("/"))
    with open(path, "rb") as handle:
        original = handle.read()
    mutated = original[:-2] + b"9\n"
    assert len(mutated) == len(original) and mutated != original
    with open(path, "wb") as handle:
        handle.write(mutated)

    report = A.validate_campaign(root, strict=False)
    assert report["ok"] is False
    kinds = {(e["kind"], e["path"]) for e in report["errors"]}
    assert ("modified", victim["relative_path"]) in kinds
    assert ("size_mismatch", victim["relative_path"]) not in kinds, (
        "a same-length edit is a hash failure, not a size failure")


def test_validation_rejects_a_truncated_artifact(campaign):
    """Protects the size check as an independent signal from the hash check."""
    root, index = campaign
    victim = index["entries"][0]["relative_path"]
    with open(os.path.join(root, *victim.split("/")), "wb") as handle:
        handle.write(b"x")
    report = A.validate_campaign(root, strict=False)
    kinds = {e["kind"] for e in report["errors"] if e["path"] == victim}
    assert {"modified", "size_mismatch"} <= kinds, report["errors"]


def test_validation_rejects_duplicate_index_entries(campaign):
    """Protects against a duplicated logical file, whether or not the copies agree."""
    root, index = campaign
    duplicate = dict(index["entries"][0])
    index["entries"].append(duplicate)
    index["n_entries"] = len(index["entries"])
    _rewrite_index(root, index)

    report = A.validate_campaign(root, strict=False)
    assert report["ok"] is False
    assert any(e["kind"] == "duplicate_entry" and e["path"] == duplicate["relative_path"]
               for e in report["errors"]), report["errors"]


def test_validation_rejects_the_same_file_assigned_to_two_packages(campaign):
    """Protects the one-file-one-package rule at validation time, not only at packaging time."""
    root, index = campaign
    duplicate = dict(index["entries"][0])
    duplicate["package"] = f"{cfg.PACKAGE_REPLICATE_PREFIX}-99"
    index["entries"].append(duplicate)
    index["n_entries"] = len(index["entries"])
    _rewrite_index(root, index)

    report = A.validate_campaign(root, strict=False)
    assert report["ok"] is False
    assert any(e["kind"] == "duplicate_package" and e["path"] == duplicate["relative_path"]
               for e in report["errors"]), report["errors"]


def test_validation_rejects_an_unindexed_artifact(campaign):
    """Protects against a stray file riding along unaccounted for."""
    root, _ = campaign
    stray = _write_text(root, f"{A.SUMMARIES_DIR}/stray_notes.csv", "a,b\n1,2\n")
    report = A.validate_campaign(root, strict=False)
    assert report["ok"] is False
    assert any(e["kind"] == "unindexed" and e["path"] == stray for e in report["errors"])


def test_validation_rejects_an_index_whose_digest_does_not_recompute(campaign):
    """Protects the index against edits: its own hash must recompute from its own entries."""
    root, index = campaign
    index["entries"][0]["sha256"] = "0" * 64
    A.write_campaign_index(root, index)     # deliberately NOT re-sealed

    report = A.validate_campaign(root, strict=False)
    assert report["ok"] is False
    assert "index_sha256_mismatch" in report["error_kinds"]
    assert report["checked"]["index_sha256_ok"] is False


def test_validation_reports_a_missing_index(tmp_path):
    """Protects against validating a directory that carries no claim about itself."""
    root = str(tmp_path / "empty")
    A.create_campaign_tree(root, n_blocks=1)
    report = A.validate_campaign(root, strict=False)
    assert report["ok"] is False
    assert report["error_kinds"] == ["index_missing"]
    with pytest.raises(A.ValidationError):
        A.validate_campaign(root, strict=True)


def test_a_clean_campaign_validates_and_reports_no_errors(campaign):
    """Protects against a validator that is merely strict: the clean case must pass cleanly."""
    root, index = campaign
    report = A.validate_campaign(root, strict=True)
    assert report["ok"] is True
    assert report["errors"] == []
    assert report["n_entries"] == index["n_entries"]
    assert report["checked"]["n_files_on_disk"] == index["n_entries"]
