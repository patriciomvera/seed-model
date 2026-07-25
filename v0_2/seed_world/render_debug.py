"""Top-down DEBUG renderer — researcher-facing only (contract §11).

A god's-eye picture of the binocular body for the researcher: the body disc and its
collision envelope, the two eye anchors, the two visual axes, both eyes' rays, and the
frontal binocular-overlap region. This is NEVER what the agent perceives and is NEVER an
agent input — the agent receives only the two ordered 1-D distance vectors
(``BinocularPercept``). Everything drawn here (world coordinates, absolute ray angles, hit
points, object identity) lives on the researcher side of the contract boundary (§7, §11).

matplotlib is imported lazily so importing this module pulls in no plotting dependency.
"""

from __future__ import annotations

import math
from typing import Optional

import numpy as np

from seed_world.binocular import BinocularPercept, sample_binocular
from seed_world.geometry import World
from seed_world.morphology import MorphologyConfig
from seed_world.pose import BodyPose


def render_debug(world: World, pose: BodyPose, morphology: MorphologyConfig,
                 percept: Optional[BinocularPercept] = None, ax=None,
                 show_rays: bool = True):
    """Draw the researcher-only top-down debug view. Returns the matplotlib Axes.

    Shows: world boundary + objects; the body disc (collision envelope) and the outer
    boundary inset by the radius (the config-space free region for the center); the body
    center + heading; the two eye anchors and their ±offset visual axes; each eye's rays to
    their hit points; and the shaded frontal binocular-overlap wedge.

    DEBUG ONLY — never an agent input (contract §11).
    """
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Polygon as MplPolygon, Wedge

    if ax is None:
        _, ax = plt.subplots(figsize=(6, 6))

    if percept is None:
        percept = sample_binocular(world, pose, morphology, include_debug=True)

    r = morphology.radius
    cx, cy = pose.x, pose.y

    # World boundary (the perceptible outer wall).
    ax.add_patch(MplPolygon(
        [(0, 0), (world.width, 0), (world.width, world.height), (0, world.height)],
        closed=True, fill=False, edgecolor="black", linewidth=2.0))

    # Config-space free region for the CENTER: outer boundary inset by r (dashed). The disc
    # is valid exactly when its center stays inside this inset box and clear of inflated
    # objects — the equivalent point-in-configuration-space picture (contract §4).
    ax.add_patch(MplPolygon(
        [(r, r), (world.width - r, r), (world.width - r, world.height - r),
         (r, world.height - r)],
        closed=True, fill=False, edgecolor="#bbbbbb", linewidth=1.0, linestyle=":"))

    # Static objects.
    for obj in world.objects:
        ax.add_patch(MplPolygon(list(obj.vertices), closed=True, facecolor="#9ecae1",
                                edgecolor="#3182bd", linewidth=1.5, alpha=0.9))

    # Frontal binocular-overlap wedge (heading-relative interval, drawn from the center).
    overlap = morphology.binocular_overlap_interval_deg()
    if overlap is not None:
        heading_deg = math.degrees(pose.heading)
        lo, hi = overlap
        wedge_r = 0.35 * max(world.width, world.height)
        ax.add_patch(Wedge((cx, cy), wedge_r, heading_deg + lo, heading_deg + hi,
                           facecolor="#31a354", alpha=0.12, edgecolor="none", zorder=1))

    # Both eyes' rays to their hit points (uses the debug hit_points).
    eyes = pose.eyes(morphology)
    eye_percepts = (percept.left, percept.right)
    ray_colors = ("#e6550d", "#756bb1")
    if show_rays:
        for eye, ep, col in zip(eyes, eye_percepts, ray_colors):
            if ep.hit_points is None:
                continue
            ox, oy = eye.origin
            for i in range(len(ep)):
                hx, hy = ep.hit_points[i]
                shade = col if (ep.hit_mask is None or ep.hit_mask[i]) else "#cccccc"
                ax.plot([ox, hx], [oy, hy], color=shade, linewidth=0.4, alpha=0.5, zorder=2)

    # The body disc = the collision envelope.
    ax.add_patch(Circle((cx, cy), r, fill=False, edgecolor="#756bb1", linewidth=2.0,
                        zorder=3))

    # Eye anchors + visual axes.
    axis_len = 0.5 * max(world.width, world.height)
    for eye, col in zip(eyes, ("#d62728", "#1f77b4")):
        ox, oy = eye.origin
        ax.plot(ox, oy, "o", color=col, markersize=6, zorder=5)
        ax.plot([ox, ox + math.cos(eye.axis_angle) * axis_len],
                [oy, oy + math.sin(eye.axis_angle) * axis_len],
                color=col, linewidth=1.4, linestyle="--", alpha=0.9, zorder=4)

    # Body center + heading arrow.
    body = 0.03 * max(world.width, world.height)
    ax.plot(cx, cy, "o", color="#756bb1", markersize=6, zorder=6)
    ax.arrow(cx, cy, math.cos(pose.heading) * r, math.sin(pose.heading) * r,
             head_width=body, head_length=body, fc="#756bb1", ec="#756bb1", zorder=6)

    ax.set_xlim(-0.05 * world.width, 1.05 * world.width)
    ax.set_ylim(-0.05 * world.height, 1.05 * world.height)
    ax.set_aspect("equal")
    ax.set_title("DEBUG VIEW — researcher only; NOT an agent input")
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    return ax


def plot_binocular_horizon(percept: BinocularPercept, morphology: MorphologyConfig, ax=None):
    """Plot the two 1-D distance profiles (left, right). DEBUG aid; not an agent input."""
    import matplotlib.pyplot as plt

    if ax is None:
        _, ax = plt.subplots(figsize=(7, 3))

    offsets_deg = np.degrees(
        -morphology.eye_fov_rad / 2.0
        + (np.arange(morphology.n_rays_per_eye) + 0.5)
        * (morphology.eye_fov_rad / morphology.n_rays_per_eye))
    ax.plot(offsets_deg, percept.left.distances, color="#d62728", marker=".",
            linewidth=1.0, label="left")
    ax.plot(offsets_deg, percept.right.distances, color="#1f77b4", marker=".",
            linewidth=1.0, label="right")
    ax.set_xlabel("ray angle relative to eye axis (deg)")
    ax.set_ylabel("distance (world units)")
    ax.set_title("DEBUG: binocular 1-D horizons (left, right)")
    ax.legend()
    ax.grid(True, alpha=0.3)
    return ax


__all__ = ["render_debug", "plot_binocular_horizon"]
