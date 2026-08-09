"""Phase 3-D (Dynamic-World Discovery) — the one configuration module.

**Status: DRAFT. Nothing here is a frozen protocol value.** This module is the single place
where every Phase 3-D name, schema version, structural constant, and *candidate* scientific
parameter lives. It follows the ``online_config`` / ``stage_b_config`` idiom: values are
imported, never edited to chase an outcome.

Two kinds of value live here and they are deliberately **not** interchangeable:

``structural``
    Names, identifiers, schema versions, cell/branch/domain vocabularies, execution modes,
    guard tokens, and arithmetic that follows from them. These are engineering facts; they
    are settled by implementation.

``candidate``
    Every scientific choice Phase 3-D still owes to a human decision — the movement law, the
    velocity distribution, the boundary response, the object geometry, the reset interval,
    the exposure per checkpoint, the number of layouts and replicates, and whether all five
    formally selected ``f_self`` checkpoints are used. Each is registered in
    :data:`CANDIDATE_DECISIONS` with ``status = "PENDING_APPROVAL"``. A candidate value is a
    *proposal that makes the code runnable for engineering smokes*, never a frozen decision.
    :func:`unresolved_decisions` reports which are still open, and the discovery entry point
    refuses to start while any of them is.

**Exposure units.** Phase 3-D evaluates *frozen* predictors. Its budget is therefore counted
in **evaluated transitions**, not optimizer updates (see ``V0_2_ONLINE_BRIDGE_CLOSING.md``
on the failure of the Stage B 500-700 window to transfer, and on right-censoring at the
1,000-update ceiling). No Phase 3-D module may inherit 1,000 updates as a training budget.

**Confirmatory firewall.** The confirmatory split is sealed. Nothing in this package may
open it; :data:`SPLIT_CONFIRMATORY` exists here only so it can be *refused* by name.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

# ---------------------------------------------------------------------------
# Identity (structural).
# ---------------------------------------------------------------------------

EXPERIMENT_ID: str = "phase_3d_discovery_v1"
PROTOCOL_VERSION: str = "swm-p3d-0.1-draft"
PROTOCOL_PATH: str = "docs/V0_2_PHASE_3D_DISCOVERY_PROTOCOL_DRAFT.md"
IMPLEMENTATION_PLAN_PATH: str = "docs/V0_2_PHASE_3D_IMPLEMENTATION_PLAN.md"
BRIDGE_CLOSING_PATH: str = "docs/V0_2_ONLINE_BRIDGE_CLOSING.md"

#: The protocol is a **draft**. No value in this module is frozen, and the discovery entry
#: point refuses to run while this is true.
PROTOCOL_STATUS: str = "DRAFT_NOT_FROZEN"

#: Phase 3-D evaluates the v0.2 primary binocular package only (SCOPE 2026-07-20, Phase 3-D).
ARM: str = "v02_binocular"

# ---------------------------------------------------------------------------
# The factorial vocabulary (structural — SCOPE 2026-07-20 measurement instrument).
# ---------------------------------------------------------------------------

BRANCH_STATIC: str = "static"
BRANCH_MOVING: str = "moving"
BRANCHES: Tuple[str, str] = (BRANCH_STATIC, BRANCH_MOVING)

ACTION_CORRECT: str = "correct"
ACTION_SHUFFLED: str = "shuffled"
ACTION_CONDITIONS: Tuple[str, str] = (ACTION_CORRECT, ACTION_SHUFFLED)

#: The four raw cells, in their canonical reporting order. ``E`` follows the authoritative
#: Stage B / online-bridge metric contract (see :mod:`seed_world.phase3d_factorial`).
CELL_SC: str = "E_SC"
CELL_SS: str = "E_SS"
CELL_MC: str = "E_MC"
CELL_MS: str = "E_MS"
CELLS: Tuple[str, str, str, str] = (CELL_SC, CELL_SS, CELL_MC, CELL_MS)

#: ``cell name -> (branch, action_condition)``. The single source of the mapping.
CELL_DEFINITION: Dict[str, Tuple[str, str]] = {
    CELL_SC: (BRANCH_STATIC, ACTION_CORRECT),
    CELL_SS: (BRANCH_STATIC, ACTION_SHUFFLED),
    CELL_MC: (BRANCH_MOVING, ACTION_CORRECT),
    CELL_MS: (BRANCH_MOVING, ACTION_SHUFFLED),
}

CONTRAST_DELTA_SELF: str = "delta_self"
CONTRAST_DELTA_WORLD: str = "delta_world"
CONTRAST_INTERACTION: str = "I"
CONTRASTS: Tuple[str, str, str] = (CONTRAST_DELTA_SELF, CONTRAST_DELTA_WORLD,
                                   CONTRAST_INTERACTION)

#: Reported separately, never collapsed into one score (SCOPE 2026-07-20).
CONTRAST_FORMULAS: Dict[str, str] = {
    CONTRAST_DELTA_SELF: "E_SS - E_SC",
    CONTRAST_DELTA_WORLD: "E_MC - E_SC",
    CONTRAST_INTERACTION: "(E_MS - E_MC) - (E_SS - E_SC)",
}

# ---------------------------------------------------------------------------
# The four independent randomness domains (structural; §6.2 of the draft protocol).
# ---------------------------------------------------------------------------

DOMAIN_POLICY: str = "policy"
DOMAIN_RESET: str = "reset"
DOMAIN_WORLD: str = "world"
DOMAIN_SHUFFLE: str = "shuffle"
RNG_DOMAINS: Tuple[str, str, str, str] = (DOMAIN_POLICY, DOMAIN_RESET, DOMAIN_WORLD,
                                          DOMAIN_SHUFFLE)

# ---------------------------------------------------------------------------
# Splits (structural). Confirmatory is named ONLY so it can be refused.
# ---------------------------------------------------------------------------

SPLIT_CALIBRATION: str = "calibration"
SPLIT_DISCOVERY: str = "discovery"
SPLIT_VALIDATION: str = "validation"
SPLIT_CONFIRMATORY: str = "confirmatory_test"
SPLITS: Tuple[str, str, str, str] = (SPLIT_CALIBRATION, SPLIT_DISCOVERY, SPLIT_VALIDATION,
                                     SPLIT_CONFIRMATORY)

#: Splits Phase 3-D may open at all (SCOPE Phase 3-D: calibration + discovery + explicitly
#: designated validation). The confirmatory split is sealed.
OPENABLE_SPLITS: Tuple[str, str, str] = (SPLIT_CALIBRATION, SPLIT_DISCOVERY, SPLIT_VALIDATION)
SEALED_SPLITS: Tuple[str] = (SPLIT_CONFIRMATORY,)

#: The engineering smoke may use **calibration layouts only** — nothing else, ever.
SMOKE_ALLOWED_SPLITS: Tuple[str] = (SPLIT_CALIBRATION,)

# ---------------------------------------------------------------------------
# Layout bank (structural namespace; the counts are candidates).
# ---------------------------------------------------------------------------

LAYOUT_ID_PREFIX: str = "p3d_layout"
#: Own seed base and own id namespace. The bases must not merely differ — their *ranges* must
#: not overlap, because layout ``i`` is generated from ``seed_base + i``. Stage A occupies
#: ``20260725..20260736`` (12 layouts) and the online bridge occupies ``20260801..20260848``
#: (48 layouts), so a base of ``20260809`` would have silently regenerated forty of the
#: bridge's layouts — including sealed ones. ``20260901`` starts clear of both ranges, and
#: :func:`phase3d_layouts.assert_disjoint_from_prior_banks` proves it by geometry hash rather
#: than by arithmetic alone.
LAYOUT_SEED_BASE: int = 20260901
LAYOUT_SPLIT_SEED: int = 3140809

# ---------------------------------------------------------------------------
# Execution modes and guards (structural).
# ---------------------------------------------------------------------------

MODE_SMOKE: str = "smoke"
MODE_COVERAGE_AUDIT: str = "coverage-audit"
MODE_DRY_RUN: str = "dry-run"
MODE_DISCOVERY: str = "discovery"
DEFAULT_MODE: str = MODE_SMOKE

#: A real discovery run additionally requires this exact token, an approved manifest, and
#: complete checkpoint provenance. No default, test, or ordinary tool path supplies it.
DISCOVERY_CONFIRMATION_TOKEN: str = "I-HAVE-SEPARATE-AUTHORIZATION-FOR-A-PHASE-3D-DISCOVERY-RUN"

SMOKE_MARKER: str = ("NON-SCIENTIFIC ENGINEERING SMOKE TEST — CALIBRATION LAYOUTS ONLY — "
                     "DO NOT AGGREGATE OR INTERPRET")
SMOKE_RECORD_KIND: str = "non_scientific_smoke"
DISCOVERY_RECORD_KIND: str = "discovery"

RUN_STATUS_COMPLETE: str = "complete"
RUN_STATUS_INVALID: str = "invalid"

# ---------------------------------------------------------------------------
# The closed online-bridge campaign: provenance Phase 3-D must carry forward.
# ---------------------------------------------------------------------------

#: The formally selected checkpoints of the completed campaign (2026-08-08), by replicate.
#: These are **facts about a closed experiment**, recorded so Phase 3-D can preserve
#: checkpoint identity and report the observed right-censoring. They are not a training
#: budget and must never be reused as one.
BRIDGE_EXPERIMENT_ID: str = "online_random_walk_bridge_v1"
BRIDGE_PROTOCOL_VERSION: str = "swm-orw-1.0"
BRIDGE_CAMPAIGN_DATE: str = "2026-08-08"
BRIDGE_TOTAL_UPDATE_CEILING: int = 1_000

BRIDGE_SELECTED_UPDATES: Dict[str, Tuple[int, ...]] = {
    "v01_derived": (950, 975, 1000, 975, 975),
    "v02_binocular": (975, 1000, 975, 1000, 1000),
}

#: Replicate indices of the closed campaign, in registered order.
BRIDGE_REPLICATES: Tuple[int, ...] = (0, 1, 2, 3, 4)


def bridge_right_censoring(arm: str = ARM) -> Dict[str, Any]:
    """The observed right-censoring of the closed campaign, computed, never narrated.

    A selected checkpoint that lands on the registered ceiling could not be bracketed on its
    right within the allocated budget. That limits claims about absolute residual magnitude,
    asymptotic predictor quality, and the location of the true optimum — and it does **not**
    invalidate the paired ``Delta_world`` contrast, because each frozen ``f_self`` is
    evaluated on matched static and moving transitions and its own static error is
    subtracted.
    """
    selected = BRIDGE_SELECTED_UPDATES[arm]
    at_ceiling = [u for u in selected if u == BRIDGE_TOTAL_UPDATE_CEILING]
    return {
        "arm": arm,
        "selected_updates": list(selected),
        "update_ceiling": BRIDGE_TOTAL_UPDATE_CEILING,
        "n_at_ceiling": len(at_ceiling),
        "n_replicates": len(selected),
        "right_censored": bool(at_ceiling),
        "convergence_established_within_budget": False,
        "stage_b_window_500_700_transferred": False,
        "note": (
            "convergence was NOT established within the observed budget; the location of the "
            "eventual optimum is unknown. The Stage B 500-700 window did not transfer to the "
            "fresh online regime and must not be reused as an expected window. The 1,000-update "
            "ceiling must not be inherited as a justified future training budget. Checkpoint "
            "identity stays visible in every derived metric, CSV row, figure, and report."),
    }


# ---------------------------------------------------------------------------
# Candidate scientific decisions — every one PENDING Pato's approval.
# ---------------------------------------------------------------------------

APPROVAL_PENDING: str = "PENDING_APPROVAL"
APPROVAL_APPROVED: str = "APPROVED"

#: Decision keys, in the order they appear in the task's approval list (§14).
DECISION_MOVEMENT_LAW: str = "movement_law"
DECISION_VELOCITY: str = "velocity_distribution_and_bounds"
DECISION_BOUNDARY: str = "boundary_response"
DECISION_OBJECT_GEOMETRY: str = "object_geometry_and_initialization"
DECISION_NON_COLLIDABLE: str = "object_non_collidable_in_both_branches"
DECISION_RESET_INTERVAL: str = "reset_interval"
DECISION_EXPOSURE: str = "transition_exposure_per_checkpoint_layout_replicate"
DECISION_N_LAYOUTS: str = "number_of_layouts"
DECISION_REPLICATE_ORGANISATION: str = "number_and_organisation_of_replicates"
DECISION_CHECKPOINT_SET: str = "use_all_five_selected_f_self_checkpoints"
DECISION_SHUFFLE_CONSTRUCTION: str = "action_shuffle_construction"

DECISION_KEYS: Tuple[str, ...] = (
    DECISION_MOVEMENT_LAW, DECISION_VELOCITY, DECISION_BOUNDARY,
    DECISION_OBJECT_GEOMETRY, DECISION_NON_COLLIDABLE, DECISION_RESET_INTERVAL,
    DECISION_EXPOSURE, DECISION_N_LAYOUTS, DECISION_REPLICATE_ORGANISATION,
    DECISION_CHECKPOINT_SET, DECISION_SHUFFLE_CONSTRUCTION,
)

#: Every candidate, with the value the code runs on for engineering smokes and the reason it
#: is not settled. ``status`` is ``PENDING_APPROVAL`` for all of them, in this repository
#: state, and no code path may promote one silently.
CANDIDATE_DECISIONS: Dict[str, Dict[str, Any]] = {
    DECISION_MOVEMENT_LAW: {
        "status": APPROVAL_PENDING,
        "candidate": "constant_velocity_reflecting",
        "units": "world units per simulation step",
        "why_open": ("the law fixes what 'exogenous change' means perceptually; it is a "
                     "scientific choice, not an implementation detail"),
    },
    DECISION_VELOCITY: {
        "status": APPROVAL_PENDING,
        "candidate": {"distribution": "uniform", "speed_min": 0.10, "speed_max": 0.30,
                      "direction": "uniform_0_2pi", "resampled_per_episode": True},
        "units": "world units per simulation step; radians",
        "bounds": {"speed_min_hard": 0.0, "speed_max_hard": 0.60},
        "why_open": ("speed relative to the agent's own 0.2-0.6 forward draw sets how "
                     "separable self-caused and exogenous perceptual change can be"),
    },
    DECISION_BOUNDARY: {
        "status": APPROVAL_PENDING,
        "candidate": "specular_reflection_in_object_arena",
        "candidate_arena_inset": 1.0,
        "why_open": "boundary behaviour changes the stationary spatial distribution of the object",
    },
    DECISION_OBJECT_GEOMETRY: {
        "status": APPROVAL_PENDING,
        "candidate": {"shape": "square", "side": 1.0, "orientation_rad": 0.0,
                      "rotates": False,
                      "initialization": "uniform over the object arena, world RNG only"},
        "why_open": "size sets angular subtense, hence how much of the eye an object can occupy",
    },
    DECISION_NON_COLLIDABLE: {
        "status": APPROVAL_PENDING,
        "candidate": True,
        "why_open": ("non-collidability is what makes the paired agent trajectory bit-identical "
                     "across branches; it must be confirmed, not assumed"),
        "consequence_if_false": ("the branches would no longer be a clean counterfactual and "
                                 "Delta_world would confound perception with physics"),
    },
    DECISION_RESET_INTERVAL: {
        "status": APPROVAL_PENDING,
        "candidate": 32,
        "units": "transitions per stream between resets",
        "why_open": ("the online bridge produced ~81-83% contact transitions and ~48% realized/"
                     "intended distance; the interval that restores interior sampling is an "
                     "empirical question the calibration-only coverage audit informs — it may "
                     "NEVER be chosen by inspecting Phase 3-D residual outcomes"),
    },
    DECISION_EXPOSURE: {
        "status": APPROVAL_PENDING,
        "candidate": {"transitions_per_layout": 256,
                      "streams_per_layout": 8,
                      "transitions_per_stream": 32,
                      "unit": "evaluated transitions",
                      "not_optimizer_updates": True},
        "why_open": ("Phase 3-D evaluates frozen predictors, so its budget is evaluated "
                     "transitions — but the same total factorizes very differently: one "
                     "stream of 256 samples one long walk, eight streams of 32 sample eight "
                     "independent starts. The factorization is part of the decision, not a "
                     "detail left to a call site"),
        "shared_across_checkpoint_blocks": True,
        "cost_note": ("the policy, reset and world domains are block-independent, so ONE "
                      "matched transition set serves every checkpoint block. The count is a "
                      "shared set size, NOT a per-checkpoint multiplier: rollout and encoding "
                      "are paid once, and only the frozen forward pass repeats per block"),
    },
    DECISION_N_LAYOUTS: {
        "status": APPROVAL_PENDING,
        "candidate": {"total": 48, SPLIT_CALIBRATION: 8, SPLIT_DISCOVERY: 16,
                      SPLIT_VALIDATION: 8, SPLIT_CONFIRMATORY: 16},
        "why_open": "layout count trades coverage against cost and fixes the sealed reserve",
    },
    DECISION_REPLICATE_ORGANISATION: {
        "status": APPROVAL_PENDING,
        "candidate": {"unit": "f_self checkpoint block", "n_blocks": 5,
                      "note": ("transitions, episodes, layouts and factorial cells are NOT "
                               "model replicates and are never treated as such")},
        "why_open": "the replicate unit determines what any later interval could mean",
    },
    DECISION_CHECKPOINT_SET: {
        "status": APPROVAL_PENDING,
        "candidate": "all_five_formally_selected_binocular_checkpoints",
        "alternative_requires": ["Pato's explicit approval",
                                 "an outcome-independent selection rule",
                                 "a documented resource justification",
                                 "preservation of the unused checkpoint identities in provenance"],
        "why_open": "the preferred five-checkpoint design must not be silently frozen",
    },
    DECISION_SHUFFLE_CONSTRUCTION: {
        "status": APPROVAL_PENDING,
        "candidate": "manifested_seed_permutation",
        "alternative": "deterministic_mapping_from_immutable_transition_ids",
        "allow_identity_permutation": False,
        "candidate_block_dependent": False,
        "why_open": ("both constructions are admissible and the protocol must name exactly "
                     "one. A second, easily missed sub-decision rides along: the shuffle key "
                     "MAY include the checkpoint block. Within a block that is harmless — the "
                     "static and moving branches still share one permutation, which is what I "
                     "requires — but a block-dependent permutation confounds the checkpoint "
                     "with its permutation in any cross-block comparison of Delta_self or I. "
                     "The candidate is therefore block-INdependent, and every permutation "
                     "record states which it was"),
    },
}


def candidate(key: str) -> Any:
    """The candidate value for one decision. Raises on an unknown key (a typo is a bug)."""
    if key not in CANDIDATE_DECISIONS:
        raise KeyError(f"unknown Phase 3-D decision {key!r}; expected one of {DECISION_KEYS}")
    return CANDIDATE_DECISIONS[key]["candidate"]


def unresolved_decisions(approvals: Dict[str, Any] | None = None) -> List[str]:
    """Decision keys still unresolved, given an ``approvals`` mapping from a manifest.

    A decision counts as resolved only when the approvals record carries
    ``status == "APPROVED"``, a non-empty ``approved_by``, a non-empty ``approved_on``, and
    an explicit ``value``. Anything less — including a bare ``True`` — leaves it open.
    """
    approvals = approvals or {}
    open_keys: List[str] = []
    for key in DECISION_KEYS:
        entry = approvals.get(key)
        if not isinstance(entry, dict):
            open_keys.append(key)
            continue
        ok = (entry.get("status") == APPROVAL_APPROVED
              and bool(entry.get("approved_by"))
              and bool(entry.get("approved_on"))
              and "value" in entry)
        if not ok:
            open_keys.append(key)
    return open_keys


# ---------------------------------------------------------------------------
# Candidate structural sizes derived from the candidate decisions.
# ---------------------------------------------------------------------------

_LAYOUTS = CANDIDATE_DECISIONS[DECISION_N_LAYOUTS]["candidate"]
CANDIDATE_N_LAYOUTS: int = int(_LAYOUTS["total"])
CANDIDATE_SPLIT_SIZES: Dict[str, int] = {s: int(_LAYOUTS[s]) for s in SPLITS}

CANDIDATE_RESET_INTERVAL: int = int(CANDIDATE_DECISIONS[DECISION_RESET_INTERVAL]["candidate"])
_EXPOSURE = CANDIDATE_DECISIONS[DECISION_EXPOSURE]["candidate"]
CANDIDATE_TRANSITIONS_PER_LAYOUT: int = int(_EXPOSURE["transitions_per_layout"])
CANDIDATE_STREAMS_PER_LAYOUT: int = int(_EXPOSURE["streams_per_layout"])
CANDIDATE_TRANSITIONS_PER_STREAM: int = int(_EXPOSURE["transitions_per_stream"])
CANDIDATE_N_CHECKPOINT_BLOCKS: int = int(
    CANDIDATE_DECISIONS[DECISION_REPLICATE_ORGANISATION]["candidate"]["n_blocks"])

# ---------------------------------------------------------------------------
# Export packaging (structural, with one configurable limit).
# ---------------------------------------------------------------------------

#: Configurable package ceiling. The task fixes the admissible band at 400-450 MB; the
#: exporter estimates or stages package size and fails safely *before* writing an oversized
#: final package.
EXPORT_MAX_BYTES_DEFAULT: int = 430 * 1024 * 1024
EXPORT_MAX_BYTES_MIN: int = 400 * 1024 * 1024
EXPORT_MAX_BYTES_MAX: int = 450 * 1024 * 1024

PACKAGE_AUDIT_BUNDLE: str = "audit_bundle"
PACKAGE_REPLICATE_PREFIX: str = "discovery_replicate"

# ---------------------------------------------------------------------------
# Schema versions (structural).
# ---------------------------------------------------------------------------

SCHEMA_WORLD_DYNAMICS: str = "phase3d-world-dynamics-1.0"
SCHEMA_RESET_POLICY: str = "phase3d-reset-policy-1.0"
SCHEMA_LAYOUT_SPLIT: str = "phase3d-layout-split-1.0"
SCHEMA_CHECKPOINTS: str = "phase3d-f-self-checkpoints-1.0"
SCHEMA_FACTORIAL_CELLS: str = "phase3d-factorial-cells-1.0"
SCHEMA_FACTORIAL_METRICS: str = "phase3d-factorial-metrics-1.0"
SCHEMA_CAMPAIGN_INDEX: str = "phase3d-campaign-index-1.0"
SCHEMA_CAMPAIGN_MANIFEST: str = "phase3d-campaign-manifest-1.0"
SCHEMA_CAMPAIGN_STATUS: str = "phase3d-campaign-status-1.0"
SCHEMA_INTEGRITY_REPORT: str = "phase3d-integrity-report-1.0"
SCHEMA_COVERAGE_AUDIT: str = "phase3d-coverage-audit-1.0"

# ---------------------------------------------------------------------------
# The predictor-visible payload (structural; SCOPE data-separation discipline).
# ---------------------------------------------------------------------------

#: The ONLY fields a predictor may ever see. Everything else is god's-eye sidecar.
PREDICTOR_VISIBLE_FIELDS: Tuple[str, ...] = (
    "z_left_t", "z_right_t", "action_t", "z_left_t1", "z_right_t1")

#: God's-eye fields that must never reach predictor inputs, model batches, predictor
#: configuration, normalization fitted on model-visible data, the action permutation (except
#: immutable transition identity, where the protocol explicitly permits it), or checkpoint
#: selection.
SIDECAR_ONLY_FIELDS: Tuple[str, ...] = (
    "pose_t", "pose_t1", "heading_t", "heading_t1",
    "object_id", "object_position_t", "object_position_t1", "object_velocity",
    "object_visible_t", "object_visible_t1",
    "collision", "sliding", "layout_id", "split", "branch", "pair_id",
    "reset_step", "reset_index", "episode_index", "regime_label",
    "checkpoint_block", "formal_replicate", "selected_update",
)

#: Exploratory exogenous-transition regimes (SCOPE 2026-07-20). During Phase 3-D these
#: labels are EXPLORATORY. Before Phase 3-C the classifier must become mechanically defined,
#: mutually exclusive, exhaustive, precedence-governed, and frozen.
REGIME_NO_VISIBLE_EFFECT: str = "no_visible_effect"
REGIME_SAME_RAY_RANGE_CHANGE: str = "same_ray_range_change"
REGIME_LATERAL_SWEEP: str = "lateral_sweep"
REGIME_OCCLUSION_TRANSITION: str = "occlusion_entry_or_exit"
REGIME_VISIBLE_SURFACE_CHANGE: str = "visible_surface_change"
REGIME_OBJECT_BOUNDARY_INTERACTION: str = "object_boundary_interaction"
REGIMES: Tuple[str, ...] = (
    REGIME_NO_VISIBLE_EFFECT, REGIME_SAME_RAY_RANGE_CHANGE, REGIME_LATERAL_SWEEP,
    REGIME_OCCLUSION_TRANSITION, REGIME_VISIBLE_SURFACE_CHANGE,
    REGIME_OBJECT_BOUNDARY_INTERACTION)
REGIME_STATUS: str = ("EXPLORATORY in Phase 3-D; the mechanical, mutually exclusive, "
                      "exhaustive, precedence-governed classifier is frozen before Phase 3-C")

# ---------------------------------------------------------------------------
# Determinism.
# ---------------------------------------------------------------------------

TORCH_NUM_THREADS: int = 1


def registered_settings() -> Dict[str, Any]:
    """Serializable record of the whole configuration, for the campaign manifest."""
    return {
        "experiment_id": EXPERIMENT_ID,
        "protocol_version": PROTOCOL_VERSION,
        "protocol_path": PROTOCOL_PATH,
        "protocol_status": PROTOCOL_STATUS,
        "arm": ARM,
        "factorial": {
            "cells": list(CELLS),
            "cell_definition": {k: list(v) for k, v in CELL_DEFINITION.items()},
            "contrasts": list(CONTRASTS),
            "contrast_formulas": dict(CONTRAST_FORMULAS),
            "never_collapsed_into_one_score": True,
            "raw_cells_persisted_before_any_derived_contrast": True,
        },
        "rng_domains": list(RNG_DOMAINS),
        "splits": {
            "all": list(SPLITS),
            "openable": list(OPENABLE_SPLITS),
            "sealed": list(SEALED_SPLITS),
            "smoke_allowed": list(SMOKE_ALLOWED_SPLITS),
        },
        "layout_namespace": {"id_prefix": LAYOUT_ID_PREFIX, "seed_base": LAYOUT_SEED_BASE,
                             "split_seed": LAYOUT_SPLIT_SEED},
        "exposure_unit": "evaluated_transitions",
        "optimizer_updates_are_not_the_budget": True,
        "f_self": {
            "trained": False,
            "fine_tuned_on_autonomous_motion": False,
            "frozen": True,
            "evaluation_mode": True,
            "source_campaign": BRIDGE_EXPERIMENT_ID,
            "source_protocol_version": BRIDGE_PROTOCOL_VERSION,
            "source_campaign_date": BRIDGE_CAMPAIGN_DATE,
            "right_censoring": bridge_right_censoring(),
        },
        "f_dynamic": ("NOT trained in Phase 3-D; a clearly separated future extension under a "
                      "separately frozen protocol (SCOPE 2026-07-20 predictor contract)"),
        "predictor_visible_fields": list(PREDICTOR_VISIBLE_FIELDS),
        "sidecar_only_fields": list(SIDECAR_ONLY_FIELDS),
        "exogenous_regimes": {"labels": list(REGIMES), "status": REGIME_STATUS},
        "candidate_decisions": CANDIDATE_DECISIONS,
        "unresolved_decisions": unresolved_decisions(),
        "export": {"max_bytes_default": EXPORT_MAX_BYTES_DEFAULT,
                   "max_bytes_band": [EXPORT_MAX_BYTES_MIN, EXPORT_MAX_BYTES_MAX]},
        "determinism": {"torch_num_threads": TORCH_NUM_THREADS,
                        "note": ("bit-identical reproduction is guaranteed only within a "
                                 "pinned software stack and device class")},
    }


def _validate() -> None:
    """Assert the structural arithmetic at import, so a typo can never load silently."""
    assert set(CELL_DEFINITION) == set(CELLS)
    assert {b for b, _ in CELL_DEFINITION.values()} == set(BRANCHES)
    assert {a for _, a in CELL_DEFINITION.values()} == set(ACTION_CONDITIONS)
    assert len(set(CELL_DEFINITION.values())) == 4, "the four cells must be distinct"
    assert set(CONTRAST_FORMULAS) == set(CONTRASTS)
    assert len(set(RNG_DOMAINS)) == 4, "four independent randomness domains"
    assert SPLIT_CONFIRMATORY not in OPENABLE_SPLITS
    assert SMOKE_ALLOWED_SPLITS == (SPLIT_CALIBRATION,)
    assert sum(CANDIDATE_SPLIT_SIZES.values()) == CANDIDATE_N_LAYOUTS
    assert set(CANDIDATE_DECISIONS) == set(DECISION_KEYS)
    assert all(d["status"] == APPROVAL_PENDING for d in CANDIDATE_DECISIONS.values()), \
        "no candidate decision may be marked approved in the repository itself"
    assert unresolved_decisions() == list(DECISION_KEYS), \
        "with no approvals record, every decision is open"
    assert PROTOCOL_STATUS == "DRAFT_NOT_FROZEN"
    assert EXPORT_MAX_BYTES_MIN <= EXPORT_MAX_BYTES_DEFAULT <= EXPORT_MAX_BYTES_MAX
    assert set(PREDICTOR_VISIBLE_FIELDS).isdisjoint(SIDECAR_ONLY_FIELDS)
    assert len(BRIDGE_SELECTED_UPDATES[ARM]) == len(BRIDGE_REPLICATES)
    assert bridge_right_censoring()["n_at_ceiling"] == 3, \
        "three of the five selected binocular checkpoints lie at the 1,000-update ceiling"


_validate()


__all__ = [
    "EXPERIMENT_ID", "PROTOCOL_VERSION", "PROTOCOL_PATH", "IMPLEMENTATION_PLAN_PATH",
    "BRIDGE_CLOSING_PATH", "PROTOCOL_STATUS", "ARM",
    "BRANCH_STATIC", "BRANCH_MOVING", "BRANCHES",
    "ACTION_CORRECT", "ACTION_SHUFFLED", "ACTION_CONDITIONS",
    "CELL_SC", "CELL_SS", "CELL_MC", "CELL_MS", "CELLS", "CELL_DEFINITION",
    "CONTRAST_DELTA_SELF", "CONTRAST_DELTA_WORLD", "CONTRAST_INTERACTION",
    "CONTRASTS", "CONTRAST_FORMULAS",
    "DOMAIN_POLICY", "DOMAIN_RESET", "DOMAIN_WORLD", "DOMAIN_SHUFFLE", "RNG_DOMAINS",
    "SPLIT_CALIBRATION", "SPLIT_DISCOVERY", "SPLIT_VALIDATION", "SPLIT_CONFIRMATORY",
    "SPLITS", "OPENABLE_SPLITS", "SEALED_SPLITS", "SMOKE_ALLOWED_SPLITS",
    "LAYOUT_ID_PREFIX", "LAYOUT_SEED_BASE", "LAYOUT_SPLIT_SEED",
    "MODE_SMOKE", "MODE_COVERAGE_AUDIT", "MODE_DRY_RUN", "MODE_DISCOVERY", "DEFAULT_MODE",
    "DISCOVERY_CONFIRMATION_TOKEN", "SMOKE_MARKER", "SMOKE_RECORD_KIND",
    "DISCOVERY_RECORD_KIND", "RUN_STATUS_COMPLETE", "RUN_STATUS_INVALID",
    "BRIDGE_EXPERIMENT_ID", "BRIDGE_PROTOCOL_VERSION", "BRIDGE_CAMPAIGN_DATE",
    "BRIDGE_TOTAL_UPDATE_CEILING", "BRIDGE_SELECTED_UPDATES", "BRIDGE_REPLICATES",
    "bridge_right_censoring",
    "APPROVAL_PENDING", "APPROVAL_APPROVED", "DECISION_KEYS", "CANDIDATE_DECISIONS",
    "DECISION_MOVEMENT_LAW", "DECISION_VELOCITY", "DECISION_BOUNDARY",
    "DECISION_OBJECT_GEOMETRY", "DECISION_NON_COLLIDABLE", "DECISION_RESET_INTERVAL",
    "DECISION_EXPOSURE", "DECISION_N_LAYOUTS", "DECISION_REPLICATE_ORGANISATION",
    "DECISION_CHECKPOINT_SET", "DECISION_SHUFFLE_CONSTRUCTION",
    "candidate", "unresolved_decisions",
    "CANDIDATE_N_LAYOUTS", "CANDIDATE_SPLIT_SIZES", "CANDIDATE_RESET_INTERVAL",
    "CANDIDATE_TRANSITIONS_PER_LAYOUT", "CANDIDATE_STREAMS_PER_LAYOUT",
    "CANDIDATE_TRANSITIONS_PER_STREAM", "CANDIDATE_N_CHECKPOINT_BLOCKS",
    "EXPORT_MAX_BYTES_DEFAULT", "EXPORT_MAX_BYTES_MIN", "EXPORT_MAX_BYTES_MAX",
    "PACKAGE_AUDIT_BUNDLE", "PACKAGE_REPLICATE_PREFIX",
    "SCHEMA_WORLD_DYNAMICS", "SCHEMA_RESET_POLICY", "SCHEMA_LAYOUT_SPLIT",
    "SCHEMA_CHECKPOINTS", "SCHEMA_FACTORIAL_CELLS", "SCHEMA_FACTORIAL_METRICS",
    "SCHEMA_CAMPAIGN_INDEX", "SCHEMA_CAMPAIGN_MANIFEST", "SCHEMA_CAMPAIGN_STATUS",
    "SCHEMA_INTEGRITY_REPORT", "SCHEMA_COVERAGE_AUDIT",
    "PREDICTOR_VISIBLE_FIELDS", "SIDECAR_ONLY_FIELDS",
    "REGIMES", "REGIME_STATUS", "REGIME_NO_VISIBLE_EFFECT",
    "REGIME_SAME_RAY_RANGE_CHANGE", "REGIME_LATERAL_SWEEP", "REGIME_OCCLUSION_TRANSITION",
    "REGIME_VISIBLE_SURFACE_CHANGE", "REGIME_OBJECT_BOUNDARY_INTERACTION",
    "TORCH_NUM_THREADS", "registered_settings",
]
