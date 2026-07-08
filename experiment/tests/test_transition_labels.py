"""Tests for the ADDED diagnostic dimensions in diagnostics.py (external review):

  1. Transition-based labels (hitset_changed / surface_enters_fov /
     surface_leaves_fov / min_distance_* / nearest_surface_type_*) -- geometric,
     encoder-INDEPENDENT, threshold-free.
  2. The near_wall / near_object split of the near_surface pose regime.
  3. Sensitivity stratified BOTH ways (pose regime AND transition label), the
     pose_regime x hitset_changed cross-tab, and multi-seed aggregation.

Running against the stub is a SELF-TEST OF THE TOOL, not evidence about H1: these
tests assert the tool labels transitions correctly and honestly, and that the
labelling never touches the encoder (the anti-circularity guarantee). They assert
NOTHING about geometry-vs-encoder outcomes, and NOTHING that would reformulate H1.
"""

import inspect
import json
import math
import warnings

import numpy as np
import pytest

from seed_world.diagnostics import (
    HITSET_BINS,
    REGIMES,
    REGIMES_REFINED,
    SURFACE_TYPES,
    MultiSeedTailResult,
    TransitionLabels,
    _summarize_distribution,
    _summarize_tree,
    classify_pose_regime,
    compute_transition_labels,
    nearest_surface_type,
    refine_pose_regime,
    run_tail_sensitivity_diagnostic,
    run_tail_sensitivity_multiseed,
)
from seed_world.perception import Encoder, StubEncoder
from seed_world.world import (
    Agent,
    DEFAULT_SENSOR,
    Percept,
    WALL_ENTITY_ID,
    World,
    perceive,
    raycast_entity_ids,
    square,
)

THREE_AXES = ("translation_forward", "translation_lateral", "rotation")
DENOMS = ("input_dist", "input_image")
BAND = 0.15 * math.hypot(20.0, 20.0)  # matches DEFAULT_NEAR_SURFACE_FRAC on a 20x20 world


def demo_world() -> World:
    return World(width=20.0, height=20.0,
                 objects=(square((10.0, 10.0), 3.0), square((6.0, 15.0), 2.0)))


class TinyEncoder(Encoder):
    """A different (non-stub) encoder, to prove labelling ignores the encoder."""

    @property
    def embedding_dim(self) -> int:
        return 5

    def encode(self, image):
        return np.asarray(image, dtype=np.float32).reshape(-1)[:5]


def _run(world, encoder, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return run_tail_sensitivity_diagnostic(world, encoder, **kw)


def _run_ms(world, encoder, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return run_tail_sensitivity_multiseed(world, encoder, **kw)


# ==========================================================================
# 1. Transition labels: geometric, encoder-INDEPENDENT, threshold-free
# ==========================================================================

def test_transition_labeller_takes_no_encoder():
    """Structural anti-circularity: the labellers cannot even see an encoder."""
    for fn in (compute_transition_labels, nearest_surface_type, refine_pose_regime):
        assert "encoder" not in set(inspect.signature(fn).parameters)


def test_transition_labels_are_deterministic():
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 3.0),))
    before = Agent(x=10.0, y=3.0, heading=math.radians(80.0))
    after = Agent(x=10.0, y=3.0, heading=math.radians(95.0))
    a = compute_transition_labels(world, before, after)
    b = compute_transition_labels(world, before, after)
    assert a == b
    assert isinstance(a, TransitionLabels)


def test_transition_labels_are_encoder_independent_in_pipeline():
    """The direct anti-circularity guarantee: identical labels for ANY encoder.

    The transition-label counts and the refined regimes are pure geometry, so they
    are byte-identical across encoders; only the measured SENSITIVITY may differ.
    """
    world = demo_world()
    kw = dict(n_base_poses=20, seed=3)
    a = _run(world, StubEncoder(embedding_dim=128), **kw)
    b = _run(world, StubEncoder(embedding_dim=32), **kw)
    c = _run(world, TinyEncoder(), **kw)
    assert a.transition_label_counts == b.transition_label_counts == c.transition_label_counts
    assert a.pose_regimes_refined == b.pose_regimes_refined == c.pose_regimes_refined
    # ...while the sensitivity stratified by transition label IS free to differ.
    assert a.distributions_by_transition != c.distributions_by_transition


def test_entity_ids_are_deterministic_and_geometry_only():
    """Entity ids come from geometry alone -- deterministic, no encoder anywhere."""
    world = _two_touching_squares()
    a = Agent(x=10.0, y=6.5, heading=math.pi / 2)
    ids1 = raycast_entity_ids(world, a)
    ids2 = raycast_entity_ids(world, a)
    assert np.array_equal(ids1, ids2)                      # deterministic
    assert "encoder" not in set(inspect.signature(raycast_entity_ids).parameters)
    # Ids are exactly {WALL_ENTITY_ID} U {object indices}; nothing else.
    assert set(ids1.tolist()) <= {WALL_ENTITY_ID, 0, 1}


# ==========================================================================
# 1b. Investigator-vs-agent boundary: entity identity must NOT leak (structural)
# ==========================================================================

def test_entity_identity_does_not_leak_into_the_percept_or_perception():
    """The god's-eye entity id is analysis-side ONLY -- structurally, not by docs."""
    import seed_world.perception as perception_mod

    world = demo_world()
    a = Agent(x=10.0, y=10.0, heading=0.3)
    p = perceive(world, a)

    # (1) Percept exposes ONLY the frozen contract fields -- no entity identity.
    assert set(p.__dataclass_fields__) == {
        "distances", "ray_angles", "hit_mask", "hit_points"}
    assert isinstance(p, Percept)
    for attr in ("entity", "entity_ids", "entities", "object_id", "object_ids"):
        assert not hasattr(p, attr)

    # (2) The perception pipeline never imports or references the entity labeller,
    #     and PerceptEmbedding carries no entity field either.
    assert not hasattr(perception_mod, "raycast_entity_ids")
    assert "raycast_entity_ids" not in inspect.getsource(perception_mod)
    assert set(perception_mod.PerceptEmbedding.__dataclass_fields__) == {
        "percept", "image", "embedding"}

    # (3) Entity ids DO exist on the analysis side, ray-aligned with the percept,
    #     but are produced by a SEPARATE call the percept never consumes.
    ids = raycast_entity_ids(world, a)
    assert ids.shape == p.distances.shape
    # The rendered image / embedding is a function of distances only: feeding the
    # renderer the percept yields the same image regardless of entity identity
    # (there is no channel for entity id to enter).
    img = perception_mod.HorizonRenderer(render_range=28.0).render(p)
    assert img.ndim == 2 and "entity" not in repr(img.dtype)


# ---- hand-constructed hitset / enters / leaves cases ---------------------

def test_surface_enters_fov_when_a_ray_crosses_wall_to_object():
    """Rotating a bare-wall view onto a square: a ray flips wall -> object."""
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 3.0),))
    before = Agent(x=10.0, y=3.0, heading=-math.pi / 2)  # looks down at the y=0 wall
    after = Agent(x=10.0, y=3.0, heading=math.pi / 2)    # looks up at the square
    lab = compute_transition_labels(world, before, after)
    assert lab.surface_enters_fov is True
    assert lab.surface_leaves_fov is False
    assert lab.hitset_changed is True
    assert lab.nearest_surface_type_before == "wall"
    assert lab.nearest_surface_type_after == "object"
    # min distances are geometric floats (nearer surface after the square appears).
    assert math.isfinite(lab.min_distance_before) and math.isfinite(lab.min_distance_after)


def test_surface_leaves_fov_is_the_exact_reverse():
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 3.0),))
    up = Agent(x=10.0, y=3.0, heading=math.pi / 2)      # square in view
    down = Agent(x=10.0, y=3.0, heading=-math.pi / 2)   # bare wall
    lab = compute_transition_labels(world, up, down)
    assert lab.surface_leaves_fov is True
    assert lab.surface_enters_fov is False
    assert lab.hitset_changed is True
    assert lab.nearest_surface_type_before == "object"
    assert lab.nearest_surface_type_after == "wall"


def test_parallel_slide_with_no_hitset_change_gives_false():
    """A slide that keeps every ray on a wall (object out of FOV) -> no change."""
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 3.0),))
    # Facing the x=0 wall from the left side; the square sits behind/to the side,
    # outside the forward cone. A lateral slide keeps every ray on a wall.
    before = Agent(x=3.0, y=10.0, heading=math.pi)
    after = Agent(x=3.0, y=9.0, heading=math.pi)
    lab = compute_transition_labels(world, before, after)
    assert lab.hitset_changed is False
    assert lab.surface_enters_fov is False
    assert lab.surface_leaves_fov is False
    assert lab.nearest_surface_type_before == "wall"
    assert lab.nearest_surface_type_after == "wall"


def test_hitset_changed_equals_enters_or_leaves_when_only_one_object_in_play():
    """With a SINGLE object, no object-object flip is possible, so every hitset
    change is a background<->object flip and the identity coincidentally holds.

    (This identity is exactly what breaks once two objects can swap on a ray -- see
    test_object_to_object_transition_fires_hitset_changed.)
    """
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 3.0),))
    for hb, ha in [(-math.pi / 2, math.pi / 2), (0.0, math.pi / 2), (0.3, 0.35)]:
        lab = compute_transition_labels(world, Agent(10.0, 3.0, hb),
                                        Agent(10.0, 3.0, ha))
        assert lab.hitset_changed == (lab.surface_enters_fov or lab.surface_leaves_fov)


# ---- entity-aware behaviour: object-object AND slide-within-object -------

def _two_touching_squares() -> World:
    """Two size-3 squares meeting at x=10, front faces at y=8.5 (spanning x[7,13])."""
    return World(width=20.0, height=20.0,
                 objects=(square((8.5, 10.0), 3.0), square((11.5, 10.0), 3.0)))


def test_object_to_object_transition_fires_hitset_changed():
    """THE case that was invisible under the old wall/object binary.

    Two adjacent squares fill the forward cone; a lateral slide moves a near-centre
    ray from square-0 to square-1. Every ray stays on an OBJECT throughout, so
    enters/leaves are both False -- yet the nearest ENTITY changed, so an
    entity-aware hitset_changed MUST fire (the old binary gave False here).
    """
    world = _two_touching_squares()
    before = Agent(x=10.0, y=6.5, heading=math.pi / 2)   # seam (x=10) straight ahead
    after = Agent(x=10.4, y=6.5, heading=math.pi / 2)    # slid right along the faces
    # Sanity: both poses see ONLY objects (the two squares fill the cone, no wall).
    assert np.all(raycast_entity_ids(world, before) >= 0)
    assert np.all(raycast_entity_ids(world, after) >= 0)
    # ...and both object entities are actually present (a genuine A/B boundary).
    assert set(raycast_entity_ids(world, before).tolist()) == {0, 1}

    lab = compute_transition_labels(world, before, after)
    assert lab.hitset_changed is True          # entity-aware: object-0 -> object-1
    assert lab.surface_enters_fov is False     # no background -> object anywhere
    assert lab.surface_leaves_fov is False     # no object -> background anywhere
    assert lab.nearest_surface_type_before == "object"
    assert lab.nearest_surface_type_after == "object"


def test_sliding_within_the_same_object_does_not_fire_hitset_changed():
    """A ray moving between points/edges of the SAME square is not a discontinuity."""
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 6.0),))
    # Hug a big square that fills the whole cone; slide laterally so rays sweep
    # across the SAME square's face(s) -- nearest entity stays object-0 throughout.
    before = Agent(x=10.0, y=6.2, heading=math.pi / 2)
    after = Agent(x=10.5, y=6.2, heading=math.pi / 2)
    assert np.all(raycast_entity_ids(world, before) == 0)
    assert np.all(raycast_entity_ids(world, after) == 0)
    lab = compute_transition_labels(world, before, after)
    assert lab.hitset_changed is False
    assert lab.surface_enters_fov is False
    assert lab.surface_leaves_fov is False
    assert lab.nearest_surface_type_before == "object"
    assert lab.nearest_surface_type_after == "object"


# ==========================================================================
# 2. Wall-near vs object-near split respects surface type (known scene)
# ==========================================================================

def test_near_object_vs_near_wall_split_respects_surface_type():
    # OBJECT-near: hugging a square that fills the forward cone -> nearest is object.
    world = World(width=20.0, height=20.0, objects=(square((10.0, 10.0), 3.0),))
    obj_pose = Agent(x=10.0, y=7.5, heading=math.pi / 2)  # 1.0 unit off the front face
    assert nearest_surface_type(world, obj_pose) == "object"
    assert refine_pose_regime("near_surface", world, obj_pose) == "near_object"

    # WALL-near: hugging a bare wall in an empty world -> nearest is wall.
    empty = World(width=20.0, height=20.0)
    wall_pose = Agent(x=2.0, y=10.0, heading=math.pi)     # faces the x=0 wall
    assert nearest_surface_type(empty, wall_pose) == "wall"
    assert refine_pose_regime("near_surface", empty, wall_pose) == "near_wall"


def test_refine_passes_interior_and_border_through_unchanged():
    world = demo_world()
    a = Agent(x=10.0, y=10.0, heading=0.0)
    assert refine_pose_regime("interior", world, a) == "interior"
    assert refine_pose_regime("border", world, a) == "border"


def test_refined_regimes_collapse_back_to_the_original_three():
    """near_wall/near_object come ONLY from near_surface; interior/border untouched."""
    res = _run(demo_world(), StubEncoder(), n_base_poses=40, seed=8)
    for orig, ref in zip(res.pose_regimes, res.pose_regimes_refined):
        if orig == "near_surface":
            assert ref in ("near_wall", "near_object")
        else:
            assert ref == orig
    rc, rcr = res.regime_counts, res.regime_counts_refined
    assert rcr["interior"] == rc["interior"]
    assert rcr["border"] == rc["border"]
    assert rcr["near_wall"] + rcr["near_object"] == rc["near_surface"]
    assert sum(rcr.values()) == sum(rc.values())


# ==========================================================================
# 3. Sensitivity stratified by transition label: correct per-bin stats
# ==========================================================================

def test_summarize_tree_per_bin_stats_on_a_synthetic_fixture():
    tree = {"rotation": {"input_image": {
        "hitset_changed": {"changed": list(np.arange(0.0, 101.0)),
                            "unchanged": [10.0] * 5}}}}
    out = _summarize_tree(tree, percentiles=(90.0, 99.0), robust_max_k=3)
    hc = out["rotation"]["input_image"]["hitset_changed"]
    assert hc["changed"]["n"] == 101
    assert hc["changed"]["mean"] == pytest.approx(50.0)
    assert hc["changed"]["p99"] == pytest.approx(99.0)
    assert hc["changed"]["robust_max"] == pytest.approx(99.0)  # mean of top 3
    assert hc["unchanged"]["n"] == 5
    assert hc["unchanged"]["mean"] == pytest.approx(10.0)


def test_transition_distributions_match_raw_samples_and_partition_the_set():
    res = _run(demo_world(), StubEncoder(), n_base_poses=24, seed=1)
    for axis in THREE_AXES:
        for denom in DENOMS:
            by_t = res.distributions_by_transition[axis][denom]
            raw = res.samples_by_transition[axis][denom]
            # Reported per-bin stats equal a fresh summary of the raw per-bin samples.
            for hb in HITSET_BINS:
                assert by_t["hitset_changed"][hb] == _summarize_distribution(
                    raw["hitset_changed"][hb])
            for st in SURFACE_TYPES:
                assert by_t["nearest_surface_type"][st] == _summarize_distribution(
                    raw["nearest_surface_type"][st])
            # changed+unchanged and wall+object each PARTITION the same finite sample
            # set: their counts agree, and match the regime-pooled total.
            n_hitset = sum(by_t["hitset_changed"][hb]["n"] for hb in HITSET_BINS)
            n_surface = sum(by_t["nearest_surface_type"][st]["n"] for st in SURFACE_TYPES)
            n_regime = sum(res.distributions[axis][denom][rg]["n"] for rg in REGIMES)
            assert n_hitset == n_surface == n_regime


def test_cross_tab_structure_and_sparse_cells():
    res = _run(demo_world(), StubEncoder(), n_base_poses=16, seed=2, min_cell_n=1000)
    for axis in THREE_AXES:
        for denom in DENOMS:
            cell = res.cross_tab[axis][denom]
            assert set(cell.keys()) == set(REGIMES)
            for rg in REGIMES:
                assert set(cell[rg].keys()) == set(HITSET_BINS)
    # With min_cell_n huge, every populated cell is flagged sparse; each flag is well-formed.
    assert isinstance(res.sparse_cells, list) and res.sparse_cells
    for f in res.sparse_cells:
        assert set(f.keys()) == {"axis", "denominator", "pose_regime", "hitset", "n"}
        assert f["pose_regime"] in REGIMES and f["hitset"] in HITSET_BINS


# ==========================================================================
# 4. Primary denominator: documented default, configurable
# ==========================================================================

def test_primary_denominator_defaults_to_input_image_and_is_configurable():
    res = _run(demo_world(), StubEncoder(), n_base_poses=8, seed=0)
    assert res.config["primary_denominator"] == "input_image"
    res2 = _run(demo_world(), StubEncoder(), n_base_poses=8, seed=0,
                primary_denominator="input_dist")
    assert res2.config["primary_denominator"] == "input_dist"
    with pytest.raises(ValueError):
        _run(demo_world(), StubEncoder(), n_base_poses=8, seed=0,
             primary_denominator="not_a_denom")


# ==========================================================================
# 5. Existing pose-regime behavior UNCHANGED (regression)
# ==========================================================================

def test_pose_regime_classification_unchanged_by_the_additions():
    """The original 3-way regime labels still equal a direct classify call."""
    world = demo_world()
    res = _run(world, StubEncoder(), n_base_poses=20, seed=5)
    # Reconstruct the pose set exactly as the diagnostic did and re-classify.
    from seed_world.diagnostics import (
        DEFAULT_NEAR_SURFACE_FRAC, DEFAULT_TRANSLATION_FRAC, DEFAULT_WALL_MARGIN,
        DEFAULT_N_EPS, sample_base_poses,
    )
    t_max = DEFAULT_TRANSLATION_FRAC * min(world.width, world.height)
    teps = np.linspace(t_max / DEFAULT_N_EPS, t_max, DEFAULT_N_EPS)
    margin = DEFAULT_WALL_MARGIN + float(teps.max())
    poses = sample_base_poses(world, 20, margin, seed=5)
    band = DEFAULT_NEAR_SURFACE_FRAC * math.hypot(world.width, world.height)
    expected = [classify_pose_regime(world, a, DEFAULT_SENSOR, near_surface_band=band)
                for a in poses]
    assert res.pose_regimes == expected
    # The original distributions are still keyed by exactly the three regimes, and
    # the H1-border comparison is still computed on them (comparability preserved).
    for axis in THREE_AXES:
        for denom in DENOMS:
            assert set(res.distributions[axis][denom].keys()) == set(REGIMES)
            assert set(res.h1_border_comparison[axis][denom].keys()) == {"p99", "robust_max"}


# ==========================================================================
# 6. Determinism under fixed seed (single + multi-seed)
# ==========================================================================

def _json(d):
    return json.dumps(d, sort_keys=True)  # NaN-aware (empty bins -> literal "NaN")


def test_single_seed_determinism_of_added_dimensions():
    a = _run(demo_world(), StubEncoder(), n_base_poses=14, seed=42)
    b = _run(demo_world(), StubEncoder(), n_base_poses=14, seed=42)
    assert _json(a.to_dict()) == _json(b.to_dict())


def test_multiseed_determinism_under_fixed_seeds():
    a = _run_ms(demo_world(), StubEncoder(), seeds=(0, 1, 2), n_base_poses=12)
    b = _run_ms(demo_world(), StubEncoder(), seeds=(0, 1, 2), n_base_poses=12)
    assert _json(a.to_dict()) == _json(b.to_dict())


# ==========================================================================
# 7. Multi-seed aggregation: counts pool, seed recorded, serializable
# ==========================================================================

def test_multiseed_pools_counts_and_records_seed():
    seeds = (0, 1, 2)
    ms = _run_ms(demo_world(), StubEncoder(), seeds=seeds, n_base_poses=15)
    assert isinstance(ms, MultiSeedTailResult)
    assert ms.seeds == list(seeds)
    # Pooled regime counts equal the sum of the per-seed counts.
    for rg in REGIMES:
        assert ms.pooled_regime_counts[rg] == sum(
            ms.per_seed_regime_counts[str(s)][rg] for s in seeds)
    for rg in REGIMES_REFINED:
        assert ms.pooled_regime_counts_refined[rg] == sum(
            ms.per_seed_regime_counts_refined[str(s)][rg] for s in seeds)
    # Pooled transition-label counts pool per axis.
    for axis in THREE_AXES:
        for k, v in ms.pooled_transition_label_counts[axis].items():
            assert v == sum(ms.per_seed_transition_label_counts[str(s)][axis][k]
                            for s in seeds)
    # Every high-sensitivity pose record carries the seed it came from.
    for denom in DENOMS:
        for rec in ms.high_sensitivity_poses[denom]:
            assert rec["seed"] in seeds


def test_multiseed_config_and_serialization():
    ms = _run_ms(demo_world(), StubEncoder(), seeds=(7, 8, 9), n_base_poses=10)
    assert ms.config["seeds"] == [7, 8, 9]
    assert ms.config["n_seeds"] == 3
    assert ms.config["primary_denominator"] == "input_image"
    assert "seed" not in ms.config
    d = ms.to_dict()
    json.dumps(d)                       # must not raise
    assert "samples" not in d           # in-memory sample trees excluded
    assert "per_seed_results" not in d
    assert ms.samples                    # ...but present on the object for plotting


def test_multiseed_rejects_empty_or_duplicate_seeds():
    with pytest.raises(ValueError):
        _run_ms(demo_world(), StubEncoder(), seeds=(), n_base_poses=6)
    with pytest.raises(ValueError):
        _run_ms(demo_world(), StubEncoder(), seeds=(1, 1, 2), n_base_poses=6)


def test_multiseed_honesty_warning_fires_once():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        ms = run_tail_sensitivity_multiseed(demo_world(), StubEncoder(),
                                            seeds=(0, 1, 2), n_base_poses=8)
    non_ref = [w for w in caught if "NON-REFERENCE ENCODER" in str(w.message)]
    assert len(non_ref) == 1                      # warned once, not once-per-seed
    assert ms.is_reference_geometry is False
    assert any("NON-REFERENCE ENCODER" in w for w in ms.warnings)
