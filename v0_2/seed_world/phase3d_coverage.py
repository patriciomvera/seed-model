"""Calibration-only spatial coverage audit for the Phase 3-D reset policy.

Why this module exists
----------------------
The completed online random-walk bridge (``docs/V0_2_ONLINE_BRIDGE_CLOSING.md``) ran a
bounded random walk with **no resets**, and the walk collapsed onto the boundary: roughly
**81-83% of transitions carried contact** and **realized distance was about 48% of intended
distance**. The interior of the arena was therefore sampled thinly. Phase 3-D introduces a
periodic reset policy (:mod:`seed_world.phase3d_resets`) to restore interior sampling, and
that policy needs an *interval* — a number that has to come from somewhere.

The dangerous way to pick it is to run Phase 3-D at several intervals and keep the one whose
residuals look best. That is outcome-dependent selection, and it would silently make the
headline contrasts a function of a choice made by looking at them. This module is the safe
alternative: a **cheap, calibration-only, geometry-only diagnostic** that compares candidate
intervals on **spatial statistics alone**, computed *before any residual exists to be tempted
by*. It walks the same random-walk policy through calibration layouts with and without
resets, and reports where the body actually went.

Hard constraints, enforced here and tested
------------------------------------------
1. **Calibration layouts only.** :data:`phase3d_config.SMOKE_ALLOWED_SPLITS` is the allowed
   set, and it contains exactly ``calibration``. Requesting ``discovery``, ``validation`` or
   the sealed ``confirmatory_test`` split raises :class:`CoverageSplitError` **before** a
   layout bank is generated or a layout is opened. The confirmatory firewall is never even
   approached.
2. **No encoder, no predictor, no latents, no residuals.** The audit needs geometry, the
   frozen action policy, and the frozen disc collision solver — nothing else. It never
   renders a strip, never encodes one, never builds a model, never computes an error. It
   *cannot* be used to select anything from an outcome, because it never sees one.
3. **The recommendation is advisory.** :func:`recommend_reset_interval` proposes an interval
   under a criterion fixed in advance; the decision itself is
   :data:`phase3d_config.DECISION_RESET_INTERVAL`, whose status stays
   :data:`phase3d_config.APPROVAL_PENDING` until a human approves it. A returned
   ``recommended_interval`` is an input to that decision, never an approval of it.

    The reset interval may **never** be chosen by examining Phase 3-D residual outcomes,
    latents, prediction errors, or any factorial cell. This module exists precisely so that
    it does not have to be.

What this diagnostic cannot tell you
------------------------------------
Coverage is not evidence about residual structure. An interval that spreads the body more
evenly over the floor is **not thereby scientifically better**: it may sample regions whose
perceptual statistics are easier or harder, it says nothing about whether ``f_self``'s errors
are informative, and it cannot rank intervals on anything a Phase 3-D contrast is about. The
honest claim this module supports is narrow — *"interval X samples the interior more evenly
than no resets, on calibration layouts, under the candidate movement law"* — and nothing
larger. In particular a higher ``interior_fraction`` is not a proxy for a better experiment,
and the fact that the criterion is outcome-independent makes it *legitimate*, not *correct*.

Implementation note on imports (recorded, not hidden)
-----------------------------------------------------
The authoritative disc movement is :meth:`online_arms.V02BinocularArm.step_body`, and this
module uses it rather than restating collision, sliding and standoff semantics that already
exist. ``seed_world.online_arms`` transitively imports ``torch``, ``stage_b_model``,
``seed_world.pipeline`` and ``seed_world.encoder`` for the *predictor* half of its surface,
so that import is deferred into :func:`walk_stream_detailed` and is stated here plainly
rather than papered over. What matters scientifically is that **this module never constructs
a model, an encoder, a renderer, a percept, a latent or an error** — only ``step_body``, a
pure geometry call, is used. The source of this file contains no import of ``torch``,
``seed_world.encoder``, ``seed_world.pipeline`` or ``stage_b_model``, and
``tests/test_phase3d_coverage.py`` asserts that by reading the file text.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from seed_world import phase3d_config as cfg
from seed_world import phase3d_layouts as pl
from seed_world import phase3d_resets as pr
from seed_world import phase3d_seeds as ps
from seed_world import policy as P
from seed_world.online_records import write_json
from seed_world.provenance import round_field, sha256_of

# ---------------------------------------------------------------------------
# Structural defaults.
# ---------------------------------------------------------------------------

#: A 10x10 occupancy grid over the 20x20 arena: 2x2 world-unit cells, about four body
#: diameters across. Coarse on purpose — a fine grid would mostly measure walk length.
DEFAULT_GRID: int = 10

#: World units from every outer wall a pose must clear to count as "interior". Six body
#: radii; large enough that a pose sliding along a wall never counts as interior.
DEFAULT_INTERIOR_MARGIN: float = 3.0

#: Transitions per stream, defaulting to the candidate exposure so the audit measures the
#: walk length Phase 3-D would actually run. Tests use far fewer.
DEFAULT_N_TRANSITIONS: int = cfg.CANDIDATE_TRANSITIONS_PER_LAYOUT

#: Absolute improvement a candidate interval must show on *both* spatial statistics before
#: :func:`recommend_reset_interval` will name it. Fixed here, in advance, as a parameter.
DEFAULT_IMPROVEMENT_MARGIN: float = 0.02

#: The completed bridge's observed figures. These are **observations of a different,
#: finished experiment** (``online_random_walk_bridge_v1``), recorded only as the baseline
#: this audit compares against. They are not targets, thresholds, or predictions.
BRIDGE_OBSERVED_CONTACT_FRACTION: Tuple[float, float] = (0.81, 0.83)
BRIDGE_OBSERVED_REALIZED_OVER_ATTEMPTED: float = 0.48

#: Stated once, embedded in every report.
AUDIT_NOTE: str = (
    "Calibration layouts only; encoder-free and predictor-free. This audit walks geometry "
    "with the frozen random-walk policy and the frozen disc collision solver, and reports "
    "spatial statistics only. It never observes a latent, a residual, a prediction error or "
    "a factorial cell, and therefore cannot be used to select any protocol quantity from an "
    "outcome. Spatial coverage is not evidence about residual structure: a better-covering "
    "reset interval is not thereby a scientifically better one.")


class CoverageSplitError(RuntimeError):
    """A non-calibration split was requested from the coverage audit.

    Raised *before* any layout bank is generated or any layout opened, so a request for the
    sealed confirmatory split never reaches the layout machinery at all.
    """


# ---------------------------------------------------------------------------
# Samples.
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class CoverageSample:
    """One walked pose sample (god's-eye; never a model input).

    ``x``, ``y`` and ``heading`` are the pose **after** the transition (``pose_t1``): the
    state the walk actually reached. ``attempted_translation`` is the commanded forward
    distance and ``realized_translation`` what the collision solver granted, so their ratio
    is the quantity the bridge reported as ~0.48.

    Every field here is in :data:`phase3d_config.SIDECAR_ONLY_FIELDS` territory — pose,
    collision and sliding are experimenter's diagnostics and may never reach a predictor.
    """

    layout_id: str
    stream_id: int
    timestep: int
    episode_index: int
    x: float
    y: float
    heading: float
    realized_translation: float
    attempted_translation: float
    collision: bool
    sliding: bool


@dataclass(frozen=True)
class StreamWalk:
    """Everything one walked stream produced — the introspection hook for tests.

    :func:`walk_stream` returns only :attr:`samples`, which is the audit's input. The other
    fields exist so a test can prove the structural claim the design rests on: the drawn
    ``(turn, forward)`` sequence in :attr:`actions` is a function of the policy seed alone
    and is **bit-identical whether or not resets occur**, because the reset draws come from a
    different generator object in a different RNG domain.
    """

    samples: List[CoverageSample]
    actions: List[Tuple[float, float]]
    reset_steps: Tuple[int, ...]
    reset_poses: List[Tuple[float, float, float]]
    start_pose: Tuple[float, float, float]


# ---------------------------------------------------------------------------
# The calibration-only firewall.
# ---------------------------------------------------------------------------

def _require_calibration(split: str) -> None:
    """Refuse anything but calibration, by name, before a layout exists.

    Routes through :func:`phase3d_layouts.assert_split_requested_is_openable` so there is one
    firewall implementation, then re-raises as :class:`CoverageSplitError` so callers of this
    module have a single exception type to catch. The sealed-split case is deliberately not
    softened: it is a refusal condition, not a runtime option.
    """
    try:
        pl.assert_split_requested_is_openable(split, cfg.SMOKE_ALLOWED_SPLITS)
    except (pl.SealedLayoutError, pl.SplitError) as exc:
        raise CoverageSplitError(
            f"the Phase 3-D coverage audit is calibration-only: split {split!r} is refused "
            f"(allowed: {cfg.SMOKE_ALLOWED_SPLITS}). {exc}") from exc
    # Belt and braces: the allowed set is a config value, and this module's guarantee is the
    # stronger literal one. If the config ever widened, this would still refuse.
    if split != cfg.SPLIT_CALIBRATION:
        raise CoverageSplitError(
            f"the Phase 3-D coverage audit is calibration-only; refusing split {split!r}")


# ---------------------------------------------------------------------------
# Walking one stream.
# ---------------------------------------------------------------------------

def walk_stream_detailed(layout: pl.Phase3DLayout, *, split: str, stream_id: int,
                         n_transitions: int, reset_policy: pr.ResetPolicy,
                         radius: float = pl.BODY_RADIUS) -> StreamWalk:
    """Walk one stream and return the samples plus the introspection hook.

    Determinism, stated explicitly:

    * the walk **starts at the layout's registered spawn** (``layout.spawn``), which the
      split manifest records and asserts disc-valid, so no start pose is invented here;
    * actions come from one generator in the ``policy`` domain, keyed by
      ``(split, layout_id, stream_id)``, consumed once per transition;
    * reset poses come from a *separate* generator in the ``reset`` domain with the same key,
      consumed once per scheduled reset.

    Because the two generators are distinct objects seeded from distinct domain keys
    (:mod:`seed_world.phase3d_seeds`), enabling resets cannot advance, delay or perturb the
    action stream. That is the property :func:`StreamWalk.actions` exists to expose.

    The reset is applied **before** the transition at every ``reset_policy.is_reset_step(t)``,
    matching :mod:`phase3d_resets`, so no emitted transition straddles a reset boundary and
    every sample carries the episode index its timestep belongs to.

    The world used for both movement and reset-pose validity is ``layout.world``. In this
    audit that *is* the collision world: no autonomous perceptual object exists here at all,
    since the audit is geometry-only. The reset pose is therefore branch-independent by
    construction, exactly as :func:`phase3d_resets.sample_reset_pose` requires.
    """
    # Deferred import: see the module docstring. Only the geometry-only ``step_body`` is used.
    from seed_world.online_arms import V02BinocularArm

    arm = V02BinocularArm()
    world = layout.world

    policy_rng = ps.rng(cfg.DOMAIN_POLICY, split=split, layout_id=layout.layout_id,
                        stream_id=int(stream_id))
    reset_rng = ps.rng(cfg.DOMAIN_RESET, split=split, layout_id=layout.layout_id,
                       stream_id=int(stream_id))

    x, y, heading = float(layout.spawn.x), float(layout.spawn.y), float(layout.spawn.heading)
    start_pose = (x, y, heading)

    samples: List[CoverageSample] = []
    actions: List[Tuple[float, float]] = []
    reset_poses: List[Tuple[float, float, float]] = []

    for t in range(int(n_transitions)):
        if reset_policy.is_reset_step(t):
            rx, ry, rh, _n_proposals = pr.sample_reset_pose(world, reset_rng, radius=radius)
            x, y, heading = float(rx), float(ry), float(rh)
            reset_poses.append((x, y, heading))

        turn, forward = P.random_walk_action(policy_rng)
        actions.append((float(turn), float(forward)))

        realized = arm.step_body(world, x, y, heading, turn, forward)
        x, y, heading = (float(realized.pose[0]), float(realized.pose[1]),
                         float(realized.pose[2]))

        samples.append(CoverageSample(
            layout_id=layout.layout_id, stream_id=int(stream_id), timestep=int(t),
            episode_index=int(reset_policy.episode_index(t)),
            x=x, y=y, heading=heading,
            realized_translation=float(realized.realized_translation),
            attempted_translation=abs(float(forward)),
            collision=bool(realized.collision), sliding=bool(realized.sliding)))

    return StreamWalk(samples=samples, actions=actions,
                      reset_steps=reset_policy.reset_steps(int(n_transitions)),
                      reset_poses=reset_poses, start_pose=start_pose)


def walk_stream(layout: pl.Phase3DLayout, *, split: str, stream_id: int, n_transitions: int,
                reset_policy: pr.ResetPolicy,
                radius: float = pl.BODY_RADIUS) -> List[CoverageSample]:
    """The samples of one walked stream. Thin wrapper over :func:`walk_stream_detailed`."""
    return walk_stream_detailed(layout, split=split, stream_id=stream_id,
                                n_transitions=n_transitions, reset_policy=reset_policy,
                                radius=radius).samples


# ---------------------------------------------------------------------------
# Spatial statistics.
# ---------------------------------------------------------------------------

def distance_to_nearest_wall(x: float, y: float, width: float, height: float) -> float:
    """Distance from ``(x, y)`` to the nearest **outer wall** of the rectangular arena.

    Objects are deliberately excluded: this measures the boundary-domination the bridge
    exhibited, and an interior pose adjacent to an object is still an interior pose.
    """
    return float(min(x, y, width - x, height - y))


def _cell_index(x: float, y: float, width: float, height: float, grid: int) -> int:
    """Occupancy cell of a pose; the far edge folds into the last cell rather than escaping."""
    cx = min(int(x / width * grid), grid - 1) if width > 0 else 0
    cy = min(int(y / height * grid), grid - 1) if height > 0 else 0
    return max(0, cx) * grid + max(0, cy)


def _normalized_entropy(counts: Sequence[int], n_cells: int) -> float:
    """Shannon entropy of the visit distribution, divided by ``log(n_cells)``.

    Two degenerate cases are defined rather than left to float arithmetic, because both occur
    for real inputs: with ``n_cells <= 1`` the normaliser ``log(n_cells)`` is zero, and with
    every visit in one cell the entropy is zero. **Both are defined as 0.0** — a distribution
    with no spread, and a grid with nowhere to spread, carry no coverage information.
    """
    total = float(sum(counts))
    if total <= 0.0 or n_cells <= 1:
        return 0.0
    h = 0.0
    for c in counts:
        if c <= 0:
            continue
        p = float(c) / total
        h -= p * math.log(p)
    return float(h / math.log(float(n_cells)))


def summarize_samples(samples: Sequence[CoverageSample], *, width: float, height: float,
                      grid: int = DEFAULT_GRID,
                      interior_margin: float = DEFAULT_INTERIOR_MARGIN) -> Dict[str, Any]:
    """The spatial statistics block for a set of samples. Pure arithmetic, no I/O, no RNG."""
    n = len(samples)
    if n == 0:
        raise ValueError("cannot summarize an empty sample set; the audit walked no transitions")

    n_contact = sum(1 for s in samples if s.collision)
    n_sliding = sum(1 for s in samples if s.sliding)
    total_realized = float(sum(s.realized_translation for s in samples))
    total_attempted = float(sum(s.attempted_translation for s in samples))

    wall_distances = [distance_to_nearest_wall(s.x, s.y, width, height) for s in samples]
    n_interior = sum(1 for d in wall_distances if d >= float(interior_margin))

    n_cells = int(grid) * int(grid)
    counts = [0] * n_cells
    for s in samples:
        counts[_cell_index(s.x, s.y, width, height, int(grid))] += 1
    cells_visited = sum(1 for c in counts if c > 0)

    return {
        "n_samples": n,
        "contact_fraction": round_field(n_contact / n),
        "sliding_fraction": round_field(n_sliding / n),
        "n_contact_transitions": n_contact,
        "n_sliding_transitions": n_sliding,
        # 0/0 is defined as 0.0: no attempted distance means no realized fraction to report.
        "realized_over_attempted": round_field(
            total_realized / total_attempted if total_attempted > 0.0 else 0.0),
        "total_realized_translation": round_field(total_realized),
        "total_attempted_translation": round_field(total_attempted),
        "interior_fraction": round_field(n_interior / n),
        "n_interior_samples": n_interior,
        "interior_margin": round_field(float(interior_margin)),
        "mean_distance_to_nearest_wall": round_field(sum(wall_distances) / n),
        "occupancy": {
            "grid": int(grid),
            "n_cells": n_cells,
            "cells_visited": cells_visited,
            "cell_coverage": round_field(cells_visited / n_cells),
            "normalized_entropy": round_field(_normalized_entropy(counts, n_cells)),
            "entropy_definition": ("Shannon entropy of the per-cell visit distribution divided "
                                   "by log(n_cells); defined as 0.0 when n_cells <= 1 or when "
                                   "every visit falls in one cell"),
        },
    }


# ---------------------------------------------------------------------------
# The audit.
# ---------------------------------------------------------------------------

def _bridge_reference() -> Dict[str, Any]:
    """The completed bridge's figures, labelled as what they are: another experiment."""
    return {
        "source_experiment_id": cfg.BRIDGE_EXPERIMENT_ID,
        "source_protocol_version": cfg.BRIDGE_PROTOCOL_VERSION,
        "source_campaign_date": cfg.BRIDGE_CAMPAIGN_DATE,
        "source_document": cfg.BRIDGE_CLOSING_PATH,
        "reset_policy_in_source": pr.POLICY_NONE,
        "observed_contact_fraction_range": [round_field(v)
                                            for v in BRIDGE_OBSERVED_CONTACT_FRACTION],
        "observed_realized_over_attempted": round_field(
            BRIDGE_OBSERVED_REALIZED_OVER_ATTEMPTED),
        "status": "OBSERVATION_OF_A_DIFFERENT_COMPLETED_EXPERIMENT",
        "note": ("these are recorded figures of the closed online random-walk bridge, which "
                 "ran a different layout bank with no resets. They are the baseline this "
                 "audit compares against, not a target, a threshold, a prediction, or a "
                 "quantity any Phase 3-D run is expected to reproduce."),
    }


def audit_coverage(*, split: str = cfg.SPLIT_CALIBRATION,
                   reset_policy: pr.ResetPolicy,
                   layout_ids: Optional[Sequence[str]] = None,
                   n_streams_per_layout: int = 2,
                   n_transitions: int = DEFAULT_N_TRANSITIONS,
                   grid: int = DEFAULT_GRID,
                   interior_margin: float = DEFAULT_INTERIOR_MARGIN,
                   bank: Optional[Sequence[pl.Phase3DLayout]] = None) -> Dict[str, Any]:
    """Walk calibration layouts under ``reset_policy`` and report spatial coverage.

    The returned record is JSON-serializable, carries **no wall-clock field and no filesystem
    path**, and is therefore content-addressable: two audits with the same arguments produce
    byte-identical reports with the same :func:`provenance.sha256_of`. Provenance that *does*
    vary (timestamps, commit ids) belongs outside the report, which is why
    :func:`write_audit` wraps rather than mutates it.

    ``bank`` may be supplied to reuse an already-generated layout bank; it changes nothing
    about the result and exists so :func:`recommend_reset_interval` can generate the bank
    once across several candidate intervals.
    """
    _require_calibration(split)

    if int(n_transitions) < 1:
        raise ValueError("an audit must walk at least one transition per stream")
    if int(n_streams_per_layout) < 1:
        raise ValueError("an audit must walk at least one stream per layout")
    if int(grid) < 1:
        raise ValueError("the occupancy grid must have at least one cell per axis")

    bank = list(bank) if bank is not None else pl.build_bank()
    if layout_ids is None:
        layout_ids = pl.split_layout_ids(bank, split)
    layout_ids = [str(lid) for lid in layout_ids]
    if not layout_ids:
        raise ValueError(f"no layouts to audit in split {split!r}")

    samples: List[CoverageSample] = []
    widths: set = set()
    heights: set = set()
    episode_indices: set = set()
    for lid in layout_ids:
        # ``open_layout`` re-applies the firewall per layout: a discovery, validation or
        # sealed layout cannot be reached even if a caller hand-wrote its id.
        layout = pl.open_layout(bank, lid, allowed_splits=cfg.SMOKE_ALLOWED_SPLITS)
        widths.add(float(layout.world.width))
        heights.add(float(layout.world.height))
        for stream_id in range(int(n_streams_per_layout)):
            walked = walk_stream(layout, split=split, stream_id=stream_id,
                                 n_transitions=int(n_transitions),
                                 reset_policy=reset_policy)
            samples.extend(walked)
            episode_indices.update(s.episode_index for s in walked)

    if len(widths) != 1 or len(heights) != 1:
        raise RuntimeError(
            f"the audited layouts do not share one arena size ({sorted(widths)} x "
            f"{sorted(heights)}); a single occupancy grid would not be comparable across them")
    width, height = widths.pop(), heights.pop()

    stats = summarize_samples(samples, width=width, height=height, grid=int(grid),
                              interior_margin=float(interior_margin))
    reset_manifest = reset_policy.manifest()

    report: Dict[str, Any] = {
        "schema": "phase3d_coverage_audit",
        "schema_version": cfg.SCHEMA_COVERAGE_AUDIT,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "protocol_status": cfg.PROTOCOL_STATUS,
        "mode": cfg.MODE_COVERAGE_AUDIT,
        "arm": cfg.ARM,
        "split": split,
        "calibration_only": True,
        "allowed_splits": list(cfg.SMOKE_ALLOWED_SPLITS),
        "uses_encoder": False,
        "uses_predictor": False,
        "uses_latents": False,
        "uses_residuals": False,
        "uses_percepts": False,
        "selects_from_outcomes": False,
        "movement_source": ("seed_world.online_arms.V02BinocularArm.step_body "
                            "(collision.swept_disc_move; not re-implemented here)"),
        "action_source": P.POLICY_SOURCE,
        "action_policy_manifest_sha256": P.manifest_hash(),
        "rng_domains_used": [cfg.DOMAIN_POLICY, cfg.DOMAIN_RESET],
        "rng_domains_not_used": [cfg.DOMAIN_WORLD, cfg.DOMAIN_SHUFFLE],
        "seed_derivation": ps.derivation_rule()["algorithm"],
        "start_pose_rule": "each stream starts at the layout's registered spawn (layout.spawn)",
        "reset_policy": {
            "policy": reset_policy.policy,
            "interval": int(reset_policy.interval),
            "manifest_sha256": reset_manifest["manifest_sha256"],
            "reset_steps_per_stream": list(reset_policy.reset_steps(int(n_transitions))),
            "n_reset_steps_per_stream": len(reset_policy.reset_steps(int(n_transitions))),
            "n_episodes_per_stream": int(reset_policy.n_episodes(int(n_transitions))),
            "decision_key": cfg.DECISION_RESET_INTERVAL,
            "approval_status": cfg.APPROVAL_PENDING,
        },
        "layout_ids": list(layout_ids),
        "counts": {
            "n_layouts": len(layout_ids),
            "n_streams_per_layout": int(n_streams_per_layout),
            "n_streams": len(layout_ids) * int(n_streams_per_layout),
            "n_transitions_per_stream": int(n_transitions),
            "n_samples": len(samples),
        },
        "world": {"width": round_field(width), "height": round_field(height)},
        "body_radius": round_field(pl.BODY_RADIUS),
        "episodes": {
            "n_episodes_per_stream": int(reset_policy.n_episodes(int(n_transitions))),
            "distinct_episode_indices": sorted(int(e) for e in episode_indices),
        },
        "bridge_reference": _bridge_reference(),
        "note": AUDIT_NOTE,
    }
    report.update(stats)
    return report


# ---------------------------------------------------------------------------
# The advisory recommendation.
# ---------------------------------------------------------------------------

#: The criterion, stated **before** any candidate is run and embedded verbatim in the record.
RECOMMENDATION_CRITERION: str = (
    "the SMALLEST candidate interval whose interior_fraction AND occupancy.cell_coverage both "
    "exceed the no-reset (policy 'none') baseline by at least `margin` in absolute terms, with "
    "baseline and candidates evaluated on identical layouts, streams, seeds, transition counts, "
    "grid and interior margin; if no candidate meets both conditions the recommendation is None")

#: Why the criterion is outcome-independent, stated in the record rather than in a commit
#: message that no reader of the artifact will ever see.
RECOMMENDATION_RATIONALE: str = (
    "the criterion reads only spatial statistics of a geometry-only walk — where the body went "
    "and how often it touched a wall. It never reads a latent, a residual, a prediction error, "
    "a factorial cell or any Phase 3-D outcome, and the ordering rule ('smallest qualifying "
    "interval') is fixed in the source before any candidate is run, so the recommendation "
    "cannot be tuned by what the answer turns out to be.")


def _candidate_summary(interval: Optional[int], report: Dict[str, Any]) -> Dict[str, Any]:
    """The comparable slice of an audit report: spatial statistics and nothing else."""
    return {
        "interval": interval,
        "policy": report["reset_policy"]["policy"],
        "interior_fraction": report["interior_fraction"],
        "cell_coverage": report["occupancy"]["cell_coverage"],
        "normalized_entropy": report["occupancy"]["normalized_entropy"],
        "contact_fraction": report["contact_fraction"],
        "sliding_fraction": report["sliding_fraction"],
        "realized_over_attempted": report["realized_over_attempted"],
        "mean_distance_to_nearest_wall": report["mean_distance_to_nearest_wall"],
        "reset_policy_manifest_sha256": report["reset_policy"]["manifest_sha256"],
        "report_sha256": sha256_of(report),
    }


def recommend_reset_interval(*, candidate_intervals: Sequence[int],
                             split: str = cfg.SPLIT_CALIBRATION,
                             baseline: Optional[Dict[str, Any]] = None,
                             margin: float = DEFAULT_IMPROVEMENT_MARGIN,
                             **audit_kwargs: Any) -> Dict[str, Any]:
    """Run one audit per candidate interval and apply :data:`RECOMMENDATION_CRITERION`.

    ``baseline`` may be a previously computed no-reset report; otherwise one is computed here
    with :data:`phase3d_resets.POLICY_NONE` on exactly the same layouts, streams, seeds and
    transition count, so the comparison isolates the reset policy.

    The result is **advisory**. It carries ``decision_key ==
    phase3d_config.DECISION_RESET_INTERVAL`` and ``approval_status ==
    phase3d_config.APPROVAL_PENDING``, and naming an interval here neither approves it nor
    changes any candidate decision. A ``recommended_interval`` of ``None`` is a real answer —
    "no candidate cleared the stated margin" — and is never replaced by a quiet fallback.
    """
    _require_calibration(split)

    intervals = [int(i) for i in candidate_intervals]
    if not intervals:
        raise ValueError("recommend_reset_interval needs at least one candidate interval")
    if any(i < 1 for i in intervals):
        raise ValueError("a periodic reset interval must be at least 1 transition")

    # Generate the bank once; every audit below then walks bit-identical layouts.
    if audit_kwargs.get("bank") is None:
        audit_kwargs["bank"] = pl.build_bank()

    if baseline is None:
        baseline = audit_coverage(split=split,
                                  reset_policy=pr.ResetPolicy(policy=pr.POLICY_NONE, interval=1),
                                  **audit_kwargs)
    baseline_summary = _candidate_summary(None, baseline)

    base_interior = float(baseline_summary["interior_fraction"])
    base_coverage = float(baseline_summary["cell_coverage"])
    margin = float(margin)

    candidates: List[Dict[str, Any]] = []
    for interval in sorted(set(intervals)):
        report = audit_coverage(
            split=split,
            reset_policy=pr.ResetPolicy(policy=pr.POLICY_PERIODIC, interval=interval),
            **audit_kwargs)
        summary = _candidate_summary(interval, report)
        d_interior = float(summary["interior_fraction"]) - base_interior
        d_coverage = float(summary["cell_coverage"]) - base_coverage
        summary["delta_interior_fraction"] = round_field(d_interior)
        summary["delta_cell_coverage"] = round_field(d_coverage)
        summary["meets_criterion"] = bool(d_interior >= margin and d_coverage >= margin)
        candidates.append(summary)

    qualifying = [c for c in candidates if c["meets_criterion"]]
    recommended = int(qualifying[0]["interval"]) if qualifying else None

    return {
        "schema": "phase3d_reset_interval_recommendation",
        "schema_version": cfg.SCHEMA_COVERAGE_AUDIT,
        "experiment_id": cfg.EXPERIMENT_ID,
        "protocol_version": cfg.PROTOCOL_VERSION,
        "split": split,
        "calibration_only": True,
        "uses_encoder": False,
        "uses_predictor": False,
        "uses_residuals": False,
        "criterion": RECOMMENDATION_CRITERION,
        "criterion_is_outcome_independent": True,
        "criterion_rationale": RECOMMENDATION_RATIONALE,
        "criterion_fixed_before_data": True,
        "improvement_margin": round_field(margin),
        "candidate_intervals": sorted(set(intervals)),
        "candidates": candidates,
        "baseline": baseline_summary,
        "baseline_policy": pr.POLICY_NONE,
        "recommended_interval": recommended,
        "recommendation_is_advisory": True,
        "no_candidate_met_criterion": recommended is None,
        "decision_key": cfg.DECISION_RESET_INTERVAL,
        "approval_status": cfg.APPROVAL_PENDING,
        "current_candidate_interval": cfg.CANDIDATE_RESET_INTERVAL,
        "bridge_reference": _bridge_reference(),
        "note": AUDIT_NOTE,
        "approval_note": (
            "this record is advisory input to a human decision "
            f"({cfg.DECISION_RESET_INTERVAL}), not an approval of one. The reset interval "
            "may never be chosen by examining Phase 3-D residual outcomes, and a "
            "better-covering interval is not thereby a scientifically better one."),
    }


# ---------------------------------------------------------------------------
# Persistence.
# ---------------------------------------------------------------------------

def write_audit(path: str, report: Dict[str, Any]) -> str:
    """Write a report deterministically, wrapped with its own content hash.

    The report is stored under ``content`` untouched, so the hash a reader recomputes is the
    hash the audit produced. Nothing wall-clock is added: the record stays reproducible from
    its arguments alone, which is the whole point of a diagnostic that must be re-runnable
    long after the decision it informed.
    """
    return write_json(path, {"content": report, "report_sha256": sha256_of(report)})


__all__ = [
    "DEFAULT_GRID", "DEFAULT_INTERIOR_MARGIN", "DEFAULT_N_TRANSITIONS",
    "DEFAULT_IMPROVEMENT_MARGIN",
    "BRIDGE_OBSERVED_CONTACT_FRACTION", "BRIDGE_OBSERVED_REALIZED_OVER_ATTEMPTED",
    "AUDIT_NOTE", "RECOMMENDATION_CRITERION", "RECOMMENDATION_RATIONALE",
    "CoverageSplitError", "CoverageSample", "StreamWalk",
    "walk_stream", "walk_stream_detailed",
    "distance_to_nearest_wall", "summarize_samples",
    "audit_coverage", "recommend_reset_interval", "write_audit",
]
