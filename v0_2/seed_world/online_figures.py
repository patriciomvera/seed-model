"""Deterministic visualization for the online random-walk bridge (protocol §15).

Three required figure families, all generated **from the raw logged records** with no manual
step, so re-running the generator on the same log reproduces the same bytes:

* **A — learning dynamics** (:func:`figure_learning_dynamics`): every replicate, the step-0
  initialization diagnostic marked as ineligible, all registered eligible checkpoints, the
  selected checkpoint, the highlighted 500-700 reference window, the step-1,000 boundary, and
  boundary-censored runs marked distinctly. The two arms appear in **aligned panels with
  explicit units and independent y-axes** — never on one shared axis, because their errors
  are not commensurable (protocol §11.3, §15.1).
* **B — spatial trajectory and error** (:func:`figure_spatial_error`): world geometry, the
  agent-centre trajectory, start and end, readable heading, prediction error by colour,
  collisions, sliding, and the point at which the two bodies' realized paths first separate.
  **Identical spatial scales** across the paired panels; **separate colour scales**, each with
  its range printed, because the error quantities are not commensurable.
* **C — compact temporal diagnostic** (:func:`figure_temporal_diagnostic`): attempted turn and
  forward, realized translation and rotation, collision and sliding events, perceptual change
  (the copy-last error, the natural scalar for "how much the view moved"), and per-transition
  prediction error.

**Leakage.** Every figure reads the god's-eye diagnostic records *after the fact*. Nothing
here is ever handed to the predictor or to the command generator; the training path does not
import this module.

**Determinism.** ``matplotlib`` is used with the ``Agg`` backend, PNG metadata is stripped
(matplotlib otherwise stamps a ``Software`` tag), and no timestamp, RNG, or dict-ordering
dependence enters. :func:`figure_hashes` returns the SHA-256 of each emitted file so a
regeneration can be compared byte for byte.
"""

from __future__ import annotations

import hashlib
import os
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from seed_world import online_config as cfg

#: Stripped so the PNG bytes depend only on the plotted content.
_PNG_METADATA = {"Software": None}
_DPI = 110


def _plt():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _save(fig, path: str) -> str:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    fig.savefig(path, dpi=_DPI, metadata=_PNG_METADATA)
    return path


def _banner(fig, mode: str) -> None:
    """Stamp the non-scientific marker on every smoke figure."""
    if mode != cfg.MODE_FORMAL:
        fig.text(0.5, 0.985, cfg.SMOKE_MARKER, ha="center", va="top", fontsize=7,
                 color="#b30000", fontweight="bold")


# ---------------------------------------------------------------------------
# A — learning dynamics.
# ---------------------------------------------------------------------------

def figure_learning_dynamics(runs: Sequence[Dict[str, Any]], path: str, *,
                             mode: str = cfg.MODE_SMOKE,
                             total_steps: int = cfg.FORMAL_TOTAL_STEPS,
                             window: Sequence[int] = cfg.REFERENCE_WINDOW) -> str:
    """Aligned per-arm panels of the validation curves. Never a shared y-axis."""
    plt = _plt()
    arms = [a for a in cfg.ARMS if any(r["record"]["content"]["arm"] == a for r in runs)]
    fig, axes = plt.subplots(1, max(1, len(arms)), figsize=(6.2 * max(1, len(arms)), 4.6),
                             squeeze=False)
    for ax, arm in zip(axes[0], arms):
        arm_runs = [r for r in runs if r["record"]["content"]["arm"] == arm]
        ax.axvspan(window[0], window[1], color="#ffe9b3", zorder=0,
                   label=f"{window[0]}-{window[1]} reference window")
        ax.axvline(total_steps, color="#444444", ls="--", lw=1.0,
                   label=f"step-{total_steps} boundary")
        for r in sorted(arm_runs, key=lambda x: x["record"]["content"]["replicate"]):
            c = r["record"]["content"]
            hist = np.asarray(c["validation_curve"], dtype=float)
            trained = hist[hist[:, 0] > 0]
            rep = c["replicate"]
            line, = ax.plot(trained[:, 0], trained[:, 1], marker=".", ms=3, lw=1.1,
                            label=f"replicate {rep}")
            if hist.size and hist[0, 0] == 0:
                ax.plot([0], [hist[0, 1]], marker="s", ms=5, mfc="none",
                        color=line.get_color())
            sel = c["selection"].get("selected_step")
            if sel:
                sel_err = dict((int(s), float(e)) for s, e in c["validation_curve"])[sel]
                censored = c["selection"]["selection_boundary_censored"]
                ax.plot([sel], [sel_err], marker="X" if censored else "o", ms=9,
                        color=line.get_color(), mec="#b30000" if censored else "black",
                        mew=1.6, zorder=5)
        ax.set_title(f"{arm}\n(square = step-0 diagnostic, ineligible; "
                     f"X = boundary-censored)", fontsize=9)
        ax.set_xlabel("optimizer step")
        ax.set_ylabel("validation cosine error (this package's own units)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7)
    fig.suptitle("Learning dynamics — aligned panels, independent y-axes "
                 "(the two packages' errors are NOT commensurable)", fontsize=10)
    _banner(fig, mode)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    out = _save(fig, path)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# B — spatial trajectory and error.
# ---------------------------------------------------------------------------

def figure_spatial_error(per_arm: Dict[str, Dict[str, Any]], path: str, *,
                         mode: str = cfg.MODE_SMOKE,
                         divergence_step: Optional[int] = None) -> str:
    """Paired top-down panels: same commands, different realized paths."""
    plt = _plt()
    arms = [a for a in cfg.ARMS if a in per_arm]
    fig, axes = plt.subplots(1, max(1, len(arms)), figsize=(6.0 * max(1, len(arms)), 5.6),
                             squeeze=False)
    for ax, arm in zip(axes[0], arms):
        d = per_arm[arm]
        world, rows = d["world"], d["rows"]
        ax.add_patch(plt.Polygon([(0, 0), (world.width, 0), (world.width, world.height),
                                  (0, world.height)], closed=True, fill=False,
                                 edgecolor="black", lw=1.6))
        for obj in world.objects:
            ax.add_patch(plt.Polygon(list(obj.vertices), closed=True, facecolor="#9ecae1",
                                     edgecolor="#3182bd", lw=1.2, alpha=0.9))
        xs = np.array([r["pose_t"][0] for r in rows] + [rows[-1]["pose_t1"][0]])
        ys = np.array([r["pose_t"][1] for r in rows] + [rows[-1]["pose_t1"][1]])
        err = np.array([r["prediction_error"] for r in rows], dtype=float)
        ax.plot(xs, ys, color="#999999", lw=0.7, zorder=1)
        sc = ax.scatter(xs[:-1], ys[:-1], c=err, cmap="viridis", s=26, zorder=3)
        cb = fig.colorbar(sc, ax=ax, fraction=0.046, pad=0.04)
        cb.set_label(f"prediction error  [{err.min():.4f}, {err.max():.4f}]", fontsize=7)

        for r, x, y in zip(rows, xs[:-1], ys[:-1]):
            h = r["heading_t"]
            ax.arrow(x, y, 0.35 * np.cos(h), 0.35 * np.sin(h), head_width=0.12,
                     color="#756bb1", alpha=0.55, zorder=2, length_includes_head=True)
        coll = [(r["pose_t1"][0], r["pose_t1"][1]) for r in rows if r["collision"]]
        slid = [(r["pose_t1"][0], r["pose_t1"][1]) for r in rows if r["sliding"]]
        if coll:
            ax.scatter(*zip(*coll), marker="x", c="#e6550d", s=48, lw=1.6, zorder=4,
                       label=f"collision ({len(coll)})")
        if slid:
            ax.scatter(*zip(*slid), marker="+", c="#31a354", s=56, lw=1.6, zorder=4,
                       label=f"sliding ({len(slid)})")
        ax.scatter([xs[0]], [ys[0]], marker="o", c="white", edgecolors="black", s=70,
                   zorder=6, label="start (identical across arms)")
        ax.scatter([xs[-1]], [ys[-1]], marker="s", c="black", s=55, zorder=6, label="end")
        if divergence_step is not None and divergence_step < len(xs):
            ax.scatter([xs[divergence_step]], [ys[divergence_step]], marker="*", s=190,
                       c="#b30000", zorder=7,
                       label=f"first realized divergence (t={divergence_step})")
        ax.set_xlim(-0.05 * world.width, 1.05 * world.width)
        ax.set_ylim(-0.05 * world.height, 1.05 * world.height)
        ax.set_aspect("equal")
        ax.set_title(f"{arm} — stream {d['stream_id']} on {d['layout_id']}", fontsize=9)
        ax.set_xlabel("x"); ax.set_ylabel("y")
        ax.legend(fontsize=6, loc="upper right")
    fig.suptitle("Matched attempted commands do NOT imply matched realized paths "
                 "(identical spatial scales; separate error colour scales)", fontsize=10)
    _banner(fig, mode)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    out = _save(fig, path)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# C — compact temporal diagnostic.
# ---------------------------------------------------------------------------

def figure_temporal_diagnostic(rows: Sequence[Dict[str, Any]], path: str, *,
                               arm: str, mode: str = cfg.MODE_SMOKE) -> str:
    """Attempted vs realized motion, contacts, perceptual change, and prediction error."""
    plt = _plt()
    t = np.arange(len(rows))
    fig, axes = plt.subplots(4, 1, figsize=(9.0, 7.4), sharex=True)

    axes[0].plot(t, [r["attempted_rotation"] for r in rows], label="attempted turn (rad)")
    axes[0].plot(t, [r["realized_rotation"] for r in rows], ls="--",
                 label="realized rotation (rad)")
    axes[0].set_ylabel("rotation"); axes[0].legend(fontsize=7); axes[0].grid(alpha=0.3)

    axes[1].plot(t, [r["attempted_translation"] for r in rows], label="attempted forward")
    axes[1].plot(t, [r["realized_translation"] for r in rows], ls="--",
                 label="realized translation")
    axes[1].set_ylabel("translation"); axes[1].legend(fontsize=7); axes[1].grid(alpha=0.3)

    axes[2].step(t, [int(r["collision"]) for r in rows], where="mid", label="collision")
    axes[2].step(t, [int(r["sliding"]) * 0.9 for r in rows], where="mid", label="sliding")
    axes[2].set_ylim(-0.15, 1.3); axes[2].set_ylabel("contact")
    axes[2].legend(fontsize=7); axes[2].grid(alpha=0.3)

    axes[3].plot(t, [r["copy_error"] for r in rows],
                 label="perceptual change (copy-last error)")
    axes[3].plot(t, [r["prediction_error"] for r in rows], label="prediction error")
    axes[3].set_ylabel("cosine"); axes[3].set_xlabel("stream timestep")
    axes[3].legend(fontsize=7); axes[3].grid(alpha=0.3)

    fig.suptitle(f"Temporal diagnostic — {arm}, stream {rows[0]['stream_id']} "
                 f"on {rows[0]['layout_id']}", fontsize=10)
    _banner(fig, mode)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    out = _save(fig, path)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Determinism helper.
# ---------------------------------------------------------------------------

def figure_hashes(paths: Sequence[str]) -> Dict[str, str]:
    """SHA-256 of each emitted figure, for the regeneration-determinism check."""
    out: Dict[str, str] = {}
    for p in paths:
        with open(p, "rb") as fh:
            out[os.path.basename(p)] = hashlib.sha256(fh.read()).hexdigest()
    return out


def generate_all(runs: Sequence[Dict[str, Any]], out_dir: str, *,
                 mode: str = cfg.MODE_SMOKE,
                 total_steps: int = cfg.FORMAL_TOTAL_STEPS) -> List[str]:
    """Generate every required figure family from raw records. No manual step."""
    paths: List[str] = [figure_learning_dynamics(
        runs, os.path.join(out_dir, "learning_dynamics.png"), mode=mode,
        total_steps=total_steps)]

    per_arm: Dict[str, Dict[str, Any]] = {}
    for r in runs:
        arm = r["record"]["content"]["arm"]
        rows = r.get("figure_data") or []
        if not rows or arm in per_arm:
            continue
        bank, _train_ids = r["world"]
        lid = rows[0]["layout_id"]
        world = next(s.world for s in bank if s.layout_id == lid)
        per_arm[arm] = {"world": world, "rows": rows, "stream_id": rows[0]["stream_id"],
                        "layout_id": lid}

    if per_arm:
        div = _first_divergence(per_arm)
        paths.append(figure_spatial_error(
            per_arm, os.path.join(out_dir, "spatial_error.png"), mode=mode,
            divergence_step=div))
        for arm, d in per_arm.items():
            paths.append(figure_temporal_diagnostic(
                d["rows"], os.path.join(out_dir, f"temporal_diagnostic_{arm}.png"),
                arm=arm, mode=mode))
    return paths


def _first_divergence(per_arm: Dict[str, Dict[str, Any]]) -> Optional[int]:
    """Timestep at which the two arms' realized positions first differ (§12.4)."""
    if len(per_arm) < 2:
        return None
    a, b = [per_arm[k]["rows"] for k in list(per_arm)[:2]]
    for i, (ra, rb) in enumerate(zip(a, b)):
        if (ra["pose_t1"][0] != rb["pose_t1"][0]) or (ra["pose_t1"][1] != rb["pose_t1"][1]):
            return i
    return None


__all__ = [
    "figure_learning_dynamics", "figure_spatial_error", "figure_temporal_diagnostic",
    "figure_hashes", "generate_all",
]
