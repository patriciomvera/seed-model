"""Perceptual smoothness diagnostic -- a substrate PRE-CHECK for H1.

The day the real frozen DINOv2 encoder is plugged in on Colab, the FIRST thing to
run -- before building any predictor -- is this. In minutes it answers: is the
encoder's geometry well-behaved over our horizon strips, or do the strips fall
into a degenerate / out-of-distribution corner where small viewpoint changes
cause wild latent jumps? A forward model built on a pathological substrate would
be measuring encoder noise, not predictability.

What it does
------------
Sample agent poses in a world; perturb each pose by a small epsilon along three
INDEPENDENT axes -- forward translation, lateral translation, rotation -- and
measure, per axis:
  * how much the INPUT changes (raw distance vector AND rendered image), and
  * how much the EMBEDDING changes (L2 and cosine).
The health signal is the RELATIONSHIP between input-change and embedding-change:
roughly monotone and bounded = healthy; large embedding jumps where the input
barely moved = encoder pathology. Absolute embedding change alone is not
diagnostic, because the world has genuine discontinuities (an object edge
sweeping into the FOV is a real step in the distance profile).

Load-bearing design choices (do not collapse these):
  * Translation (world units) and rotation (radians) are NEVER mixed into one
    epsilon. Three separate sweeps, three separate epsilon ranges, reported
    separately. Byproduct: per-unit sensitivity of the horizon to forward
    motion vs strafing vs turning -- intel for the future action representation.
  * Change is measured RELATIVE to input change, not in the absolute.
  * Both L2 and cosine embedding metrics are reported. Which one is
    authoritative is DEFERRED to DINOv2-time (it should match the metric the
    Lexical Consensus lexical layer used) -- same deferred bucket as encoder
    variant / embedding-type. Not locked here.

HONESTY (read this)
-------------------
Running this against :class:`~seed_world.perception.StubEncoder` is a SELF-TEST
OF THE TOOL, not evidence about H1. The stub is trivially smooth, so it is a good
fixture to confirm the tool emits sane output and to validate the
encoder-independent input-side measurement. When ``encoder.is_reference_geometry``
is False the diagnostic emits a prominent warning saying exactly this. Only a run
against the real reference encoder carries evidential weight for H1.

Statistics are deliberately simple and honest: Spearman rank correlation between
epsilon and change, and between input-change and embedding-change. No p-values,
no inference theater. This is a diagnostic, not a result.
"""

from __future__ import annotations

import json
import math
import warnings
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, List, Optional

import numpy as np

from seed_world.perception import (
    Encoder,
    HorizonRenderer,
    StubEncoder,
)
from seed_world.world import (
    Agent,
    DEFAULT_SENSOR,
    Sensor,
    WALL_ENTITY_ID,
    World,
    perceive,
    raycast_entity_ids,
)

# ---------------------------------------------------------------------------
# Named defaults -- every magic number lives here, all overridable.
# ---------------------------------------------------------------------------

DEFAULT_SEED: int = 0
DEFAULT_N_BASE_POSES: int = 24        # poses sampled across the world
DEFAULT_N_EPS: int = 6                # perturbation steps per sweep

DEFAULT_TRANSLATION_FRAC: float = 0.08  # max translation eps as a fraction of the
                                        # smaller world dimension
DEFAULT_ROTATION_MAX_DEG: float = 15.0  # max rotation eps, degrees
DEFAULT_WALL_MARGIN: float = 0.5        # keep sampled poses this far off the walls
DEFAULT_CMP_METRICS = ("l2", "cosine")  # embedding metrics reported (both)

_EPS: float = 1.0e-12

# The three independent perturbation axes and their units.
TRANSLATION_AXES = ("translation_forward", "translation_lateral")
ROTATION_AXES = ("rotation",)

# ---------------------------------------------------------------------------
# Tail / local-sensitivity metrics (the H1-border probe). Named + configurable.
# ---------------------------------------------------------------------------
#
# Regime-band thresholds. These define the geometric interior / near-surface / border
# strata. The constants below were used throughout the substrate diagnostics and are now
# ADOPTED UNCHANGED for the confirmatory predictor (PREREGISTRATION.md §7/§9.4): they
# predate predictor development and were NOT selected from any predictor result. Do not
# tune them from predictor output or the near_object x rotation substrate finding.
DEFAULT_NEAR_SURFACE_FRAC: float = 0.15   # near-surface band = frac * world diagonal.
                                          # The nearest VISIBLE surface (object OR wall)
                                          # within this distance => near-surface. Adopted
                                          # unchanged (see the note above).
DEFAULT_BORDER_DEPTH_RATIO: float = 0.5   # a relative depth step (far-near)/near between
                                          # adjacent rays, where an object is involved,
                                          # >= this => occlusion border (silhouette
                                          # discontinuity). Adopted unchanged (see above).
DEFAULT_OCCLUSION_EPS: float = 1.0e-6     # a ray "sees an object" when it lands nearer
                                          # than the wall-only distance by at least this.

# H1's predicted difficulty order. Tail sensitivity is predicted to INCREASE along
# it (heaviest at border). Classification is GEOMETRIC and encoder-independent (see
# regime_features): defining border as "where the embedding jumps" would make
# "the tail lives at borders" circular, so regime is fixed from world geometry ONLY.
REGIMES = ("interior", "near_surface", "border")
REGIME_ORDER = ("interior", "near_surface", "border")

# Both input denominators are reported CO-PRIMARY (neither is the headline): the
# raw distance vector AND the rendered image. Sensitivity = d(embed L2) / d(input).
# Dividing by input change isolates encoder AMPLIFICATION of a given input change:
# a big embedding jump where the input also jumped is the world being discontinuous
# (H1-border predicts exactly that); only a big embedding jump where the input
# barely moved is manifold fracture. That is why d_x is never the action magnitude.
SENSITIVITY_DENOMINATORS = ("input_dist", "input_image")

DEFAULT_TAIL_PERCENTILES = (90.0, 95.0, 99.0, 99.5)
DEFAULT_ROBUST_MAX_K: int = 3               # robust max = mean of top-k (never raw max)
DEFAULT_TAIL_DOMINANCE_RATIO: float = 10.0  # flag a regime whose p99/mean exceeds this
DEFAULT_N_TOP_POSES: int = 12               # size of the high-sensitivity pose map (/denom)
DEFAULT_DX_FLOOR: float = _EPS              # drop ONLY exact-degenerate input changes; a
                                            # tiny-but-nonzero d_x is the signal we WANT.

# ---------------------------------------------------------------------------
# ADDED DIAGNOSTIC DIMENSIONS (external review) -- named + configurable.
#
# WHY. The pose-regime classifier above labels WHERE the agent is; H1-border is
# really about the TRANSITION -- what the micro-action does to the horizon. A pose
# labeled "border" may have a micro-action that crosses no discontinuity; an
# "interior" pose may have a micro-rotation that sweeps a surface into the FOV.
# We DIAGNOSE that mismatch by ADDING cross-cutting dimensions; we do NOT replace
# the pose regime (which stays byte-for-byte as-is for comparability with the
# prior run). This block is DIAGNOSTIC ONLY: it GENERATES hypotheses, it does not
# CONFIRM them. Any reformulation of H1 (e.g. toward a proximity/high-gain regime)
# would be a SEPARATE, registered pre-registration amendment tested confirmatorily
# later -- never a silent adjustment from looking at this run.
# ---------------------------------------------------------------------------

# Dimension 2: near_surface split. The ORIGINAL three regimes stay in REGIMES;
# these refined regimes split near_surface into near_wall / near_object WITHOUT
# changing classify_pose_regime (a refinement layered on top -- see refine_pose_regime).
REGIMES_REFINED = ("interior", "near_wall", "near_object", "border")
REGIME_ORDER_REFINED = ("interior", "near_wall", "near_object", "border")

# Dimension 1: transition-label bins (geometric, encoder-independent).
SURFACE_TYPES = ("wall", "object")          # nearest-surface type enum
HITSET_BINS = ("changed", "unchanged")      # string keys (JSON-safe) for hitset_changed
# Type-split enters/leaves event tags (NON-exclusive: a single transition may fire
# several). object_* are H1-relevant object discontinuities; wall_* the trivial
# wall/background mirror. See the WALL-vs-OBJECT ENTERS note on TransitionLabels.
ENTERS_LEAVES_BY_TYPE = ("object_enters", "object_leaves",
                         "wall_enters", "wall_leaves")

# Which input denominator is the PRIMARY headline. Default input_image because it
# is what DINOv2 actually consumes; input_dist is kept co-reported. This is a
# DELIBERATE, DOCUMENTED default, NOT a locked freeze decision -- override freely.
DEFAULT_PRIMARY_DENOMINATOR: str = "input_image"

# Cross-tab cells (pose_regime x hitset_changed) below this count are flagged
# sparse so they are not over-interpreted at small sample sizes. This is a
# REPORTING sparsity heuristic, NOT an H1 threshold and NOT a freeze decision.
DEFAULT_MIN_CELL_N: int = 30

# Multi-seed default. The notebook calls with ~200-500 poses and >= 3 seeds; both
# n_base_poses and seeds are plain arguments (see run_tail_sensitivity_multiseed).
DEFAULT_SEEDS = (0, 1, 2)


# ---------------------------------------------------------------------------
# STRATIFIED POSE SAMPLING (a SEARCH knob, NOT a classification change).
#
# WHY. Uniform pose sampling gives very few near_object poses (objects occupy
# little of the world's area), so the near_object tail -- the H1-border-relevant
# regime -- is read on a handful of poses, indistinguishable from an outlier (the
# pilot had n=3). Stratified sampling fills each geometric regime to a minimum
# count so the rare regimes can be measured with power.
#
# LOAD-BEARING (anti-contamination). This changes ONLY the SEARCH -- WHICH poses
# get drawn. Every drawn pose's regime is decided by the SAME geometric classifier
# (classify_pose_regime + refine_pose_regime); stratification NEVER relabels a
# pose. So "we measured near_object with power" cannot smuggle in a changed
# definition of near_object. Uniform sampling stays the default; stratified is
# opt-in (sampling="stratified").
SAMPLING_MODES = ("uniform", "stratified")

# Stratify by the REFINED regimes (interior/near_wall/near_object/border) so the
# near_object bucket is guaranteed a floor. Stratifying only the 3 base regimes
# could fill near_surface entirely with near_wall and still starve near_object --
# exactly the pilot failure. Configurable; default = the four refined regimes.
STRATIFY_REGIMES = REGIMES_REFINED

DEFAULT_MIN_PER_REGIME: int = 50          # stratified floor per refined regime. A
                                          # SAMPLING knob (search power) -- NOT an H1
                                          # threshold and NOT a freeze decision.
DEFAULT_NATURAL_SAMPLE_SIZE: int = 2000   # size of the SEPARATE uniform draw that
                                          # records the natural regime proportions
                                          # (context: what fraction of space each
                                          # regime occupies under normal motion).
DEFAULT_STRATIFIED_MAX_DRAWS: int = 100000  # hard cap on rejection draws so a
                                          # (near-)unreachable regime (e.g. no
                                          # objects -> no near_object) can never loop
                                          # forever; unmet quotas are REPORTED, not
                                          # silently hidden.


# ---------------------------------------------------------------------------
# BOOTSTRAP CONFIDENCE INTERVALS + PRE-COMMITTED DECISION RULE.
#
# WHY. A point tail statistic burned us: p99 = 49.61 turned out to be an n=3
# outlier. A CI turns "p99 = 9.3" into "p99 = 9.3, CI [x, y]" (is it real or could
# it be noise?), and the near_object-vs-interior RATIO with a CI is what the verdict
# actually needs. The decision rule is Odysseus-at-the-mast: the robustness
# criterion is committed HERE, in code, BEFORE the full run is interpreted, and
# evaluated MECHANICALLY afterwards. It governs reading this EXPLORATORY substrate
# check only -- it is NOT a preregistration amendment and touches nothing frozen.
DEFAULT_BOOTSTRAP: bool = True            # compute CIs by default (cheap, vectorized)
DEFAULT_N_RESAMPLES: int = 1000           # bootstrap resamples per CI
DEFAULT_CI_LEVEL: float = 0.95            # two-sided percentile CI level
DEFAULT_BOOTSTRAP_SEED: int = 0           # fixed => CIs are fully deterministic
DEFAULT_MIN_BOOTSTRAP_N: int = 10         # below this a bin's CI is NaN (too few to
                                          # resample meaningfully -- reported, not faked)

# The regime ratios the verdict turns on (near_object is the H1-border-relevant tail).
REGIME_RATIO_COMPARISONS = (
    ("near_object", "interior"),          # the primary verdict ratio
    ("near_object", "near_wall"),         # object vs trivial-wall control
)

# Pre-committed decision rule (defaults CONFIRMED before the full run). Every value is
# a named DECISION-RULE PARAMETER, set in advance -- NOT an H1 freeze threshold and NOT a
# preregistration decision.
DECISION_RULE_AXIS: str = "rotation"          # the axis the pilot signal lives on
DECISION_RULE_HIGH_REGIME: str = "near_object"  # the candidate high-tail regime
DECISION_RULE_REF_REGIME: str = "interior"      # the reference (smooth) regime
DECISION_RULE_STAT: str = "p99"                 # tail statistic the rule reads
DEFAULT_DR_MIN_RATIO_FACTOR: float = 1.5        # (a) high p99 >= factor x ref p99

# Resolution-control experiment: is the robust near_object x rotation signal REAL
# encoder geometry, or an artifact of 64 rays sampling a localized object coarsely?
# Confirmatory blinding of the ESTABLISHED signal -- pre-committed, mechanically
# evaluated, NOT a preregistration amendment (see PROTOCOL.md). Three sensor conditions
# over the SAME EXACT base poses (identical coords+headings -- the load-bearing control):
#   100deg_64rays  -- current config (~1.56 deg/ray)
#   180deg_64rays  -- wider FOV, coarser (~2.81 deg/ray): changes BOTH fov and resolution
#   180deg_115rays -- wider FOV, resolution MATCHED to 100/64 (~1.56 deg/ray): isolates FOV
RC_CONDITION_REFERENCE: str = "100deg_64rays"     # the current config
RC_CONDITION_WIDE_COARSE: str = "180deg_64rays"   # wider FOV, coarser
RC_CONDITION_WIDE_MATCHED: str = "180deg_115rays"  # wider FOV, resolution matched
RC_DECISIVE_CONDITION: str = RC_CONDITION_WIDE_MATCHED  # the resolution-matched test
DEFAULT_RC_MIN_RATIO: float = 2.0     # (survives) near_object/interior p99 >= this AND
RC_NULL_RATIO: float = 1.0            # its bootstrap CI EXCLUDES this. [decision param]


# ---------------------------------------------------------------------------
# Small, dependency-free statistics (honest and simple).
# ---------------------------------------------------------------------------

def _rankdata(a: np.ndarray) -> np.ndarray:
    """Average ranks (ties shared), matching scipy.stats.rankdata('average')."""
    a = np.asarray(a, dtype=float)
    sorter = np.argsort(a, kind="mergesort")
    inv = np.empty(len(a), dtype=int)
    inv[sorter] = np.arange(len(a))
    a_sorted = a[sorter]
    obs = np.r_[True, a_sorted[1:] != a_sorted[:-1]]
    dense = obs.cumsum()[inv]
    counts = np.r_[np.nonzero(obs)[0], len(a)]
    return 0.5 * (counts[dense] + counts[dense - 1] + 1)


def _spearman(x: np.ndarray, y: np.ndarray) -> float:
    """Spearman rank correlation. NaN if undefined (too few / constant samples)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) < 3 or np.ptp(x) == 0.0 or np.ptp(y) == 0.0:
        return float("nan")
    return float(np.corrcoef(_rankdata(x), _rankdata(y))[0, 1])


def _stats(a: np.ndarray) -> Dict[str, float]:
    a = np.asarray(a, dtype=float)
    if a.size == 0:
        return {"mean": float("nan"), "median": float("nan"), "std": float("nan")}
    return {"mean": float(a.mean()), "median": float(np.median(a)), "std": float(a.std())}


def _slope_through_origin(eps: np.ndarray, change: np.ndarray) -> float:
    """Least-squares slope of change vs eps forced through the origin."""
    eps = np.asarray(eps, dtype=float)
    change = np.asarray(change, dtype=float)
    denom = float((eps * eps).sum())
    if denom < _EPS:
        return float("nan")
    return float((eps * change).sum() / denom)


def _cosine_distance(a: np.ndarray, b: np.ndarray) -> float:
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na < _EPS or nb < _EPS:
        return float("nan")
    return 1.0 - float(np.dot(a, b) / (na * nb))


# ---------------------------------------------------------------------------
# Reproducible sampling (respects world bounds and the agent-can't-leave clamp).
# ---------------------------------------------------------------------------

def sample_base_poses(world: World, n: int, margin: float,
                      seed: int = DEFAULT_SEED) -> List[Agent]:
    """Draw ``n`` agent poses uniformly inside the world, inset by ``margin``.

    Positions are uniform in ``[margin, W - margin] x [margin, H - margin]`` and
    headings uniform in ``[0, 2*pi)``. ``margin`` is chosen by the caller large
    enough that a full-epsilon perturbation stays inside the world, so the
    agent-can't-leave clamp never has to fire (it is still applied defensively).
    """
    if margin <= 0 or margin >= min(world.width, world.height) / 2:
        raise ValueError("margin must be positive and smaller than half the "
                         "smaller world dimension.")
    rng = np.random.default_rng(seed)
    xs = rng.uniform(margin, world.width - margin, size=n)
    ys = rng.uniform(margin, world.height - margin, size=n)
    hs = rng.uniform(0.0, 2.0 * math.pi, size=n)
    return [Agent(x=float(x), y=float(y), heading=float(h))
            for x, y, h in zip(xs, ys, hs)]


def _perturb_forward(agent: Agent, eps: float, world: World, margin: float) -> Agent:
    return agent.moved_forward(eps, world=world, margin=margin)


def _perturb_lateral(agent: Agent, eps: float, world: World, margin: float) -> Agent:
    # Left-perpendicular to heading (CCW 90 deg): (-sin, cos). Strafe -> parallax.
    lx, ly = -math.sin(agent.heading), math.cos(agent.heading)
    nx, ny = world.clamp(agent.x + lx * eps, agent.y + ly * eps, margin=margin)
    return Agent(x=nx, y=ny, heading=agent.heading)


def _perturb_rotation(agent: Agent, eps: float, world: World, margin: float) -> Agent:
    return agent.turned(eps)


_PERTURB: Dict[str, Callable[[Agent, float, World, float], Agent]] = {
    "translation_forward": _perturb_forward,
    "translation_lateral": _perturb_lateral,
    "rotation": _perturb_rotation,
}
_AXIS_UNIT = {
    "translation_forward": "world_units",
    "translation_lateral": "world_units",
    "rotation": "radians",
}


# ---------------------------------------------------------------------------
# Result containers.
# ---------------------------------------------------------------------------

@dataclass
class SweepResult:
    """One perturbation axis, reported on its own scale."""

    name: str
    unit: str                      # "world_units" | "radians"
    eps_values: List[float]
    per_eps: List[Dict]            # one row per eps: input/embed change stats
    spearman: Dict[str, float]     # eps<->change and input<->embed monotonicity
    sensitivity: Dict[str, float]  # change per unit (the action-rep intel)


@dataclass
class DiagnosticResult:
    """Full diagnostic output: config, per-axis sweeps, honesty warnings."""

    encoder: Dict
    is_reference_geometry: bool
    warnings: List[str]
    config: Dict
    sweeps: Dict[str, SweepResult]

    def to_dict(self) -> Dict:
        d = asdict(self)
        d["sweeps"] = {k: asdict(v) for k, v in self.sweeps.items()}
        return d

    def save_json(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2)


# ---------------------------------------------------------------------------
# Core diagnostic.
# ---------------------------------------------------------------------------

def run_smoothness_diagnostic(
    world: World,
    encoder: Encoder,
    *,
    sensor: Sensor = DEFAULT_SENSOR,
    renderer: Optional[HorizonRenderer] = None,
    n_base_poses: int = DEFAULT_N_BASE_POSES,
    translation_eps: Optional[np.ndarray] = None,
    rotation_eps: Optional[np.ndarray] = None,
    wall_margin: float = DEFAULT_WALL_MARGIN,
    seed: int = DEFAULT_SEED,
    emit_warning: bool = True,
) -> DiagnosticResult:
    """Run the substrate pre-check and return a :class:`DiagnosticResult`.

    Three independent sweeps (forward translation, lateral translation,
    rotation). For each, across ``n_base_poses`` sampled poses and each epsilon,
    record input-side change (distance vector L2, image L2) and embedding change
    (L2, cosine), then summarize with Spearman correlations and per-unit
    sensitivity. Fully reproducible from ``seed``.

    If ``encoder.is_reference_geometry`` is False, a prominent warning is emitted
    (unless ``emit_warning=False``) and recorded in the result: the numbers are a
    self-test of the tooling, NOT evidence about H1.
    """
    if renderer is None:
        renderer = HorizonRenderer(render_range=math.hypot(world.width, world.height))

    # Default epsilon ranges -- translation in world units, rotation in radians,
    # each excluding zero so there is always motion. Kept on separate scales.
    if translation_eps is None:
        t_max = DEFAULT_TRANSLATION_FRAC * min(world.width, world.height)
        translation_eps = np.linspace(t_max / DEFAULT_N_EPS, t_max, DEFAULT_N_EPS)
    else:
        translation_eps = np.asarray(translation_eps, dtype=float)
    if rotation_eps is None:
        r_max = math.radians(DEFAULT_ROTATION_MAX_DEG)
        rotation_eps = np.linspace(r_max / DEFAULT_N_EPS, r_max, DEFAULT_N_EPS)
    else:
        rotation_eps = np.asarray(rotation_eps, dtype=float)

    # Sampling margin: large enough that the largest translation stays in bounds
    # in ANY direction, so the clamp never distorts the sweep.
    max_trans = float(np.max(translation_eps)) if translation_eps.size else 0.0
    sampling_margin = wall_margin + max_trans
    base_poses = sample_base_poses(world, n_base_poses, sampling_margin, seed=seed)

    def render_encode(agent: Agent):
        p = perceive(world, agent, sensor)
        img = renderer.render(p)
        emb = np.asarray(encoder.encode(img), dtype=float)
        return p.distances, img, emb

    # Base (unperturbed) percept/image/embedding per pose -- shared by all axes.
    bases = [render_encode(a) for a in base_poses]

    axis_eps = {
        "translation_forward": translation_eps,
        "translation_lateral": translation_eps,
        "rotation": rotation_eps,
    }

    sweeps: Dict[str, SweepResult] = {}
    for axis, eps_values in axis_eps.items():
        perturb = _PERTURB[axis]
        # Flat per-sample records for correlation; grouped for per-eps stats.
        rec_dimg, rec_el2, rec_ecos = [], [], []
        per_eps_rows = []

        for eps in eps_values:
            din, dimg, el2, ecos = [], [], [], []
            for (d0, img0, e0), agent in zip(bases, base_poses):
                d1, img1, e1 = render_encode(perturb(agent, float(eps), world, wall_margin))
                din.append(float(np.linalg.norm(d1 - d0)))
                dimg.append(float(np.linalg.norm(img1 - img0)))
                el2.append(float(np.linalg.norm(e1 - e0)))
                ecos.append(_cosine_distance(e0, e1))
            per_eps_rows.append({
                "eps": float(eps),
                "input_dist_change": _stats(np.array(din)),
                "input_image_change": _stats(np.array(dimg)),
                "embed_l2": _stats(np.array(el2)),
                "embed_cosine": _stats(np.array(ecos)),
            })
            rec_dimg += dimg
            rec_el2 += el2
            rec_ecos += ecos

        rec_dimg = np.array(rec_dimg)
        rec_el2 = np.array(rec_el2)
        rec_ecos = np.array(rec_ecos)

        # Per-eps mean curves (dose-response), isolated from pose heterogeneity.
        mean_img = np.array([r["input_image_change"]["mean"] for r in per_eps_rows])
        mean_el2 = np.array([r["embed_l2"]["mean"] for r in per_eps_rows])
        mean_ecos = np.array([r["embed_cosine"]["mean"] for r in per_eps_rows])
        ev = np.asarray(eps_values, dtype=float)

        spearman = {
            # Dose-response: does the MEAN change grow with the perturbation size?
            # Computed on the per-eps mean curve (pooling raw samples would mix
            # high- and low-sensitivity poses and understate a real trend).
            "eps_vs_input_image": _spearman(ev, mean_img),
            "eps_vs_embed_l2": _spearman(ev, mean_el2),
            "eps_vs_embed_cosine": _spearman(ev, mean_ecos),
            # THE health signal: does embedding change track INPUT change, sample
            # for sample? Pooled across all (pose, eps) -- a large embedding jump
            # where the input barely moved shows up here as lost correlation.
            "input_image_vs_embed_l2": _spearman(rec_dimg, rec_el2),
            "input_image_vs_embed_cosine": _spearman(rec_dimg, rec_ecos),
        }
        sensitivity = {
            "input_image_per_unit": _slope_through_origin(ev, mean_img),
            "embed_l2_per_unit": _slope_through_origin(ev, mean_el2),
            "embed_cosine_per_unit": _slope_through_origin(ev, mean_ecos),
            "unit": _AXIS_UNIT[axis],
        }
        if axis == "rotation":  # add a human-readable per-degree figure
            per_rad = math.radians(1.0)
            sensitivity["embed_l2_per_degree"] = sensitivity["embed_l2_per_unit"] * per_rad
            sensitivity["input_image_per_degree"] = sensitivity["input_image_per_unit"] * per_rad

        sweeps[axis] = SweepResult(
            name=axis,
            unit=_AXIS_UNIT[axis],
            eps_values=[float(e) for e in eps_values],
            per_eps=per_eps_rows,
            spearman=spearman,
            sensitivity=sensitivity,
        )

    # Honesty gate.
    is_ref = bool(encoder.is_reference_geometry)
    warns: List[str] = []
    if not is_ref:
        msg = (
            "NON-REFERENCE ENCODER "
            f"({type(encoder).__name__}, is_reference_geometry=False): this "
            "diagnostic is a SELF-TEST OF THE TOOL, not evidence about H1. The "
            "stub is trivially smooth; these numbers validate plumbing and the "
            "encoder-independent input-side measurement only. Re-run against the "
            "real reference encoder before drawing any conclusion about the "
            "perceptual geometry."
        )
        warns.append(msg)
        if emit_warning:
            warnings.warn(msg, stacklevel=2)

    config = {
        "seed": seed,
        "n_base_poses": n_base_poses,
        "wall_margin": wall_margin,
        "sampling_margin": sampling_margin,
        "translation_eps": [float(e) for e in translation_eps],
        "rotation_eps": [float(e) for e in rotation_eps],
        "metrics_reported": list(DEFAULT_CMP_METRICS),
        "metric_choice_status": (
            "DEFERRED to DINOv2-time; should match the Lexical Consensus lexical "
            "layer metric (same deferred bucket as encoder variant/embedding-type)."
        ),
        "world": {"width": world.width, "height": world.height,
                  "n_objects": len(world.objects)},
        "sensor": {"fov_deg": sensor.fov_deg, "n_rays": sensor.n_rays,
                   "max_range": sensor.max_range},
        "renderer": {"height": renderer.height, "width": renderer.width,
                     "mapping": renderer.mapping, "render_range": renderer.render_range},
    }
    encoder_info = {
        "class": type(encoder).__name__,
        "embedding_dim": int(encoder.embedding_dim),
        "is_reference_geometry": is_ref,
    }
    return DiagnosticResult(
        encoder=encoder_info,
        is_reference_geometry=is_ref,
        warnings=warns,
        config=config,
        sweeps=sweeps,
    )


# ---------------------------------------------------------------------------
# DEBUG ONLY -- researcher-facing plot. Lazy matplotlib import.
# ---------------------------------------------------------------------------

def plot_diagnostic(result: DiagnosticResult, path: Optional[str] = None):
    """DEBUG: visualize each sweep (change-vs-eps and input-vs-embed scatter).

    NOT part of any result. For eyeballing whether the encoder is well-behaved.
    Saves to ``path`` if given. Returns the matplotlib Figure.
    """
    import matplotlib.pyplot as plt

    axes_names = list(result.sweeps.keys())
    fig, grid = plt.subplots(len(axes_names), 2, figsize=(11, 3.2 * len(axes_names)))
    if len(axes_names) == 1:
        grid = grid[None, :]

    banner = ("REFERENCE ENCODER" if result.is_reference_geometry
              else "NON-REFERENCE (self-test of tool, NOT H1 evidence)")
    fig.suptitle(f"DEBUG: perceptual smoothness diagnostic -- {banner}", fontsize=11)

    for row, name in enumerate(axes_names):
        sw = result.sweeps[name]
        eps = np.array(sw.eps_values)
        img_mean = np.array([r["input_image_change"]["mean"] for r in sw.per_eps])
        el2_mean = np.array([r["embed_l2"]["mean"] for r in sw.per_eps])

        ax0 = grid[row, 0]
        ax0.plot(eps, img_mean / (img_mean.max() + _EPS), "o-", label="input image (norm)")
        ax0.plot(eps, el2_mean / (el2_mean.max() + _EPS), "s-", label="embed L2 (norm)")
        ax0.set_title(f"{name}: change vs eps ({sw.unit})")
        ax0.set_xlabel(f"eps ({sw.unit})")
        ax0.set_ylabel("normalized mean change")
        ax0.legend(fontsize=8)
        ax0.grid(True, alpha=0.3)

        ax1 = grid[row, 1]
        rho = sw.spearman["input_image_vs_embed_l2"]
        for r in sw.per_eps:
            ax1.scatter(r["input_image_change"]["mean"], r["embed_l2"]["mean"],
                        c="#e6550d")
        ax1.set_title(f"{name}: input vs embed  (Spearman rho={rho:.2f})")
        ax1.set_xlabel("mean input image change")
        ax1.set_ylabel("mean embed L2 change")
        ax1.grid(True, alpha=0.3)

    fig.tight_layout(rect=(0, 0, 1, 0.97))
    if path is not None:
        fig.savefig(path, dpi=110)
    return fig


# ===========================================================================
# TAIL METRICS -- local-sensitivity distribution stratified by geometric regime.
#
# WHY THIS EXISTS. The mean smoothness curve above can hide the signal H1-border
# needs: it lives in the TAIL of the local-sensitivity distribution -- poses where
# the encoder amplifies a small INPUT change disproportionately. Sensitivity is
# measured RELATIVE to input change (not action magnitude): s = d(embed) / d(input).
# The tail of s is the genuine manifold fracture; a big embedding jump where the
# input also jumped is just the world being discontinuous (what H1-border predicts).
#
# ANTI-CIRCULARITY (load-bearing). Each pose's regime is classified from WORLD
# GEOMETRY ONLY (the god's-eye distance profile), NEVER from the embedding. If
# "border" meant "where the embedding jumps," then finding the tail at borders
# would be a tautology. The classification criterion (geometry) and the measured
# quantity (encoder sensitivity) are independent BY CONSTRUCTION -- that
# independence is what makes tail-mass concentrating at borders a real finding.
# ===========================================================================

def _render_encode(world: World, agent: Agent, sensor: Sensor,
                   renderer: HorizonRenderer, encoder: Encoder):
    """(distances, image, embedding) for one pose. Shared by the sweeps."""
    p = perceive(world, agent, sensor)
    img = renderer.render(p)
    emb = np.asarray(encoder.encode(img), dtype=float)
    return p.distances, img, emb


def _walls_only(world: World) -> World:
    """The same world with interior objects removed (walls only).

    Used purely as GEOMETRY to decide, per ray, whether it lands on an object or
    on the wall behind it -- an occlusion test, encoder-free. If the world has no
    objects it is returned unchanged.
    """
    if not world.objects:
        return world
    return World(width=world.width, height=world.height, objects=())


def regime_features(world: World, agent: Agent, sensor: Sensor = DEFAULT_SENSOR, *,
                    occlusion_eps: float = DEFAULT_OCCLUSION_EPS,
                    walls_only_world: Optional[World] = None) -> Dict[str, float]:
    """Encoder-INDEPENDENT geometric features used to classify a pose's regime.

    Computed ONLY from the raycast distance profile (the god's-eye geometric
    truth from ``world.py``) -- never from any embedding. This is the
    anti-circularity guarantee: nothing here can see the encoder.

    Returns
    -------
    ``min_visible_dist``:
        Distance to the nearest VISIBLE surface (object OR wall) -- ``min`` of the
        distance profile. Drives near-surface vs interior.
    ``max_object_depth_ratio``:
        Largest relative depth step ``(far - near) / near`` between adjacent rays
        where at least one ray lands on an object -- i.e. an object silhouette
        occluding the wall (or another object) behind it. Drives border.
    ``n_object_rays``:
        How many rays land on an object (occlusion count).
    """
    d_full = np.asarray(perceive(world, agent, sensor).distances, dtype=float)
    if world.objects:
        wo = walls_only_world if walls_only_world is not None else _walls_only(world)
        d_walls = np.asarray(perceive(wo, agent, sensor).distances, dtype=float)
        sees_object = d_full < (d_walls - occlusion_eps)
    else:
        sees_object = np.zeros(d_full.shape, dtype=bool)

    min_visible = float(d_full.min()) if d_full.size else float("nan")

    max_ratio = 0.0
    for i in range(d_full.size - 1):
        # A depth step only counts as an occlusion border if an OBJECT is involved;
        # a grazing wall gradient (neither ray on an object) is smooth, not a border.
        if sees_object[i] or sees_object[i + 1]:
            near = float(min(d_full[i], d_full[i + 1]))
            far = float(max(d_full[i], d_full[i + 1]))
            ratio = (far - near) / (near + _EPS)
            if ratio > max_ratio:
                max_ratio = ratio

    return {
        "min_visible_dist": min_visible,
        "max_object_depth_ratio": float(max_ratio),
        "n_object_rays": int(sees_object.sum()),
    }


def classify_pose_regime(world: World, agent: Agent, sensor: Sensor = DEFAULT_SENSOR, *,
                         near_surface_band: float,
                         border_depth_ratio: float = DEFAULT_BORDER_DEPTH_RATIO,
                         occlusion_eps: float = DEFAULT_OCCLUSION_EPS,
                         walls_only_world: Optional[World] = None) -> str:
    """Classify a pose into ``interior`` | ``near_surface`` | ``border``.

    GEOMETRIC and encoder-independent (see :func:`regime_features`). ``border``
    takes precedence (it is H1's hardest stratum): a visible object silhouette
    with a relative depth step >= ``border_depth_ratio``. Otherwise ``near_surface``
    if the nearest visible surface is within ``near_surface_band``; else
    ``interior`` (open view, nearest surface far).
    """
    f = regime_features(world, agent, sensor, occlusion_eps=occlusion_eps,
                        walls_only_world=walls_only_world)
    if f["n_object_rays"] > 0 and f["max_object_depth_ratio"] >= border_depth_ratio:
        return "border"
    if f["min_visible_dist"] <= near_surface_band:
        return "near_surface"
    return "interior"


# ===========================================================================
# ADDED DIMENSION 1 -- TRANSITION LABELS (geometric, encoder-independent).
#
# For each (base pose, axis, eps) perturbation -- i.e. each transition from a pose
# to its perturbed pose -- these labels are computed from the per-ray ENTITY that
# each ray's nearest hit lands on, BEFORE and AFTER, using WORLD GEOMETRY ONLY.
#
# ENTITY-AWARE (this is a horizon discontinuity, not a wall/object binary). Every
# surface belongs to a stable entity: the outer boundary is ONE entity (all four
# walls -- trivial background geometry, treated consistently), and each interior
# object is its own entity (object-0, object-1, ...). ``hitset_changed`` fires when
# a ray's nearest hit moves to a DIFFERENT entity -- wall->object, object->wall AND
# object-A->object-B all count. Sliding WITHIN one entity (a ray moving between two
# edges of the SAME square) does NOT count: same entity, continuous surface, no
# horizon discontinuity. This is the geometric definition of a horizon
# discontinuity (the ray jumped from one surface to a distinct one); it captures
# object-object transitions without the noise of raw segment-identity (which would
# flag every micro-rotation along a single object's edges).
#
# INVESTIGATOR-ONLY (hard boundary). The entity id is god's-eye truth from
# ``seed_world.world.raycast_entity_ids`` -- used ONLY here for analysis-side
# labeling. It NEVER enters the agent's percept or any policy: the agent still sees
# distances only and has no notion of "object-1". Same investigator-vs-agent
# boundary as INSTINCT.md and the pose-regime classifier; a leak-guard test asserts
# it structurally (Percept carries no entity field; perception.py never consumes
# raycast_entity_ids).
#
# ANTI-CIRCULARITY (load-bearing, same discipline as classify_pose_regime). The
# label criterion is INDEPENDENT of the measured sensitivity by construction: the
# labeller takes no encoder and cannot see any embedding. So "sensitivity
# concentrates where the hitset changed" cannot be a tautology.
#
# NO MAGNITUDE THRESHOLDS. Every label is a DISCRETE geometric event ("a ray's
# nearest entity changed") -- full stop. There is deliberately NO "changed if the
# distance dropped more than X" knob; such a knob could be tuned to make the data
# look clean, which is exactly the circularity this discipline forbids. The only
# epsilon anywhere in the geometry is the pre-existing float-rounding guard inside
# the raycast (parallel-ray tolerance / ``occlusion_eps`` for the SEPARATE occlusion
# used by the pose-regime path) -- not a magnitude knob for the transition labels.
# ===========================================================================

def _surface_hit_profile(world: World, agent: Agent, sensor: Sensor = DEFAULT_SENSOR, *,
                         occlusion_eps: float = DEFAULT_OCCLUSION_EPS,
                         walls_only_world: Optional[World] = None):
    """(distances, sees_object) for one pose -- the encoder-free occlusion geometry.

    ``sees_object[i]`` is True where ray ``i``'s nearest hit is an OBJECT (it lands
    nearer than the walls-only distance by at least ``occlusion_eps``); otherwise the
    ray hits a wall/background. This is the occlusion test :func:`regime_features`
    uses; it feeds the POSE-REGIME path (near_wall/near_object), NOT the transition
    labels (which are entity-aware -- see :func:`_entity_hit_profile`).
    """
    d_full = np.asarray(perceive(world, agent, sensor).distances, dtype=float)
    if world.objects:
        wo = walls_only_world if walls_only_world is not None else _walls_only(world)
        d_walls = np.asarray(perceive(wo, agent, sensor).distances, dtype=float)
        sees_object = d_full < (d_walls - occlusion_eps)
    else:
        sees_object = np.zeros(d_full.shape, dtype=bool)
    return d_full, sees_object


def _nearest_type(d_full: np.ndarray, sees_object: np.ndarray) -> str:
    """Surface type ('wall'|'object') of the NEAREST hit in the cone (argmin ray)."""
    if d_full.size == 0:
        return "wall"
    i = int(np.argmin(d_full))
    return "object" if bool(sees_object[i]) else "wall"


def _entity_hit_profile(world: World, agent: Agent, sensor: Sensor = DEFAULT_SENSOR):
    """(distances, entity_ids) per ray -- the entity-aware, encoder-free hit geometry.

    ``entity_ids[i]`` is the entity of ray ``i``'s nearest hit:
    ``WALL_ENTITY_ID`` (= -1) for the outer boundary/background (all four walls, one
    entity) and ``k >= 0`` for interior object ``world.objects[k]``. Investigator-
    side god's-eye labeling only (see :func:`seed_world.world.raycast_entity_ids`);
    NEVER surfaced through the percept.
    """
    d_full = np.asarray(perceive(world, agent, sensor).distances, dtype=float)
    entity_ids = raycast_entity_ids(world, agent, sensor)
    return d_full, entity_ids


def _nearest_type_from_entities(d_full: np.ndarray, entity_ids: np.ndarray) -> str:
    """'wall'|'object' of the NEAREST hit, from entity ids (object == id >= 0)."""
    if d_full.size == 0:
        return "wall"
    i = int(np.argmin(d_full))
    return "object" if int(entity_ids[i]) >= 0 else "wall"


def _entity_transition(d0, e0, d1, e1) -> "TransitionLabels":
    """Build :class:`TransitionLabels` from before/after (distances, entity_ids).

    ENTITY-AWARE core, shared by :func:`compute_transition_labels` and the sweep
    loop so both label transitions identically. An entity id ``>= 0`` is an object;
    ``< 0`` is the boundary/background. ``hitset_changed`` = any ray's nearest entity
    changed (object-object counts); ``enters`` = some ray went background->object;
    ``leaves`` = the reverse. Discrete events; no magnitude threshold.
    """
    e0 = np.asarray(e0)
    e1 = np.asarray(e1)
    obj0 = e0 >= 0
    obj1 = e1 >= 0
    changed = bool(np.any(e0 != e1))          # ANY entity change (incl. object<->object)
    enters = bool(np.any(~obj0 & obj1))       # background -> object (any object entity)
    leaves = bool(np.any(obj0 & ~obj1))       # object -> background
    # TYPE-SPLIT of enters/leaves (added -- see the WALL-vs-OBJECT ENTERS note below).
    # Per-ray directed events: object appears (wall->object), object disappears
    # (object->wall). The wall/background is a SINGLE entity, so "wall becomes nearest
    # on a ray" is exactly the same per-ray event as "an object left that ray": hence
    # wall_enters == object_leaves and wall_leaves == object_enters BY CONSTRUCTION in
    # this world. Both names are kept so the DIRECTION is explicit and the pair will
    # diverge if the walls ever become distinct entities; today they mirror.
    object_enters = enters                    # wall/background -> object (H1-relevant)
    object_leaves = leaves                    # object -> wall/background (H1-relevant)
    wall_enters = leaves                      # wall/background becomes nearest (trivial)
    wall_leaves = enters                      # wall/background stops being nearest
    return TransitionLabels(
        hitset_changed=changed,
        surface_enters_fov=enters,
        surface_leaves_fov=leaves,
        object_enters_fov=object_enters,
        object_leaves_fov=object_leaves,
        wall_enters_fov=wall_enters,
        wall_leaves_fov=wall_leaves,
        min_distance_before=float(d0.min()) if d0.size else float("nan"),
        min_distance_after=float(d1.min()) if d1.size else float("nan"),
        nearest_surface_type_before=_nearest_type_from_entities(d0, e0),
        nearest_surface_type_after=_nearest_type_from_entities(d1, e1),
    )


@dataclass
class TransitionLabels:
    """Geometric, encoder-INDEPENDENT labels for ONE pose -> perturbed-pose transition.

    All fields are computed from the per-ray ENTITY each ray's nearest hit lands on,
    before/after, using world geometry only (see the section note above).
    Deterministic; no dependence on any encoder. ``hitset_changed`` is ENTITY-AWARE:
    it fires for wall<->object AND object-A->object-B, but NOT for sliding within a
    single entity's continuous surface.
    """

    hitset_changed: bool
    surface_enters_fov: bool            # COARSE (kept): any ray background -> object
    surface_leaves_fov: bool            # COARSE (kept): any ray object -> background
    min_distance_before: float
    min_distance_after: float
    nearest_surface_type_before: str   # "wall" | "object"
    nearest_surface_type_after: str    # "wall" | "object"
    # TYPE-SPLIT of the coarse enters/leaves (added). object_* are the H1-relevant
    # object discontinuities; wall_* are the trivial wall/background mirror. In this
    # single-wall-entity world wall_enters_fov == object_leaves_fov and
    # wall_leaves_fov == object_enters_fov BY CONSTRUCTION (see _entity_transition);
    # both names are kept so the direction is explicit and they diverge if the walls
    # ever become distinct entities.
    object_enters_fov: bool = False
    object_leaves_fov: bool = False
    wall_enters_fov: bool = False
    wall_leaves_fov: bool = False


def compute_transition_labels(world: World, agent_before: Agent, agent_after: Agent,
                              sensor: Sensor = DEFAULT_SENSOR) -> TransitionLabels:
    """Label a transition from ``agent_before`` to ``agent_after`` -- geometry only.

    - ``hitset_changed``: any ray's nearest hit moved to a DIFFERENT ENTITY. The
      outer boundary is one entity and each object is its own, so wall->object,
      object->wall AND object-A->object-B all fire; sliding within one entity does
      NOT. This is the geometric horizon-discontinuity criterion.
    - ``surface_enters_fov``: some ray went boundary/background -> an object entity
      (a nearer object surface appeared in that ray).
    - ``surface_leaves_fov``: the reverse (object -> boundary/background).
    - ``object_enters_fov`` / ``object_leaves_fov`` / ``wall_enters_fov`` /
      ``wall_leaves_fov``: the type-split of enters/leaves. ``object_*`` are the
      H1-relevant object discontinuities; ``wall_*`` the trivial wall/background
      mirror (identical to ``object_leaves``/``object_enters`` in this single-wall-
      entity world -- kept distinct for direction and future multi-wall entities).
    - ``min_distance_before/after``: nearest hit distance in the cone.
    - ``nearest_surface_type_before/after``: that nearest hit's type (wall|object).

    All booleans are DISCRETE geometric events with NO magnitude threshold. Takes NO
    encoder -- the anti-circularity guarantee is structural (asserted in the tests).
    Entity identity is investigator-side god's-eye truth only and never reaches the
    percept.
    """
    d0, e0 = _entity_hit_profile(world, agent_before, sensor)
    d1, e1 = _entity_hit_profile(world, agent_after, sensor)
    return _entity_transition(d0, e0, d1, e1)


# ===========================================================================
# ADDED DIMENSION 2 -- WALL-NEAR vs OBJECT-NEAR split of the near_surface regime.
#
# The near_surface pose regime CONFLATES being near a wall (a large flat boundary
# -- trivial background geometry, the very thing the C5 walls-only gate exists to
# discount) with being near an object (a localized surface -- the discontinuity H1
# cares about). We SPLIT it into near_wall / near_object using the SAME geometric
# surface-type test -- WITHOUT touching classify_pose_regime, which still returns
# interior/near_surface/border verbatim (comparability with the prior run). This
# tests whether a "high-gain near-surface" signal is really "high-gain near-object"
# (which would partly reconcile with H1-border) or is driven by trivial walls.
# ===========================================================================

def nearest_surface_type(world: World, agent: Agent, sensor: Sensor = DEFAULT_SENSOR, *,
                         occlusion_eps: float = DEFAULT_OCCLUSION_EPS,
                         walls_only_world: Optional[World] = None) -> str:
    """'wall' | 'object': type of the nearest visible surface. Geometry only."""
    d_full, sees_object = _surface_hit_profile(
        world, agent, sensor, occlusion_eps=occlusion_eps,
        walls_only_world=walls_only_world)
    return _nearest_type(d_full, sees_object)


def refine_pose_regime(base_regime: str, world: World, agent: Agent,
                       sensor: Sensor = DEFAULT_SENSOR, *,
                       occlusion_eps: float = DEFAULT_OCCLUSION_EPS,
                       walls_only_world: Optional[World] = None) -> str:
    """Refine near_surface -> near_wall|near_object; other regimes pass through.

    Layered ON TOP of :func:`classify_pose_regime`: it never re-decides interior or
    border, so the original three-way classification is preserved unchanged, and the
    four refined labels collapse back to the three original ones exactly (near_wall
    and near_object both come from -- and only from -- near_surface).
    """
    if base_regime != "near_surface":
        return base_regime
    t = nearest_surface_type(world, agent, sensor, occlusion_eps=occlusion_eps,
                             walls_only_world=walls_only_world)
    return "near_object" if t == "object" else "near_wall"


# ===========================================================================
# STRATIFIED POSE SAMPLING + NATURAL-PROPORTION RECORDING.
#
# The stratified sampler and the natural-proportion draw BOTH label poses with the
# IDENTICAL geometric criterion the diagnostic itself uses (:func:`classify_pose_regime`
# + :func:`refine_pose_regime`, via :func:`_classify_base_and_refined`). Stratification
# is a SEARCH over which poses to keep; it adds no rule and changes no label -- the
# anti-contamination guarantee. See the STRATIFY_REGIMES / SAMPLING_MODES block above.
# ===========================================================================

def _classify_base_and_refined(world: World, agent: Agent, sensor: Sensor, *,
                               near_surface_band: float,
                               border_depth_ratio: float,
                               occlusion_eps: float,
                               walls_only_world: Optional[World]):
    """(base 3-regime, refined 4-regime) label for one pose -- the EXISTING classifier.

    A thin shared wrapper over :func:`classify_pose_regime` + :func:`refine_pose_regime`
    so the stratified sampler and the natural-proportion draw label poses with exactly
    the geometric criterion the diagnostic uses. It introduces NO new rule: search only.
    """
    base = classify_pose_regime(world, agent, sensor,
                                near_surface_band=near_surface_band,
                                border_depth_ratio=border_depth_ratio,
                                occlusion_eps=occlusion_eps,
                                walls_only_world=walls_only_world)
    refined = refine_pose_regime(base, world, agent, sensor,
                                 occlusion_eps=occlusion_eps,
                                 walls_only_world=walls_only_world)
    return base, refined


def natural_regime_proportions(world: World, n: int, margin: float, *, seed: int,
                               sensor: Sensor = DEFAULT_SENSOR,
                               near_surface_band: float,
                               border_depth_ratio: float = DEFAULT_BORDER_DEPTH_RATIO,
                               occlusion_eps: float = DEFAULT_OCCLUSION_EPS,
                               walls_only_world: Optional[World] = None) -> Dict:
    """Natural regime frequencies from a SEPARATE uniform draw (context, not measured on).

    Draws ``n`` poses uniformly (the SAME sampler and ``margin`` the uniform mode uses)
    and classifies each with the EXISTING geometric classifier, returning per-regime
    counts and proportions for BOTH the 3 base regimes and the 4 refined regimes.

    This is the HONEST denominator for a stratified run: it records what fraction of
    space each regime actually occupies under normal (uniform) motion, so a regime the
    stratified sample deliberately over-samples (near_object) is never confused with one
    that dominates the agent's actual experience. Fully reproducible from ``seed``, and
    independent of the stratified sample's own RNG stream.
    """
    if walls_only_world is None:
        walls_only_world = _walls_only(world)
    poses = sample_base_poses(world, n, margin, seed=seed)
    base_counts = {r: 0 for r in REGIMES}
    refined_counts = {r: 0 for r in REGIMES_REFINED}
    for a in poses:
        base, refined = _classify_base_and_refined(
            world, a, sensor, near_surface_band=near_surface_band,
            border_depth_ratio=border_depth_ratio, occlusion_eps=occlusion_eps,
            walls_only_world=walls_only_world)
        base_counts[base] += 1
        refined_counts[refined] += 1
    total = len(poses)
    return {
        "n": int(total),
        "seed": int(seed),
        "counts": base_counts,
        "counts_refined": refined_counts,
        "proportions": {r: (base_counts[r] / total if total else float("nan"))
                        for r in REGIMES},
        "proportions_refined": {r: (refined_counts[r] / total if total else float("nan"))
                                for r in REGIMES_REFINED},
        "note": ("Natural regime frequencies under UNIFORM sampling -- the fraction of "
                 "space each regime occupies under normal motion. This is CONTEXT for "
                 "the stratified sample, which deliberately over-samples rare regimes; "
                 "the two must never be conflated."),
    }


@dataclass
class StratifiedSampleResult:
    """Poses drawn so each refined regime meets a minimum count (SEARCH, not labels).

    ``poses`` is a UNIFORM base (``n_uniform_base`` draws, kept in full so the common
    regimes carry their natural counts -- the ~400-500 "effective" sample) PLUS top-up
    poses drawn by rejection until every regime in ``stratify_regimes`` reaches
    ``min_per_regime`` (or ``max_draws`` uniform draws are made). Each pose's
    ``base_regimes`` / ``refined_regimes`` label is from the EXISTING classifier;
    stratification chose WHICH poses to keep, never how they are labeled -- so
    re-classifying ``poses`` reproduces these labels byte-for-byte (anti-contamination).
    """

    poses: List[Agent]
    base_regimes: List[str]                  # 3-regime label per returned pose
    refined_regimes: List[str]               # 4-regime label per returned pose
    stratified_counts: Dict[str, int]        # refined-regime counts in `poses`
    stratified_counts_base: Dict[str, int]   # base 3-regime counts in `poses`
    min_per_regime: int
    stratify_regimes: List[str]
    n_uniform_base: int                      # poses from the uniform base phase
    n_extra: int                             # top-up poses added beyond the base
    n_draws_total: int                       # uniform draws made (kept + rejected)
    quota_met: Dict[str, bool]               # per target regime: reached the floor?


def sample_base_poses_stratified(world: World, n_uniform_base: int, min_per_regime: int,
                                 margin: float, *, seed: int,
                                 sensor: Sensor = DEFAULT_SENSOR,
                                 near_surface_band: float,
                                 border_depth_ratio: float = DEFAULT_BORDER_DEPTH_RATIO,
                                 occlusion_eps: float = DEFAULT_OCCLUSION_EPS,
                                 walls_only_world: Optional[World] = None,
                                 stratify_regimes=STRATIFY_REGIMES,
                                 max_draws: int = DEFAULT_STRATIFIED_MAX_DRAWS
                                 ) -> StratifiedSampleResult:
    """Draw poses so each refined regime has >= ``min_per_regime`` -- SEARCH ONLY.

    Two phases over ONE reproducible RNG stream (deterministic from ``seed``):

      1. UNIFORM BASE -- ``n_uniform_base`` poses drawn uniformly, ALL kept. This gives
         the common regimes their natural counts (the ~400-500 effective sample).
      2. TOP-UP -- keep drawing uniform candidates and keep ONLY those whose refined
         regime is still below ``min_per_regime``, until every regime in
         ``stratify_regimes`` meets the floor, or ``max_draws`` total uniform draws are
         made (the anti-infinite-loop cap).

    The regime of every candidate comes from the EXISTING geometric classifier
    (:func:`_classify_base_and_refined`); this function only decides which poses to
    KEEP, so it cannot change any classification. A regime that is geometrically
    unreachable in ``world`` (e.g. no objects -> no near_object) simply never fills;
    its ``quota_met`` entry is False and the caller emits a prominent warning -- the
    rare-regime tail is honestly flagged as still under-powered rather than silently
    padded.

    ``margin`` matches the uniform sampler's convention (large enough that a full-eps
    perturbation stays in bounds). Uniform sampling remains available separately via
    :func:`sample_base_poses`; this is the opt-in stratified search.
    """
    if margin <= 0 or margin >= min(world.width, world.height) / 2:
        raise ValueError("margin must be positive and smaller than half the "
                         "smaller world dimension.")
    if n_uniform_base < 0:
        raise ValueError("n_uniform_base must be >= 0.")
    if min_per_regime < 0:
        raise ValueError("min_per_regime must be >= 0.")
    if walls_only_world is None:
        walls_only_world = _walls_only(world)

    rng = np.random.default_rng(seed)
    targets = [str(r) for r in stratify_regimes]

    def _draw_one() -> Agent:
        # One candidate at a time (interleaving draw + classify + accept). This has its
        # OWN reproducible stream; it need not match sample_base_poses's vectorized
        # sequence -- determinism only requires same seed -> same output, which holds.
        x = float(rng.uniform(margin, world.width - margin))
        y = float(rng.uniform(margin, world.height - margin))
        h = float(rng.uniform(0.0, 2.0 * math.pi))
        return Agent(x=x, y=y, heading=h)

    def _classify(a: Agent):
        return _classify_base_and_refined(
            world, a, sensor, near_surface_band=near_surface_band,
            border_depth_ratio=border_depth_ratio, occlusion_eps=occlusion_eps,
            walls_only_world=walls_only_world)

    kept_poses: List[Agent] = []
    kept_base: List[str] = []
    kept_refined: List[str] = []
    strat_counts = {r: 0 for r in REGIMES_REFINED}
    strat_counts_base = {r: 0 for r in REGIMES}
    n_draws = 0

    def _keep(a: Agent, base: str, refined: str) -> None:
        kept_poses.append(a)
        kept_base.append(base)
        kept_refined.append(refined)
        strat_counts[refined] += 1
        strat_counts_base[base] += 1

    # Phase 1: uniform base -- every pose kept (natural counts for common regimes).
    for _ in range(n_uniform_base):
        a = _draw_one()
        n_draws += 1
        base, refined = _classify(a)
        _keep(a, base, refined)
    n_after_base = len(kept_poses)

    # Phase 2: rejection top-up -- keep only under-quota target regimes.
    def _all_met() -> bool:
        return all(strat_counts[r] >= min_per_regime for r in targets)

    while not _all_met() and n_draws < max_draws:
        a = _draw_one()
        n_draws += 1
        base, refined = _classify(a)
        if refined in targets and strat_counts[refined] < min_per_regime:
            _keep(a, base, refined)
        # otherwise: drawn (counts toward n_draws + the natural denominator) but not
        # needed for any quota -> discarded. It does NOT enter the measured sample.

    quota_met = {r: strat_counts[r] >= min_per_regime for r in targets}
    return StratifiedSampleResult(
        poses=kept_poses,
        base_regimes=kept_base,
        refined_regimes=kept_refined,
        stratified_counts={k: int(v) for k, v in strat_counts.items()},
        stratified_counts_base={k: int(v) for k, v in strat_counts_base.items()},
        min_per_regime=int(min_per_regime),
        stratify_regimes=targets,
        n_uniform_base=int(n_after_base),
        n_extra=int(len(kept_poses) - n_after_base),
        n_draws_total=int(n_draws),
        quota_met=quota_met,
    )


# --- sensitivity + distribution summary + flags (pure, testable) -----------

def _sensitivity_ratio(dz: float, dx: float, floor: float = DEFAULT_DX_FLOOR) -> float:
    """Input-relative local sensitivity ``d_z / d_x`` (NaN if ``d_x`` degenerate).

    ``d_x`` is the INPUT change (raw distance vector or rendered image), NEVER the
    action magnitude. A big ``d_z`` where ``d_x`` barely moved is manifold fracture
    (the tail we want); a big ``d_z`` where ``d_x`` also jumped is just the world
    being discontinuous. Only exact-degenerate ``d_x`` (below ``floor``) is dropped
    -- a tiny-but-nonzero ``d_x`` is precisely the pathology this metric surfaces,
    so it is NOT floored away.
    """
    return dz / dx if dx > floor else float("nan")


def _pname(q: float) -> str:
    q = float(q)
    return str(int(q)) if q.is_integer() else str(q).replace(".", "_")


def _summarize_distribution(values, percentiles=DEFAULT_TAIL_PERCENTILES,
                            robust_max_k: int = DEFAULT_ROBUST_MAX_K) -> Dict[str, float]:
    """Full distribution summary: mean/median/std, percentiles, robust max.

    ``robust_max`` = mean of the top-``k`` values (NOT the raw max, which is a
    single outlier). All percentile keys are named ``p90``, ``p95``, ``p99``,
    ``p99_5`` (dots -> underscores).
    """
    a = np.asarray(values, dtype=float)
    a = a[np.isfinite(a)]
    out: Dict[str, float] = {"n": int(a.size)}
    if a.size == 0:
        nan = float("nan")
        out.update({"mean": nan, "median": nan, "std": nan,
                    "robust_max": nan, "raw_max": nan, "min": nan})
        for q in percentiles:
            out[f"p{_pname(q)}"] = nan
        return out
    out["mean"] = float(a.mean())
    out["median"] = float(np.median(a))
    out["std"] = float(a.std())
    for q in percentiles:
        out[f"p{_pname(q)}"] = float(np.percentile(a, q))
    k = max(1, min(int(robust_max_k), a.size))
    out["robust_max"] = float(np.sort(a)[-k:].mean())
    out["raw_max"] = float(a.max())
    out["min"] = float(a.min())
    return out


def _tail_dominates(summary: Dict[str, float], ratio: float) -> bool:
    """True when a regime's tail (p99) dwarfs its mean -- the mislead-by-mean case."""
    mean = summary.get("mean", float("nan"))
    p99 = summary.get("p99", float("nan"))
    if not (math.isfinite(mean) and math.isfinite(p99)) or mean <= 0.0:
        return False
    return (p99 / mean) > ratio


def _ordering_matches_h1(interior: float, near: float, border: float):
    """interior <= near_surface <= border on the tail? None if any is undefined."""
    if not all(math.isfinite(v) for v in (interior, near, border)):
        return None
    return bool(interior <= near <= border)


# ===========================================================================
# BOOTSTRAP CONFIDENCE INTERVALS -- turn point tail statistics into CIs.
#
# The failure mode this exists for: a point p99 of 49.61 that was really an n=3
# outlier. Resampling the per-observation sensitivity values (with replacement) and
# recomputing the statistic gives a CI whose WIDTH exposes exactly that fragility.
# Vectorized (one (n_resamples, n) index draw per bin); deterministic from a fixed
# rng. NOTE: the resampling unit is the stored per-(pose, eps) sensitivity value --
# the observation the tail is computed over -- not the pose (bins are not keyed by
# pose). This is the standard bin-level bootstrap; it is honest about what it
# resamples and is stated as such in the config.
# ===========================================================================

def _tail_stat(values: np.ndarray, kind: str, q: Optional[float],
               robust_max_k: int) -> np.ndarray:
    """Vectorized tail statistic over the LAST axis of ``values``.

    ``kind`` is ``"percentile"`` (needs ``q``) or ``"robust_max"`` (mean of the top
    ``robust_max_k``). Accepts 1-D (returns a scalar array) or 2-D (row-wise, for the
    bootstrap resample matrix). Encapsulates the SAME definitions as
    :func:`_summarize_distribution` so CI point estimates match the reported summary.
    """
    a = np.asarray(values, dtype=float)
    if kind == "percentile":
        return np.percentile(a, q, axis=-1)
    if kind == "robust_max":
        k = max(1, min(int(robust_max_k), a.shape[-1]))
        return np.sort(a, axis=-1)[..., -k:].mean(axis=-1)
    raise ValueError(f"unknown tail-stat kind {kind!r}")


def _bootstrap_ci(values, kind: str, *, q: Optional[float] = None,
                  robust_max_k: int = DEFAULT_ROBUST_MAX_K,
                  n_resamples: int = DEFAULT_N_RESAMPLES,
                  ci_level: float = DEFAULT_CI_LEVEL,
                  rng: Optional[np.random.Generator] = None,
                  min_n: int = DEFAULT_MIN_BOOTSTRAP_N) -> Dict[str, float]:
    """Point estimate + percentile bootstrap CI for one tail statistic of ``values``.

    Returns ``{"point", "lo", "hi", "n", "ci_level"}``. If fewer than ``min_n`` finite
    values, the CI is NaN (too few to resample -- reported, never faked). Deterministic
    given ``rng``.
    """
    a = np.asarray(values, dtype=float)
    a = a[np.isfinite(a)]
    n = int(a.size)
    lo_q = 100.0 * (1.0 - ci_level) / 2.0
    hi_q = 100.0 * (1.0 - (1.0 - ci_level) / 2.0)
    out = {"point": float("nan"), "lo": float("nan"), "hi": float("nan"),
           "n": n, "ci_level": float(ci_level)}
    if n == 0:
        return out
    out["point"] = float(_tail_stat(a, kind, q, robust_max_k))
    if n < min_n:
        return out                              # point kept; CI undefined (too few)
    if rng is None:
        rng = np.random.default_rng(DEFAULT_BOOTSTRAP_SEED)
    idx = rng.integers(0, n, size=(int(n_resamples), n))
    boot = _tail_stat(a[idx], kind, q, robust_max_k)      # (n_resamples,)
    out["lo"] = float(np.percentile(boot, lo_q))
    out["hi"] = float(np.percentile(boot, hi_q))
    return out


def _bootstrap_ratio_ci(values_high, values_ref, kind: str, *, q: Optional[float] = None,
                        robust_max_k: int = DEFAULT_ROBUST_MAX_K,
                        n_resamples: int = DEFAULT_N_RESAMPLES,
                        ci_level: float = DEFAULT_CI_LEVEL,
                        rng: Optional[np.random.Generator] = None,
                        min_n: int = DEFAULT_MIN_BOOTSTRAP_N) -> Dict[str, float]:
    """Point ratio ``stat(high)/stat(ref)`` + bootstrap CI (both bins resampled).

    Each resample draws BOTH bins independently and takes the ratio of their tail
    statistics; the CI is the percentile interval of those ratios. Returns
    ``{"ratio", "lo", "hi", "n_high", "n_ref", "ci_level"}``; NaN CI if either bin is
    below ``min_n``. Deterministic given ``rng``.
    """
    ah = np.asarray(values_high, dtype=float); ah = ah[np.isfinite(ah)]
    ar = np.asarray(values_ref, dtype=float); ar = ar[np.isfinite(ar)]
    nh, nr = int(ah.size), int(ar.size)
    lo_q = 100.0 * (1.0 - ci_level) / 2.0
    hi_q = 100.0 * (1.0 - (1.0 - ci_level) / 2.0)
    out = {"ratio": float("nan"), "lo": float("nan"), "hi": float("nan"),
           "n_high": nh, "n_ref": nr, "ci_level": float(ci_level)}
    if nh == 0 or nr == 0:
        return out
    ph = float(_tail_stat(ah, kind, q, robust_max_k))
    pr = float(_tail_stat(ar, kind, q, robust_max_k))
    out["ratio"] = (ph / pr) if pr > 0.0 else float("nan")
    if nh < min_n or nr < min_n:
        return out
    if rng is None:
        rng = np.random.default_rng(DEFAULT_BOOTSTRAP_SEED)
    bh = _tail_stat(ah[rng.integers(0, nh, size=(int(n_resamples), nh))], kind, q, robust_max_k)
    br = _tail_stat(ar[rng.integers(0, nr, size=(int(n_resamples), nr))], kind, q, robust_max_k)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratios = np.where(br > 0.0, bh / br, np.nan)
    ratios = ratios[np.isfinite(ratios)]
    if ratios.size:
        out["lo"] = float(np.percentile(ratios, lo_q))
        out["hi"] = float(np.percentile(ratios, hi_q))
    return out


def _intervals_overlap(lo1: float, hi1: float, lo2: float, hi2: float):
    """Do closed intervals [lo1,hi1] and [lo2,hi2] overlap? None if any bound is NaN."""
    if not all(math.isfinite(v) for v in (lo1, hi1, lo2, hi2)):
        return None
    return bool(lo1 <= hi2 and lo2 <= hi1)


def _bootstrap_tail_cis_for_bin(values, *, percentiles, robust_max_k, n_resamples,
                                ci_level, rng, min_n) -> Dict:
    """CIs for p95/p99/robust_max of one bin (keys ``p95``, ``p99``, ``robust_max``)."""
    out: Dict = {}
    for q in percentiles:
        out[f"p{_pname(q)}"] = _bootstrap_ci(
            values, "percentile", q=q, robust_max_k=robust_max_k,
            n_resamples=n_resamples, ci_level=ci_level, rng=rng, min_n=min_n)
    out["robust_max"] = _bootstrap_ci(
        values, "robust_max", robust_max_k=robust_max_k, n_resamples=n_resamples,
        ci_level=ci_level, rng=rng, min_n=min_n)
    return out


def build_tail_cis(samples_refined_tree, *, ci_percentiles=(95.0, 99.0),
                   robust_max_k=DEFAULT_ROBUST_MAX_K, n_resamples=DEFAULT_N_RESAMPLES,
                   ci_level=DEFAULT_CI_LEVEL, bootstrap_seed=DEFAULT_BOOTSTRAP_SEED,
                   min_n=DEFAULT_MIN_BOOTSTRAP_N) -> Dict:
    """Bootstrap tail CIs over ``samples_refined[axis][denom][regime]`` -> value list.

    One deterministic rng streamed over bins in SORTED order (so the result is fixed
    given ``bootstrap_seed`` regardless of dict iteration order). Returns
    ``axis -> denom -> regime -> {p95, p99, robust_max} -> {point, lo, hi, n}``.
    """
    rng = np.random.default_rng(bootstrap_seed)
    out: Dict = {}
    for axis in sorted(samples_refined_tree):
        out[axis] = {}
        for denom in sorted(samples_refined_tree[axis]):
            out[axis][denom] = {}
            for regime in sorted(samples_refined_tree[axis][denom]):
                out[axis][denom][regime] = _bootstrap_tail_cis_for_bin(
                    samples_refined_tree[axis][denom][regime],
                    percentiles=ci_percentiles, robust_max_k=robust_max_k,
                    n_resamples=n_resamples, ci_level=ci_level, rng=rng, min_n=min_n)
    return out


def build_regime_ratio_cis(samples_refined_tree, *,
                           comparisons=REGIME_RATIO_COMPARISONS,
                           ratio_stat=DECISION_RULE_STAT,
                           robust_max_k=DEFAULT_ROBUST_MAX_K,
                           n_resamples=DEFAULT_N_RESAMPLES, ci_level=DEFAULT_CI_LEVEL,
                           bootstrap_seed=DEFAULT_BOOTSTRAP_SEED,
                           min_n=DEFAULT_MIN_BOOTSTRAP_N) -> Dict:
    """Bootstrap CIs for the between-regime ratios the verdict turns on.

    ``ratio_stat`` is ``p95`` | ``p99`` | ``robust_max``. Returns
    ``axis -> denom -> "high_over_ref" -> {ratio, lo, hi, n_high, n_ref}`` for each
    ``(high, ref)`` in ``comparisons`` (e.g. ``near_object_over_interior``). rng is
    streamed deterministically over sorted (axis, denom, comparison).
    """
    kind = "robust_max" if ratio_stat == "robust_max" else "percentile"
    q = None if kind == "robust_max" else float(ratio_stat.lstrip("p").replace("_", "."))
    rng = np.random.default_rng(bootstrap_seed)
    out: Dict = {}
    for axis in sorted(samples_refined_tree):
        out[axis] = {}
        for denom in sorted(samples_refined_tree[axis]):
            out[axis][denom] = {}
            per_regime = samples_refined_tree[axis][denom]
            for high, ref in comparisons:
                key = f"{high}_over_{ref}"
                out[axis][denom][key] = _bootstrap_ratio_ci(
                    per_regime.get(high, []), per_regime.get(ref, []), kind, q=q,
                    robust_max_k=robust_max_k, n_resamples=n_resamples,
                    ci_level=ci_level, rng=rng, min_n=min_n)
    return out


# ===========================================================================
# PRE-COMMITTED DECISION RULE (Odysseus at the mast for the substrate check).
#
# The robustness criterion is fixed in code BEFORE the full run is interpreted and
# evaluated MECHANICALLY from the data. It governs reading this EXPLORATORY check;
# it is NOT a preregistration amendment and touches nothing frozen.
# ===========================================================================

def _dr_stat_kind_q(stat: str):
    kind = "robust_max" if stat == "robust_max" else "percentile"
    q = None if kind == "robust_max" else float(stat.lstrip("p").replace("_", "."))
    return kind, q


def decision_rule_criteria(*, axis=DECISION_RULE_AXIS, denom=DEFAULT_PRIMARY_DENOMINATOR,
                           high_regime=DECISION_RULE_HIGH_REGIME,
                           ref_regime=DECISION_RULE_REF_REGIME,
                           stat=DECISION_RULE_STAT,
                           min_ratio_factor=DEFAULT_DR_MIN_RATIO_FACTOR,
                           ci_level=DEFAULT_CI_LEVEL,
                           n_resamples=DEFAULT_N_RESAMPLES) -> Dict:
    """The PRE-COMMITTED criteria block (stamped into the result before interpretation)."""
    return {
        "axis": axis, "denominator": denom,
        "high_regime": high_regime, "ref_regime": ref_regime, "statistic": stat,
        "min_ratio_factor": float(min_ratio_factor),
        "ci_level": float(ci_level), "n_resamples": int(n_resamples),
        "conditions": {
            "a_ratio_factor": (f"{high_regime} x {axis} {stat} >= "
                               f"{min_ratio_factor} x {ref_regime} x {axis} {stat} "
                               "(point estimate)"),
            "b_ci_nonoverlap": (f"the bootstrap {stat} CIs of {high_regime} and "
                                f"{ref_regime} ({axis}) do NOT overlap"),
            "c_per_seed_ordering": (f"{high_regime} {stat} > {ref_regime} {stat} "
                                    f"({axis}) in EACH seed separately"),
        },
        "verdict_logic": ("robust_signal = true iff a AND b AND c all pass; "
                          "false iff all evaluable and >=1 fails; inconclusive iff "
                          "any condition cannot be evaluated (empty/too-few bin)."),
        "commitment_note": (
            "PRE-COMMITTED before interpreting the full run (Odysseus at the mast). "
            "Governs reading this EXPLORATORY substrate check ONLY -- it is NOT a "
            "preregistration amendment and does not touch PREREGISTRATION.md, the "
            "percept contract, or the regime classifier."),
    }


def evaluate_decision_rule(per_seed_samples_refined, pooled_tail_cis, *,
                           axis=DECISION_RULE_AXIS, denom=DEFAULT_PRIMARY_DENOMINATOR,
                           high_regime=DECISION_RULE_HIGH_REGIME,
                           ref_regime=DECISION_RULE_REF_REGIME,
                           stat=DECISION_RULE_STAT,
                           min_ratio_factor=DEFAULT_DR_MIN_RATIO_FACTOR,
                           robust_max_k=DEFAULT_ROBUST_MAX_K,
                           ci_level=DEFAULT_CI_LEVEL, n_resamples=DEFAULT_N_RESAMPLES) -> Dict:
    """Evaluate the three conditions mechanically and emit the criteria + verdict block.

    ``per_seed_samples_refined`` is a list (one per seed) of
    ``samples_refined[axis][denom][regime] -> value list``. ``pooled_tail_cis`` is the
    output of :func:`build_tail_cis` on the POOLED samples (for the CI-overlap test).
    ``robust_signal`` is ``"true"`` / ``"false"`` / ``"inconclusive"``.
    """
    kind, q = _dr_stat_kind_q(stat)
    stat_key = stat

    # (a) point ratio factor on the POOLED samples.
    pooled_high, pooled_ref = [], []
    for s in per_seed_samples_refined:
        pooled_high += list(s[axis][denom].get(high_regime, []))
        pooled_ref += list(s[axis][denom].get(ref_regime, []))
    ah = np.asarray(pooled_high, float); ah = ah[np.isfinite(ah)]
    ar = np.asarray(pooled_ref, float); ar = ar[np.isfinite(ar)]
    high_p = float(_tail_stat(ah, kind, q, robust_max_k)) if ah.size else float("nan")
    ref_p = float(_tail_stat(ar, kind, q, robust_max_k)) if ar.size else float("nan")
    if math.isfinite(high_p) and math.isfinite(ref_p) and ref_p > 0.0:
        ratio = high_p / ref_p
        a_pass = bool(ratio >= min_ratio_factor)
    else:
        ratio, a_pass = float("nan"), None
    cond_a = {"pass": a_pass, "ratio_point": ratio, "threshold": float(min_ratio_factor),
              "high_stat": high_p, "ref_stat": ref_p}

    # (b) CI non-overlap on the pooled tail CIs.
    hci = pooled_tail_cis.get(axis, {}).get(denom, {}).get(high_regime, {}).get(stat_key, {})
    rci = pooled_tail_cis.get(axis, {}).get(denom, {}).get(ref_regime, {}).get(stat_key, {})
    overlap = _intervals_overlap(hci.get("lo", float("nan")), hci.get("hi", float("nan")),
                                 rci.get("lo", float("nan")), rci.get("hi", float("nan")))
    b_pass = (None if overlap is None else (not overlap))
    cond_b = {"pass": b_pass, "overlap": overlap,
              "high_ci": [hci.get("lo", float("nan")), hci.get("hi", float("nan"))],
              "ref_ci": [rci.get("lo", float("nan")), rci.get("hi", float("nan"))]}

    # (c) per-seed ordering high stat > ref stat, EACH seed separately.
    per_seed = {}
    holds_flags = []
    for i, s in enumerate(per_seed_samples_refined):
        hv = np.asarray(s[axis][denom].get(high_regime, []), float); hv = hv[np.isfinite(hv)]
        rv = np.asarray(s[axis][denom].get(ref_regime, []), float); rv = rv[np.isfinite(rv)]
        h = float(_tail_stat(hv, kind, q, robust_max_k)) if hv.size else float("nan")
        r = float(_tail_stat(rv, kind, q, robust_max_k)) if rv.size else float("nan")
        holds = (None if not (math.isfinite(h) and math.isfinite(r)) else bool(h > r))
        holds_flags.append(holds)
        per_seed[str(i)] = {"high_stat": h, "ref_stat": r, "holds": holds}
    if any(f is None for f in holds_flags) or not holds_flags:
        c_pass = None
    else:
        c_pass = bool(all(holds_flags))
    cond_c = {"pass": c_pass, "n_seeds": len(per_seed_samples_refined), "per_seed": per_seed}

    passes = [cond_a["pass"], cond_b["pass"], cond_c["pass"]]
    if any(p is None for p in passes):
        robust_signal = "inconclusive"
    elif all(passes):
        robust_signal = "true"
    else:
        robust_signal = "false"

    verdict_note = {
        "true": (f"ROBUST candidate signal: {high_regime} x {axis} tail exceeds "
                 f"{ref_regime} by >= {min_ratio_factor}x, CIs disjoint, and the "
                 "ordering holds in every seed. Proceed to EXPLAIN it (e.g. a "
                 "resolution-control experiment) in a later run -- not to reformulate H1."),
        "false": (f"NOT robust: at least one pre-committed condition failed. The "
                  f"{high_regime} x {axis} pattern is best read as small-sample "
                  "structure; document as a null/weak result honestly."),
        "inconclusive": ("INCONCLUSIVE: a condition could not be evaluated (an empty or "
                         "too-few-sample bin). Increase sampling/stratification before "
                         "reading the tail."),
    }[robust_signal]

    return {
        "criteria": decision_rule_criteria(
            axis=axis, denom=denom, high_regime=high_regime, ref_regime=ref_regime,
            stat=stat, min_ratio_factor=min_ratio_factor, ci_level=ci_level,
            n_resamples=n_resamples),
        "evaluation": {
            "a_ratio_factor": cond_a,
            "b_ci_nonoverlap": cond_b,
            "c_per_seed_ordering": cond_c,
            "robust_signal": robust_signal,
            "verdict_note": verdict_note,
        },
    }


# ===========================================================================
# RESOLUTION-CONTROL EXPERIMENT -- blind the near_object x rotation signal against a
# coarse-angular-sampling artifact.
#
# Build the near_object base pose set ONCE (stratified, reference sensor), then measure
# sensitivity over those SAME EXACT poses under several sensor configs. The pose SET and
# its regime LABELS are fixed from the reference sensor -- downstream conditions do NOT
# re-sample and do NOT re-classify -- so the ONLY variable across conditions is the
# sensor. (near_object is rare, ~8% of space, so non-identical pose sets would give
# non-comparable near_object samples; identity is load-bearing.)
# ===========================================================================

def build_stratified_pose_set(world: World, *, seeds=DEFAULT_SEEDS,
                              n_base_poses: int = DEFAULT_N_BASE_POSES,
                              min_per_regime: int = DEFAULT_MIN_PER_REGIME,
                              sensor: Sensor = DEFAULT_SENSOR,
                              wall_margin: float = DEFAULT_WALL_MARGIN,
                              translation_eps: Optional[np.ndarray] = None,
                              near_surface_frac: float = DEFAULT_NEAR_SURFACE_FRAC,
                              border_depth_ratio: float = DEFAULT_BORDER_DEPTH_RATIO,
                              occlusion_eps: float = DEFAULT_OCCLUSION_EPS,
                              stratify_regimes=STRATIFY_REGIMES,
                              stratified_max_draws: int = DEFAULT_STRATIFIED_MAX_DRAWS) -> Dict:
    """Build a POOLED stratified pose set ONCE, with its REFERENCE regime labels.

    Draws stratified poses per seed (classified with ``sensor`` -- the reference config)
    and pools them across seeds. Returns the poses plus their base/refined regime labels
    and provenance. The intended use is the resolution-control experiment: fix the pose
    set HERE, then feed the SAME poses+labels to :func:`run_tail_sensitivity_diagnostic`
    (via ``base_poses`` / ``base_pose_regimes``) under several sensor configs, so the
    only thing that varies across conditions is the sensor.

    ``margin`` is computed exactly as :func:`run_tail_sensitivity_diagnostic` computes
    its sampling margin (from the world-derived translation eps), so a full-eps
    perturbation stays in bounds under all conditions. Fully reproducible from ``seeds``.
    """
    if translation_eps is None:
        t_max = DEFAULT_TRANSLATION_FRAC * min(world.width, world.height)
        translation_eps = np.linspace(t_max / DEFAULT_N_EPS, t_max, DEFAULT_N_EPS)
    else:
        translation_eps = np.asarray(translation_eps, dtype=float)
    margin = wall_margin + (float(np.max(translation_eps)) if translation_eps.size else 0.0)
    band = near_surface_frac * math.hypot(world.width, world.height)
    walls_only = _walls_only(world)

    poses: List[Agent] = []
    base_regimes: List[str] = []
    refined_regimes: List[str] = []
    per_seed_counts: Dict = {}
    for sd in seeds:
        r = sample_base_poses_stratified(
            world, n_base_poses, min_per_regime, margin, seed=int(sd), sensor=sensor,
            near_surface_band=band, border_depth_ratio=border_depth_ratio,
            occlusion_eps=occlusion_eps, walls_only_world=walls_only,
            stratify_regimes=stratify_regimes, max_draws=stratified_max_draws)
        poses += r.poses
        base_regimes += r.base_regimes
        refined_regimes += r.refined_regimes
        per_seed_counts[str(int(sd))] = r.stratified_counts
    return {
        "poses": poses,
        "base_regimes": base_regimes,
        "refined_regimes": refined_regimes,
        "poses_xyh": [[float(a.x), float(a.y), float(a.heading)] for a in poses],
        "margin": float(margin),
        "reference_sensor": {"fov_deg": sensor.fov_deg, "n_rays": sensor.n_rays,
                             "max_range": sensor.max_range},
        "near_surface_band": float(band),
        "seeds": [int(s) for s in seeds],
        "n_poses": len(poses),
        "per_seed_stratified_counts": per_seed_counts,
        "regime_counts_refined": {rg: refined_regimes.count(rg) for rg in REGIMES_REFINED},
        "note": ("Reference pose set for the resolution-control experiment: labels are "
                 "from the REFERENCE sensor and are NOT recomputed per condition; the "
                 "SAME poses are measured under every sensor config, so the only variable "
                 "is the sensor."),
    }


def resolution_control_criteria(*, decisive_condition: str = RC_DECISIVE_CONDITION,
                                high_regime: str = DECISION_RULE_HIGH_REGIME,
                                ref_regime: str = DECISION_RULE_REF_REGIME,
                                axis: str = DECISION_RULE_AXIS,
                                denom: str = DEFAULT_PRIMARY_DENOMINATOR,
                                stat: str = DECISION_RULE_STAT,
                                min_ratio: float = DEFAULT_RC_MIN_RATIO,
                                null_ratio: float = RC_NULL_RATIO,
                                ci_level: float = DEFAULT_CI_LEVEL,
                                n_resamples: int = DEFAULT_N_RESAMPLES) -> Dict:
    """The PRE-COMMITTED resolution-control criterion (stamped before interpretation)."""
    return {
        "decisive_condition": decisive_condition,
        "high_regime": high_regime, "ref_regime": ref_regime, "axis": axis,
        "denominator": denom, "statistic": stat,
        "min_ratio": float(min_ratio), "null_ratio": float(null_ratio),
        "ci_level": float(ci_level), "n_resamples": int(n_resamples),
        "survives_if": (f"in the resolution-matched {decisive_condition} condition, the "
                        f"{high_regime}/{ref_regime} {axis} {stat} ratio ({denom}) is "
                        f">= {min_ratio} AND its bootstrap CI EXCLUDES {null_ratio}"),
        "collapses_if": (f"that ratio < {min_ratio} OR its CI overlaps {null_ratio} "
                         "(the effect was an angular-sampling artifact)"),
        "predicted_signature": (
            f"real geometry: the ratio in {decisive_condition} stays comparable to "
            f"{RC_CONDITION_REFERENCE} (resolution matched, effect persists). Artifact: "
            f"the ratio drops sharply specifically in {decisive_condition}. The "
            f"{RC_CONDITION_WIDE_COARSE}-vs-{decisive_condition} contrast isolates "
            "resolution from FOV."),
        "commitment_note": (
            "PRE-COMMITTED before interpreting the run (Odysseus at the mast). "
            "CONFIRMATORY of the established near_object x rotation signal; governs "
            "reading this EXPLORATORY substrate check ONLY -- NOT a preregistration "
            "amendment, and it touches nothing frozen."),
    }


def evaluate_resolution_control(per_condition_ratio_ci: Dict, *,
                                decisive_condition: str = RC_DECISIVE_CONDITION,
                                min_ratio: float = DEFAULT_RC_MIN_RATIO,
                                null_ratio: float = RC_NULL_RATIO,
                                high_regime: str = DECISION_RULE_HIGH_REGIME,
                                ref_regime: str = DECISION_RULE_REF_REGIME,
                                axis: str = DECISION_RULE_AXIS,
                                denom: str = DEFAULT_PRIMARY_DENOMINATOR,
                                stat: str = DECISION_RULE_STAT,
                                ci_level: float = DEFAULT_CI_LEVEL,
                                n_resamples: int = DEFAULT_N_RESAMPLES) -> Dict:
    """Evaluate the resolution-control rule MECHANICALLY from the per-condition ratio CIs.

    ``per_condition_ratio_ci`` maps each condition name -> the ``{ratio, lo, hi}`` dict
    for the ``high/ref`` tail ratio (as produced by :func:`build_regime_ratio_cis`, key
    ``f"{high}_over_{ref}"``). The verdict reads ONLY the ``decisive_condition``
    (resolution-matched); the other conditions are reported for the full picture.

    ``effect_survives`` is ``"true"`` (ratio >= ``min_ratio`` AND CI excludes
    ``null_ratio``), ``"false"`` (ratio < ``min_ratio`` OR CI overlaps ``null_ratio``),
    or ``"inconclusive"`` (the decisive ratio/CI could not be evaluated -- empty bin).
    """
    dec = per_condition_ratio_ci.get(decisive_condition, {}) or {}
    ratio = dec.get("ratio", float("nan"))
    lo = dec.get("lo", float("nan"))
    hi = dec.get("hi", float("nan"))
    ci_excludes_null = _intervals_overlap(lo, hi, null_ratio, null_ratio)
    if ci_excludes_null is not None:
        ci_excludes_null = not ci_excludes_null   # overlap(interval, point) => contains
    if not (math.isfinite(ratio) and ci_excludes_null is not None):
        effect_survives = "inconclusive"
    elif ratio >= min_ratio and ci_excludes_null:
        effect_survives = "true"
    else:
        effect_survives = "false"

    verdict_note = {
        "true": (f"REAL GEOMETRY: the {high_regime}/{ref_regime} {axis} {stat} ratio "
                 f"survives resolution matching ({decisive_condition}) at >= {min_ratio} "
                 f"with a CI excluding {null_ratio}. The signal is not an artifact of "
                 "coarse angular sampling; proceed to build the predictor."),
        "false": (f"ARTIFACT: the ratio collapses in the resolution-matched "
                  f"{decisive_condition} condition (< {min_ratio} or CI overlaps "
                  f"{null_ratio}). The near_object x rotation tail is best read as coarse "
                  "angular sampling of a localized object, not encoder geometry."),
        "inconclusive": (f"INCONCLUSIVE: the {decisive_condition} ratio/CI could not be "
                         "evaluated (empty/too-few near_object or interior bin). Increase "
                         "stratification before reading the verdict."),
    }[effect_survives]

    return {
        "criteria": resolution_control_criteria(
            decisive_condition=decisive_condition, high_regime=high_regime,
            ref_regime=ref_regime, axis=axis, denom=denom, stat=stat,
            min_ratio=min_ratio, null_ratio=null_ratio, ci_level=ci_level,
            n_resamples=n_resamples),
        "evaluation": {
            "decisive_condition": decisive_condition,
            "decisive_ratio": ratio, "decisive_ci": [lo, hi],
            "ci_excludes_null": ci_excludes_null,
            "per_condition_ratio_ci": per_condition_ratio_ci,
            "effect_survives": effect_survives,
            "verdict_note": verdict_note,
        },
    }


# ===========================================================================
# BOUNDED FACTORIAL FOV x ANGULAR-RESOLUTION RE-DIAGNOSTIC -- characterize the
# specific substrate effect the resolution control surfaced.
#
# The resolution control found the near_object x rotation p99 ratio survives at
# 100deg/64rays (~1.56 deg/ray, ratio ~2.98) but NOT in the resolution-matched
# 180deg/115rays condition (~1.56 deg/ray, ratio ~0.97): matching angular
# resolution alone did NOT preserve the effect, so FOV / render morphology
# interacts with it. This pre-committed follow-up walks a bounded factorial grid
# (FOV x target deg/ray) over ONE frozen base-pose set to decide, mechanically,
# whether the near_object x rotation signal is robust across FOV, FOV-specific, an
# angular-sampling artifact, absent, or inconclusive.
#
# LOAD-BEARING CONTROLS (same discipline as the resolution control):
#   * ONE stratified base-pose set (near_object + interior), built once from the
#     reference sensor; the EXACT same pose IDs / coords / headings / seeds / eps
#     are evaluated under every (fov, target_dpr) cell.
#   * Regime labels are computed ONCE from world geometry and FROZEN across all
#     cells -- never recomputed from FOV-dependent sensor outputs (that would move
#     observation and regime membership together and confound the readout).
#   * The primary readout is ROTATION only; the CI is a PAIRED bootstrap over base
#     pose IDs (the same pose-id resample is reused across every cell), exploiting
#     the paired design instead of treating cells as independent samples.
#
# This is a SUBSTRATE DIAGNOSTIC ONLY. It does NOT gate the downstream predictor
# and does NOT alter H1. The verdict is emitted MECHANICALLY from pre-committed
# criteria; no output is interpreted by hand in this module.
# ===========================================================================

# The bounded factorial grid (CONFIRMED before the run -- do NOT expand).
FF_FOV_DEGREES = (100.0, 140.0, 180.0)
FF_TARGET_DEGREES_PER_RAY = (2.8, 1.56, 0.7)   # coarse -> fine

# The primary readout lives on the SAME axis/regimes/stat as the resolution control.
FF_AXIS: str = DECISION_RULE_AXIS               # "rotation"
FF_HIGH_REGIME: str = DECISION_RULE_HIGH_REGIME  # "near_object"
FF_REF_REGIME: str = DECISION_RULE_REF_REGIME    # "interior"
FF_STAT: str = DECISION_RULE_STAT                # "p99"

# Pre-committed interpretation thresholds (decision params -- NOT H1 / freeze).
FF_STAT_PRESENT_NULL: float = RC_NULL_RATIO      # 1.0: CI lower must EXCEED this to be
                                                 # statistically_present at finest resolution
FF_LARGE_EFFECT_RATIO: float = DEFAULT_RC_MIN_RATIO  # 2.0: ratio >= this AND CI-lower > null
                                                 # => LARGE actionable effect (existence is
                                                 # the CI test; 2.0 only marks "large").
FF_CURVE_FLAT_REL_TOL: float = 0.10              # a coarse->fine step below this fraction of
                                                 # the curve scale is "flat" (p99 has noise --
                                                 # descriptive, NOT perfect monotonicity)

FF_VERDICTS = ("robust_across_fov", "fov_specific", "angular_sampling_artifact",
               "no_effect", "inconclusive")


def factorial_n_rays(fov_deg: float, target_deg_per_ray: float):
    """(n_rays, actual_deg_per_ray) for one factorial cell.

    ``n_rays = round(fov / target_dpr)`` (floored at 1 so the Sensor stays valid);
    ``actual_dpr = fov / n_rays``. The TARGET is the design knob; the ACTUAL is what
    the sensor really delivers after integer rounding -- both are recorded so the
    (small) rounding gap is never hidden.
    """
    if fov_deg <= 0 or target_deg_per_ray <= 0:
        raise ValueError("fov_deg and target_deg_per_ray must be positive.")
    n_rays = max(1, int(round(fov_deg / target_deg_per_ray)))
    return n_rays, float(fov_deg) / n_rays


def classify_curve_shape(values, *, flat_rel_tol: float = FF_CURVE_FLAT_REL_TOL) -> str:
    """Mechanical coarse->fine curve shape: decreasing|flat|increasing|non_monotonic.

    ``values`` are the per-cell ratios ordered COARSE -> FINE (largest actual deg/ray
    first). A consecutive step counts as up/down only if it exceeds a noise tolerance
    ``flat_rel_tol * scale`` (``scale = max(|mean|, 1.0)`` -- ratios sit near 1, so the
    floor keeps the tolerance sane); otherwise it is flat. DESCRIPTIVE input to the
    verdict (not perfect-monotonicity-within-CI, since p99 is noisy):
      * only up steps (>= 1)      -> ``increasing``  (effect grows as the sensor refines)
      * only down steps (>= 1)    -> ``decreasing``  (effect dies as the sensor refines --
                                                      the aliasing signature)
      * both up and down steps    -> ``non_monotonic``
      * neither (all within tol)  -> ``flat``
    """
    a = [float(v) for v in values if math.isfinite(v)]
    if len(a) < 2:
        return "flat"
    scale = max(abs(sum(a) / len(a)), 1.0)
    tol = flat_rel_tol * scale
    diffs = [a[i + 1] - a[i] for i in range(len(a) - 1)]
    up = any(d > tol for d in diffs)
    down = any(d < -tol for d in diffs)
    if up and down:
        return "non_monotonic"
    if up:
        return "increasing"
    if down:
        return "decreasing"
    return "flat"


def factorial_finest_evidence(ratio: float, ci_lo: float, *,
                              null_ratio: float = FF_STAT_PRESENT_NULL,
                              large_ratio: float = FF_LARGE_EFFECT_RATIO) -> Dict:
    """Finest-resolution evidence flags for one FOV (mechanical, from ratio + CI lower).

    ``statistically_present`` = the paired-bootstrap CI lower bound EXCEEDS ``null_ratio``
    (there is an effect). ``large_actionable_effect`` = present AND ``ratio >= large_ratio``
    (the 2.0 threshold marks a LARGE effect, NOT its existence; a present-but-small ratio
    is recorded as present-not-large, never as an artifact).
    """
    present = bool(math.isfinite(ci_lo) and ci_lo > null_ratio)
    large = bool(present and math.isfinite(ratio) and ratio >= large_ratio)
    return {"statistically_present": present, "large_actionable_effect": large,
            "ratio": float(ratio) if math.isfinite(ratio) else float("nan"),
            "ci_lo": float(ci_lo) if math.isfinite(ci_lo) else float("nan")}


def _nanpercentile_flat(a: np.ndarray, q: float) -> float:
    """Percentile over the finite entries of a flattened array (NaN if none)."""
    a = np.asarray(a, dtype=float).reshape(-1)
    a = a[np.isfinite(a)]
    if a.size == 0:
        return float("nan")
    return float(np.percentile(a, q))


def collect_rotation_pose_sensitivity(
    world: World, encoder: Encoder, sensor: Sensor,
    base_poses: List[Agent], base_pose_regimes_refined: List[str], *,
    renderer: Optional[HorizonRenderer] = None,
    rotation_eps: Optional[np.ndarray] = None,
    wall_margin: float = DEFAULT_WALL_MARGIN,
    dx_floor: float = DEFAULT_DX_FLOOR,
    regimes=(FF_HIGH_REGIME, FF_REF_REGIME),
):
    """Per-pose ROTATION sensitivity arrays for the paired-pose bootstrap.

    For every base pose whose FROZEN refined regime is in ``regimes``, rotate it by
    each ``rotation_eps`` and record ``s = d(embed L2) / d(input)`` for BOTH input
    denominators. Returns ``(per_denom, rotation_eps_list)`` where ``per_denom`` maps
    each denominator to ``{regime: array (n_poses_regime, n_eps)}`` (NaN where the input
    change was degenerate and the sensitivity is undefined).

    The rows of each regime array follow ``base_poses`` order, so row ``i`` is the SAME
    physical pose in every sensor cell -- that alignment is what the paired-pose
    bootstrap resamples over. Regime labels are the caller's FROZEN labels; this
    function never re-classifies (the anti-confound guarantee). No RNG -- deterministic.
    """
    if renderer is None:
        renderer = HorizonRenderer(render_range=math.hypot(world.width, world.height))
    if rotation_eps is None:
        r_max = math.radians(DEFAULT_ROTATION_MAX_DEG)
        rotation_eps = np.linspace(r_max / DEFAULT_N_EPS, r_max, DEFAULT_N_EPS)
    else:
        rotation_eps = np.asarray(rotation_eps, dtype=float)
    if len(base_poses) != len(base_pose_regimes_refined):
        raise ValueError("base_poses and base_pose_regimes_refined must align in length.")
    regimes = tuple(regimes)
    n_eps = int(rotation_eps.size)
    perturb = _PERTURB["rotation"]

    rows = {dn: {rg: [] for rg in regimes} for dn in SENSITIVITY_DENOMINATORS}
    for agent, rg in zip(base_poses, base_pose_regimes_refined):
        if rg not in regimes:
            continue
        d0, img0, e0 = _render_encode(world, agent, sensor, renderer, encoder)
        per_denom_row = {dn: [] for dn in SENSITIVITY_DENOMINATORS}
        for eps in rotation_eps:
            moved = perturb(agent, float(eps), world, wall_margin)
            d1, img1, e1 = _render_encode(world, moved, sensor, renderer, encoder)
            el2 = float(np.linalg.norm(e1 - e0))
            din = float(np.linalg.norm(d1 - d0))
            dimg = float(np.linalg.norm(img1 - img0))
            for dn, dx in (("input_dist", din), ("input_image", dimg)):
                s = _sensitivity_ratio(el2, dx, dx_floor)
                per_denom_row[dn].append(s if math.isfinite(s) else float("nan"))
        for dn in SENSITIVITY_DENOMINATORS:
            rows[dn][rg].append(per_denom_row[dn])

    per_denom = {}
    for dn in SENSITIVITY_DENOMINATORS:
        per_denom[dn] = {}
        for rg in regimes:
            arr = (np.asarray(rows[dn][rg], dtype=float).reshape(-1, n_eps)
                   if rows[dn][rg] else np.empty((0, n_eps), dtype=float))
            per_denom[dn][rg] = arr
    return per_denom, [float(e) for e in rotation_eps]


def paired_pose_bootstrap_over_cells(cells_high_ref, *, q: float = 99.0,
                                     n_resamples: int = DEFAULT_N_RESAMPLES,
                                     ci_level: float = DEFAULT_CI_LEVEL,
                                     bootstrap_seed: int = DEFAULT_BOOTSTRAP_SEED,
                                     min_n: int = DEFAULT_MIN_BOOTSTRAP_N) -> Dict:
    """Paired-pose bootstrap CI for stat(high)/stat(ref), sharing ONE resample across cells.

    ``cells_high_ref`` is an ordered list of ``(cell_key, high_arr, ref_arr)`` where each
    array is ``(n_poses_regime, n_eps)`` (NaN-padded). Because every cell measures the SAME
    poses under a different sensor, the per-regime pose counts MUST match across cells
    (asserted). ONE pose-index resample per regime is drawn from ``bootstrap_seed`` and
    REUSED for every cell -- so the CIs exploit the paired design instead of treating cells
    as independent draws. The resampling unit is the POSE (a whole pose's eps-values move
    together), NOT the per-(pose, eps) observation.

    STATISTICAL UNIT (be precise). This is a CLUSTER bootstrap with the POSE as the cluster:
    each resample redraws whole pose ROWS with replacement, so a pose's eps-values are never
    split and the CI carries NO pseudo-replication from treating (pose, eps) pairs as
    independent -- the base pose is the independent unit for the interval. The POINT statistic
    ``stat(high)/stat(ref)`` is a p_q taken over the POOLED (pose, eps) sensitivities within a
    regime (``_nanpercentile_flat``), NOT a p_q of one-value-per-pose aggregates; the eps
    dimension is a within-pose repeated measure that the pooled tail reads directly and the
    cluster resample accounts for. (A one-value-per-pose pre-aggregation is a DIFFERENT,
    equally-defensible statistic; the pooled-tail + pose-cluster-resample choice is fixed here
    and recorded in the artifact so the pre-registration record is unambiguous about it.)

    Returns an (insertion-ordered) dict ``cell_key -> {ratio, lo, hi, n_high_poses,
    n_ref_poses, ci_level}``. Fully deterministic from ``bootstrap_seed``.
    """
    cells = list(cells_high_ref)
    out: Dict = {}
    if not cells:
        return out
    nh = cells[0][1].shape[0]
    nr = cells[0][2].shape[0]
    for key, h, r in cells:
        if h.shape[0] != nh or r.shape[0] != nr:
            raise ValueError("paired bootstrap requires identical per-regime pose counts "
                             "across cells (the same poses under every sensor).")
    lo_q = 100.0 * (1.0 - ci_level) / 2.0
    hi_q = 100.0 * (1.0 - (1.0 - ci_level) / 2.0)

    rng = np.random.default_rng(bootstrap_seed)
    # One shared resample per regime (drawn before iterating cells -> reused for all).
    idx_h = (rng.integers(0, nh, size=(int(n_resamples), nh)) if nh >= min_n else None)
    idx_r = (rng.integers(0, nr, size=(int(n_resamples), nr)) if nr >= min_n else None)

    for key, h, r in cells:
        ph = _nanpercentile_flat(h, q)
        pr = _nanpercentile_flat(r, q)
        ratio = (ph / pr) if (math.isfinite(ph) and math.isfinite(pr) and pr > 0.0) \
            else float("nan")
        lo = hi = float("nan")
        if idx_h is not None and idx_r is not None and math.isfinite(ratio):
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # all-NaN slices are legitimately NaN
                bh = np.nanpercentile(h[idx_h].reshape(int(n_resamples), -1), q, axis=1)
                br = np.nanpercentile(r[idx_r].reshape(int(n_resamples), -1), q, axis=1)
            with np.errstate(divide="ignore", invalid="ignore"):
                ratios = np.where(br > 0.0, bh / br, np.nan)
            ratios = ratios[np.isfinite(ratios)]
            if ratios.size:
                lo = float(np.percentile(ratios, lo_q))
                hi = float(np.percentile(ratios, hi_q))
        out[key] = {"ratio": ratio, "lo": lo, "hi": hi,
                    "n_high_poses": int(nh), "n_ref_poses": int(nr),
                    "ci_level": float(ci_level)}
    return out


def factorial_criteria(*, fov_degrees=FF_FOV_DEGREES,
                       target_degrees_per_ray=FF_TARGET_DEGREES_PER_RAY,
                       high_regime: str = FF_HIGH_REGIME, ref_regime: str = FF_REF_REGIME,
                       axis: str = FF_AXIS, stat: str = FF_STAT,
                       null_ratio: float = FF_STAT_PRESENT_NULL,
                       large_ratio: float = FF_LARGE_EFFECT_RATIO,
                       flat_rel_tol: float = FF_CURVE_FLAT_REL_TOL,
                       ci_level: float = DEFAULT_CI_LEVEL,
                       n_resamples: int = DEFAULT_N_RESAMPLES) -> Dict:
    """The PRE-COMMITTED factorial criteria block (serialized BEFORE any interpretation)."""
    return {
        "fov_degrees": [float(f) for f in fov_degrees],
        "target_degrees_per_ray": [float(t) for t in target_degrees_per_ray],
        "high_regime": high_regime, "ref_regime": ref_regime, "axis": axis,
        "statistic": stat,
        "null_ratio": float(null_ratio), "large_effect_ratio": float(large_ratio),
        "curve_flat_rel_tol": float(flat_rel_tol),
        "ci_level": float(ci_level), "n_resamples": int(n_resamples),
        "cell_rule": ("per (fov, target_dpr): n_rays = round(fov / target_dpr), "
                      "actual_dpr = fov / n_rays; both target and actual dpr recorded."),
        "finest_resolution_evidence": {
            "statistically_present": (f"paired-bootstrap CI lower of the "
                                      f"{high_regime}/{ref_regime} {axis} {stat} ratio "
                                      f"EXCEEDS {null_ratio} at the finest angular resolution"),
            "large_actionable_effect": (f"ratio >= {large_ratio} AND CI lower > {null_ratio} "
                                        "at the finest angular resolution (the 2.0 threshold "
                                        "marks a LARGE effect, NOT its existence)"),
        },
        "curve_shape": ("mechanical coarse->fine label decreasing|flat|increasing|"
                        "non_monotonic (descriptive; p99 is noisy, so this is NOT "
                        "perfect-monotonicity-within-CI)"),
        "verdict_logic": {
            "robust_across_fov": ("large_actionable_effect at finest resolution for ALL FOV"),
            "fov_specific": ("large_actionable_effect at finest resolution for >=1 but not "
                             "all FOV"),
            "angular_sampling_artifact": ("no FOV statistically_present at finest resolution "
                                          "AND >=1 FOV has a decreasing coarse->fine curve"),
            "no_effect": ("no FOV statistically_present at finest resolution and no "
                          "decreasing signature (flat near ~1 throughout)"),
            "inconclusive": ("non-monotonic behavior or uncertainty prevents the above -- "
                             "e.g. a curve that dips then rebounds at finest resolution is "
                             "NOT counted as signal (a stable geometric property should not "
                             "oscillate with resolution), and a present-but-not-large ratio "
                             "everywhere is real-but-modest, not a clean category"),
        },
        "commitment_note": (
            "PRE-COMMITTED before interpreting the run (Odysseus at the mast). This is a "
            "SUBSTRATE DIAGNOSTIC ONLY: it characterizes the near_object x rotation effect's "
            "response to sensor refinement across FOV. It does NOT gate the downstream "
            "predictor and does NOT alter H1; it is not a preregistration amendment and "
            "touches nothing frozen."),
        "scope_note": (
            "Primary readout is ROTATION only. The CI is a PAIRED bootstrap over base pose "
            "IDs (the same pose-id resample reused across every cell), exploiting the paired "
            "design -- cells are NOT treated as independent samples. The base poses and their "
            "regime labels are FROZEN across all cells (labels never recomputed from "
            "FOV-dependent sensor outputs)."),
    }


def evaluate_factorial(per_fov, *, null_ratio: float = FF_STAT_PRESENT_NULL,
                       large_ratio: float = FF_LARGE_EFFECT_RATIO,
                       flat_rel_tol: float = FF_CURVE_FLAT_REL_TOL,
                       high_regime: str = FF_HIGH_REGIME, ref_regime: str = FF_REF_REGIME,
                       axis: str = FF_AXIS, stat: str = FF_STAT,
                       ci_level: float = DEFAULT_CI_LEVEL,
                       n_resamples: int = DEFAULT_N_RESAMPLES,
                       fov_degrees=FF_FOV_DEGREES,
                       target_degrees_per_ray=FF_TARGET_DEGREES_PER_RAY) -> Dict:
    """Evaluate the factorial verdict MECHANICALLY from the per-FOV ratio curves + CIs.

    ``per_fov`` maps ``fov_deg -> list of cell dicts``, each cell carrying at least
    ``actual_dpr``, ``ratio`` and ``ci_lo`` (``target_dpr``, ``n_rays``, ``ci_hi``,
    ``near_object_p99`` / ``interior_p99`` are passed through if present). Per FOV the
    cells are ordered COARSE -> FINE by ``actual_dpr``; the curve shape is classified from
    the ordered ratios and the finest cell drives the finest-resolution evidence flags.

    Overall verdict (one of :data:`FF_VERDICTS`), by pre-committed precedence:
      * ``robust_across_fov`` -- large_actionable_effect at finest for ALL FOV;
      * ``fov_specific`` -- large at finest for >=1 but not all FOV;
      * else if any FOV is statistically_present at finest (but none large) -> ``inconclusive``
        (present-but-not-large is real-but-modest, NOT an artifact);
      * else if any FOV curve is non_monotonic -> ``inconclusive`` (a dip-then-rebound is
        not counted as signal);
      * else if any FOV curve is decreasing -> ``angular_sampling_artifact``;
      * else -> ``no_effect`` (flat near ~1 throughout, nothing present).
    """
    per_fov_eval: Dict = {}
    for fov, cells in per_fov.items():
        ordered = sorted(cells, key=lambda c: -float(c["actual_dpr"]))  # coarse -> fine
        ratios = [float(c["ratio"]) for c in ordered]
        shape = classify_curve_shape(ratios, flat_rel_tol=flat_rel_tol)
        finest = ordered[-1] if ordered else {"ratio": float("nan"), "ci_lo": float("nan")}
        evidence = factorial_finest_evidence(
            finest.get("ratio", float("nan")), finest.get("ci_lo", float("nan")),
            null_ratio=null_ratio, large_ratio=large_ratio)
        per_fov_eval[str(fov)] = {
            "fov_deg": float(fov),
            "cells_coarse_to_fine": ordered,
            "ratios_coarse_to_fine": ratios,
            "curve_shape": shape,
            "finest_cell": finest,
            "finest_evidence": evidence,
        }

    large = [e["finest_evidence"]["large_actionable_effect"] for e in per_fov_eval.values()]
    present = [e["finest_evidence"]["statistically_present"] for e in per_fov_eval.values()]
    shapes = [e["curve_shape"] for e in per_fov_eval.values()]
    n = len(per_fov_eval)

    if n == 0:
        verdict = "inconclusive"
    elif all(large):
        verdict = "robust_across_fov"
    elif any(large):
        verdict = "fov_specific"
    elif any(present):
        verdict = "inconclusive"
    elif any(s == "non_monotonic" for s in shapes):
        verdict = "inconclusive"
    elif any(s == "decreasing" for s in shapes):
        verdict = "angular_sampling_artifact"
    else:
        verdict = "no_effect"

    verdict_note = {
        "robust_across_fov": (
            f"ROBUST ACROSS FOV: the {high_regime}/{ref_regime} {axis} {stat} effect is "
            f"large (ratio >= {large_ratio}, CI excludes {null_ratio}) at the finest "
            "angular resolution for EVERY FOV -- sensor refinement does not erase it and "
            "it is not FOV-specific."),
        "fov_specific": (
            f"FOV-SPECIFIC: a large {high_regime}/{ref_regime} {axis} effect persists at "
            "the finest angular resolution for some but not all FOV -- the effect interacts "
            "with FOV / render morphology rather than being universal or a pure artifact."),
        "angular_sampling_artifact": (
            f"ANGULAR-SAMPLING ARTIFACT: no FOV shows a statistically present "
            f"{high_regime}/{ref_regime} {axis} effect at the finest angular resolution, and "
            "at least one FOV's ratio decreases coarse->fine -- the effect dies as the sensor "
            "refines, the aliasing signature."),
        "no_effect": (
            f"NO EFFECT: no FOV shows a statistically present {high_regime}/{ref_regime} "
            f"{axis} effect at the finest angular resolution and there is no decreasing "
            "signature -- the ratio sits near ~1 throughout."),
        "inconclusive": (
            "INCONCLUSIVE: non-monotonic behavior or a present-but-not-large effect prevents "
            "a clean verdict. A curve that dips then rebounds at the finest resolution is NOT "
            "counted as signal (a stable geometric property should not oscillate with "
            "resolution); a present-but-modest ratio is recorded as such, not as an artifact."),
    }[verdict]

    return {
        "criteria": factorial_criteria(
            fov_degrees=fov_degrees, target_degrees_per_ray=target_degrees_per_ray,
            high_regime=high_regime, ref_regime=ref_regime, axis=axis, stat=stat,
            null_ratio=null_ratio, large_ratio=large_ratio, flat_rel_tol=flat_rel_tol,
            ci_level=ci_level, n_resamples=n_resamples),
        "evaluation": {
            "per_fov": per_fov_eval,
            "curve_shapes": {f: e["curve_shape"] for f, e in per_fov_eval.items()},
            "n_fov": n,
            "n_statistically_present_finest": int(sum(bool(p) for p in present)),
            "n_large_actionable_finest": int(sum(bool(l) for l in large)),
            "verdict": verdict,
            "verdict_note": verdict_note,
        },
    }


# --- generic tree summarize / merge (reused by both single- and multi-seed) --

def _summarize_tree(tree, percentiles=DEFAULT_TAIL_PERCENTILES,
                    robust_max_k: int = DEFAULT_ROBUST_MAX_K):
    """Recursively summarize a nested dict whose LEAVES are sample lists.

    Turns ``samples[axis][denom][...]`` (any depth) into the matching nested dict of
    :func:`_summarize_distribution` summaries. One implementation summarizes the
    per-regime, refined-regime, transition-label, and cross-tab trees identically.
    """
    if isinstance(tree, (list, np.ndarray)):
        return _summarize_distribution(tree, percentiles, robust_max_k)
    return {k: _summarize_tree(v, percentiles, robust_max_k) for k, v in tree.items()}


def _merge_sample_trees(trees):
    """Concatenate the leaf sample-lists of identically-shaped nested dicts.

    Used to POOL raw samples across seeds (the multi-seed aggregation). The seed is
    recorded separately (per-seed counts + on the high-sensitivity pose records), so
    pooling the raw values here loses no provenance.
    """
    first = trees[0]
    if isinstance(first, (list, np.ndarray)):
        out: List = []
        for t in trees:
            out.extend(list(t))
        return out
    return {k: _merge_sample_trees([t[k] for t in trees]) for k in first}


def _build_h1_border_comparison(distributions, axes, denoms):
    """The registered H1-border test on the ORIGINAL three regimes (unchanged).

    Deliberately still keyed by interior/near_surface/border -- the refined
    near_wall/near_object split is reported separately and does NOT enter this
    comparison, so the H1 test stays identical to the prior run.
    """
    out: Dict = {}
    for axis in axes:
        out[axis] = {}
        for denom in denoms:
            d = distributions[axis][denom]
            comp: Dict = {}
            for stat in ("p99", "robust_max"):
                b, ns, it = d["border"][stat], d["near_surface"][stat], d["interior"][stat]
                comp[stat] = {
                    "interior": it, "near_surface": ns, "border": b,
                    "border_over_interior": (float(b / it) if math.isfinite(b)
                                             and math.isfinite(it) and it > 0.0
                                             else float("nan")),
                    "ordering_matches_h1": _ordering_matches_h1(it, ns, b),
                }
            out[axis][denom] = comp
    return out


def _build_tail_dominance_flags(distributions, axes, denoms, regimes, ratio):
    """List regime cells whose tail (p99) dwarfs their mean by more than ``ratio``."""
    flags: List[Dict] = []
    for axis in axes:
        for denom in denoms:
            for rg in regimes:
                summ = distributions[axis][denom][rg]
                if _tail_dominates(summ, ratio):
                    flags.append({
                        "axis": axis, "denominator": denom, "regime": rg,
                        "mean": summ["mean"], "p99": summ["p99"],
                        "p99_over_mean": float(summ["p99"] / summ["mean"]),
                    })
    return flags


def _tail_dominance_warning(flag: Dict) -> str:
    return ("TAIL DOMINATES MEAN "
            f"[{flag['axis']}/{flag['denominator']}/{flag['regime']}]: "
            f"p99={flag['p99']:.4g} is {flag['p99_over_mean']:.1f}x the mean "
            f"({flag['mean']:.4g}). Reporting only the mean here would mislead -- "
            "this is exactly the tail signal the metric exists to surface.")


def _build_sparse_cells(crosstab_dist, min_cell_n):
    """Flag pose_regime x hitset_changed cross-tab cells with too few samples.

    Sparse cells are reported so they are NOT over-interpreted at small sample
    sizes; this is a reporting heuristic, not an H1 threshold.
    """
    sparse: List[Dict] = []
    for axis, per_denom in crosstab_dist.items():
        for denom, per_regime in per_denom.items():
            for regime, per_bin in per_regime.items():
                for bin_name, summ in per_bin.items():
                    if summ["n"] < min_cell_n:
                        sparse.append({"axis": axis, "denominator": denom,
                                       "pose_regime": regime, "hitset": bin_name,
                                       "n": int(summ["n"])})
    return sparse


# --- result container ------------------------------------------------------

@dataclass
class TailDiagnosticResult:
    """Local-sensitivity tail metrics, stratified TWO WAYS (pose regime + transition).

    The pose-regime side (``pose_regimes``/``regime_counts``/``distributions``/
    ``h1_border_comparison``) is UNCHANGED from the prior run for comparability. The
    added dimensions (external review) are cross-cutting:
      * ``*_refined`` -- near_surface split into near_wall / near_object;
      * ``distributions_by_transition`` -- sensitivity split by transition label
        (hitset_changed, nearest_surface_type);
      * ``cross_tab`` + ``sparse_cells`` -- pose_regime x hitset_changed;
      * ``transition_label_counts`` -- prominent per-axis label tallies.

    The ``samples*`` dicts (raw per-bin sensitivity values) are kept in memory for
    the debug plot, multi-seed pooling, and re-analysis, but are EXCLUDED from
    ``to_dict`` (and the JSON) to keep the serialized artifact lean.
    """

    encoder: Dict
    is_reference_geometry: bool
    warnings: List[str]
    config: Dict
    regime_counts: Dict[str, int]               # ORIGINAL 3 regimes (unchanged)
    regime_counts_refined: Dict[str, int]        # near_surface split -> 4 regimes
    pose_regimes: List[str]                     # ORIGINAL regime per base pose (audit)
    pose_regimes_refined: List[str]              # refined regime per base pose
    distributions: Dict                         # axis -> denom -> regime(3) -> summary
    distributions_refined: Dict                 # axis -> denom -> regime(4) -> summary
    distributions_by_transition: Dict           # axis -> denom -> label_dim -> bin -> summary
    cross_tab: Dict                             # axis -> denom -> regime(3) -> hitset_bin -> summary
    sparse_cells: List[Dict]                    # flagged low-n cross-tab cells
    transition_label_counts: Dict               # axis -> {n_transitions, hitset_changed, ...}
    h1_border_comparison: Dict                  # axis -> denom -> {tail comparison} (3 regimes)
    tail_dominance_flags: List[Dict]
    high_sensitivity_poses: Dict                # denom -> [pose records, sorted desc]
    sampling: str = "uniform"                   # "uniform" | "stratified" | "provided"
    natural_proportions: Dict = field(default_factory=dict)   # {} unless stratified
    stratified_sampling: Dict = field(default_factory=dict)   # {} unless stratified
    tail_cis: Dict = field(default_factory=dict)              # bootstrap CIs (refined)
    regime_ratio_cis: Dict = field(default_factory=dict)      # near_object-vs-* ratio CIs
    base_poses_xyh: List = field(default_factory=list)        # [[x,y,heading], ...] used
    samples: Dict = field(default_factory=dict, repr=False)              # in-memory only
    samples_refined: Dict = field(default_factory=dict, repr=False)      # in-memory only
    samples_by_transition: Dict = field(default_factory=dict, repr=False)  # in-memory only
    samples_crosstab: Dict = field(default_factory=dict, repr=False)     # in-memory only

    def to_dict(self) -> Dict:
        return {
            "encoder": self.encoder,
            "is_reference_geometry": self.is_reference_geometry,
            "warnings": self.warnings,
            "config": self.config,
            "regime_counts": self.regime_counts,
            "regime_counts_refined": self.regime_counts_refined,
            "pose_regimes": self.pose_regimes,
            "pose_regimes_refined": self.pose_regimes_refined,
            "distributions": self.distributions,
            "distributions_refined": self.distributions_refined,
            "distributions_by_transition": self.distributions_by_transition,
            "cross_tab": self.cross_tab,
            "sparse_cells": self.sparse_cells,
            "transition_label_counts": self.transition_label_counts,
            "h1_border_comparison": self.h1_border_comparison,
            "tail_dominance_flags": self.tail_dominance_flags,
            "high_sensitivity_poses": self.high_sensitivity_poses,
            "sampling": self.sampling,
            "natural_proportions": self.natural_proportions,
            "stratified_sampling": self.stratified_sampling,
            "tail_cis": self.tail_cis,
            "regime_ratio_cis": self.regime_ratio_cis,
            "base_poses_xyh": self.base_poses_xyh,
            # NOTE: `samples*` deliberately omitted (in-memory only; see class doc).
        }

    def save_json(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2)


# --- the diagnostic --------------------------------------------------------

def run_tail_sensitivity_diagnostic(
    world: World,
    encoder: Encoder,
    *,
    sensor: Sensor = DEFAULT_SENSOR,
    renderer: Optional[HorizonRenderer] = None,
    n_base_poses: int = DEFAULT_N_BASE_POSES,
    translation_eps: Optional[np.ndarray] = None,
    rotation_eps: Optional[np.ndarray] = None,
    wall_margin: float = DEFAULT_WALL_MARGIN,
    seed: int = DEFAULT_SEED,
    near_surface_frac: float = DEFAULT_NEAR_SURFACE_FRAC,
    border_depth_ratio: float = DEFAULT_BORDER_DEPTH_RATIO,
    occlusion_eps: float = DEFAULT_OCCLUSION_EPS,
    tail_percentiles=DEFAULT_TAIL_PERCENTILES,
    robust_max_k: int = DEFAULT_ROBUST_MAX_K,
    tail_dominance_ratio: float = DEFAULT_TAIL_DOMINANCE_RATIO,
    n_top_poses: int = DEFAULT_N_TOP_POSES,
    dx_floor: float = DEFAULT_DX_FLOOR,
    primary_denominator: str = DEFAULT_PRIMARY_DENOMINATOR,
    min_cell_n: int = DEFAULT_MIN_CELL_N,
    sampling: str = "uniform",
    min_per_regime: int = DEFAULT_MIN_PER_REGIME,
    natural_sample_size: int = DEFAULT_NATURAL_SAMPLE_SIZE,
    stratified_max_draws: int = DEFAULT_STRATIFIED_MAX_DRAWS,
    bootstrap: bool = DEFAULT_BOOTSTRAP,
    n_resamples: int = DEFAULT_N_RESAMPLES,
    ci_level: float = DEFAULT_CI_LEVEL,
    bootstrap_seed: int = DEFAULT_BOOTSTRAP_SEED,
    ci_percentiles=(95.0, 99.0),
    min_bootstrap_n: int = DEFAULT_MIN_BOOTSTRAP_N,
    base_poses: Optional[List[Agent]] = None,
    base_pose_regimes: Optional[List[str]] = None,
    base_pose_regimes_refined: Optional[List[str]] = None,
    emit_warning: bool = True,
) -> TailDiagnosticResult:
    """Local-sensitivity distribution stratified TWO WAYS -- the H1-border probe.

    Builds on the smoothness sweep: same three INDEPENDENT axes (forward, lateral,
    rotation), same input-relative discipline, same honesty gate. For each base
    pose and each axis it collects per-sample sensitivity ``s = d(embed L2)/d(input)``
    for BOTH input denominators (distance vector and rendered image, co-reported),
    then reports the full distribution -- mean/median/std, p90/p95/p99, robust max --
    stratified BOTH ways:

    1. by POSE REGIME (interior/near_surface/border) -- UNCHANGED from the prior run
       for comparability -- PLUS a refined view splitting near_surface into
       near_wall / near_object (:func:`refine_pose_regime`; the classifier itself is
       untouched);
    2. by TRANSITION LABEL (:func:`compute_transition_labels`) -- ``hitset_changed``
       (changed vs unchanged) and ``nearest_surface_type`` (wall vs object) -- the
       geometric, encoder-independent description of what the micro-action does.

    It also emits a ``pose_regime x hitset_changed`` cross-tab (with sparse cells
    flagged), the border-vs-interior tail comparison H1-border predicts (on the
    original three regimes), prominent per-axis transition-label counts, a
    high-sensitivity pose map, and tail-dominates-mean flags.

    THE KEY DIAGNOSTIC QUESTION this surfaces: is sensitivity better predicted by
    pose regime (WHERE the agent is) or by transition label (WHAT the micro-action
    does)? DISCIPLINE: this run DIAGNOSES that -- it GENERATES hypotheses, it does
    NOT confirm them. Any H1 reformulation is a SEPARATE registered amendment tested
    confirmatorily later, never a silent adjustment from looking at this run.

    ``primary_denominator`` (default input_image, what DINOv2 consumes) marks the
    headline denominator; both are always computed. It is a DELIBERATE, DOCUMENTED
    default, NOT a locked freeze decision. Rotation-tail and translation-tail are
    DISTINCT phenomena and never pooled.

    SAMPLING (``sampling``, default ``"uniform"``). Uniform draws give very few
    near_object poses, so that H1-border-relevant tail is read on a handful of poses.
    With ``sampling="stratified"`` the base poses are drawn so each REFINED regime
    (interior/near_wall/near_object/border) reaches ``min_per_regime``
    (:func:`sample_base_poses_stratified`) -- a SEARCH change only; the geometric
    classifier is untouched, so the regime labels are byte-identical to the uniform
    path. Because that over-samples rare regimes, a SEPARATE uniform draw of
    ``natural_sample_size`` poses records the NATURAL regime proportions
    (:func:`natural_regime_proportions`) as honest context; both are reported and must
    never be conflated. Uniform mode leaves ``natural_proportions`` empty (the sample
    IS the natural distribution there). This DIAGNOSES rare regimes with power; it
    changes no H1 definition.

    PROVIDED POSES (``base_poses``, optional). When given, sampling is skipped and these
    exact poses are used (``sampling`` becomes ``"provided"``); supplying
    ``base_pose_regimes`` / ``base_pose_regimes_refined`` also skips classification so the
    FIXED reference labels are kept. This lets the SAME exact poses be measured under
    several sensor configs (the resolution-control experiment): the only variable across
    conditions is the sensor. The poses actually used are recorded in ``base_poses_xyh``.

    If ``encoder.is_reference_geometry`` is False a prominent warning fires and is
    stored: against the stub (a linear projection) the tail is meaningless for H1;
    this run is a SELF-TEST OF THE TOOL only.
    """
    if primary_denominator not in SENSITIVITY_DENOMINATORS:
        raise ValueError(f"primary_denominator must be one of "
                         f"{SENSITIVITY_DENOMINATORS}, got {primary_denominator!r}")
    if sampling not in SAMPLING_MODES:
        raise ValueError(f"sampling must be one of {SAMPLING_MODES}, got {sampling!r}")
    if base_poses is None and (base_pose_regimes is not None
                               or base_pose_regimes_refined is not None):
        raise ValueError("base_pose_regimes / base_pose_regimes_refined require "
                         "base_poses to be provided too.")
    if renderer is None:
        renderer = HorizonRenderer(render_range=math.hypot(world.width, world.height))

    if translation_eps is None:
        t_max = DEFAULT_TRANSLATION_FRAC * min(world.width, world.height)
        translation_eps = np.linspace(t_max / DEFAULT_N_EPS, t_max, DEFAULT_N_EPS)
    else:
        translation_eps = np.asarray(translation_eps, dtype=float)
    if rotation_eps is None:
        r_max = math.radians(DEFAULT_ROTATION_MAX_DEG)
        rotation_eps = np.linspace(r_max / DEFAULT_N_EPS, r_max, DEFAULT_N_EPS)
    else:
        rotation_eps = np.asarray(rotation_eps, dtype=float)

    max_trans = float(np.max(translation_eps)) if translation_eps.size else 0.0
    sampling_margin = wall_margin + max_trans

    # --- geometric, encoder-independent regime classification (once per pose) ---
    scale = math.hypot(world.width, world.height)
    near_surface_band = near_surface_frac * scale
    walls_only_world = _walls_only(world)

    # --- draw base poses: provided (injected) | uniform (default) | stratified -----
    # Stratified sampling changes ONLY which poses are drawn; every pose below is then
    # classified by the SAME classifier used in uniform mode (the lines that follow are
    # identical for both modes -- the anti-contamination guarantee). PROVIDED poses skip
    # sampling entirely: the caller supplies the exact poses (and optionally their fixed
    # reference regime labels) so the SAME poses can be measured under several sensor
    # configs -- the load-bearing control of the resolution-control experiment.
    natural_proportions: Dict = {}
    stratified_sampling: Dict = {}
    if base_poses is not None:
        base_poses = list(base_poses)
        if not base_poses:
            raise ValueError("base_poses, if given, must be non-empty.")
        sampling_mode = "provided"
    elif sampling == "uniform":
        base_poses = sample_base_poses(world, n_base_poses, sampling_margin, seed=seed)
        sampling_mode = "uniform"
    else:  # "stratified" -- validated above
        sampling_mode = "stratified"
        # Two independent, fully-reproducible RNG streams from the single `seed`: one
        # for the stratified search, one for the separate natural-proportion draw.
        _ss = np.random.SeedSequence(seed)
        _strat_seed, _nat_seed = (int(c.generate_state(1)[0]) for c in _ss.spawn(2))
        _strat = sample_base_poses_stratified(
            world, n_base_poses, min_per_regime, sampling_margin, seed=_strat_seed,
            sensor=sensor, near_surface_band=near_surface_band,
            border_depth_ratio=border_depth_ratio, occlusion_eps=occlusion_eps,
            walls_only_world=walls_only_world, stratify_regimes=STRATIFY_REGIMES,
            max_draws=stratified_max_draws)
        base_poses = _strat.poses
        natural_proportions = natural_regime_proportions(
            world, natural_sample_size, sampling_margin, seed=_nat_seed, sensor=sensor,
            near_surface_band=near_surface_band, border_depth_ratio=border_depth_ratio,
            occlusion_eps=occlusion_eps, walls_only_world=walls_only_world)
        stratified_sampling = {
            "min_per_regime": int(min_per_regime),
            "stratify_regimes": list(STRATIFY_REGIMES),
            "stratified_counts_refined": _strat.stratified_counts,
            "stratified_counts_base": _strat.stratified_counts_base,
            "quota_met": _strat.quota_met,
            "n_uniform_base": int(_strat.n_uniform_base),
            "n_extra": int(_strat.n_extra),
            "n_poses_total": int(len(base_poses)),
            "n_draws_total": int(_strat.n_draws_total),
            "natural_sample_size": int(natural_sample_size),
            "note": ("Stratified counts (over-sampled, adequate N per regime) vs the "
                     "SEPARATE natural_proportions (uniform-sampling frequencies). "
                     "Read the near_object tail off the stratified counts and its "
                     "share of space off natural_proportions -- never conflate them."),
        }

    # Regime labels: classify from geometry, OR use the caller's FIXED reference labels
    # (resolution-control: the labels come from the reference sensor and are NOT
    # recomputed per condition, so near_object membership is identical across conditions).
    if base_pose_regimes is not None:
        if len(base_pose_regimes) != len(base_poses):
            raise ValueError("base_pose_regimes must match base_poses in length.")
        pose_regimes = list(base_pose_regimes)
    else:
        pose_regimes = [
            classify_pose_regime(world, a, sensor, near_surface_band=near_surface_band,
                                 border_depth_ratio=border_depth_ratio,
                                 occlusion_eps=occlusion_eps,
                                 walls_only_world=walls_only_world)
            for a in base_poses
        ]
    regime_counts = {r: int(pose_regimes.count(r)) for r in REGIMES}

    # ADDED DIMENSION 2: near_surface -> near_wall|near_object (classifier untouched).
    if base_pose_regimes_refined is not None:
        if len(base_pose_regimes_refined) != len(base_poses):
            raise ValueError("base_pose_regimes_refined must match base_poses in length.")
        pose_regimes_refined = list(base_pose_regimes_refined)
    else:
        pose_regimes_refined = [
            refine_pose_regime(rg, world, a, sensor, occlusion_eps=occlusion_eps,
                               walls_only_world=walls_only_world)
            for rg, a in zip(pose_regimes, base_poses)
        ]
    regime_counts_refined = {r: int(pose_regimes_refined.count(r))
                             for r in REGIMES_REFINED}

    # Base (unperturbed) ENTITY hit geometry per pose -- the "before" of each
    # transition, computed once and reused across all axes/eps. Entity-aware and
    # encoder-free (god's-eye labeling; never reaches the percept).
    base_profiles = [_entity_hit_profile(world, a, sensor) for a in base_poses]

    bases = [_render_encode(world, a, sensor, renderer, encoder) for a in base_poses]

    axis_eps = {
        "translation_forward": translation_eps,
        "translation_lateral": translation_eps,
        "rotation": rotation_eps,
    }

    # Sample containers. samples[axis][denom][regime] is the ORIGINAL 3-regime tree
    # (unchanged); the added trees are cross-cutting (see class doc).
    samples = {ax: {dn: {rg: [] for rg in REGIMES} for dn in SENSITIVITY_DENOMINATORS}
               for ax in axis_eps}
    samples_refined = {ax: {dn: {rg: [] for rg in REGIMES_REFINED}
                            for dn in SENSITIVITY_DENOMINATORS} for ax in axis_eps}
    samples_by_transition = {ax: {dn: {
        "hitset_changed": {b: [] for b in HITSET_BINS},
        "nearest_surface_type": {t: [] for t in SURFACE_TYPES},
        # Type-split enters/leaves: NON-exclusive event tags -- a transition is
        # appended to EACH bin whose event fired (so bins may overlap and need not
        # partition the sample). object_* = H1-relevant object discontinuities.
        "enters_leaves_by_type": {t: [] for t in ENTERS_LEAVES_BY_TYPE},
    } for dn in SENSITIVITY_DENOMINATORS} for ax in axis_eps}
    samples_crosstab = {ax: {dn: {rg: {b: [] for b in HITSET_BINS} for rg in REGIMES}
                             for dn in SENSITIVITY_DENOMINATORS} for ax in axis_eps}
    records = {dn: [] for dn in SENSITIVITY_DENOMINATORS}
    n_dropped = {dn: 0 for dn in SENSITIVITY_DENOMINATORS}
    # Prominent transition-label counts, per axis (geometric events -- denom-free).
    transition_label_counts = {ax: {"n_transitions": 0, "hitset_changed": 0,
                                    "surface_enters_fov": 0, "surface_leaves_fov": 0,
                                    "object_enters_fov": 0, "object_leaves_fov": 0,
                                    "wall_enters_fov": 0, "wall_leaves_fov": 0,
                                    "nearest_wall_before": 0, "nearest_object_before": 0}
                               for ax in axis_eps}

    for axis, eps_values in axis_eps.items():
        perturb = _PERTURB[axis]
        for eps in eps_values:
            for (d0, img0, e0), (dp0, ent0), agent, regime, regime_ref in zip(
                    bases, base_profiles, base_poses, pose_regimes, pose_regimes_refined):
                moved = perturb(agent, float(eps), world, wall_margin)
                d1, img1, e1 = _render_encode(world, moved, sensor, renderer, encoder)

                # --- transition labels: ENTITY-AWARE, GEOMETRY ONLY (encoder never
                #     consulted; entity id is investigator-side, never in the percept) ---
                dp1, ent1 = _entity_hit_profile(world, moved, sensor)
                lab = _entity_transition(dp0, ent0, dp1, ent1)
                hbin = "changed" if lab.hitset_changed else "unchanged"
                ntype_before = lab.nearest_surface_type_before
                tc = transition_label_counts[axis]
                tc["n_transitions"] += 1
                tc["hitset_changed"] += int(lab.hitset_changed)
                tc["surface_enters_fov"] += int(lab.surface_enters_fov)
                tc["surface_leaves_fov"] += int(lab.surface_leaves_fov)
                tc["object_enters_fov"] += int(lab.object_enters_fov)
                tc["object_leaves_fov"] += int(lab.object_leaves_fov)
                tc["wall_enters_fov"] += int(lab.wall_enters_fov)
                tc["wall_leaves_fov"] += int(lab.wall_leaves_fov)
                tc["nearest_wall_before"] += int(ntype_before == "wall")
                tc["nearest_object_before"] += int(ntype_before == "object")
                # Type-split event tags for this transition (NON-exclusive).
                _el_tags = [t for t, fired in (
                    ("object_enters", lab.object_enters_fov),
                    ("object_leaves", lab.object_leaves_fov),
                    ("wall_enters", lab.wall_enters_fov),
                    ("wall_leaves", lab.wall_leaves_fov)) if fired]

                # --- input-relative sensitivity for BOTH denominators ---
                din = float(np.linalg.norm(d1 - d0))
                dimg = float(np.linalg.norm(img1 - img0))
                el2 = float(np.linalg.norm(e1 - e0))     # d_z: embedding L2 change
                for denom, dx in (("input_dist", din), ("input_image", dimg)):
                    s = _sensitivity_ratio(el2, dx, dx_floor)  # d_z / d_x, input-relative
                    if math.isfinite(s):
                        samples[axis][denom][regime].append(s)
                        samples_refined[axis][denom][regime_ref].append(s)
                        samples_by_transition[axis][denom]["hitset_changed"][hbin].append(s)
                        samples_by_transition[axis][denom]["nearest_surface_type"][ntype_before].append(s)
                        for _tag in _el_tags:
                            samples_by_transition[axis][denom]["enters_leaves_by_type"][_tag].append(s)
                        samples_crosstab[axis][denom][regime][hbin].append(s)
                        records[denom].append({
                            "axis": axis, "regime": regime, "sensitivity": s,
                            "x": float(agent.x), "y": float(agent.y),
                            "heading": float(agent.heading), "eps": float(eps),
                        })
                    else:
                        n_dropped[denom] += 1

    axes = list(axis_eps)
    denoms = SENSITIVITY_DENOMINATORS

    # --- summarize every stratification tree with the same summary machinery ---
    distributions = _summarize_tree(samples, tail_percentiles, robust_max_k)
    distributions_refined = _summarize_tree(samples_refined, tail_percentiles, robust_max_k)
    distributions_by_transition = _summarize_tree(samples_by_transition,
                                                  tail_percentiles, robust_max_k)
    cross_tab = _summarize_tree(samples_crosstab, tail_percentiles, robust_max_k)

    # H1-border test: UNCHANGED, on the original three regimes only.
    h1_border_comparison = _build_h1_border_comparison(distributions, axes, denoms)
    tail_dominance_flags = _build_tail_dominance_flags(
        distributions, axes, denoms, REGIMES, tail_dominance_ratio)
    sparse_cells = _build_sparse_cells(cross_tab, min_cell_n)

    # --- bootstrap CIs on the REFINED-regime tails + the verdict ratios ---------
    # Point tail statistics burned us (an n=3 p99 outlier); CIs expose that fragility.
    tail_cis: Dict = {}
    regime_ratio_cis: Dict = {}
    if bootstrap:
        tail_cis = build_tail_cis(
            samples_refined, ci_percentiles=ci_percentiles, robust_max_k=robust_max_k,
            n_resamples=n_resamples, ci_level=ci_level, bootstrap_seed=bootstrap_seed,
            min_n=min_bootstrap_n)
        regime_ratio_cis = build_regime_ratio_cis(
            samples_refined, comparisons=REGIME_RATIO_COMPARISONS,
            ratio_stat=DECISION_RULE_STAT, robust_max_k=robust_max_k,
            n_resamples=n_resamples, ci_level=ci_level, bootstrap_seed=bootstrap_seed,
            min_n=min_bootstrap_n)

    # --- high-sensitivity pose map (per denominator, sorted desc) ---
    high_sensitivity_poses: Dict = {}
    for denom in SENSITIVITY_DENOMINATORS:
        ordered = sorted(
            records[denom],
            key=lambda r: (-r["sensitivity"], r["axis"], r["x"], r["y"],
                           r["heading"], r["eps"]))
        high_sensitivity_poses[denom] = ordered[:n_top_poses]

    # --- honesty gate (same discipline as the smoothness diagnostic) ---
    is_ref = bool(encoder.is_reference_geometry)
    warns: List[str] = []
    if not is_ref:
        msg = (
            "NON-REFERENCE ENCODER "
            f"({type(encoder).__name__}, is_reference_geometry=False): these tail "
            "metrics are a SELF-TEST OF THE TOOL, not evidence about H1-border. A "
            "linear-projection stub has no manifold fracture, so its tail is "
            "meaningless for the geometry. Re-run against the real reference encoder "
            "before reading any regime tail as an H1-border result."
        )
        warns.append(msg)
        if emit_warning:
            warnings.warn(msg, stacklevel=2)
    if sampling_mode == "stratified":
        _unmet = [r for r, ok in stratified_sampling["quota_met"].items() if not ok]
        if _unmet:
            msg = (
                "STRATIFIED QUOTA UNMET for regime(s) " + ", ".join(_unmet) + ": drew "
                f"{stratified_sampling['n_draws_total']} poses (cap max_draws="
                f"{stratified_max_draws}) and still did not reach min_per_regime="
                f"{min_per_regime}. Either the regime is (near-)unreachable in this "
                "world or max_draws is too low. That rare-regime tail is STILL "
                "under-powered -- do not read it as if the quota were met.")
            warns.append(msg)
            if emit_warning:
                warnings.warn(msg, stacklevel=2)
    for flag in tail_dominance_flags:
        warns.append(_tail_dominance_warning(flag))

    config = {
        "seed": seed,
        "n_base_poses": n_base_poses,
        "wall_margin": wall_margin,
        "sampling_margin": sampling_margin,
        "world_diagonal": float(scale),
        "translation_eps": [float(e) for e in translation_eps],
        "rotation_eps": [float(e) for e in rotation_eps],
        "denominators": list(SENSITIVITY_DENOMINATORS),
        "primary_denominator": primary_denominator,
        "primary_denominator_note": (
            "DELIBERATE default = input_image (what DINOv2 actually consumes); "
            "input_dist co-reported. Configurable, NOT a locked freeze decision."),
        "embedding_change_metric": "l2",
        "regimes": list(REGIMES),
        "regimes_refined": list(REGIMES_REFINED),
        "stratification_note": (
            "Reported BOTH ways: pose regime (WHERE the agent is; the original "
            "classifier is UNCHANGED for comparability, near_surface additionally "
            "split into near_wall/near_object) AND transition label (WHAT the "
            "micro-action does; hitset_changed, nearest_surface_type). DIAGNOSTIC "
            "ONLY -- generates hypotheses, does not confirm them; no H1 "
            "reformulation and no preregistration change is implied by this run."),
        "regime_bands": {
            "near_surface_frac": near_surface_frac,
            "near_surface_band_world_units": float(near_surface_band),
            "border_depth_ratio": border_depth_ratio,
            "occlusion_eps": occlusion_eps,
            "status": ("repo-default geometric regime bands, used throughout the "
                       "substrate diagnostics and ADOPTED UNCHANGED for the confirmatory "
                       "predictor (PREREGISTRATION.md sec 7/9.4); not selected from any "
                       "predictor result."),
        },
        "transition_labels": {
            "definition": (
                "Per (pose, axis, eps) transition, from the per-ray ENTITY each "
                "ray's nearest hit lands on, before/after, using world geometry ONLY "
                "(encoder-independent). ENTITY-AWARE: the outer boundary is one "
                "entity (all four walls) and each object is its own. hitset_changed: "
                "any ray's nearest ENTITY changed -- wall<->object AND "
                "object-A<->object-B fire; sliding within one entity does NOT. "
                "surface_enters/leaves_fov: background<->object-entity flips. "
                "nearest_surface_type_before/after and min_distance_before/after: "
                "nearest hit's type and distance."),
            "wall_representation": (
                "The outer boundary is treated as a SINGLE entity (all four wall "
                "segments), not four separate entities: a ray sweeping from one wall "
                "to another is trivial boundary geometry (the C5 walls-only case), "
                "not a horizon discontinuity, so it must not fire hitset_changed."),
            "entity_id_boundary": (
                "Entity identity is INVESTIGATOR-side god's-eye truth "
                "(world.raycast_entity_ids); it NEVER enters the percept or any "
                "policy -- the agent perceives distances only (INSTINCT.md boundary)."),
            "no_magnitude_threshold": (
                "Labels are DISCRETE geometric events -- no 'changed if distance "
                "dropped more than X' knob (that could be tuned for clean data). No "
                "tunable magnitude threshold; only the raycast's float-rounding "
                "guard is involved."),
        },
        "cross_tab_min_cell_n": int(min_cell_n),
        "cross_tab_note": ("pose_regime x hitset_changed; cells with n < "
                           "cross_tab_min_cell_n are flagged sparse (see "
                           "sparse_cells) -- do not over-interpret them."),
        "tail": {
            "percentiles": [float(q) for q in tail_percentiles],
            "robust_max_k": int(robust_max_k),
            "tail_dominance_ratio": float(tail_dominance_ratio),
            "n_top_poses": int(n_top_poses),
            "dx_floor": float(dx_floor),
            "n_dropped_degenerate": {k: int(v) for k, v in n_dropped.items()},
        },
        "sampling": {
            "mode": sampling_mode,
            "n_poses_effective": int(len(base_poses)),
            "min_per_regime": int(min_per_regime) if sampling_mode == "stratified" else None,
            "natural_sample_size": (int(natural_sample_size)
                                    if sampling_mode == "stratified" else None),
            "stratify_regimes": (list(STRATIFY_REGIMES)
                                 if sampling_mode == "stratified" else None),
            "max_draws": (int(stratified_max_draws)
                          if sampling_mode == "stratified" else None),
            "provided_poses_note": (
                "mode='provided': base poses (and optionally fixed reference regime "
                "labels) were injected by the caller and NOT re-sampled/re-classified -- "
                "so the SAME exact poses can be measured under several sensor configs "
                "(the resolution-control experiment's load-bearing control)."
                if sampling_mode == "provided" else None),
            "min_per_regime_status": ("SAMPLING knob (search power) -- NOT an H1 "
                                      "threshold and NOT a freeze decision."),
            "note": (
                "uniform: poses drawn uniformly, so the sample IS the natural regime "
                "distribution (natural_proportions left empty). stratified: rare "
                "refined regimes topped up to min_per_regime so near_object et al. are "
                "measured with power -- SEARCH only, the geometric classifier is "
                "unchanged. Natural proportions are recorded SEPARATELY so an "
                "over-sampled regime is never read as one that dominates experience."),
        },
        "bootstrap": {
            "enabled": bool(bootstrap),
            "n_resamples": int(n_resamples),
            "ci_level": float(ci_level),
            "ci_percentiles": [float(q) for q in ci_percentiles],
            "bootstrap_seed": int(bootstrap_seed),
            "min_bootstrap_n": int(min_bootstrap_n),
            "resample_unit": ("per-(pose, eps) sensitivity observation within each "
                              "refined-regime bin (the unit the tail is computed over; "
                              "bins are not keyed by pose)."),
            "note": ("Percentile bootstrap CIs on p95/p99/robust_max per refined regime, "
                     "and on the near_object-vs-interior / near_object-vs-near_wall tail "
                     "RATIOS. A point p99 misled us once (n=3 outlier); the CI width is "
                     "the guard. Deterministic from bootstrap_seed."),
        },
        "sensor": {"fov_deg": sensor.fov_deg, "n_rays": sensor.n_rays,
                   "max_range": sensor.max_range},
        "renderer": {"height": renderer.height, "width": renderer.width,
                     "mapping": renderer.mapping, "render_range": renderer.render_range},
    }
    encoder_info = {
        "class": type(encoder).__name__,
        "embedding_dim": int(encoder.embedding_dim),
        "is_reference_geometry": is_ref,
    }
    return TailDiagnosticResult(
        encoder=encoder_info,
        is_reference_geometry=is_ref,
        warnings=warns,
        config=config,
        regime_counts=regime_counts,
        regime_counts_refined=regime_counts_refined,
        pose_regimes=pose_regimes,
        pose_regimes_refined=pose_regimes_refined,
        distributions=distributions,
        distributions_refined=distributions_refined,
        distributions_by_transition=distributions_by_transition,
        cross_tab=cross_tab,
        sparse_cells=sparse_cells,
        transition_label_counts=transition_label_counts,
        h1_border_comparison=h1_border_comparison,
        tail_dominance_flags=tail_dominance_flags,
        high_sensitivity_poses=high_sensitivity_poses,
        sampling=sampling_mode,
        natural_proportions=natural_proportions,
        stratified_sampling=stratified_sampling,
        tail_cis=tail_cis,
        regime_ratio_cis=regime_ratio_cis,
        base_poses_xyh=[[float(a.x), float(a.y), float(a.heading)] for a in base_poses],
        samples=samples,
        samples_refined=samples_refined,
        samples_by_transition=samples_by_transition,
        samples_crosstab=samples_crosstab,
    )


# ===========================================================================
# MULTI-SEED AGGREGATION -- scale support for the real run.
#
# The pilot used n_base_poses=24 (interior=4, near_surface=8, border=12) -- too
# small to order regimes. The notebook calls this with ~200-500 poses and >= 3
# seeds. n_base_poses and seeds are plain arguments; per-regime and
# per-transition-label counts are reported prominently so sample adequacy is
# visible at a glance. Seeds are aggregated by POOLING the raw per-bin sensitivity
# samples across seeds (the seed is recorded: per-seed counts are kept, and every
# high-sensitivity pose record carries its seed), then re-summarizing the pool.
# ===========================================================================

@dataclass
class MultiSeedTailResult:
    """Tail metrics pooled across seeds (see :func:`run_tail_sensitivity_multiseed`).

    Same TWO-WAY stratification as :class:`TailDiagnosticResult`, computed on the
    across-seed POOL. ``per_seed_*`` fields expose each seed's counts so sample
    adequacy per seed is visible; ``pooled_*`` fields are the across-seed totals.
    The in-memory ``samples*`` (pooled) and ``per_seed_results`` are excluded from
    ``to_dict``.
    """

    encoder: Dict
    is_reference_geometry: bool
    warnings: List[str]
    config: Dict
    seeds: List[int]
    per_seed_regime_counts: Dict                 # str(seed) -> counts (3 regimes)
    per_seed_regime_counts_refined: Dict         # str(seed) -> counts (4 regimes)
    per_seed_transition_label_counts: Dict       # str(seed) -> axis -> counts
    pooled_regime_counts: Dict
    pooled_regime_counts_refined: Dict
    pooled_transition_label_counts: Dict
    distributions: Dict                          # pooled, 3 regimes
    distributions_refined: Dict                  # pooled, 4 regimes
    distributions_by_transition: Dict            # pooled, by transition label
    cross_tab: Dict                              # pooled, pose_regime x hitset
    sparse_cells: List[Dict]
    transition_label_counts: Dict                # alias of pooled (prominent access)
    h1_border_comparison: Dict                   # pooled, 3 regimes
    tail_dominance_flags: List[Dict]
    high_sensitivity_poses: Dict                 # pooled, each record carries "seed"
    sampling: str = "uniform"                    # "uniform" | "stratified"
    natural_proportions: Dict = field(default_factory=dict)          # pooled (counts summed)
    per_seed_natural_proportions: Dict = field(default_factory=dict)  # str(seed) -> dict
    stratified_sampling: Dict = field(default_factory=dict)          # pooled counts/quota
    per_seed_stratified_sampling: Dict = field(default_factory=dict)  # str(seed) -> dict
    tail_cis: Dict = field(default_factory=dict)              # pooled bootstrap CIs (refined)
    regime_ratio_cis: Dict = field(default_factory=dict)      # pooled near_object-vs-* ratio CIs
    decision_rule: Dict = field(default_factory=dict)         # criteria + evaluated verdict
    per_seed_results: List = field(default_factory=list, repr=False)     # in-memory
    samples: Dict = field(default_factory=dict, repr=False)              # in-memory
    samples_refined: Dict = field(default_factory=dict, repr=False)      # in-memory
    samples_by_transition: Dict = field(default_factory=dict, repr=False)  # in-memory
    samples_crosstab: Dict = field(default_factory=dict, repr=False)     # in-memory

    def to_dict(self) -> Dict:
        return {
            "encoder": self.encoder,
            "is_reference_geometry": self.is_reference_geometry,
            "warnings": self.warnings,
            "config": self.config,
            "seeds": self.seeds,
            "per_seed_regime_counts": self.per_seed_regime_counts,
            "per_seed_regime_counts_refined": self.per_seed_regime_counts_refined,
            "per_seed_transition_label_counts": self.per_seed_transition_label_counts,
            "pooled_regime_counts": self.pooled_regime_counts,
            "pooled_regime_counts_refined": self.pooled_regime_counts_refined,
            "pooled_transition_label_counts": self.pooled_transition_label_counts,
            "distributions": self.distributions,
            "distributions_refined": self.distributions_refined,
            "distributions_by_transition": self.distributions_by_transition,
            "cross_tab": self.cross_tab,
            "sparse_cells": self.sparse_cells,
            "transition_label_counts": self.transition_label_counts,
            "h1_border_comparison": self.h1_border_comparison,
            "tail_dominance_flags": self.tail_dominance_flags,
            "high_sensitivity_poses": self.high_sensitivity_poses,
            "sampling": self.sampling,
            "natural_proportions": self.natural_proportions,
            "per_seed_natural_proportions": self.per_seed_natural_proportions,
            "stratified_sampling": self.stratified_sampling,
            "per_seed_stratified_sampling": self.per_seed_stratified_sampling,
            "tail_cis": self.tail_cis,
            "regime_ratio_cis": self.regime_ratio_cis,
            "decision_rule": self.decision_rule,
            # NOTE: in-memory `samples*` / `per_seed_results` deliberately omitted.
        }

    def save_json(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2)


def run_tail_sensitivity_multiseed(
    world: World,
    encoder: Encoder,
    *,
    seeds=DEFAULT_SEEDS,
    emit_warning: bool = True,
    **kwargs,
) -> MultiSeedTailResult:
    """Run :func:`run_tail_sensitivity_diagnostic` per seed and pool across seeds.

    ``seeds`` is any non-empty sequence of ints (the notebook uses >= 3). All other
    keyword arguments (``n_base_poses``, ``tail_percentiles``, ``primary_denominator``,
    ...) pass straight through to the per-seed diagnostic. Raw per-bin sensitivity
    samples are POOLED across seeds and re-summarized; per-seed counts are retained
    so per-seed adequacy stays visible, and each high-sensitivity pose record is
    tagged with the seed it came from.

    The honesty gate fires ONCE (on the first seed) to avoid spamming identical
    warnings; it is still stored. Same DISCIPLINE as the single-seed run: this
    DIAGNOSES, it does not confirm -- no H1 reformulation is implied.
    """
    seeds = [int(s) for s in seeds]
    if not seeds:
        raise ValueError("seeds must be a non-empty sequence of ints.")
    if len(set(seeds)) != len(seeds):
        raise ValueError(f"seeds must be unique, got {seeds}.")

    # Resolve the summary/reporting knobs (needed to re-summarize the pool) with the
    # SAME defaults as the per-seed diagnostic, honoring any overrides in kwargs.
    tail_percentiles = kwargs.get("tail_percentiles", DEFAULT_TAIL_PERCENTILES)
    robust_max_k = kwargs.get("robust_max_k", DEFAULT_ROBUST_MAX_K)
    tail_dominance_ratio = kwargs.get("tail_dominance_ratio", DEFAULT_TAIL_DOMINANCE_RATIO)
    n_top_poses = kwargs.get("n_top_poses", DEFAULT_N_TOP_POSES)
    min_cell_n = kwargs.get("min_cell_n", DEFAULT_MIN_CELL_N)
    primary_denominator = kwargs.get("primary_denominator", DEFAULT_PRIMARY_DENOMINATOR)
    bootstrap = kwargs.get("bootstrap", DEFAULT_BOOTSTRAP)
    n_resamples = kwargs.get("n_resamples", DEFAULT_N_RESAMPLES)
    ci_level = kwargs.get("ci_level", DEFAULT_CI_LEVEL)
    bootstrap_seed = kwargs.get("bootstrap_seed", DEFAULT_BOOTSTRAP_SEED)
    ci_percentiles = kwargs.get("ci_percentiles", (95.0, 99.0))
    min_bootstrap_n = kwargs.get("min_bootstrap_n", DEFAULT_MIN_BOOTSTRAP_N)

    per_seed: List[TailDiagnosticResult] = []
    for i, sd in enumerate(seeds):
        r = run_tail_sensitivity_diagnostic(
            world, encoder, seed=sd,
            emit_warning=(emit_warning and i == 0),  # warn once, not once-per-seed
            **kwargs)
        per_seed.append(r)

    # --- pool raw samples across seeds, then re-summarize the pool ---
    pooled_samples = _merge_sample_trees([r.samples for r in per_seed])
    pooled_refined = _merge_sample_trees([r.samples_refined for r in per_seed])
    pooled_by_trans = _merge_sample_trees([r.samples_by_transition for r in per_seed])
    pooled_crosstab = _merge_sample_trees([r.samples_crosstab for r in per_seed])

    axes = list(pooled_samples.keys())
    denoms = SENSITIVITY_DENOMINATORS
    distributions = _summarize_tree(pooled_samples, tail_percentiles, robust_max_k)
    distributions_refined = _summarize_tree(pooled_refined, tail_percentiles, robust_max_k)
    distributions_by_transition = _summarize_tree(pooled_by_trans,
                                                  tail_percentiles, robust_max_k)
    cross_tab = _summarize_tree(pooled_crosstab, tail_percentiles, robust_max_k)
    h1_border_comparison = _build_h1_border_comparison(distributions, axes, denoms)
    tail_dominance_flags = _build_tail_dominance_flags(
        distributions, axes, denoms, REGIMES, tail_dominance_ratio)
    sparse_cells = _build_sparse_cells(cross_tab, min_cell_n)

    # --- POOLED bootstrap CIs + the PRE-COMMITTED decision rule ------------------
    # The decision rule lives here (not single-seed) because condition (c) is
    # inherently per-seed: it needs each seed's near_object/interior tail separately.
    tail_cis: Dict = {}
    regime_ratio_cis: Dict = {}
    decision_rule: Dict = {}
    if bootstrap:
        tail_cis = build_tail_cis(
            pooled_refined, ci_percentiles=ci_percentiles, robust_max_k=robust_max_k,
            n_resamples=n_resamples, ci_level=ci_level, bootstrap_seed=bootstrap_seed,
            min_n=min_bootstrap_n)
        regime_ratio_cis = build_regime_ratio_cis(
            pooled_refined, comparisons=REGIME_RATIO_COMPARISONS,
            ratio_stat=DECISION_RULE_STAT, robust_max_k=robust_max_k,
            n_resamples=n_resamples, ci_level=ci_level, bootstrap_seed=bootstrap_seed,
            min_n=min_bootstrap_n)
        decision_rule = evaluate_decision_rule(
            [r.samples_refined for r in per_seed], tail_cis,
            axis=DECISION_RULE_AXIS, denom=primary_denominator,
            high_regime=DECISION_RULE_HIGH_REGIME, ref_regime=DECISION_RULE_REF_REGIME,
            stat=DECISION_RULE_STAT, min_ratio_factor=DEFAULT_DR_MIN_RATIO_FACTOR,
            robust_max_k=robust_max_k, ci_level=ci_level, n_resamples=n_resamples)

    # --- per-seed + pooled counts (seed recorded) ---
    per_seed_regime_counts = {str(sd): r.regime_counts
                              for sd, r in zip(seeds, per_seed)}
    per_seed_regime_counts_refined = {str(sd): r.regime_counts_refined
                                      for sd, r in zip(seeds, per_seed)}
    per_seed_transition_label_counts = {str(sd): r.transition_label_counts
                                        for sd, r in zip(seeds, per_seed)}
    pooled_regime_counts = {rg: sum(r.regime_counts.get(rg, 0) for r in per_seed)
                            for rg in REGIMES}
    pooled_regime_counts_refined = {
        rg: sum(r.regime_counts_refined.get(rg, 0) for r in per_seed)
        for rg in REGIMES_REFINED}
    pooled_transition_label_counts: Dict = {}
    for ax in axes:
        keys = per_seed[0].transition_label_counts[ax].keys()
        pooled_transition_label_counts[ax] = {
            k: sum(r.transition_label_counts[ax][k] for r in per_seed) for k in keys}

    # --- pooled high-sensitivity poses (seed-tagged; global top-N is exact since
    #     each seed contributes its own top-N and n_top_poses is shared) ---
    high_sensitivity_poses: Dict = {}
    for denom in denoms:
        merged: List[Dict] = []
        for sd, r in zip(seeds, per_seed):
            for rec in r.high_sensitivity_poses[denom]:
                tagged = dict(rec)
                tagged["seed"] = int(sd)
                merged.append(tagged)
        merged.sort(key=lambda p: (-p["sensitivity"], p["axis"], p["x"], p["y"],
                                   p["heading"], p["eps"], p["seed"]))
        high_sensitivity_poses[denom] = merged[:n_top_poses]

    # --- sampling: mode, per-seed + pooled natural proportions / stratified counts ---
    sampling = per_seed[0].sampling
    per_seed_natural_proportions = {str(sd): r.natural_proportions
                                    for sd, r in zip(seeds, per_seed)}
    per_seed_stratified_sampling = {str(sd): r.stratified_sampling
                                    for sd, r in zip(seeds, per_seed)}
    natural_proportions: Dict = {}
    stratified_sampling: Dict = {}
    if sampling == "stratified":
        # Pool the natural-proportion draws by SUMMING counts across seeds, then
        # recomputing proportions from the pooled counts (a bigger, more precise
        # uniform sample). Each seed's draw is independent, so the sum is unbiased.
        nat_total = sum(r.natural_proportions.get("n", 0) for r in per_seed)
        base_counts = {rg: sum(r.natural_proportions.get("counts", {}).get(rg, 0)
                               for r in per_seed) for rg in REGIMES}
        refined_counts = {rg: sum(r.natural_proportions.get("counts_refined", {}).get(rg, 0)
                                  for r in per_seed) for rg in REGIMES_REFINED}
        natural_proportions = {
            "n": int(nat_total),
            "seeds": seeds,
            "counts": base_counts,
            "counts_refined": refined_counts,
            "proportions": {rg: (base_counts[rg] / nat_total if nat_total else float("nan"))
                            for rg in REGIMES},
            "proportions_refined": {rg: (refined_counts[rg] / nat_total if nat_total
                                         else float("nan")) for rg in REGIMES_REFINED},
            "note": ("Pooled natural regime frequencies under UNIFORM sampling (counts "
                     "summed across seeds). CONTEXT for the stratified sample -- the "
                     "fraction of space each regime occupies under normal motion; never "
                     "conflate with the deliberately over-sampled stratified counts."),
        }
        # Pool the stratified sample counts across seeds; quota is met pooled iff met in
        # EVERY seed (each seed fills to min_per_regime independently).
        strat_min = per_seed[0].stratified_sampling.get("min_per_regime")
        pooled_strat_refined = {
            rg: sum(r.stratified_sampling.get("stratified_counts_refined", {}).get(rg, 0)
                    for r in per_seed) for rg in REGIMES_REFINED}
        pooled_strat_base = {
            rg: sum(r.stratified_sampling.get("stratified_counts_base", {}).get(rg, 0)
                    for r in per_seed) for rg in REGIMES}
        quota_met_all = {
            rg: all(r.stratified_sampling.get("quota_met", {}).get(rg, False)
                    for r in per_seed)
            for rg in per_seed[0].stratified_sampling.get("quota_met", {})}
        stratified_sampling = {
            "min_per_regime": strat_min,
            "stratify_regimes": list(STRATIFY_REGIMES),
            "stratified_counts_refined": pooled_strat_refined,
            "stratified_counts_base": pooled_strat_base,
            "quota_met_all_seeds": quota_met_all,
            "n_poses_total": int(sum(len(r.pose_regimes) for r in per_seed)),
            "n_extra_total": int(sum(r.stratified_sampling.get("n_extra", 0)
                                     for r in per_seed)),
            "n_draws_total": int(sum(r.stratified_sampling.get("n_draws_total", 0)
                                     for r in per_seed)),
            "note": ("Stratified counts POOLED across seeds (adequate N per regime) vs "
                     "the SEPARATE pooled natural_proportions (uniform frequencies). "
                     "Report near_object's tail off these counts and its share of space "
                     "off natural_proportions -- the two answer different questions."),
        }

    # --- config: reuse the per-seed config, swap seed -> seeds ---
    config = dict(per_seed[0].config)
    config.pop("seed", None)
    config["seeds"] = seeds
    config["n_seeds"] = len(seeds)
    config["aggregation"] = (
        "raw per-bin sensitivity samples POOLED across seeds, then re-summarized; "
        "seed recorded via per_seed_* counts and on each high-sensitivity pose "
        "record. Per-regime and per-transition-label counts reported for adequacy.")

    # --- warnings: the (single) honesty warning + pooled tail-dominance warnings ---
    is_ref = per_seed[0].is_reference_geometry
    warns = [w for w in per_seed[0].warnings if "NON-REFERENCE ENCODER" in w]
    if sampling == "stratified":
        _unmet = [rg for rg, ok in
                  stratified_sampling.get("quota_met_all_seeds", {}).items() if not ok]
        if _unmet:
            warns.append(
                "STRATIFIED QUOTA UNMET in >=1 seed for regime(s) " + ", ".join(_unmet) +
                f": min_per_regime={stratified_sampling.get('min_per_regime')} not "
                "reached everywhere (regime (near-)unreachable or max_draws too low). "
                "That rare-regime tail is STILL under-powered -- do not over-read it.")
    for flag in tail_dominance_flags:
        warns.append(_tail_dominance_warning(flag))

    return MultiSeedTailResult(
        encoder=per_seed[0].encoder,
        is_reference_geometry=is_ref,
        warnings=warns,
        config=config,
        seeds=seeds,
        per_seed_regime_counts=per_seed_regime_counts,
        per_seed_regime_counts_refined=per_seed_regime_counts_refined,
        per_seed_transition_label_counts=per_seed_transition_label_counts,
        pooled_regime_counts=pooled_regime_counts,
        pooled_regime_counts_refined=pooled_regime_counts_refined,
        pooled_transition_label_counts=pooled_transition_label_counts,
        distributions=distributions,
        distributions_refined=distributions_refined,
        distributions_by_transition=distributions_by_transition,
        cross_tab=cross_tab,
        sparse_cells=sparse_cells,
        transition_label_counts=pooled_transition_label_counts,
        h1_border_comparison=h1_border_comparison,
        tail_dominance_flags=tail_dominance_flags,
        high_sensitivity_poses=high_sensitivity_poses,
        sampling=sampling,
        natural_proportions=natural_proportions,
        per_seed_natural_proportions=per_seed_natural_proportions,
        stratified_sampling=stratified_sampling,
        per_seed_stratified_sampling=per_seed_stratified_sampling,
        tail_cis=tail_cis,
        regime_ratio_cis=regime_ratio_cis,
        decision_rule=decision_rule,
        per_seed_results=per_seed,
        samples=pooled_samples,
        samples_refined=pooled_refined,
        samples_by_transition=pooled_by_trans,
        samples_crosstab=pooled_crosstab,
    )


# ---------------------------------------------------------------------------
# DEBUG ONLY -- sensitivity distributions, BOTH stratifications. Lazy matplotlib.
# ---------------------------------------------------------------------------

def plot_tail_diagnostic(result, path: Optional[str] = None,
                         denominator: Optional[str] = None):
    """DEBUG: sensitivity histograms stratified BOTH ways, one ROW per axis.

    Works on a :class:`TailDiagnosticResult` OR a :class:`MultiSeedTailResult`
    (both expose the in-memory ``samples_*`` trees). Columns show the two
    stratifications side by side so they can be compared directly:
      col 0 -- REFINED POSE REGIME (interior/near_wall/near_object/border);
      col 1 -- TRANSITION LABEL hitset_changed (changed vs unchanged);
      col 2 -- TRANSITION LABEL nearest_surface_type (wall vs object).

    NOT part of any result -- for eyeballing whether the tail is better organized
    by WHERE the agent is (pose regime) or by WHAT the micro-action does (transition
    label). Saves to ``path`` if given.
    """
    import matplotlib.pyplot as plt

    if denominator is None:
        denominator = result.config.get("primary_denominator", DEFAULT_PRIMARY_DENOMINATOR)

    axes_names = list(result.samples.keys())
    n = len(axes_names)
    fig, grid = plt.subplots(n, 3, figsize=(13.0, 3.2 * n), squeeze=False)
    banner = ("REFERENCE ENCODER" if result.is_reference_geometry
              else "NON-REFERENCE (self-test of tool, NOT H1 evidence)")
    fig.suptitle(
        "DEBUG: local-sensitivity tail -- pose regime vs transition label  "
        f"[{denominator}]  -- {banner}", fontsize=11)

    regime_colors = {"interior": "#31a354", "near_wall": "#9ecae1",
                     "near_object": "#3182bd", "border": "#e6550d"}
    hitset_colors = {"changed": "#e6550d", "unchanged": "#31a354"}
    surface_colors = {"object": "#3182bd", "wall": "#9ecae1"}

    def _hist(ax, groups, colors, title, xlabel):
        drew = False
        for key, color in colors.items():
            vals = np.asarray(groups.get(key, []), dtype=float)
            vals = vals[np.isfinite(vals)]
            if vals.size:
                ax.hist(vals, bins=30, histtype="step", linewidth=1.4,
                        color=color, label=f"{key} (n={vals.size})")
                drew = True
        ax.set_title(title, fontsize=9)
        ax.set_xlabel(xlabel, fontsize=8)
        ax.set_ylabel("count")
        ax.set_yscale("log")
        if drew:
            ax.legend(fontsize=7)
        ax.grid(True, alpha=0.3)

    xlabel = f"sensitivity  d(embed L2) / d({denominator})"
    for i, axis in enumerate(axes_names):
        by_trans = result.samples_by_transition[axis][denominator]
        _hist(grid[i, 0], result.samples_refined[axis][denominator], regime_colors,
              f"{axis}: by refined pose regime", xlabel)
        _hist(grid[i, 1], by_trans["hitset_changed"], hitset_colors,
              f"{axis}: by hitset_changed", xlabel)
        _hist(grid[i, 2], by_trans["nearest_surface_type"], surface_colors,
              f"{axis}: by nearest_surface_type", xlabel)

    fig.tight_layout(rect=(0, 0, 1, 0.95))
    if path is not None:
        fig.savefig(path, dpi=110)
    return fig


# ---------------------------------------------------------------------------
# Thin CLI wrapper (the core above is what tests import).
# ---------------------------------------------------------------------------

def main(argv: Optional[List[str]] = None) -> None:  # pragma: no cover - CLI glue
    """Run the diagnostic on the demo scene with the stub encoder (self-test).

    Usage: python -m seed_world.diagnostics [out_dir]
    """
    import os
    import sys

    from seed_world.world import DEMO_SCENE

    out_dir = (argv or sys.argv[1:] or ["."])[0]
    os.makedirs(out_dir, exist_ok=True)

    result = run_smoothness_diagnostic(DEMO_SCENE.world, StubEncoder())
    json_path = os.path.join(out_dir, "smoothness_diagnostic.json")
    result.save_json(json_path)
    print(f"saved {json_path}")
    for w in result.warnings:
        print(f"WARNING: {w}")
    for name, sw in result.sweeps.items():
        s = sw.sensitivity
        print(f"[{name}] input_image_vs_embed_l2 rho="
              f"{sw.spearman['input_image_vs_embed_l2']:.3f}  "
              f"embed_l2_per_unit={s['embed_l2_per_unit']:.4g} ({sw.unit})")
    try:
        fig_path = os.path.join(out_dir, "smoothness_diagnostic.png")
        plot_diagnostic(result, path=fig_path)
        print(f"saved {fig_path}")
    except Exception as exc:  # matplotlib optional for the CLI
        print(f"(plot skipped: {exc})")


__all__ = [
    "DEFAULT_SEED", "DEFAULT_N_BASE_POSES", "DEFAULT_N_EPS",
    "DEFAULT_TRANSLATION_FRAC", "DEFAULT_ROTATION_MAX_DEG", "DEFAULT_WALL_MARGIN",
    "TRANSLATION_AXES", "ROTATION_AXES",
    "sample_base_poses", "SweepResult", "DiagnosticResult",
    "run_smoothness_diagnostic", "plot_diagnostic", "main",
    # Tail metrics (H1-border probe).
    "DEFAULT_NEAR_SURFACE_FRAC", "DEFAULT_BORDER_DEPTH_RATIO", "DEFAULT_OCCLUSION_EPS",
    "DEFAULT_TAIL_PERCENTILES", "DEFAULT_ROBUST_MAX_K", "DEFAULT_TAIL_DOMINANCE_RATIO",
    "DEFAULT_N_TOP_POSES", "DEFAULT_DX_FLOOR",
    "REGIMES", "REGIME_ORDER", "SENSITIVITY_DENOMINATORS",
    "regime_features", "classify_pose_regime",
    "TailDiagnosticResult", "run_tail_sensitivity_diagnostic", "plot_tail_diagnostic",
    # Added diagnostic dimensions (external review): transition labels + splits.
    "REGIMES_REFINED", "REGIME_ORDER_REFINED", "SURFACE_TYPES", "HITSET_BINS",
    "DEFAULT_PRIMARY_DENOMINATOR", "DEFAULT_MIN_CELL_N", "DEFAULT_SEEDS",
    "TransitionLabels", "compute_transition_labels",
    "nearest_surface_type", "refine_pose_regime",
    "MultiSeedTailResult", "run_tail_sensitivity_multiseed",
    # Stratified sampling (search only; classifier untouched) + natural proportions.
    "SAMPLING_MODES", "STRATIFY_REGIMES", "DEFAULT_MIN_PER_REGIME",
    "DEFAULT_NATURAL_SAMPLE_SIZE", "DEFAULT_STRATIFIED_MAX_DRAWS",
    "StratifiedSampleResult", "sample_base_poses_stratified",
    "natural_regime_proportions",
    # Bootstrap CIs + pre-committed decision rule (robustness to small-sample tails).
    "DEFAULT_BOOTSTRAP", "DEFAULT_N_RESAMPLES", "DEFAULT_CI_LEVEL",
    "DEFAULT_BOOTSTRAP_SEED", "DEFAULT_MIN_BOOTSTRAP_N", "REGIME_RATIO_COMPARISONS",
    "DECISION_RULE_AXIS", "DECISION_RULE_HIGH_REGIME", "DECISION_RULE_REF_REGIME",
    "DECISION_RULE_STAT", "DEFAULT_DR_MIN_RATIO_FACTOR",
    "build_tail_cis", "build_regime_ratio_cis",
    "decision_rule_criteria", "evaluate_decision_rule",
    # Type-split enters/leaves transition labels.
    "ENTERS_LEAVES_BY_TYPE",
    # Resolution-control experiment (confirmatory blinding of near_object x rotation).
    "RC_CONDITION_REFERENCE", "RC_CONDITION_WIDE_COARSE", "RC_CONDITION_WIDE_MATCHED",
    "RC_DECISIVE_CONDITION", "DEFAULT_RC_MIN_RATIO", "RC_NULL_RATIO",
    "build_stratified_pose_set", "resolution_control_criteria",
    "evaluate_resolution_control",
    # Bounded factorial FOV x angular-resolution re-diagnostic (substrate only).
    "FF_FOV_DEGREES", "FF_TARGET_DEGREES_PER_RAY", "FF_AXIS", "FF_HIGH_REGIME",
    "FF_REF_REGIME", "FF_STAT", "FF_STAT_PRESENT_NULL", "FF_LARGE_EFFECT_RATIO",
    "FF_CURVE_FLAT_REL_TOL", "FF_VERDICTS",
    "factorial_n_rays", "classify_curve_shape", "factorial_finest_evidence",
    "collect_rotation_pose_sensitivity", "paired_pose_bootstrap_over_cells",
    "factorial_criteria", "evaluate_factorial",
]


if __name__ == "__main__":  # pragma: no cover
    main()
