"""Phase 3-D configuration integrity and the four independent randomness domains.

Covers the required tests: independence of the ``policy``, ``reset``, ``world`` and
``shuffle`` RNG domains, and deterministic reconstruction of all four streams. It also pins
the facts Phase 3-D inherits from the closed online bridge — the selected checkpoints, the
right-censoring at the 1,000-update ceiling, and the rule that no candidate scientific
decision is approved in the repository itself.
"""

from __future__ import annotations

import numpy as np
import pytest

from seed_world import phase3d_config as cfg
from seed_world import phase3d_seeds as S


# ---------------------------------------------------------------------------
# Configuration integrity.
# ---------------------------------------------------------------------------

def test_the_four_cells_are_distinct_and_cover_the_factorial():
    """Protects the instrument: four cells, one per (branch, action condition) combination."""
    assert set(cfg.CELLS) == set(cfg.CELL_DEFINITION)
    assert len(set(cfg.CELL_DEFINITION.values())) == 4
    assert set(cfg.CELL_DEFINITION.values()) == {
        (b, a) for b in cfg.BRANCHES for a in cfg.ACTION_CONDITIONS}


def test_contrast_formulas_are_stated_literally():
    """Protects against a contrast being redefined in prose while the code says otherwise."""
    assert cfg.CONTRAST_FORMULAS[cfg.CONTRAST_DELTA_SELF] == "E_SS - E_SC"
    assert cfg.CONTRAST_FORMULAS[cfg.CONTRAST_DELTA_WORLD] == "E_MC - E_SC"
    assert cfg.CONTRAST_FORMULAS[cfg.CONTRAST_INTERACTION] == "(E_MS - E_MC) - (E_SS - E_SC)"


def test_every_candidate_decision_is_pending_in_the_repository():
    """Protects the rule that no scientific choice may be silently frozen in code."""
    assert set(cfg.CANDIDATE_DECISIONS) == set(cfg.DECISION_KEYS)
    assert all(d["status"] == cfg.APPROVAL_PENDING for d in cfg.CANDIDATE_DECISIONS.values())
    assert cfg.unresolved_decisions() == list(cfg.DECISION_KEYS)
    assert cfg.PROTOCOL_STATUS == "DRAFT_NOT_FROZEN"


@pytest.mark.parametrize("approvals,expected_open", [
    ({}, 11),
    ({cfg.DECISION_RESET_INTERVAL: True}, 11),
    ({cfg.DECISION_RESET_INTERVAL: {"status": cfg.APPROVAL_APPROVED}}, 11),
    ({cfg.DECISION_RESET_INTERVAL: {"status": cfg.APPROVAL_APPROVED, "approved_by": "Pato",
                                    "approved_on": "2026-08-09", "value": 32}}, 10),
])
def test_an_approval_needs_who_when_and_what(approvals, expected_open):
    """Protects against a bare truthy flag counting as a human scientific decision."""
    assert len(cfg.unresolved_decisions(approvals)) == expected_open


def test_right_censoring_of_the_closed_campaign_is_computed_not_narrated():
    """Protects the provenance Phase 3-D must carry: 3 of 5 checkpoints hit the ceiling."""
    rc = cfg.bridge_right_censoring()
    assert rc["selected_updates"] == [975, 1000, 975, 1000, 1000]
    assert rc["n_at_ceiling"] == 3
    assert rc["right_censored"] is True
    assert rc["convergence_established_within_budget"] is False
    assert rc["stage_b_window_500_700_transferred"] is False


def test_exposure_is_counted_in_evaluated_transitions():
    """Protects against inheriting the bridge's 1,000-update ceiling as a Phase 3-D budget."""
    settings = cfg.registered_settings()
    assert settings["exposure_unit"] == "evaluated_transitions"
    assert settings["optimizer_updates_are_not_the_budget"] is True
    assert settings["f_self"]["frozen"] is True
    assert settings["f_self"]["fine_tuned_on_autonomous_motion"] is False
    assert "NOT trained" in settings["f_dynamic"]


def test_the_confirmatory_split_is_never_openable_and_the_smoke_is_calibration_only():
    """Protects the firewall at the vocabulary level, before any layout is generated."""
    assert cfg.SPLIT_CONFIRMATORY not in cfg.OPENABLE_SPLITS
    assert cfg.SPLIT_CONFIRMATORY in cfg.SEALED_SPLITS
    assert cfg.SMOKE_ALLOWED_SPLITS == (cfg.SPLIT_CALIBRATION,)


def test_predictor_visible_payload_is_exactly_five_fields():
    """Protects the data-separation contract at its source."""
    assert cfg.PREDICTOR_VISIBLE_FIELDS == (
        "z_left_t", "z_right_t", "action_t", "z_left_t1", "z_right_t1")
    assert set(cfg.PREDICTOR_VISIBLE_FIELDS).isdisjoint(cfg.SIDECAR_ONLY_FIELDS)


# ---------------------------------------------------------------------------
# RNG domains.
# ---------------------------------------------------------------------------

def test_there_are_exactly_four_domains():
    """Protects the design: policy, reset, world and shuffle, and nothing else."""
    assert set(S.DOMAINS) == {cfg.DOMAIN_POLICY, cfg.DOMAIN_RESET, cfg.DOMAIN_WORLD,
                              cfg.DOMAIN_SHUFFLE}
    assert len(S.DOMAINS) == 4


def test_domains_produce_different_seeds_for_the_same_key():
    """Protects independence: no two domains may collapse onto one stream."""
    kw = dict(split=cfg.SPLIT_CALIBRATION, layout_id="p3d_layout_000", stream_id=3)
    seeds = {d: S.derive_seed(d, **kw) for d in
             (cfg.DOMAIN_POLICY, cfg.DOMAIN_RESET, cfg.DOMAIN_WORLD)}
    assert len(set(seeds.values())) == 3
    shuffle = S.derive_seed(cfg.DOMAIN_SHUFFLE, split=kw["split"], layout_id=kw["layout_id"])
    assert shuffle not in set(seeds.values())


def test_no_domain_can_depend_on_a_branch():
    """Protects branch pairing: seed_key has no branch slot, so a branch cannot enter a seed."""
    import inspect
    params = set(inspect.signature(S.seed_key).parameters)
    assert "branch" not in params
    assert S.BRANCH_INDEPENDENT is True


def test_forbidden_key_components_raise_rather_than_silently_changing_a_stream():
    """Protects against an accidental dependency being introduced at a call site."""
    with pytest.raises(S.SeedDomainError):
        S.seed_key(cfg.DOMAIN_POLICY, split="calibration", block=2)
    with pytest.raises(S.SeedDomainError):
        S.seed_key(cfg.DOMAIN_SHUFFLE, split="calibration", stream_id=1)
    with pytest.raises(S.SeedDomainError):
        S.derive_seed("not_a_domain")


def test_trajectory_domains_do_not_depend_on_the_checkpoint_block():
    """Protects matched sets: every checkpoint block must see the same transitions."""
    for domain in S.BLOCK_INDEPENDENT_DOMAINS:
        assert "block" not in S.DOMAIN_DEPENDENCIES[domain]


def test_all_four_streams_reconstruct_deterministically():
    """Protects auditability: the same key yields the same integer and the same draws."""
    kw = dict(split=cfg.SPLIT_DISCOVERY, layout_id="p3d_layout_007", stream_id=2)
    for domain in (cfg.DOMAIN_POLICY, cfg.DOMAIN_RESET, cfg.DOMAIN_WORLD):
        a = S.rng(domain, **kw).random(16)
        b = S.rng(domain, **kw).random(16)
        assert np.array_equal(a, b)
        assert S.derive_seed(domain, **kw) == S.derive_seed(domain, **kw)
    s_kw = dict(split=cfg.SPLIT_DISCOVERY, layout_id="p3d_layout_007", block=1)
    assert np.array_equal(S.rng(cfg.DOMAIN_SHUFFLE, **s_kw).random(16),
                          S.rng(cfg.DOMAIN_SHUFFLE, **s_kw).random(16))


def test_drawing_from_one_domain_never_advances_another():
    """Protects the core independence claim, behaviourally rather than by inspection."""
    kw = dict(split=cfg.SPLIT_CALIBRATION, layout_id="p3d_layout_000", stream_id=0)
    reference = S.rng(cfg.DOMAIN_POLICY, **kw).random(8)
    _burn_world = S.rng(cfg.DOMAIN_WORLD, **kw).random(1000)
    _burn_reset = S.rng(cfg.DOMAIN_RESET, **kw).random(1000)
    _burn_shuffle = S.rng(cfg.DOMAIN_SHUFFLE, split=kw["split"],
                          layout_id=kw["layout_id"]).random(1000)
    assert np.array_equal(S.rng(cfg.DOMAIN_POLICY, **kw).random(8), reference)


def test_seed_mapping_resolves_every_seed_and_never_touches_the_confirmatory_split():
    """Protects the committed audit record and the sealed split simultaneously."""
    mapping = S.resolve_mapping(split=cfg.SPLIT_CALIBRATION,
                                layout_ids=["p3d_layout_000", "p3d_layout_001"],
                                streams_per_layout=2, blocks=(0, 1))
    assert mapping["counts"][cfg.DOMAIN_POLICY] == 4
    assert mapping["counts"][cfg.DOMAIN_SHUFFLE] == 4
    assert mapping["confirmatory_seeds_derived"] == 0
    for entry in mapping[cfg.DOMAIN_POLICY].values():
        assert entry["seed"] == S.derive_seed(cfg.DOMAIN_POLICY, **_parse(entry["key"]))
    with pytest.raises(S.SeedDomainError):
        S.resolve_mapping(split=cfg.SPLIT_CONFIRMATORY, layout_ids=["x"], streams_per_layout=1)


def _parse(key: str):
    """Recover the keyword components from a seed key (audit helper for the test above)."""
    _version, _domain, split, layout_id, stream_id, _block, _extra = key.split("|")
    return {"split": split or None, "layout_id": layout_id or None,
            "stream_id": int(stream_id) if stream_id else None}


def test_domains_are_disjoint_across_a_whole_run_shape():
    """Protects against a dropped key component collapsing two domains onto one seed."""
    report = S.assert_domains_disjoint(
        split=cfg.SPLIT_CALIBRATION,
        layout_ids=[f"p3d_layout_{i:03d}" for i in range(8)],
        streams_per_layout=4, blocks=(0, 1, 2, 3, 4))
    assert report["disjoint"] is True
    assert report["collisions"] == []
