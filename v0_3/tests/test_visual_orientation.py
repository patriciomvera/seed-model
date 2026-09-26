"""Focused geometry checks for current visual-orientation surface observations."""

import math

import numpy as np
import pytest

from seed_model.binocular import sample_binocular
from seed_model.geometry import World, square
from seed_model.instinct import read_local_field
from seed_model.morphology import MorphologyConfig, PRIMARY_MORPHOLOGY
from seed_model.orientation import OrientationState
from seed_model.pose import BodyPose
from seed_model.visual_orientation import observe_compact_surfaces, reconstruct_surface_sample


TOLERANCE = 1.0e-10


def _compact_profiles():
    profiles = [np.full(77, PRIMARY_MORPHOLOGY.no_hit_value),
                np.full(77, PRIMARY_MORPHOLOGY.no_hit_value)]
    profiles[0][35:40] = 4.0
    profiles[1][35:40] = 4.0
    return tuple(profiles)


def test_samples_use_actual_eye_origins_and_bin_center_bearings():
    samples = [reconstruct_surface_sample(morphology=PRIMARY_MORPHOLOGY,
                                          orientation=OrientationState(), eye=eye,
                                          ray_index=37, distance=4.0)
               for eye in ("left", "right")]
    for sample in samples:
        spec = dict((item.name, item) for item in PRIMARY_MORPHOLOGY.eyes())[sample.eye]
        expected_bearing = spec.axis_offset_rad + (-PRIMARY_MORPHOLOGY.eye_fov_rad / 2.0
            + (sample.ray_index + 0.5) * PRIMARY_MORPHOLOGY.eye_fov_rad / 77.0)
        assert sample.eye_origin_body == pytest.approx((spec.forward, spec.lateral), abs=TOLERANCE)
        assert sample.ray_bearing_body == pytest.approx(expected_bearing, abs=TOLERANCE)
        assert sample.surface_body == pytest.approx((spec.forward + 4.0 * math.cos(expected_bearing),
                                                      spec.lateral + 4.0 * math.sin(expected_bearing)), abs=TOLERANCE)


def test_internal_rotation_translation_and_no_caller_mutation_are_deterministic():
    profiles = _compact_profiles()
    before = tuple(profile.copy() for profile in profiles)
    orientation = OrientationState(3.0, -2.0, math.pi / 2.0)
    first = observe_compact_surfaces(ray_profiles=profiles, morphology=PRIMARY_MORPHOLOGY,
                                     orientation=orientation, transition_index=4)
    second = observe_compact_surfaces(ray_profiles=profiles, morphology=PRIMARY_MORPHOLOGY,
                                      orientation=orientation, transition_index=4)
    assert first == second
    assert all(np.array_equal(original, profile) for original, profile in zip(before, profiles))
    sample = first[0].samples[0]
    assert sample.surface_internal == pytest.approx((3.0 - sample.surface_body[1],
                                                      -2.0 + sample.surface_body[0]), abs=TOLERANCE)


def test_real_binocular_fixture_preserves_compact_segment_membership_and_order():
    world = World(12.0, 10.0, (square((5.0, 5.0), 0.25, kind="surface"),))
    profiles = sample_binocular(world, BodyPose(2.0, 5.0, 0.0), PRIMARY_MORPHOLOGY).ordered_distances()
    observations = observe_compact_surfaces(ray_profiles=profiles, morphology=PRIMARY_MORPHOLOGY,
                                            orientation=OrientationState(2.0, 5.0, 0.0), transition_index=2)
    _nearest, _obstacle, segments = read_local_field(profiles)
    compact = [segment for segment in segments if segment.is_compact]
    assert observations
    assert [item.segment for item in observations] == compact
    for observation in observations:
        assert observation.ordinal >= 0
        assert observation.transition_index == 2
        assert observation.samples
        assert observation.segment.start_index <= observation.segment.end_index


def test_equal_bearings_retain_inherited_left_before_right_order():
    morphology = MorphologyConfig(n_rays_per_eye=76)
    profiles = [np.full(76, morphology.no_hit_value), np.full(76, morphology.no_hit_value)]
    profiles[0][30:35] = 4.0
    profiles[1][68:73] = 4.0
    observations = observe_compact_surfaces(ray_profiles=tuple(profiles), morphology=morphology,
                                            orientation=OrientationState(), transition_index=3)
    samples = [sample for observation in observations for sample in observation.samples]
    assert observations
    # These overlap bearings are mathematically equal; the inherited stable numeric merge
    # places the representable right value first. Preserve that exact current ordering.
    assert [(sample.eye, sample.ray_index) for sample in samples] == [
        item for index in range(30, 35) for item in (("right", index + 38), ("left", index))]


def test_same_fixed_point_reconstructs_across_self_poses_within_tolerance():
    point = np.array((6.0, 5.0))
    reconstructed = []
    for heading, eye, index, distance in ((0.0, "right", 37, 4.0), (math.pi / 5.0, "left", 37, 3.0)):
        template = reconstruct_surface_sample(morphology=PRIMARY_MORPHOLOGY,
                                              orientation=OrientationState(0.0, 0.0, heading),
                                              eye=eye, ray_index=index, distance=distance)
        orientation = OrientationState(point[0] - template.surface_internal[0],
                                       point[1] - template.surface_internal[1], heading)
        sample = reconstruct_surface_sample(morphology=PRIMARY_MORPHOLOGY, orientation=orientation,
                                            eye=eye, ray_index=index, distance=distance)
        reconstructed.append(sample.surface_internal)
    np.testing.assert_allclose(reconstructed, (point, point), rtol=0.0, atol=TOLERANCE)


def test_no_hit_and_invalid_inputs_are_rejected_or_omitted():
    empty = (np.full(77, PRIMARY_MORPHOLOGY.no_hit_value), np.full(77, PRIMARY_MORPHOLOGY.no_hit_value))
    assert observe_compact_surfaces(ray_profiles=empty, morphology=PRIMARY_MORPHOLOGY,
                                    orientation=OrientationState(), transition_index=0) == ()
    bad = list(_compact_profiles())
    bad[0][0] = np.nan
    with pytest.raises(Exception):
        observe_compact_surfaces(ray_profiles=tuple(bad), morphology=PRIMARY_MORPHOLOGY,
                                 orientation=OrientationState(), transition_index=0)
    bad[0][0] = -1.0
    with pytest.raises(Exception):
        observe_compact_surfaces(ray_profiles=tuple(bad), morphology=PRIMARY_MORPHOLOGY,
                                 orientation=OrientationState(), transition_index=0)
