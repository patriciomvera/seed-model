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
    World,
    perceive,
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
]


if __name__ == "__main__":  # pragma: no cover
    main()
