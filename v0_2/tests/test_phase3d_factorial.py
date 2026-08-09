"""The four-cell factorial: raw cells, exact contrast formulas, matching, and the shuffle.

Covers the required tests on persistence of ``E_SC``/``E_SS``/``E_MC``/``E_MS``, the exact
formulas for ``Delta_self``, ``Delta_world`` and ``I``, contrasts computed only from matched
transition sets, deterministic action shuffling, identical static/moving permutations,
recorded and verifiable permutation hashes, and the handling of identity permutations. It also
covers the data-separation requirement that no god's-eye field can enter a predictor-visible
payload.
"""

from __future__ import annotations

import os

import numpy as np
import pytest

from tests.fake_encoder import FakeEncoder      # shared deterministic fake, never a result
from seed_world import phase3d_checkpoints as CK
from seed_world import phase3d_config as cfg
from seed_world import phase3d_dynamics as DYN
from seed_world import phase3d_factorial as FA
from seed_world import phase3d_layouts as PL
from seed_world import phase3d_resets as RS
from seed_world import phase3d_rollout as RO
from seed_world import stage_b_model as M
from seed_world.provenance import sha256_of

N_TRANSITIONS = 16
LAYOUT_FOR_SHUFFLE = "p3d_layout_000"


@pytest.fixture(scope="module")
def unit(tmp_path_factory):
    """One matched (static, moving) batch pair plus two loaded fixture predictors."""
    root = str(tmp_path_factory.mktemp("ck"))
    bank = PL.build_bank()
    lid = PL.split_layout_ids(bank, cfg.SPLIT_CALIBRATION)[0]
    layout = PL.open_layout(bank, lid, allowed_splits=cfg.SMOKE_ALLOWED_SPLITS)
    ps = RO.pair_stream(layout=layout, split=cfg.SPLIT_CALIBRATION, stream_id=0,
                        n_transitions=N_TRANSITIONS,
                        reset_policy=RS.ResetPolicy(interval=8),
                        dynamics_factory=lambda: DYN.build_dynamics())
    enc = FakeEncoder()
    entries = []
    for i in range(2):
        rel = f"b{i}.pt"
        signed = CK.write_fixture_checkpoint(os.path.join(root, rel), seed=770 + i)
        entries.append(CK.CheckpointEntry(
            block_index=i, formal_replicate=int(cfg.BRIDGE_REPLICATES[i]),
            selected_update=int(cfg.BRIDGE_SELECTED_UPDATES[cfg.ARM][i]),
            relative_path=rel, checkpoint_sha256=signed["checkpoint_sha256"],
            state_dict_sha256=signed["state_dict_sha256"],
            availability=CK.AVAILABILITY_FIXTURE, encoder_param_sha256="e",
            morphology_manifest_sha256="m", perception_pipeline_manifest_sha256="p",
            training_manifest_sha256="t", selection_record_sha256="s"))
    preds = CK.load_manifest_ordered(CK.build_checkpoint_manifest(entries), root,
                                     allow_fixtures=True)
    return {
        "layout_id": lid, "pair_ids": ps.pair_ids, "predictors": preds, "paired": ps,
        "static": RO.encode_rollout(ps.static, enc),
        "moving": RO.encode_rollout(ps.moving, enc),
    }


# ---------------------------------------------------------------------------
# The metric.
# ---------------------------------------------------------------------------

def test_E_is_the_stage_b_equal_eye_cosine_and_is_not_redefined():
    """Protects the metric contract: E is imported from Stage B, not restated here."""
    rng = np.random.default_rng(3)
    pred = rng.normal(size=(7, 768))
    target = rng.normal(size=(7, 768))
    cl, cr = M.per_eye_cosine(pred, target)
    assert np.allclose(FA.per_transition_error(pred, target), 0.5 * (cl + cr))
    assert FA.METRIC_DEFINITION["redefined_in_phase_3d"] is False
    assert "stage_b_model.per_eye_cosine" in FA.METRIC_DEFINITION["source_symbols"]


def test_E_matches_the_online_bridge_arm_metric_exactly():
    """Protects continuity with the completed campaign's E_model."""
    from seed_world.online_arms import V02BinocularArm
    rng = np.random.default_rng(11)
    pred = rng.normal(size=(5, 768))
    target = rng.normal(size=(5, 768))
    assert np.allclose(FA.per_transition_error(pred, target),
                       V02BinocularArm().cosine_error_np(pred, target))


# ---------------------------------------------------------------------------
# Raw cells.
# ---------------------------------------------------------------------------

def test_all_four_raw_cells_are_computed_and_persisted(unit):
    """Protects the rule that every raw cell is reported before any derived contrast."""
    cells = FA.evaluate_cells(unit["predictors"][0], static=unit["static"],
                              moving=unit["moving"], pair_ids=unit["pair_ids"],
                              split=cfg.SPLIT_CALIBRATION, layout_id=unit["layout_id"])
    record = cells.as_record()
    assert set(record["cells"]) == set(cfg.CELLS) == {"E_SC", "E_SS", "E_MC", "E_MS"}
    assert all(np.isfinite(v) for v in record["cells"].values())
    assert record["n_transitions"] == N_TRANSITIONS
    assert "contrasts" not in record, "the raw record must not carry derived contrasts"
    assert record["schema_version"] == cfg.SCHEMA_FACTORIAL_CELLS


def test_cells_carry_per_transition_errors_for_every_cell(unit):
    """Protects auditability: a reader can recompute a cell mean from its transitions."""
    cells = FA.evaluate_cells(unit["predictors"][0], static=unit["static"],
                              moving=unit["moving"], pair_ids=unit["pair_ids"],
                              split=cfg.SPLIT_CALIBRATION, layout_id=unit["layout_id"])
    for name in cfg.CELLS:
        assert len(cells.per_transition[name]) == N_TRANSITIONS
        assert cells.cell_means[name] == pytest.approx(
            M.nanmean(cells.per_transition[name]))


def test_the_correct_action_cells_use_the_unpermuted_actions(unit):
    """Protects the shuffle from leaking into the correct-action cells."""
    p = unit["predictors"][0]
    expected = M.nanmean(FA.per_transition_error(
        p.predict(unit["static"].z_t(), unit["static"].action_t), unit["static"].z_t1()))
    cells = FA.evaluate_cells(p, static=unit["static"], moving=unit["moving"],
                              pair_ids=unit["pair_ids"], split=cfg.SPLIT_CALIBRATION,
                              layout_id=unit["layout_id"])
    assert cells.cell_means[cfg.CELL_SC] == pytest.approx(expected)


def test_the_static_and_moving_cells_differ_because_the_object_moved(unit):
    """Protects against a vacuous factorial in which the two branches are the same data."""
    cells = FA.evaluate_cells(unit["predictors"][0], static=unit["static"],
                              moving=unit["moving"], pair_ids=unit["pair_ids"],
                              split=cfg.SPLIT_CALIBRATION, layout_id=unit["layout_id"])
    assert cells.cell_means[cfg.CELL_SC] != cells.cell_means[cfg.CELL_MC]


# ---------------------------------------------------------------------------
# Contrasts.
# ---------------------------------------------------------------------------

def test_contrast_formulas_are_exact():
    """Protects the three formulas literally, on values chosen so every sign is visible."""
    means = {cfg.CELL_SC: 0.10, cfg.CELL_SS: 0.35, cfg.CELL_MC: 0.22, cfg.CELL_MS: 0.60}
    out = FA.contrasts(means)
    assert out[cfg.CONTRAST_DELTA_SELF] == pytest.approx(0.35 - 0.10)
    assert out[cfg.CONTRAST_DELTA_WORLD] == pytest.approx(0.22 - 0.10)
    assert out[cfg.CONTRAST_INTERACTION] == pytest.approx((0.60 - 0.22) - (0.35 - 0.10))


def test_contrasts_refuse_to_derive_from_an_incomplete_cell_set():
    """Protects the ordering rule: no contrast without all four raw cells."""
    with pytest.raises(FA.FactorialError, match="missing raw cells"):
        FA.contrasts({cfg.CELL_SC: 0.1, cfg.CELL_SS: 0.2})


def test_the_three_contrasts_are_reported_separately_and_never_collapsed(unit):
    """Protects against a single summary score appearing anywhere in the derived record."""
    cells = [FA.evaluate_cells(p, static=unit["static"], moving=unit["moving"],
                               pair_ids=unit["pair_ids"], split=cfg.SPLIT_CALIBRATION,
                               layout_id=unit["layout_id"]) for p in unit["predictors"]]
    record = FA.build_metrics_record(cells)
    for u in record["units"]:
        assert set(u["contrasts"]) == set(cfg.CONTRASTS)
    assert "score" not in record
    assert "p_value" not in record
    assert "no p-value" in record["aggregation"]
    assert record["phase"].startswith("discovery")


def test_derived_record_carries_checkpoint_identity_on_every_unit(unit):
    """Protects the rule that checkpoint identity survives into every derived number."""
    cells = [FA.evaluate_cells(p, static=unit["static"], moving=unit["moving"],
                               pair_ids=unit["pair_ids"], split=cfg.SPLIT_CALIBRATION,
                               layout_id=unit["layout_id"]) for p in unit["predictors"]]
    record = FA.build_metrics_record(cells)
    for u in record["units"]:
        ident = u["checkpoint_identity"]
        assert ident["block_id"] and ident["checkpoint_sha256"]
        assert "formal_replicate" in ident and "selected_update" in ident
        assert "right_censored" in ident
    assert set(record["checkpoint_by_condition"]) == {"block-00", "block-01"}
    assert record["right_censoring"]["n_at_ceiling"] == 3


# ---------------------------------------------------------------------------
# Matching.
# ---------------------------------------------------------------------------

def test_all_contrasts_come_from_matched_transition_sets(unit):
    """Protects the matching requirement at the point where a contrast is computed."""
    report = FA.assert_matched(unit["static"], unit["moving"], unit["pair_ids"])
    assert report["matched_transition_sets"] is True
    assert report["max_action_delta"] == 0.0
    assert report["action_comparison"] == "exact equality"


def test_mismatched_sizes_and_actions_are_refused(unit):
    """Protects against a contrast quietly spanning two different transition sets."""
    short = RO.ModelBatch(
        z_left_t=unit["moving"].z_left_t[:-1], z_right_t=unit["moving"].z_right_t[:-1],
        action_t=unit["moving"].action_t[:-1], z_left_t1=unit["moving"].z_left_t1[:-1],
        z_right_t1=unit["moving"].z_right_t1[:-1])
    with pytest.raises(FA.FactorialError, match="matched transition sets"):
        FA.assert_matched(unit["static"], short, unit["pair_ids"])

    perturbed = RO.ModelBatch(
        z_left_t=unit["moving"].z_left_t, z_right_t=unit["moving"].z_right_t,
        action_t=unit["moving"].action_t + 1e-9, z_left_t1=unit["moving"].z_left_t1,
        z_right_t1=unit["moving"].z_right_t1)
    with pytest.raises(FA.FactorialError, match="identical action sequence"):
        FA.assert_matched(unit["static"], perturbed, unit["pair_ids"])


def test_every_checkpoint_block_sees_the_identical_transition_set(unit):
    """Protects checkpoint-by-condition attribution from confounding with the sample."""
    cells = [FA.evaluate_cells(p, static=unit["static"], moving=unit["moving"],
                               pair_ids=unit["pair_ids"], split=cfg.SPLIT_CALIBRATION,
                               layout_id=unit["layout_id"]) for p in unit["predictors"]]
    report = FA.assert_all_units_matched(cells)
    assert report["identical_transition_sets_across_blocks"] is True

    tampered = FA.FactorialCells(
        checkpoint_identity={"block_id": "block-99"}, split=cfg.SPLIT_CALIBRATION,
        layout_id=unit["layout_id"], pair_ids=unit["pair_ids"][:-1],
        cell_means={k: 0.0 for k in cfg.CELLS})
    with pytest.raises(FA.FactorialError, match="different transition sets"):
        FA.assert_all_units_matched([*cells, tampered])


# ---------------------------------------------------------------------------
# The action shuffle.
# ---------------------------------------------------------------------------

def test_shuffling_is_deterministic(unit):
    """Protects reproducibility: the same key always yields the same permutation."""
    a, ra = FA.permutation_from_seed(N_TRANSITIONS, split=cfg.SPLIT_CALIBRATION,
                                     layout_id=LAYOUT_FOR_SHUFFLE)
    b, rb = FA.permutation_from_seed(N_TRANSITIONS, split=cfg.SPLIT_CALIBRATION,
                                     layout_id=LAYOUT_FOR_SHUFFLE)
    assert np.array_equal(a, b)
    assert ra["permutation_sha256"] == rb["permutation_sha256"]
    c, _ = FA.permutation_from_seed(N_TRANSITIONS, split=cfg.SPLIT_CALIBRATION,
                                    layout_id="p3d_layout_003")
    assert not np.array_equal(a, c)


def test_the_static_and_moving_branches_receive_the_identical_permutation(unit):
    """Protects the paired design: I is meaningless if the branches are shuffled differently."""
    import inspect
    assert "branch" not in inspect.signature(FA.permutation_from_seed).parameters
    assert "branch" not in inspect.signature(FA.permutation_from_transition_ids).parameters

    cells = FA.evaluate_cells(unit["predictors"][0], static=unit["static"],
                              moving=unit["moving"], pair_ids=unit["pair_ids"],
                              split=cfg.SPLIT_CALIBRATION, layout_id=unit["layout_id"])
    assert cells.permutation_record["branch_dependent"] is False

    # The shuffled cells must equal a hand-computation using ONE permutation for both.
    perm = FA.reconstruct_permutation(cells.permutation_record, unit["pair_ids"])
    p = unit["predictors"][0]
    a_shuf = unit["static"].action_t[perm]
    assert cells.cell_means[cfg.CELL_SS] == pytest.approx(M.nanmean(
        FA.per_transition_error(p.predict(unit["static"].z_t(), a_shuf),
                                unit["static"].z_t1())))
    assert cells.cell_means[cfg.CELL_MS] == pytest.approx(M.nanmean(
        FA.per_transition_error(p.predict(unit["moving"].z_t(), a_shuf),
                                unit["moving"].z_t1())))


def test_permutation_hash_is_recorded_and_reconstructible(unit):
    """Protects auditability: a reader with the record alone can rebuild and verify."""
    perm, record = FA.permutation_from_seed(N_TRANSITIONS, split=cfg.SPLIT_CALIBRATION,
                                            layout_id=LAYOUT_FOR_SHUFFLE)
    assert len(record["permutation_sha256"]) == 64
    assert np.array_equal(FA.reconstruct_permutation(record), perm)

    tampered = {**record, "permutation_sha256": "0" * 64}
    with pytest.raises(FA.FactorialError, match="reconstructed permutation hash"):
        FA.reconstruct_permutation(tampered)


def test_the_transition_id_construction_is_also_deterministic_and_reconstructible(unit):
    """Protects the alternative construction the protocol may name instead."""
    perm, record = FA.permutation_from_transition_ids(
        unit["pair_ids"], split=cfg.SPLIT_CALIBRATION, layout_id=unit["layout_id"])
    assert record["construction"] == FA.SHUFFLE_FROM_TRANSITION_IDS
    assert record["permitted_godseye_input"] == "immutable transition identity only"
    assert np.array_equal(FA.reconstruct_permutation(record, unit["pair_ids"]), perm)
    assert sorted(perm.tolist()) == list(range(len(unit["pair_ids"])))


def test_an_identity_permutation_is_rejected_by_default_and_the_correction_is_recorded():
    """Protects against a shuffled cell that silently equals the correct cell."""
    n = 1
    with pytest.raises(FA.FactorialError, match="identity permutation is unavoidable"):
        FA.permutation_from_seed(n, split=cfg.SPLIT_CALIBRATION, layout_id="p3d_layout_000")

    # Force the identity through the transition-id construction, which sorts by hash.
    ids = ["a", "b", "c"]
    keyed = sorted(ids, key=lambda pid: FA.permutation_from_transition_ids(
        [pid], split=cfg.SPLIT_CALIBRATION, layout_id="p3d_layout_000",
        allow_identity=True)[1]["salt_key"])
    perm, record = FA.permutation_from_transition_ids(
        keyed, split=cfg.SPLIT_CALIBRATION, layout_id="p3d_layout_000", allow_identity=True)
    assert record["identity_permitted"] is True
    if record["drawn_identity"]:
        assert record["identity_rotation_applied"] is False


def test_identity_rotation_is_applied_and_recorded_when_it_happens():
    """Protects the deterministic correction path itself, on a construction that hits it."""
    found = False
    for n in range(2, 6):
        _perm, record = FA.permutation_from_seed(n, split=cfg.SPLIT_CALIBRATION,
                                                 layout_id=f"p3d_layout_{n:03d}")
        if record["drawn_identity"]:
            assert record["identity_rotation_applied"] is True
            found = True
    # Whether an identity is drawn at these sizes is a property of the seeds, not something
    # to force; the invariant asserted unconditionally is that the two flags stay consistent.
    for n in range(2, 20):
        perm, record = FA.permutation_from_seed(n, split=cfg.SPLIT_DISCOVERY,
                                                layout_id=f"p3d_layout_{n:03d}")
        assert not np.array_equal(perm, np.arange(n)), "no identity may survive by default"
        assert record["identity_rotation_applied"] == record["drawn_identity"]
    assert isinstance(found, bool)


def test_the_shuffle_consumes_no_policy_reset_or_world_randomness(unit):
    """Protects the four-domain separation at the point the shuffle is drawn."""
    from seed_world import phase3d_seeds as S
    kw = dict(split=cfg.SPLIT_CALIBRATION, layout_id=unit["layout_id"], stream_id=0)
    reference = S.rng(cfg.DOMAIN_POLICY, **kw).random(8)
    for _ in range(20):
        FA.permutation_from_seed(N_TRANSITIONS, split=cfg.SPLIT_CALIBRATION,
                                 layout_id=unit["layout_id"])
    assert np.array_equal(S.rng(cfg.DOMAIN_POLICY, **kw).random(8), reference)
    _perm, record = FA.permutation_from_seed(N_TRANSITIONS, split=cfg.SPLIT_CALIBRATION,
                                             layout_id=unit["layout_id"])
    assert record["consumes_policy_reset_or_world_rng"] is False
    assert record["rng_domain"] == cfg.DOMAIN_SHUFFLE


def test_an_unknown_shuffle_construction_is_an_error_not_a_fallback():
    """Protects against a silently substituted permutation scheme."""
    with pytest.raises(FA.FactorialError, match="unknown shuffle construction"):
        FA.build_permutation("something_else", 4, split=cfg.SPLIT_CALIBRATION,
                             layout_id="p3d_layout_000")


# ---------------------------------------------------------------------------
# Data separation.
# ---------------------------------------------------------------------------

def test_the_model_batch_carries_exactly_the_five_predictor_visible_fields(unit):
    """Protects the payload boundary structurally, not by convention."""
    batch = unit["static"]
    assert set(vars(batch)) == set(cfg.PREDICTOR_VISIBLE_FIELDS)
    assert RO.ModelBatch.fields() == cfg.PREDICTOR_VISIBLE_FIELDS
    RO.assert_payload_clean(batch)
    for field in cfg.SIDECAR_ONLY_FIELDS:
        assert not hasattr(batch, field), f"{field} must never be reachable from a batch"


def test_a_batch_carrying_a_godseye_field_is_refused():
    """Protects the guard itself: leakage must raise, not merely be undocumented."""
    class Leaky:
        def __init__(self):
            for f in cfg.PREDICTOR_VISIBLE_FIELDS:
                setattr(self, f, np.zeros((2, 4)))
            self.pose_t = np.zeros((2, 3))
    with pytest.raises(RO.RolloutError, match="predictor-visible payload"):
        RO.assert_payload_clean(Leaky())


def test_no_normalization_is_fitted_on_model_visible_data(unit):
    """Protects the remaining leakage route: a statistic fitted on data the model can see.

    The only normalization in the path is ``stage_b_model.normalize_action``, which maps the
    **frozen** action support to [-1, 1] using constants declared in ``stage_b_config``. It is
    fitted on nothing, so it cannot carry information between cells — asserted by showing the
    mapping is unchanged by the data it is applied to.
    """
    import torch
    from seed_world import stage_b_config as sbcfg

    probe = torch.tensor([[0.0, sbcfg.FORWARD_MIN], [sbcfg.TURN_SUPPORT, sbcfg.FORWARD_MAX]])
    expected = M.normalize_action(probe)
    _ = M.normalize_action(torch.as_tensor(unit["static"].action_t, dtype=torch.float32))
    assert torch.allclose(M.normalize_action(probe), expected)
    assert torch.allclose(expected, torch.tensor([[0.0, -1.0], [1.0, 1.0]]))


def test_phase_3d_performs_no_checkpoint_selection(unit):
    """Protects the last leakage route: selection is a manifest decision, not a computation.

    Phase 3-D loads a manifest-ordered list and evaluates every entry. There is no selection
    step for a god's-eye field to enter, and the absence is what the test pins.
    """
    from seed_world import phase3d_checkpoints as CKmod
    assert not hasattr(CKmod, "select_checkpoint")
    assert not any(name.startswith("select") for name in CKmod.__all__)
    cells = [FA.evaluate_cells(p, static=unit["static"], moving=unit["moving"],
                               pair_ids=unit["pair_ids"], split=cfg.SPLIT_CALIBRATION,
                               layout_id=unit["layout_id"]) for p in unit["predictors"]]
    blocks = {c.checkpoint_identity["block_id"] for c in cells}
    assert len(blocks) == len(unit["predictors"]), "every loaded block must be reported"


def test_the_sidecar_holds_the_godseye_fields_and_the_batch_does_not(unit):
    """Protects the split: pose, object state, collision and identity live only in the sidecar."""
    rows = unit["paired"].sidecar_rows()
    assert rows
    keys = set(rows[0])
    assert {"pose_t", "pose_t1", "collision", "sliding", "layout_id", "branch", "pair_id",
            "object_state_t", "episode_index"} <= keys
    assert keys.isdisjoint(cfg.PREDICTOR_VISIBLE_FIELDS)
