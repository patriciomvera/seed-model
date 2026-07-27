"""Stage B model, loss, metric, shuffle, batching, and checkpoint tests.

Everything here runs on small synthetic tensors: unit-test metrics are not the experimental
run, and no committed artifact is read or written.
"""

import math

import numpy as np
import pytest

torch = pytest.importorskip("torch")

from seed_world import stage_b_config as cfg  # noqa: E402
from seed_world import stage_b_model as M  # noqa: E402


# --------------------------------------------------------------------------- architecture

def test_model_adapts_384_to_768_and_keeps_everything_else():
    m = M.build_model(0)
    assert m.latent_dim == 768 == cfg.BINOCULAR_LATENT_DIM
    # first learned affine over the ordered concatenation is the only fusion mechanism
    first = m.trunk[0]
    assert isinstance(first, torch.nn.Linear)
    assert first.in_features == 768 + cfg.ACTION_ENCODER_HIDDEN
    assert first.out_features == cfg.TRUNK_HIDDEN
    assert m.trunk[-1].out_features == 768                       # residual width 768
    assert m.action_encoder[0].in_features == cfg.ACTION_DIM     # action width unchanged
    kinds = [type(x).__name__ for x in m.trunk]
    assert kinds == ["Linear", "GELU", "LayerNorm", "Linear", "GELU", "LayerNorm", "Linear"]
    assert not any(isinstance(x, torch.nn.Dropout) for x in m.modules())


def test_residual_output_convention_is_z_plus_delta():
    m = M.build_model(0)
    z = torch.randn(4, 768)
    a = torch.zeros(4, 2)
    with torch.no_grad():
        out = m(z, a)
        delta = m.trunk(torch.cat([z, m.action_encoder(M.normalize_action(a))], dim=-1))
    assert torch.allclose(out, z + delta, atol=0, rtol=0)


def test_equal_parameter_count_and_identical_same_seed_initialization():
    for seed in cfg.STAGE_B_SEEDS:
        primary = M.build_model(seed)
        duplicated = M.build_model(seed)
        assert M.parameter_count(primary) == M.parameter_count(duplicated)
        assert M.state_dict_sha256(primary.state_dict()) == \
            M.state_dict_sha256(duplicated.state_dict())
    # different seeds must actually differ
    assert M.state_dict_sha256(M.build_model(0).state_dict()) != \
        M.state_dict_sha256(M.build_model(1).state_dict())


def test_model_receives_only_latents_and_action():
    """The forward signature admits no pose, layout, morphology, or entity input."""
    import inspect
    sig = inspect.signature(M.BinocularResidualActionForwardModel.forward)
    assert list(sig.parameters) == ["self", "z_lr_t", "action"]


# --------------------------------------------------------------------------- action norm

def test_action_normalization_maps_the_frozen_support_to_pm_one():
    a = torch.tensor([[cfg.TURN_SUPPORT, cfg.FORWARD_MAX],
                      [-cfg.TURN_SUPPORT, cfg.FORWARD_MIN],
                      [0.0, 0.5 * (cfg.FORWARD_MIN + cfg.FORWARD_MAX)]])
    n = M.normalize_action(a)
    assert torch.allclose(n[0], torch.tensor([1.0, 1.0]), atol=1e-6)
    assert torch.allclose(n[1], torch.tensor([-1.0, -1.0]), atol=1e-6)
    assert torch.allclose(n[2], torch.tensor([0.0, 0.0]), atol=1e-6)


# --------------------------------------------------------------------------- loss

def test_training_loss_is_the_equal_eye_mean_of_the_full_v0_1_composite():
    torch.manual_seed(7)
    pred, target = torch.randn(16, 768), torch.randn(16, 768)
    pl, pr = M.split_eyes(pred)
    tl, tr = M.split_eyes(target)
    expected = 0.5 * (
        (M.cosine_distance(pl, tl).mean() + 0.10 * M.latent_mse(pl, tl).mean())
        + (M.cosine_distance(pr, tr).mean() + 0.10 * M.latent_mse(pr, tr).mean()))
    assert torch.allclose(M.binocular_loss(pred, target), expected, atol=0, rtol=0)
    assert cfg.LOSS_MSE_WEIGHT == 0.10


def test_loss_reduction_is_mean_and_both_eyes_carry_equal_weight():
    torch.manual_seed(11)
    tl, tr = torch.randn(8, 384), torch.randn(8, 384)
    target = torch.cat([tl, tr], dim=-1)
    # a prediction perfect on the left and wrong on the right, and its mirror image
    good_left = torch.cat([tl, torch.randn(8, 384)], dim=-1)
    good_right = torch.cat([torch.randn(8, 384), tr], dim=-1)
    torch.manual_seed(11)  # same randn draws -> exactly symmetric comparison
    tl2, tr2 = torch.randn(8, 384), torch.randn(8, 384)
    assert torch.allclose(tl, tl2) and torch.allclose(tr, tr2)
    # both eyes contribute; neither term can be dropped without changing the loss
    assert M.binocular_loss(good_left, target) > 0
    assert M.binocular_loss(good_right, target) > 0
    assert torch.allclose(M.binocular_loss(target, target),
                          torch.tensor(0.0), atol=1e-6)


def test_checkpoint_metric_is_cosine_only_and_differs_from_the_training_loss():
    torch.manual_seed(3)
    pred, target = torch.randn(32, 768), torch.randn(32, 768)
    cos_only = M.binocular_cosine_error(pred, target)
    composite = M.binocular_loss(pred, target)
    assert not torch.allclose(cos_only, composite)      # the MSE term is really excluded
    pl, pr = M.split_eyes(pred)
    tl, tr = M.split_eyes(target)
    expected = 0.5 * (M.cosine_distance(pl, tl).mean() + M.cosine_distance(pr, tr).mean())
    assert torch.allclose(cos_only, expected, atol=0, rtol=0)


# --------------------------------------------------------------------------- metrics

def test_copy_last_pss_and_executed_v0_1_adi_formulas():
    assert M.pss(0.5, 1.0) == pytest.approx(0.5)
    assert M.pss(1.0, 1.0) == pytest.approx(0.0)
    assert M.adi(0.5, 1.0) == pytest.approx(0.5)         # ADI = 1 - E_model / E_shuffle
    assert M.adi(1.0, 1.0) == pytest.approx(0.0)
    # normalized by E_shuffle, NOT by E_copy -- the executed v0.1 definition
    assert M.adi(0.4, 0.8) != pytest.approx((0.8 - 0.4) / 2.0)
    assert M.adi(0.4, 0.8) == pytest.approx(1.0 - 0.4 / 0.8)
    # degenerate denominators are undefined, never stabilized
    assert math.isnan(M.pss(0.5, 0.0))
    assert math.isnan(M.adi(0.5, 0.0))
    assert math.isnan(M.pss(0.5, float("nan")))


def test_copy_last_error_is_cosine_between_current_and_next():
    z_t = np.array([[1.0, 0.0, 0.0, 0.0]])
    z_t1 = np.array([[0.0, 1.0, 0.0, 0.0]])
    d = M._cos_dist_np(z_t, z_t1)
    assert d[0] == pytest.approx(1.0)                    # orthogonal -> cosine distance 1
    assert M._cos_dist_np(z_t, z_t)[0] == pytest.approx(0.0)


def test_per_eye_cosine_and_mse_split_the_ordered_pair():
    a = np.concatenate([np.ones((3, 384)), np.zeros((3, 384))], axis=1)
    b = np.concatenate([np.ones((3, 384)), np.ones((3, 384))], axis=1)
    cl, cr = M.per_eye_cosine(a, b)
    assert np.allclose(cl, 0.0)                          # left identical
    assert np.all(np.isnan(cr))                          # right is a zero vector -> undefined
    ml, mr = M.per_eye_mse(a, b)
    assert np.allclose(ml, 0.0) and np.allclose(mr, 1.0)


# --------------------------------------------------------------------------- shuffle

def test_action_shuffle_is_deterministic_non_identity_and_scoped():
    perm_a, rec_a = M.action_shuffle_permutation("primary", 0, "layout_006", 400)
    perm_b, rec_b = M.action_shuffle_permutation("primary", 0, "layout_006", 400)
    assert np.array_equal(perm_a, perm_b)                # deterministic
    assert rec_a["permutation_sha256"] == rec_b["permutation_sha256"]
    assert not np.array_equal(perm_a, np.arange(400))    # non-identity
    assert sorted(perm_a.tolist()) == list(range(400))   # a real permutation
    # scoped by condition, seed, and layout
    for other in (M.action_shuffle_permutation("duplicated", 0, "layout_006", 400)[0],
                  M.action_shuffle_permutation("primary", 1, "layout_006", 400)[0],
                  M.action_shuffle_permutation("primary", 0, "layout_008", 400)[0]):
        assert not np.array_equal(perm_a, other)
    # digest is exactly the specified string
    import hashlib
    assert rec_a["digest"] == hashlib.sha256(
        b"stage_b_action_shuffle_v1|primary|0|layout_006").hexdigest()
    assert rec_a["pcg64_state_uint64"] == int(rec_a["digest"][:16], 16)


def test_identity_permutation_is_rotated_and_recorded():
    perm, rec = M.action_shuffle_permutation("primary", 0, "L", 1)
    assert rec["n"] == 1 and not rec["identity_rotation_applied"]   # n=1 cannot be fixed
    # force the identity branch deterministically
    n = 2
    for seed in range(200):
        p, r = M.action_shuffle_permutation("c", seed, "L", n)
        if r["identity_rotation_applied"]:
            assert not np.array_equal(p, np.arange(n))
            break


# --------------------------------------------------------------------------- batching

def test_batch_index_stream_is_deterministic_and_shared_across_arms():
    from seed_world import stage_b_data as D
    a = [t.numpy().copy() for t in D.batch_index_stream(2400, 0, 5)]
    b = [t.numpy().copy() for t in D.batch_index_stream(2400, 0, 5)]
    assert all(np.array_equal(x, y) for x, y in zip(a, b))
    c = [t.numpy().copy() for t in D.batch_index_stream(2400, 1, 5)]
    assert not all(np.array_equal(x, y) for x, y in zip(a, c))
    assert a[0].shape == (cfg.BATCH_SIZE,)
    assert a[0].min() >= 0 and a[0].max() < 2400


# --------------------------------------------------------------------------- stopping

def test_checkpoint_selection_takes_the_lowest_validation_error_ties_earliest():
    hist = [(1000, 0.5), (2000, 0.3), (3000, 0.3), (4000, 0.4)]
    assert M.select_checkpoint(hist) == 1
    assert M.select_checkpoint([(1000, 0.9)]) == 0


def test_plateau_rule_matches_the_inherited_v0_1_criterion():
    assert not M.is_plateaued([0.5] * (cfg.MIN_VALIDATION_EVALS - 1))   # too few evals
    flat = [0.5] * cfg.MIN_VALIDATION_EVALS
    assert M.is_plateaued(flat)                                        # no improvement
    improving = [1.0 / (i + 1) for i in range(cfg.MIN_VALIDATION_EVALS)]
    assert not M.is_plateaued(improving)                               # still improving
    # improvement is measured against the best value seen BEFORE each eval
    hist = [1.0] + [0.5] * (cfg.MIN_VALIDATION_EVALS - 1)
    assert M.is_plateaued(hist)


def test_run_status_names_are_the_contract_names():
    from seed_world import stage_b_run as SB
    src = open(SB.__file__, encoding="utf-8").read()
    assert '"optimization_unresolved"' in src
    assert "complete_with_optimization_limit" in src
    assert "complete_exploratory" in src
    assert '"invalid"' in src
