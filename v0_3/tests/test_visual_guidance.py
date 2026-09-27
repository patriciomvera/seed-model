"""Focused deterministic checks for EXP-006 Step 4 opt-in approach guidance."""

from dataclasses import replace

import numpy as np
import pytest

from seed_model.associative_memory import AssociativeMemoryConfig, association_key, update_after_transition
from seed_model.instinct import MODE_APPROACH, _directed_action, new_state
from seed_model.memory_controller import AssociativeController
from seed_model.morphology import PRIMARY_MORPHOLOGY
from seed_model.orientation import OrientationState
from seed_model.visual_guidance import VisualGuidanceInput
from seed_model.visual_orientation import observe_compact_surfaces
from seed_model.visual_tracking import VisualTrackingConfig, new_tracking_state, update_tracking


TRACKING = VisualTrackingConfig(continuity_distance=0.1, max_surface_speed=7.0,
                                ambiguity_distance=0.01, max_observation_gap=3, track_expiry=5,
                                max_patch_spread=30.0)


def profiles(start):
    result = [np.full(77, 20.0), np.full(77, 20.0)]
    result[0][start:start + 5] = 4.0
    result[1][start:start + 5] = 4.0
    return tuple(result)


def reconstructed_guidance(first=20, second=30):
    """Use permitted profiles -> reconstruction -> tracking -> prediction input."""
    orientation = OrientationState()
    earlier = observe_compact_surfaces(ray_profiles=profiles(first), morphology=PRIMARY_MORPHOLOGY,
                                       orientation=orientation, transition_index=0)
    current = observe_compact_surfaces(ray_profiles=profiles(second), morphology=PRIMARY_MORPHOLOGY,
                                       orientation=orientation, transition_index=1)
    initial = update_tracking(observations=earlier, orientation=orientation, transition_index=0,
                              state=new_tracking_state(), config=TRACKING)
    update = update_tracking(observations=current, orientation=orientation, transition_index=1,
                             state=initial.state, config=TRACKING)
    assert update.estimate.correspondence == "matched"
    return profiles(second), VisualGuidanceInput(update, current, 1)


def test_reconstructed_nonzero_motion_changes_a_legal_discrete_proposal_and_key():
    rays, guidance = reconstructed_guidance()
    controller = AssociativeController(enabled=False)
    result = controller.decide(ray_profiles=rays, energy=.75, instinct_state=new_state(),
                               rng=np.random.default_rng(7), guidance=guidance)
    changed = [item for item in result.candidate_proposals if item.guidance_eligible]
    assert len(changed) == 1 and changed[0].proposed_action != changed[0].original_action
    assert result.decision.action == changed[0].proposed_action
    assert result.selected_key == association_key(rays, .75, changed[0].segment,
                                                  changed[0].proposed_action, controller.memory_config)
    assert result.selection_source == "guidance"
    assert result.decision.state.cue_offset_rad == pytest.approx(
        changed[0].segment.center_bearing_rad - result.decision.turn_rad)


def test_absent_and_unavailable_guidance_are_legacy_neutral_with_either_memory_setting():
    rays, guidance = reconstructed_guidance()
    for enabled in (False, True):
        controller = AssociativeController(enabled=enabled)
        left, right = np.random.default_rng(11), np.random.default_rng(11)
        plain = controller.decide(ray_profiles=rays, energy=.75, instinct_state=new_state(), rng=left)
        unavailable = controller.decide(ray_profiles=rays, energy=.75, instinct_state=new_state(), rng=right,
                                        guidance=VisualGuidanceInput(
                                            replace(guidance.update, estimate=replace(
                                                guidance.update.estimate, correspondence="initialized",
                                                surface_velocity_internal=None)), guidance.observations, 1))
        assert unavailable.decision == plain.decision
        assert unavailable.memory_state == plain.memory_state
        assert left.bit_generator.state == right.bit_generator.state


def test_zero_velocity_and_quantized_lead_preserve_original_candidate_action():
    rays, guidance = reconstructed_guidance()
    controller = AssociativeController(enabled=False)
    original = controller.decide(ray_profiles=rays, energy=.75, instinct_state=new_state(),
                                 rng=np.random.default_rng(3))
    zero = replace(guidance.update, estimate=replace(guidance.update.estimate,
                   surface_velocity_internal=(0.0, 0.0)))
    assert controller.decide(ray_profiles=rays, energy=.75, instinct_state=new_state(), rng=np.random.default_rng(3),
                             guidance=VisualGuidanceInput(zero, guidance.observations, 1)).decision == original.decision
    # A tiny numeric velocity remains a valid estimate but maps to the same inherited motor support.
    tiny = replace(guidance.update, estimate=replace(guidance.update.estimate,
                   surface_velocity_internal=(1e-6, 1e-6)))
    result = controller.decide(ray_profiles=rays, energy=.75, instinct_state=new_state(), rng=np.random.default_rng(3),
                               guidance=VisualGuidanceInput(tiny, guidance.observations, 1))
    item = next(item for item in result.candidate_proposals if item.guidance_eligible)
    assert item.proposed_action == item.original_action == _directed_action(item.segment.center_bearing_rad)


def test_only_matched_candidate_changes_and_completion_credits_issued_key():
    rays, guidance = reconstructed_guidance()
    controller = AssociativeController(enabled=True, memory_config=AssociativeMemoryConfig(trace_horizon=1))
    result = controller.decide(ray_profiles=rays, energy=.75, instinct_state=new_state(),
                               rng=np.random.default_rng(5), guidance=guidance)
    eligible = [item for item in result.candidate_proposals if item.guidance_eligible]
    assert len(eligible) == 1
    assert all(item.proposed_action == item.original_action for item in result.candidate_proposals
               if not item.guidance_eligible)
    memory, update = controller.complete(result.memory_state, selected_key=result.selected_key,
                                         mode=result.decision.mode, energy_before=.75, energy_after=.9)
    assert update.credited_keys == (result.selected_key,)
    assert memory.entries[0].key == result.selected_key


def test_stale_or_mismatched_guidance_rejects_before_rng_or_state_change_and_nonapproach_is_unchanged():
    rays, guidance = reconstructed_guidance()
    controller = AssociativeController(enabled=False)
    rng = np.random.default_rng(17); before = rng.bit_generator.state
    stale = VisualGuidanceInput(guidance.update, guidance.observations, 2)
    with pytest.raises(ValueError, match="timestamps"):
        controller.decide(ray_profiles=rays, energy=.75, instinct_state=new_state(), rng=rng, guidance=stale)
    assert rng.bit_generator.state == before
    avoid = (np.full(77, .8), np.full(77, .8))
    plain = controller.decide(ray_profiles=avoid, energy=.75, instinct_state=new_state(), rng=np.random.default_rng(2))
    missing = update_tracking(observations=(), orientation=OrientationState(), transition_index=1,
                              state=new_tracking_state(), config=TRACKING)
    # Valid but unavailable supplied evidence cannot alter the higher-priority avoid decision.
    guided = controller.decide(ray_profiles=avoid, energy=.75, instinct_state=new_state(), rng=np.random.default_rng(2),
                               guidance=VisualGuidanceInput(missing, (), 1))
    assert guided.decision == plain.decision and guided.selected_key is None


def test_retained_evidence_after_real_missing_or_ambiguous_tracker_updates_falls_back_normally():
    rays, guidance = reconstructed_guidance()
    controller = AssociativeController(enabled=False)
    missing = update_tracking(observations=(), orientation=OrientationState(), transition_index=2,
                              state=guidance.update.state, config=TRACKING)
    retained = guidance.update.state.evidence.observation
    ambiguous = update_tracking(observations=(replace(retained, transition_index=2, ordinal=0),
                                              replace(retained, transition_index=2, ordinal=1)),
                                orientation=OrientationState(), transition_index=2,
                                state=guidance.update.state, config=TRACKING)
    assert missing.state.evidence is not None and ambiguous.state.evidence is not None
    assert missing.estimate.correspondence == "missing"
    assert ambiguous.estimate.correspondence == "ambiguous"
    for update in (missing, ambiguous):
        left, right = np.random.default_rng(31), np.random.default_rng(31)
        result = controller.decide(ray_profiles=rays, energy=.75, instinct_state=new_state(), rng=left,
                                   guidance=VisualGuidanceInput(update, (), 2))
        plain = controller.decide(ray_profiles=rays, energy=.75, instinct_state=new_state(), rng=right)
        assert result.decision == plain.decision and left.bit_generator.state == right.bit_generator.state
