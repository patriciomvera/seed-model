"""Binocular sampling: synchronized, ordered (left, right) percepts (contract §7).

At time ``t`` both eyes sample the SAME world state and the SAME body pose. No world or
agent update may occur between the left and right casts — this is guaranteed structurally:
:func:`sample_binocular` receives one immutable ``world`` and one immutable ``BodyPose``,
places both eyes from that single pose, and casts left then right against that single
world. There is no hook, callback, or mutation point between the two casts.

The eye identity and order are structural and never inferred (contract §7):

    BinocularPercept = (left, right).

Both casts are always performed — there is no copy path and no zero-separation special case.
In the duplicated-channel capacity control (``interocular_ratio == 0``, legacy identifier
``eye_placement="colocated"``) the two derived eye specs coincide exactly in origin and axis,
so the two independent, *coincident* casts come out bit-identical by determinism rather than
by duplication (CONTRACT §17.1).

No disparity, depth, or fused representation is computed here or anywhere in the
environment (contract §7, §8; SCOPE method note): this module emits the two raw distance
horizons, ordered, and nothing more. Fusion, if any, lives only in a later learned model —
never in Stage A.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import numpy as np

from v0_4.reference.geometry import World
from v0_4.reference.morphology import MorphologyConfig
from v0_4.reference.pose import BodyPose
from v0_4.reference.raycasting import EyePercept, cast_eye


@dataclass(frozen=True)
class BinocularPercept:
    """Synchronized binocular output — ordered ``(left, right)`` eye percepts.

    ``left`` and ``right`` are :class:`~seed_model.raycasting.EyePercept`s sampled at the
    same simulation time from the same pose. :meth:`ordered_distances` returns the pair of
    raw distance vectors in the fixed ``(left, right)`` order — the agent-facing contract.
    """

    left: EyePercept
    right: EyePercept

    def ordered_distances(self) -> Tuple[np.ndarray, np.ndarray]:
        """The two raw distance horizons, always in ``(left, right)`` order (contract §7)."""
        return (self.left.distances, self.right.distances)


def sample_binocular(world: World, pose: BodyPose, morphology: MorphologyConfig, *,
                     include_debug: bool = False) -> BinocularPercept:
    """Produce one synchronized binocular percept from ``pose`` in ``world`` (§7).

    Both eyes are placed from the single ``pose`` and cast against the single ``world``;
    nothing between the two casts can change the world or the pose. The output order is
    always ``(left, right)``.
    """
    left_eye, right_eye = pose.eyes(morphology)
    left = cast_eye(world, left_eye, morphology, include_debug=include_debug)
    right = cast_eye(world, right_eye, morphology, include_debug=include_debug)
    return BinocularPercept(left=left, right=right)


__all__ = ["BinocularPercept", "sample_binocular"]
