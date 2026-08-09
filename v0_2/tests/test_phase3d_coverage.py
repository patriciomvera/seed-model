"""Tests for the Phase 3-D calibration-only coverage audit (``seed_world.phase3d_coverage``).

The module under test exists to keep one specific mistake impossible: choosing the Phase 3-D
reset interval by looking at Phase 3-D residuals. These tests therefore protect the
*guarantees* far more than the numbers — the calibration-only firewall, the absence of the
encoder/predictor stack, byte-level determinism, the independence of the reset RNG from the
policy RNG, and the advisory (never approving) status of the recommendation.
"""

from __future__ import annotations

import ast
import inspect
import json
import os
import re
import sys

import pytest

from seed_world import phase3d_config as cfg
from seed_world import phase3d_coverage as cov
from seed_world import phase3d_layouts as pl
from seed_world import phase3d_resets as pr
from seed_world.provenance import sha256_of

# Deliberately tiny: 2 layouts x 2 streams. The audit is geometry-only, so this is fast.
N_LAYOUTS = 2
N_STREAMS = 2
N_TRANSITIONS = 40


@pytest.fixture(scope="module")
def bank():
    """The Phase 3-D layout bank, generated once for the whole module."""
    return pl.build_bank()


@pytest.fixture(scope="module")
def cal_ids(bank):
    """The first two calibration layout ids — the only layouts these tests may touch."""
    ids = pl.split_layout_ids(bank, cfg.SPLIT_CALIBRATION)
    assert len(ids) >= N_LAYOUTS
    return ids[:N_LAYOUTS]


@pytest.fixture(scope="module")
def audit_kwargs(bank, cal_ids):
    """The shared small-audit shape, so every comparison below is like-for-like."""
    return dict(layout_ids=cal_ids, n_streams_per_layout=N_STREAMS,
                n_transitions=N_TRANSITIONS, bank=bank)


def _layout(bank, cal_ids):
    return pl.open_layout(bank, cal_ids[0], allowed_splits=cfg.SMOKE_ALLOWED_SPLITS)


# ---------------------------------------------------------------------------
# 1. Calibration-only enforcement.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("split", [cfg.SPLIT_DISCOVERY, cfg.SPLIT_VALIDATION,
                                   cfg.SPLIT_CONFIRMATORY])
def test_non_calibration_splits_are_refused(split):
    """Protects the calibration-only constraint: the audit may open no other split.

    Discovery and validation are refused because a cheap diagnostic must not touch material
    the real experiment will use; the confirmatory split is refused because it is sealed.
    """
    with pytest.raises(cov.CoverageSplitError):
        cov.audit_coverage(split=split, reset_policy=pr.ResetPolicy())
    with pytest.raises(cov.CoverageSplitError):
        cov.recommend_reset_interval(candidate_intervals=[8], split=split)


def test_confirmatory_request_never_generates_or_opens_a_layout(monkeypatch):
    """Protects the confirmatory firewall: the refusal happens before any layout exists.

    Refusing *after* generating the bank would already have regenerated sealed geometry in
    memory. Both layout entry points are replaced with tripwires; the audit must raise
    without touching either.
    """
    def _tripwire(*_args, **_kwargs):
        raise AssertionError("a sealed-split request reached the layout machinery")

    monkeypatch.setattr(pl, "build_bank", _tripwire)
    monkeypatch.setattr(pl, "open_layout", _tripwire)

    with pytest.raises(cov.CoverageSplitError):
        cov.audit_coverage(split=cfg.SPLIT_CONFIRMATORY, reset_policy=pr.ResetPolicy())
    with pytest.raises(cov.CoverageSplitError):
        cov.recommend_reset_interval(candidate_intervals=[8], split=cfg.SPLIT_CONFIRMATORY)


def test_audit_declares_itself_calibration_only(audit_kwargs):
    """Protects the self-description every downstream reader of the artifact relies on."""
    report = cov.audit_coverage(reset_policy=pr.ResetPolicy(), **audit_kwargs)
    assert report["split"] == cfg.SPLIT_CALIBRATION
    assert report["calibration_only"] is True
    assert report["allowed_splits"] == list(cfg.SMOKE_ALLOWED_SPLITS)
    assert report["schema_version"] == cfg.SCHEMA_COVERAGE_AUDIT
    assert cfg.SPLIT_CONFIRMATORY not in report["allowed_splits"]
    assert "calibration" in report["note"].lower()
    assert "predictor-free" in report["note"]


# ---------------------------------------------------------------------------
# 2. Encoder-free / predictor-free.
# ---------------------------------------------------------------------------

_FORBIDDEN_MODULES = ("torch", "seed_world.encoder", "seed_world.pipeline",
                      "seed_world.stage_b_model", "stage_b_model")


def _imported_module_names(source: str):
    """Every module name the source imports, including imports nested inside functions."""
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            names.add(mod)
            names.update(f"{mod}.{a.name}" if mod else a.name for a in node.names)
    return names


def test_module_source_imports_no_encoder_or_predictor_stack():
    """Protects the encoder-free / predictor-free guarantee at the source level.

    This is a source-level assertion by design: the point is that nobody can quietly add
    ``import torch`` or reach for the encoder here and have the diagnostic start depending on
    a model. Prose mentions of those names in the docstring are ignored — only real
    ``import`` statements are inspected, via the AST.
    """
    source = inspect.getsource(cov)
    imported = _imported_module_names(source)
    for name in imported:
        for forbidden in _FORBIDDEN_MODULES:
            assert not (name == forbidden or name.startswith(forbidden + ".")), (
                f"{cov.__name__} imports {name!r}; the coverage audit must stay encoder-free "
                "and predictor-free")
    # And the raw text carries no bare torch import either, belt and braces.
    assert not re.search(r"^\s*import\s+torch\b", source, flags=re.M)
    assert not re.search(r"^\s*from\s+torch\b", source, flags=re.M)


def test_audit_run_loads_no_further_torch_modules(audit_kwargs):
    """Protects the claim that running the audit does no predictor work.

    Honest scope: ``seed_world.online_arms`` — whose geometry-only ``step_body`` is the
    authoritative disc movement — transitively imports ``torch`` for its predictor half, and
    the module docstring records that plainly. What this test pins is that an audit imports
    nothing *beyond what is already loaded*: after the import chain is warm, a further audit
    adds no torch module at all, i.e. no model, optimizer or encoder path is ever entered.
    """
    cov.audit_coverage(reset_policy=pr.ResetPolicy(), **audit_kwargs)  # warm the import chain

    def _torch_modules():
        return {m for m in sys.modules if m == "torch" or m.startswith("torch.")}

    before = _torch_modules()
    report = cov.audit_coverage(reset_policy=pr.ResetPolicy(policy=pr.POLICY_NONE, interval=1),
                                **audit_kwargs)
    assert _torch_modules() == before
    assert report["uses_encoder"] is False
    assert report["uses_predictor"] is False
    assert report["uses_latents"] is False
    assert report["uses_residuals"] is False
    assert report["selects_from_outcomes"] is False


# ---------------------------------------------------------------------------
# 3. Determinism.
# ---------------------------------------------------------------------------

def test_two_identical_audits_are_byte_identical(audit_kwargs):
    """Protects reproducibility: the report is content-addressable, with no clock in it.

    The audit deliberately carries no timestamp, so ``sha256_of(report)`` may be compared
    directly rather than after stripping fields. A wall-clock field would have to live
    outside the hashed content (see :func:`phase3d_coverage.write_audit`).
    """
    policy = pr.ResetPolicy(policy=pr.POLICY_PERIODIC, interval=8)
    a = cov.audit_coverage(reset_policy=policy, **audit_kwargs)
    b = cov.audit_coverage(reset_policy=policy, **audit_kwargs)
    assert sha256_of(a) == sha256_of(b)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert not any(k for k in a if "time" in k.lower() or "date" in k.lower())


def test_write_audit_wraps_report_with_its_own_hash(tmp_path, audit_kwargs):
    """Protects the persisted form: content untouched, hash recomputable by any reader."""
    report = cov.audit_coverage(reset_policy=pr.ResetPolicy(), **audit_kwargs)
    path = cov.write_audit(str(tmp_path / "coverage_audit.json"), report)
    with open(path, "r", encoding="utf-8") as fh:
        written = json.load(fh)
    assert written["content"] == report
    assert written["report_sha256"] == sha256_of(written["content"])


# ---------------------------------------------------------------------------
# 4. Reset RNG independence.
# ---------------------------------------------------------------------------

def test_resets_never_consume_the_policy_stream(bank, cal_ids):
    """Protects the four-domain separation: turning resets on must not move the action stream.

    If reset poses were drawn from the policy generator, enabling resets would silently
    change every subsequent action, and a coverage comparison between intervals would be
    confounded by a different walk rather than a different sampling schedule.
    """
    layout = _layout(bank, cal_ids)
    common = dict(split=cfg.SPLIT_CALIBRATION, stream_id=0, n_transitions=N_TRANSITIONS)

    none_walk = cov.walk_stream_detailed(
        layout, reset_policy=pr.ResetPolicy(policy=pr.POLICY_NONE, interval=1), **common)
    periodic_walk = cov.walk_stream_detailed(
        layout, reset_policy=pr.ResetPolicy(policy=pr.POLICY_PERIODIC, interval=7), **common)

    assert none_walk.actions == periodic_walk.actions
    assert len(none_walk.actions) == N_TRANSITIONS

    # The resets did happen, and only under the periodic policy.
    assert none_walk.reset_steps == ()
    assert none_walk.reset_poses == []
    assert periodic_walk.reset_steps == (7, 14, 21, 28, 35)
    assert len(periodic_walk.reset_poses) == len(periodic_walk.reset_steps)

    # ... and they changed the trajectory, so the equality above is a real constraint.
    assert [(s.x, s.y) for s in none_walk.samples] != [(s.x, s.y) for s in periodic_walk.samples]
    assert none_walk.start_pose == periodic_walk.start_pose
    assert none_walk.start_pose == (layout.spawn.x, layout.spawn.y, layout.spawn.heading)


# ---------------------------------------------------------------------------
# 5. Reset schedule correctness.
# ---------------------------------------------------------------------------

def test_episode_indices_change_exactly_at_scheduled_reset_steps(bank, cal_ids):
    """Protects the reset schedule: no transition may straddle a reset boundary.

    Episode indices must change at every scheduled step and at no other step, and the number
    of distinct episodes must equal ``ResetPolicy.n_episodes(n_transitions)``.
    """
    layout = _layout(bank, cal_ids)
    policy = pr.ResetPolicy(policy=pr.POLICY_PERIODIC, interval=10)
    samples = cov.walk_stream(layout, split=cfg.SPLIT_CALIBRATION, stream_id=1,
                              n_transitions=N_TRANSITIONS, reset_policy=policy)

    assert len(samples) == N_TRANSITIONS
    assert [s.timestep for s in samples] == list(range(N_TRANSITIONS))

    changed_at = {b.timestep for a, b in zip(samples, samples[1:])
                  if b.episode_index != a.episode_index}
    assert changed_at == set(policy.reset_steps(N_TRANSITIONS))
    assert len({s.episode_index for s in samples}) == policy.n_episodes(N_TRANSITIONS)

    # Re-check with the authoritative invariant from phase3d_resets itself.
    pr.assert_no_transition_crosses_reset(
        policy, [{"layout_id": s.layout_id, "stream_id": s.stream_id,
                  "timestep": s.timestep, "episode_index": s.episode_index} for s in samples])


def test_no_reset_policy_produces_one_episode(bank, cal_ids):
    """Protects the baseline regime: policy 'none' reproduces the bridge's single episode."""
    layout = _layout(bank, cal_ids)
    policy = pr.ResetPolicy(policy=pr.POLICY_NONE, interval=1)
    samples = cov.walk_stream(layout, split=cfg.SPLIT_CALIBRATION, stream_id=0,
                              n_transitions=N_TRANSITIONS, reset_policy=policy)
    assert {s.episode_index for s in samples} == {0}
    assert policy.n_episodes(N_TRANSITIONS) == 1


# ---------------------------------------------------------------------------
# 6. Coverage responds to resets.
# ---------------------------------------------------------------------------

def test_short_interval_does_not_reduce_interior_sampling_or_cell_coverage(bank, cal_ids):
    """Protects the diagnostic's sensitivity: resets must not *hurt* spatial coverage.

    The assertion is deliberately ``>=`` rather than a strict improvement. On a sample this
    small a strict inequality is not guaranteed for every layout, stream and interval — the
    no-reset walk can happen to start well inside the arena and stay there — and asserting an
    improvement we cannot guarantee would make this test a source of false confidence rather
    than a guard. The directional claim ("periodic resets improve interior sampling") belongs
    to :func:`phase3d_coverage.recommend_reset_interval` and its stated margin, not here.
    """
    kwargs = dict(layout_ids=cal_ids, n_streams_per_layout=N_STREAMS,
                  n_transitions=120, bank=bank)
    baseline = cov.audit_coverage(
        reset_policy=pr.ResetPolicy(policy=pr.POLICY_NONE, interval=1), **kwargs)
    short = cov.audit_coverage(
        reset_policy=pr.ResetPolicy(policy=pr.POLICY_PERIODIC, interval=4), **kwargs)

    assert short["interior_fraction"] >= baseline["interior_fraction"]
    assert short["occupancy"]["cell_coverage"] >= baseline["occupancy"]["cell_coverage"]
    # The baseline must reproduce the regime the bridge reported: contact-dominated.
    assert baseline["contact_fraction"] > short["contact_fraction"]
    assert baseline["realized_over_attempted"] < short["realized_over_attempted"]


def test_occupancy_block_is_well_formed(audit_kwargs):
    """Protects the occupancy definitions, including the documented 0/0 -> 0.0 convention."""
    report = cov.audit_coverage(reset_policy=pr.ResetPolicy(), **audit_kwargs)
    occ = report["occupancy"]
    assert occ["grid"] == cov.DEFAULT_GRID
    assert occ["n_cells"] == cov.DEFAULT_GRID ** 2
    assert 0 < occ["cells_visited"] <= occ["n_cells"]
    assert occ["cell_coverage"] == pytest.approx(occ["cells_visited"] / occ["n_cells"])
    assert 0.0 <= occ["normalized_entropy"] <= 1.0
    assert 0.0 <= report["interior_fraction"] <= 1.0
    assert 0.0 <= report["contact_fraction"] <= 1.0
    assert 0.0 <= report["mean_distance_to_nearest_wall"] <= report["world"]["width"] / 2.0

    # The degenerate cases are defined, not accidental.
    assert cov._normalized_entropy([], 100) == 0.0          # noqa: SLF001 — documented contract
    assert cov._normalized_entropy([5], 1) == 0.0           # noqa: SLF001
    assert cov._normalized_entropy([7, 0, 0, 0], 4) == 0.0  # noqa: SLF001


def test_bridge_reference_is_labelled_as_another_experiment(audit_kwargs):
    """Protects against the bridge's figures being read as a Phase 3-D target."""
    report = cov.audit_coverage(reset_policy=pr.ResetPolicy(), **audit_kwargs)
    ref = report["bridge_reference"]
    assert ref["source_experiment_id"] == cfg.BRIDGE_EXPERIMENT_ID
    assert ref["reset_policy_in_source"] == pr.POLICY_NONE
    assert ref["observed_contact_fraction_range"] == [0.81, 0.83]
    assert ref["observed_realized_over_attempted"] == 0.48
    assert ref["status"] == "OBSERVATION_OF_A_DIFFERENT_COMPLETED_EXPERIMENT"
    assert "not a target" in ref["note"]


# ---------------------------------------------------------------------------
# 7. The recommendation is advisory, and may be "no candidate".
# ---------------------------------------------------------------------------

def test_recommendation_is_advisory_and_states_its_criterion(bank, cal_ids):
    """Protects the approval discipline: a recommendation is input to a decision, not one."""
    rec = cov.recommend_reset_interval(
        candidate_intervals=[4, 8, 16], layout_ids=cal_ids,
        n_streams_per_layout=N_STREAMS, n_transitions=N_TRANSITIONS, bank=bank)

    assert rec["decision_key"] == cfg.DECISION_RESET_INTERVAL
    assert rec["approval_status"] == cfg.APPROVAL_PENDING
    assert rec["recommendation_is_advisory"] is True
    assert rec["criterion"] == cov.RECOMMENDATION_CRITERION
    assert rec["criterion_is_outcome_independent"] is True
    assert rec["criterion_fixed_before_data"] is True
    assert "smallest" in rec["criterion"].lower()
    assert "residual" in rec["criterion_rationale"]
    assert rec["improvement_margin"] == cov.DEFAULT_IMPROVEMENT_MARGIN
    assert rec["baseline"]["policy"] == pr.POLICY_NONE
    assert [c["interval"] for c in rec["candidates"]] == [4, 8, 16]
    assert rec["recommended_interval"] in (4, 8, 16)
    # The named interval is the smallest qualifying one, exactly as the criterion says.
    qualifying = [c["interval"] for c in rec["candidates"] if c["meets_criterion"]]
    assert rec["recommended_interval"] == min(qualifying)
    # Every candidate summary carries only spatial statistics — no outcome fields.
    for cand in rec["candidates"]:
        assert not any("residual" in k or "latent" in k or "error" in k for k in cand)


def test_no_candidate_meeting_the_margin_yields_none(bank, cal_ids):
    """Protects against a silent fallback: an unmeetable margin must return ``None``.

    Quietly returning the "best" candidate when none cleared the bar would turn a stated
    criterion into a decoration.
    """
    rec = cov.recommend_reset_interval(
        candidate_intervals=[4, 8, 16], margin=1.0, layout_ids=cal_ids,
        n_streams_per_layout=N_STREAMS, n_transitions=N_TRANSITIONS, bank=bank)
    assert rec["recommended_interval"] is None
    assert rec["no_candidate_met_criterion"] is True
    assert all(c["meets_criterion"] is False for c in rec["candidates"])
    assert rec["approval_status"] == cfg.APPROVAL_PENDING


def test_recommendation_rejects_an_empty_or_invalid_candidate_set():
    """Protects against a recommendation with nothing to recommend from."""
    with pytest.raises(ValueError):
        cov.recommend_reset_interval(candidate_intervals=[])
    with pytest.raises(ValueError):
        cov.recommend_reset_interval(candidate_intervals=[0])


# ---------------------------------------------------------------------------
# 8. Serialization hygiene.
# ---------------------------------------------------------------------------

_DRIVE_PATH = re.compile(r"[A-Za-z]:[\\/]")


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _strings(v)


def test_report_is_json_serializable_and_carries_no_absolute_paths(bank, cal_ids,
                                                                   audit_kwargs):
    """Protects portability: an audit artifact must not leak the machine that produced it.

    An absolute path in a committed record makes the artifact non-reproducible in review and
    silently identifies a filesystem; only repository-relative document references belong in
    it.
    """
    reports = [
        cov.audit_coverage(reset_policy=pr.ResetPolicy(), **audit_kwargs),
        cov.recommend_reset_interval(candidate_intervals=[8], layout_ids=cal_ids,
                                     n_streams_per_layout=N_STREAMS,
                                     n_transitions=N_TRANSITIONS, bank=bank),
    ]
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(cov.__file__)))
    for report in reports:
        blob = json.dumps(report, sort_keys=True)      # must not raise
        assert repo_root not in blob
        for s in _strings(report):
            assert not _DRIVE_PATH.search(s), f"absolute path in report: {s!r}"
            assert not s.startswith(("/", "\\")), f"absolute path in report: {s!r}"
            assert not os.path.isabs(s), f"absolute path in report: {s!r}"


def test_counts_and_samples_agree(audit_kwargs):
    """Protects the accounting: reported counts must match the walk that was actually run."""
    report = cov.audit_coverage(reset_policy=pr.ResetPolicy(), **audit_kwargs)
    counts = report["counts"]
    assert counts["n_layouts"] == N_LAYOUTS
    assert counts["n_streams"] == N_LAYOUTS * N_STREAMS
    assert counts["n_transitions_per_stream"] == N_TRANSITIONS
    assert counts["n_samples"] == N_LAYOUTS * N_STREAMS * N_TRANSITIONS
    assert report["n_samples"] == counts["n_samples"]
    assert (report["n_contact_transitions"] / counts["n_samples"]
            == pytest.approx(report["contact_fraction"]))
