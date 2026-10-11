"""Version-owned v0.3 embodied technical foundation.

This package deliberately contains no acquired-memory mechanism, predictor, integrator,
campaign runner, or experimental result. It is independently importable and does not import
the v0.2 package.
"""

from .morphology import MorphologyConfig, PRIMARY_MORPHOLOGY
from .pose import BodyPose

__all__ = ["BodyPose", "MorphologyConfig", "PRIMARY_MORPHOLOGY"]
