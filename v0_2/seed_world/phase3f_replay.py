"""Website-replay export: enough to redraw what the organism did, and nothing more.

The goal is narrow and stated once. A future JavaScript renderer on `simbionte.org` must be
able to reconstruct a bout — where the body was, which way it faced, what it decided, when it
ate — **without rerunning Python, without loading the encoder, and without storing a single
rendered frame**. Everything in this module serves that and refuses everything else.

**Strictly passive.** :class:`ReplayRecorder` is *told* what
:func:`seed_world.phase3f_innate.run_innate_episode` already computed, after each transition
is fully resolved. It is never asked for anything, it holds no reference the loop reads back,
and it cannot reach the RNG, the instinct decision, the executed action, the trajectory, the
contact verdict, the energy or any learner state. The loop's ``recorder`` parameter defaults
to ``None``, so every historical call site is byte-for-byte unchanged, and
:func:`assert_recording_is_passive` proves the equality rather than asserting it in prose.

**Two files per bout, on purpose.** The *movement* record is small and is all a renderer needs
to animate the organism. The *sensory* record — the raw ordered ray distances, finite scalars
in world units, never an encoder latent — is much larger and is written separately so the
website can load it lazily, only when it wants to show what the organism perceived.

**Observer-only fields are labelled, not hidden.** World coordinates, the true food position
and the true distance to it are god's-eye quantities. The website needs them to draw a scene;
the organism never received them. Every one of them is listed in
:data:`OBSERVER_ONLY_FIELDS` and carried under an ``observer_only`` block, so a reader of the
JSON cannot mistake a drawing aid for an agent input.

**Refused payloads.** Model weights, checkpoints, optimizer states, gradients, encoder
latents, hidden-state tensors, rendered images, machine identifiers, credentials and caches
are refused by :func:`assert_browser_safe`, which inspects the object rather than trusting the
caller.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from seed_world import phase3f_instinct as INST
from seed_world.provenance import round_field, sha256_of

#: Bump when the on-disk shape changes in a way a renderer would notice.
REPLAY_SCHEMA_VERSION: str = "swm-p3f-replay-1.0"

MOVEMENT_KIND: str = "phase3f_innate_replay_movement"
SENSORY_KIND: str = "phase3f_innate_replay_sensory"
WORLD_KIND: str = "phase3f_innate_replay_world"
INDEX_KIND: str = "phase3f_innate_replay_index"

#: Positions, angles and distances are stored at this many decimals. The world is 20x20 world
#: units and the finest real quantity is a 1/256 energy decrement, so six decimals redraws the
#: trajectory far more precisely than any renderer can show, while keeping the files small.
POSITION_DECIMALS: int = 6
#: Energy and hunger are exact binary fractions of 1/256; nine decimals keeps them exact.
ENERGY_DECIMALS: int = 9
#: Ray distances are metric and only ever drawn; six decimals is far below one screen pixel.
RAY_DECIMALS: int = 4

#: Every god's-eye field the website may draw. None of these is an agent input.
OBSERVER_ONLY_FIELDS: Tuple[str, ...] = (
    "x", "y", "heading", "world_bounds", "surfaces", "source_position", "source_vertices",
    "true_distance_to_active_source", "sources", "start_pose",
)

#: Substrings that may never appear as a key anywhere in a replay artifact.
REFUSED_KEY_PATTERNS: Tuple[str, ...] = (
    "weight", "state_dict", "optimizer", "gradient", "grad", "latent", "embedding",
    "checkpoint", "hidden_state", "belief", "tensor", "image", "frame", "pixel",
    "token", "secret", "credential", "password", "hostname", "username", "machine_id",
)

#: Absolute-path and machine-identifier shapes refused in any string value.
_MACHINE_PATTERNS = (
    re.compile(r"[A-Za-z]:[\\/]"),          # C:\... or C:/...
    re.compile(r"/home/[^/\s]+"),
    re.compile(r"/Users/[^/\s]+"),
    re.compile(r"ghp_[A-Za-z0-9]{10,}"),    # GitHub token shape
    re.compile(r"github_pat_[A-Za-z0-9_]{10,}"),
)


class ReplayError(RuntimeError):
    """A replay artifact violated its schema or its refusal list."""


class ReplayPassivityViolation(ReplayError):
    """Recording changed something it is forbidden to change."""


# ---------------------------------------------------------------------------
# The serialization guard.
# ---------------------------------------------------------------------------

def assert_browser_safe(obj: Any, *, path: str = "$") -> int:
    """Walk a replay artifact and refuse anything a browser must not receive.

    Returns the number of scalar leaves checked. Raises :class:`ReplayError` on the first
    violation, naming the JSON path, because a refusal a reader cannot locate is not a refusal.
    """
    if isinstance(obj, dict):
        n = 0
        for key, value in obj.items():
            if not isinstance(key, str):
                raise ReplayError(f"{path}: non-string key {key!r}; this must be plain JSON")
            low = key.lower()
            for banned in REFUSED_KEY_PATTERNS:
                if banned in low:
                    raise ReplayError(
                        f"{path}.{key}: the key matches refused pattern {banned!r}; model "
                        "weights, latents, tensors, images and credentials never enter a "
                        "replay artifact")
            n += assert_browser_safe(value, path=f"{path}.{key}")
        return n
    if isinstance(obj, (list, tuple)):
        return sum(assert_browser_safe(v, path=f"{path}[{i}]") for i, v in enumerate(obj))
    if obj is None or isinstance(obj, bool):
        return 1
    if isinstance(obj, int):
        return 1
    if isinstance(obj, float):
        if not math.isfinite(obj):
            raise ReplayError(f"{path}: {obj!r} is not finite; a renderer cannot draw it")
        return 1
    if isinstance(obj, str):
        for pattern in _MACHINE_PATTERNS:
            if pattern.search(obj):
                raise ReplayError(
                    f"{path}: the string carries a machine identifier, absolute user path or "
                    "credential shape")
        return 1
    raise ReplayError(
        f"{path}: value of type {type(obj).__name__} is not JSON-scalar. Arrays, tensors and "
        "objects must be converted to plain numbers before export.")


def canonical_replay_json(content: Dict[str, Any]) -> str:
    """Deterministic serialization — the exact bytes the replay hash is taken over."""
    return json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False)


def replay_hash(content: Dict[str, Any]) -> str:
    """SHA-256 of the canonical replay serialization."""
    return hashlib.sha256(canonical_replay_json(content).encode("utf-8")).hexdigest()


def envelope(content: Dict[str, Any]) -> Dict[str, Any]:
    """Wrap one replay content block, after proving it is browser-safe."""
    n = assert_browser_safe(content)
    return {"content": content, "replay_sha256": replay_hash(content),
            "n_scalars": int(n), "schema_version": REPLAY_SCHEMA_VERSION}


def write_replay(path: str, record: Dict[str, Any]) -> str:
    """Write one replay artifact as LF-terminated, browser-readable JSON."""
    assert_browser_safe(record)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(record, fh, indent=1, sort_keys=True, allow_nan=False)
        fh.write("\n")
    return path


def read_replay(path: str, *, verify: bool = True) -> Dict[str, Any]:
    """Read one replay artifact and re-check its hash."""
    with open(path, encoding="utf-8") as fh:
        record = json.load(fh)
    if verify and "content" in record and "replay_sha256" in record:
        got = replay_hash(record["content"])
        if got != record["replay_sha256"]:
            raise ReplayError(f"{path}: replay hash {got} does not match the recorded "
                              f"{record['replay_sha256']}")
    return record


# ---------------------------------------------------------------------------
# The static scene a renderer needs once per bout.
# ---------------------------------------------------------------------------

def describe_world(env, sources: Sequence[Any]) -> Dict[str, Any]:
    """The static scene: bounds, surfaces, body and eye geometry, and the source schedule.

    Every field here is ``observer_only``. The organism never received a world coordinate, a
    polygon vertex or a source position; it received ray distances. This block exists so a
    browser can draw the room the organism was walking around in.
    """
    m = env.morphology
    base = env.base_world
    left, right = m.eyes()
    return {
        "observer_only": True,
        "observer_only_reason": ("world geometry and source positions are god's-eye drawing "
                                 "aids; the organism's only world channel is ray distance"),
        "world_bounds": {"width": round(float(base.width), POSITION_DECIMALS),
                         "height": round(float(base.height), POSITION_DECIMALS),
                         "origin": [0.0, 0.0]},
        "surfaces": [
            {"surface_id": f"surface_{i:03d}",
             "vertices": [[round(float(x), POSITION_DECIMALS),
                           round(float(y), POSITION_DECIMALS)] for (x, y) in obj.vertices],
             "closed": True}
            for i, obj in enumerate(base.objects)],
        "surfaces_note": ("the four outer walls are the world bounds and are not repeated "
                          "here; every listed surface is an interior obstacle the body "
                          "collides with"),
        "body": {"radius": round(float(m.radius), POSITION_DECIMALS),
                 "shape": "disc"},
        "eyes": {
            "n_rays_per_eye": int(m.n_rays_per_eye),
            "eye_fov_deg": round(float(m.eye_fov_deg), POSITION_DECIMALS),
            "eye_axis_offset_deg": round(float(m.eye_axis_offset_deg), POSITION_DECIMALS),
            "max_range": round(float(m.max_range), POSITION_DECIMALS),
            "no_hit_value": round(float(m.no_hit_value), POSITION_DECIMALS),
            "order": ["left", "right"],
            "ray_order": "clockwise/right edge -> counter-clockwise/left edge, bin-centred",
            "specs": [{"name": e.name,
                       "forward": round(float(e.forward), POSITION_DECIMALS),
                       "lateral": round(float(e.lateral), POSITION_DECIMALS),
                       "axis_offset_deg": round(float(e.axis_offset_deg), POSITION_DECIMALS)}
                      for e in (left, right)],
        },
        "food": {
            "radius": round(float(env.radius), POSITION_DECIMALS),
            "n_vertices": int(sources[0].n_vertices) if sources else None,
            "collidable": False,
            "note": "opaque to rays, non-collidable; contact is centre-distance based",
            "contact_radius": (round(float(sources[0].contact_radius(m)), POSITION_DECIMALS)
                               if sources else None),
        },
        "sources": [
            {"source_id": source_id(role=s.role, layout_id=s.layout_id, episode=s.episode,
                                    index=i),
             "sequence_index": i,
             "position": [round(float(s.center[0]), POSITION_DECIMALS),
                          round(float(s.center[1]), POSITION_DECIMALS)],
             "radius": round(float(s.radius), POSITION_DECIMALS),
             "vertices": [[round(float(x), POSITION_DECIMALS),
                           round(float(y), POSITION_DECIMALS)]
                          for (x, y) in s.polygon().vertices]}
            for i, s in enumerate(sources)],
        "source_schedule_note": ("resolved before the bout from the registered food stream; "
                                 "the organism is told none of it"),
    }


def source_id(*, role: str, layout_id: str, episode: int, index: int) -> str:
    """A stable identifier for one scheduled source, usable as a key in a browser."""
    return f"{role}:{layout_id}:e{int(episode):04d}:s{int(index):02d}"


# ---------------------------------------------------------------------------
# The recorder.
# ---------------------------------------------------------------------------

@dataclass
class ReplayRecorder:
    """Strictly passive per-bout writer. Told what happened; never asked anything.

    It appends to plain Python lists and computes nothing the loop reads back. Construct one
    per bout; the campaign's ``recorder_factory`` does exactly that.
    """

    replicate: int
    bout: int
    campaign_id: str
    keep_sensory: bool = True

    world: Dict[str, Any] = field(default_factory=dict)
    steps: List[Dict[str, Any]] = field(default_factory=list)
    rays_left: List[List[float]] = field(default_factory=list)
    rays_right: List[List[float]] = field(default_factory=list)
    header: Dict[str, Any] = field(default_factory=dict)
    footer: Dict[str, Any] = field(default_factory=dict)
    _sources: List[Any] = field(default_factory=list)
    _role: str = ""
    _layout_id: str = ""
    _episode: int = 0

    # -- told, at the start -------------------------------------------------

    def begin_bout(self, *, env, role: str, episode: int, sources, start_pose,
                   max_transitions: int, start_energy: float) -> None:
        self._sources = list(sources)
        self._role = str(role)
        self._layout_id = str(env.layout_id)
        self._episode = int(episode)
        self.world = describe_world(env, self._sources)
        self.header = {
            "replicate": int(self.replicate), "bout": int(self.bout),
            "role": str(role), "layout_id": str(env.layout_id),
            "episode": int(episode), "world_seed": int(env.world_seed),
            "max_transitions": int(max_transitions),
            "start_energy": round(float(start_energy), ENERGY_DECIMALS),
            "n_sources_scheduled": len(self._sources),
            "start_pose": {"x": round(float(start_pose.x), POSITION_DECIMALS),
                           "y": round(float(start_pose.y), POSITION_DECIMALS),
                           "heading": round(float(start_pose.heading), POSITION_DECIMALS),
                           "observer_only": True},
        }

    # -- told, once per resolved transition ---------------------------------

    def note_step(self, *, step: int, pose_before, pose_after, decision, applied,
                  realized: float, collided: bool, energy_before: float,
                  energy_after: float, hunger_before: float, hunger_after: float,
                  contact: bool, source_index: int, consumed_source, active_source,
                  ray_profiles, starved: bool) -> None:
        active_id = None
        active_pos = None
        true_distance = None
        if active_source is not None:
            idx = int(source_index) if not contact else int(source_index)
            active_id = source_id(role=self._role, layout_id=self._layout_id,
                                  episode=self._episode, index=idx)
            active_pos = [round(float(active_source.center[0]), POSITION_DECIMALS),
                          round(float(active_source.center[1]), POSITION_DECIMALS)]
            true_distance = round(float(math.hypot(
                pose_before.x - active_source.center[0],
                pose_before.y - active_source.center[1])), POSITION_DECIMALS)
        consumed_id = None
        if consumed_source is not None:
            consumed_id = source_id(role=self._role, layout_id=self._layout_id,
                                    episode=self._episode, index=int(source_index) - 1)

        self.steps.append({
            "replicate": int(self.replicate), "bout": int(self.bout), "step": int(step),
            # There is no continuous clock in this simulation: one transition is one tick.
            "tick": int(step), "simulation_time": None,
            "pose_before": {"x": round(float(pose_before.x), POSITION_DECIMALS),
                            "y": round(float(pose_before.y), POSITION_DECIMALS),
                            "heading": round(float(pose_before.heading), POSITION_DECIMALS)},
            "pose_after": {"x": round(float(pose_after.x), POSITION_DECIMALS),
                           "y": round(float(pose_after.y), POSITION_DECIMALS),
                           "heading": round(float(pose_after.heading), POSITION_DECIMALS)},
            "energy_before": round(float(energy_before), ENERGY_DECIMALS),
            "energy_after": round(float(energy_after), ENERGY_DECIMALS),
            "hunger_before": round(float(hunger_before), ENERGY_DECIMALS),
            "hunger_after": round(float(hunger_after), ENERGY_DECIMALS),
            "mode": str(decision.mode),
            "policy_source": str(decision.policy_source),
            "survival_priority": str(decision.survival_priority),
            # The persistence state a reader needs to explain the NEXT decision.
            "persistence": {
                "lost_age_before": int(decision.lost_age),
                "persist_horizon": int(decision.persist_horizon),
                "cue_present": bool(decision.cue_present),
                "cue_offset_rad": (None if decision.cue_offset_rad is None
                                   else round(float(decision.cue_offset_rad),
                                              POSITION_DECIMALS)),
                "cue_distance": (None if decision.cue_distance is None
                                 else round(float(decision.cue_distance),
                                            POSITION_DECIMALS)),
                "obstacle_present": bool(decision.obstacle_present),
                "trace_after": decision.state.as_record(),
            },
            "requested": {"turn_rad": round(float(decision.turn_rad), POSITION_DECIMALS),
                          "forward": round(float(decision.forward), POSITION_DECIMALS)},
            "executed": {"turn_rad": round(float(applied.effective_turn), POSITION_DECIMALS),
                         "forward": round(float(applied.effective_forward),
                                          POSITION_DECIMALS),
                         "realized_translation": round(float(realized), POSITION_DECIMALS),
                         "translation_scale": round(float(applied.translation_scale),
                                                    ENERGY_DECIMALS)},
            "collision": bool(collided),
            "events": {
                "feeding": bool(contact),
                "source_consumed": consumed_id,
                "energy_restored": bool(contact),
                "terminal": ("STARVED" if starved else None),
            },
            "active_source_id": active_id,
            "observer_only": {
                "active_source_position": active_pos,
                "true_distance_to_active_source": true_distance,
            },
        })
        if self.keep_sensory:
            left = np.asarray(ray_profiles[0], dtype=float).reshape(-1)
            right = np.asarray(ray_profiles[1], dtype=float).reshape(-1)
            self.rays_left.append([round(float(v), RAY_DECIMALS) for v in left])
            self.rays_right.append([round(float(v), RAY_DECIMALS) for v in right])

    # -- told, at the end ---------------------------------------------------

    def end_bout(self, *, outcome: str, n_transitions: int, final_energy: float) -> None:
        self.footer = {"outcome": str(outcome), "n_transitions": int(n_transitions),
                       "final_energy": round(float(final_energy), ENERGY_DECIMALS),
                       "n_feedings": sum(1 for s in self.steps if s["events"]["feeding"])}

    # -- the two artifacts --------------------------------------------------

    def movement_record(self, *, provenance: Dict[str, Any]) -> Dict[str, Any]:
        """The small file a renderer needs to animate this bout."""
        content = {
            "kind": MOVEMENT_KIND,
            "schema_version": REPLAY_SCHEMA_VERSION,
            "campaign_id": str(self.campaign_id),
            "provenance": dict(provenance),
            "bout": dict(self.header),
            "world": dict(self.world),
            "summary": dict(self.footer),
            "n_steps": len(self.steps),
            "steps": list(self.steps),
            "observer_only_fields": list(OBSERVER_ONLY_FIELDS),
            "observer_only_note": (
                "fields under an 'observer_only' key, plus world geometry and source "
                "positions, are god's-eye drawing aids. They were recorded after each "
                "transition was resolved and never entered the organism's decision function, "
                "which accepts only its own RNG, energy, ray profiles and instinct state."),
            "sensory_in_separate_file": bool(self.keep_sensory),
            "renderer_note": ("angles are radians, heading 0 points +x, CCW positive; "
                              "positions are world units in a width x height box"),
        }
        return envelope(content)

    def sensory_record(self, *, provenance: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """The larger, lazily loadable file: raw ordered ray distances per step.

        Finite scalar distances in world units — the organism's actual sensory channel. Never
        an encoder latent, never a rendered strip, never an image.
        """
        if not self.keep_sensory:
            return None
        content = {
            "kind": SENSORY_KIND,
            "schema_version": REPLAY_SCHEMA_VERSION,
            "campaign_id": str(self.campaign_id),
            "provenance": dict(provenance),
            "bout": {"replicate": int(self.replicate), "bout": int(self.bout),
                     "layout_id": self.header.get("layout_id"),
                     "episode": self.header.get("episode")},
            "n_steps": len(self.rays_left),
            "n_rays_per_eye": (len(self.rays_left[0]) if self.rays_left else 0),
            "eye_order": ["left", "right"],
            "units": "world units, first surface hit per ray",
            "content_note": ("raw ray distances only; no encoder latent, no rendered strip, "
                             "no image, no hidden state"),
            "rays_left": [list(r) for r in self.rays_left],
            "rays_right": [list(r) for r in self.rays_right],
        }
        return envelope(content)


# ---------------------------------------------------------------------------
# Structural validation of an exported bout.
# ---------------------------------------------------------------------------

def validate_movement(record: Dict[str, Any], *, expect_transitions: Optional[int] = None
                      ) -> Dict[str, Any]:
    """Check one movement record against the invariants a renderer will rely on."""
    content = record["content"]
    if content["kind"] != MOVEMENT_KIND:
        raise ReplayError(f"expected {MOVEMENT_KIND}, got {content['kind']!r}")
    if content["schema_version"] != REPLAY_SCHEMA_VERSION:
        raise ReplayError(f"schema {content['schema_version']!r} is not "
                          f"{REPLAY_SCHEMA_VERSION!r}")
    steps = content["steps"]
    if len(steps) != int(content["n_steps"]):
        raise ReplayError("n_steps disagrees with the number of recorded steps")
    if expect_transitions is not None and len(steps) != int(expect_transitions):
        raise ReplayError(
            f"the replay timeline has {len(steps)} steps but the bout lived "
            f"{expect_transitions} transitions")
    if len(steps) != int(content["summary"]["n_transitions"]):
        raise ReplayError("the timeline length disagrees with the bout summary")

    modes = set(INST.ARBITRATION_ORDER)
    n_feedings = 0
    for i, s in enumerate(steps):
        if int(s["step"]) != i or int(s["tick"]) != i:
            raise ReplayError(f"step {i}: chronology is not 0..n-1 in order")
        if s["mode"] not in modes:
            raise ReplayError(f"step {i}: unknown mode {s['mode']!r}")
        if s["policy_source"] != INST.POLICY_SOURCE:
            raise ReplayError(f"step {i}: policy source is not the registered ROM")
        if s["requested"] != s["executed"] and \
                s["requested"]["turn_rad"] != s["executed"]["turn_rad"]:
            raise ReplayError(
                f"step {i}: the executed turn differs from the requested turn; rotation is "
                "not scaled and nothing may replace the ROM's action")
        # Pose continuity: this step's end pose is the next step's start pose.
        if i + 1 < len(steps) and s["pose_after"] != steps[i + 1]["pose_before"]:
            raise ReplayError(f"step {i}: pose_after is not the next step's pose_before")
        # Energy continuity, across the feeding restoration too.
        if i + 1 < len(steps) and s["energy_after"] != steps[i + 1]["energy_before"]:
            raise ReplayError(f"step {i}: energy_after is not the next step's energy_before")
        if s["events"]["feeding"]:
            n_feedings += 1
            if s["events"]["energy_restored"] is not True:
                raise ReplayError(f"step {i}: a feeding did not restore energy")
            if s["energy_after"] <= s["energy_before"]:
                raise ReplayError(f"step {i}: a feeding did not raise energy")
            if s["events"]["source_consumed"] is None:
                raise ReplayError(f"step {i}: a feeding consumed no source")
        else:
            if s["events"]["source_consumed"] is not None:
                raise ReplayError(f"step {i}: a source was consumed without a feeding")
            if s["events"]["energy_restored"]:
                raise ReplayError(f"step {i}: energy was restored without a feeding")
    if n_feedings != int(content["summary"]["n_feedings"]):
        raise ReplayError("the feeding count disagrees with the summary")

    consumed = [s["events"]["source_consumed"] for s in steps
                if s["events"]["source_consumed"]]
    if len(set(consumed)) != len(consumed):
        raise ReplayError("a source was consumed twice")
    known = {s["source_id"] for s in content["world"]["sources"]}
    unknown = set(consumed) - known
    if unknown:
        raise ReplayError(f"consumed source id(s) not in the schedule: {sorted(unknown)}")

    n_scalars = assert_browser_safe(record)
    return {"kind": MOVEMENT_KIND, "n_steps": len(steps), "n_feedings": n_feedings,
            "n_sources_consumed": len(consumed), "n_scalars": int(n_scalars),
            "outcome": content["summary"]["outcome"],
            "chronology_consistent": True, "pose_continuous": True,
            "energy_continuous": True, "browser_safe": True,
            "replay_sha256": record["replay_sha256"]}


def validate_sensory(record: Dict[str, Any], *, expect_steps: Optional[int] = None
                     ) -> Dict[str, Any]:
    """Check one sensory record: finite scalars, right shape, no latent anywhere."""
    content = record["content"]
    if content["kind"] != SENSORY_KIND:
        raise ReplayError(f"expected {SENSORY_KIND}, got {content['kind']!r}")
    left, right = content["rays_left"], content["rays_right"]
    if len(left) != len(right):
        raise ReplayError("the two eyes recorded different numbers of steps")
    if expect_steps is not None and len(left) != int(expect_steps):
        raise ReplayError(f"sensory trace has {len(left)} steps, expected {expect_steps}")
    n = int(content["n_rays_per_eye"])
    for i, (a, b) in enumerate(zip(left, right)):
        if len(a) != n or len(b) != n:
            raise ReplayError(f"step {i}: ray count is not {n} for both eyes")
    n_scalars = assert_browser_safe(record)
    return {"kind": SENSORY_KIND, "n_steps": len(left), "n_rays_per_eye": n,
            "n_scalars": int(n_scalars), "browser_safe": True,
            "replay_sha256": record["replay_sha256"]}


# ---------------------------------------------------------------------------
# The executable passivity proof.
# ---------------------------------------------------------------------------

#: The behavioural fields recording may never change. Compared field by field, exactly.
BEHAVIOURAL_FIELDS: Tuple[str, ...] = (
    "outcome", "n_transitions", "mode_counts", "n_collisions", "n_zero_displacement",
    "n_sources_consumed", "final_energy", "n_feedings",
)


def behavioural_signature(trace) -> Dict[str, Any]:
    """The exact behavioural fingerprint of one bout, at full precision.

    Deliberately excludes prediction residuals and learner state: those are the *only* things
    a different numeric backend may move, and separating them here is what lets the
    behavioural comparison stay exact instead of being weakened after the fact.
    """
    return {
        "outcome": trace.outcome,
        "n_transitions": int(trace.n_transitions),
        "mode_counts": dict(trace.mode_counts),
        "n_collisions": int(trace.n_collisions),
        "n_zero_displacement": int(trace.n_zero_displacement),
        "n_sources_consumed": int(trace.n_sources_consumed),
        "final_energy": float(trace.final_energy),
        "n_feedings": int(trace.n_feedings),
        "steps": [
            {"t": int(s.timestep), "mode": s.mode,
             "turn": float(s.executed_turn), "forward": float(s.executed_forward),
             "eff_turn": float(s.effective_turn), "eff_forward": float(s.effective_forward),
             "energy": float(s.energy), "collision": bool(s.collision),
             "realized": float(s.realized_translation), "fed": bool(s.fed),
             "cue_present": bool(s.cue_present),
             "cue_offset": (None if s.cue_offset_rad is None else float(s.cue_offset_rad))}
            for s in trace.steps],
        "feedings": [f.as_record() for f in trace.feedings],
    }


def assert_recording_is_passive(without, with_recording, *,
                                hashes_without: Dict[str, str],
                                hashes_with: Dict[str, str]) -> Dict[str, Any]:
    """Prove that enabling replay recording changed nothing that matters.

    ``without`` and ``with_recording`` are two :class:`~seed_world.phase3f_innate.InnateTrace`
    objects produced from identical starting conditions, one with a recorder attached and one
    without. Every behavioural field must be *identical*, and so must the learner state
    hashes: within one process and one backend the recorder must not perturb even the floating
    point, because it consumes nothing and allocates no RNG draw.
    """
    a = behavioural_signature(without)
    b = behavioural_signature(with_recording)
    if a != b:
        differing = sorted(k for k in a if a[k] != b[k])
        raise ReplayPassivityViolation(
            f"website-replay recording changed the organism's behaviour; differing "
            f"field(s): {differing}")
    if hashes_without != hashes_with:
        moved = sorted(k for k in hashes_without if hashes_without[k] != hashes_with[k])
        raise ReplayPassivityViolation(
            f"website-replay recording changed learner state: {moved}")
    return {"behavioural_fields_compared": list(BEHAVIOURAL_FIELDS),
            "n_steps_compared": len(a["steps"]),
            "behaviour_identical": True, "learner_state_identical": True,
            "signature_sha256": sha256_of(a),
            "rng_draws_taken_by_recorder": 0,
            "recorder_is_told_never_asked": True}


__all__ = [
    "REPLAY_SCHEMA_VERSION", "MOVEMENT_KIND", "SENSORY_KIND", "WORLD_KIND", "INDEX_KIND",
    "POSITION_DECIMALS", "ENERGY_DECIMALS", "RAY_DECIMALS",
    "OBSERVER_ONLY_FIELDS", "REFUSED_KEY_PATTERNS",
    "ReplayError", "ReplayPassivityViolation",
    "assert_browser_safe", "canonical_replay_json", "replay_hash", "envelope",
    "write_replay", "read_replay", "describe_world", "source_id", "ReplayRecorder",
    "validate_movement", "validate_sensory", "BEHAVIOURAL_FIELDS",
    "behavioural_signature", "assert_recording_is_passive",
]
