"""Tests for the final v0.1 action-conditioned predictor and its pipeline.

Local, fast, encoder-agnostic: torch runs on CPU with synthetic latents / StubEncoder. No
real DINOv2 and no full-scale training here (that is the Colab run). Covers the 28 required
checks: model shape/residual/determinism, action normalization, encoder freeze, learning,
metrics (copy-last / PSS / ADI / shuffle), split integrity, checkpoint/plateau, five-seed
orchestration, E_copy floor, action-balancing, the mechanical verdict, and the test-lock
guards.
"""

import json
import math
import os
import tempfile

import numpy as np
import pytest
import torch

from seed_world import predictor as P
from seed_world import predictor_config as cfg
from seed_world import predictor_data as D
from seed_world import train_predictor as TP
from seed_world import evaluate_predictor as E
from seed_world.perception import Encoder, StubEncoder

LM = D.load_manifest(
    os.path.join(os.path.dirname(__file__), "..", "manifests", "layout_manifest.json"))
EM = D.load_manifest(
    os.path.join(os.path.dirname(__file__), "..", "manifests",
                 "evaluation_transition_manifest.json"))


def _synthetic_batch(n, d, seed=0):
    rng = np.random.default_rng(seed)
    z_t = rng.standard_normal((n, d)).astype(np.float32)
    turn = rng.uniform(-cfg.TURN_SUPPORT, cfg.TURN_SUPPORT, n).astype(np.float32)
    fwd = rng.uniform(cfg.FORWARD_MIN, cfg.FORWARD_MAX, n).astype(np.float32)
    actions = np.stack([turn, fwd], 1)
    return torch.tensor(z_t), torch.tensor(actions)


# 1 -----------------------------------------------------------------------
def test_01_input_output_dimensions():
    m = P.build_model(0)                      # latent 384
    z, a = _synthetic_batch(8, cfg.LATENT_DIM)
    out = m(z, a)
    assert out.shape == (8, cfg.LATENT_DIM)
    assert m.action_encoder[0].in_features == 2
    assert m.trunk[0].in_features == cfg.LATENT_DIM + cfg.ACTION_ENCODER_HIDDEN  # 416
    assert m.trunk[-1].out_features == cfg.LATENT_DIM


# 2 -----------------------------------------------------------------------
def test_02_residual_output_construction():
    m = P.build_model(1, latent_dim=16)
    z, a = _synthetic_batch(5, 16, seed=2)
    with torch.no_grad():
        enc_a = m.action_encoder(P.normalize_action(a))
        delta = m.trunk(torch.cat([z, enc_a], dim=-1))
        pred = m(z, a)
    assert torch.allclose(pred, z + delta, atol=1e-6)


# 3 -----------------------------------------------------------------------
def test_03_deterministic_initialization_by_seed():
    a1 = [p.detach().clone() for p in P.build_model(7).parameters()]
    a2 = [p.detach().clone() for p in P.build_model(7).parameters()]
    b = [p.detach().clone() for p in P.build_model(8).parameters()]
    assert all(torch.equal(x, y) for x, y in zip(a1, a2))
    assert not all(torch.equal(x, y) for x, y in zip(a1, b))


# 4 -----------------------------------------------------------------------
def test_04_action_normalization_boundaries():
    a = torch.tensor([[cfg.TURN_SUPPORT, cfg.FORWARD_MAX],
                      [-cfg.TURN_SUPPORT, cfg.FORWARD_MIN],
                      [0.0, cfg.FORWARD_MID]])
    n = P.normalize_action(a)
    assert n[0, 0] == pytest.approx(1.0) and n[0, 1] == pytest.approx(1.0)
    assert n[1, 0] == pytest.approx(-1.0) and n[1, 1] == pytest.approx(-1.0)
    assert n[2, 0] == pytest.approx(0.0) and n[2, 1] == pytest.approx(0.0)
    assert torch.allclose(P.neutral_normalized_action(3), torch.zeros(3, 2))


# 5 -----------------------------------------------------------------------
class _GradEncoder(Encoder):
    def __init__(self):
        self._p = torch.nn.Parameter(torch.zeros(2))   # requires_grad True
    def parameters(self):
        return [self._p]
    @property
    def embedding_dim(self):
        return 4
    def encode(self, image):
        return np.zeros(4, dtype=np.float32)


def test_05_encoder_frozen_before_and_after_optimization():
    enc = StubEncoder(embedding_dim=16)
    rec0 = P.assert_encoder_frozen(enc)
    assert rec0["trainable_params"] == 0
    proj_before = enc._proj.copy()
    # a predictor optimization step never sees the encoder (cached latents only)
    m = P.build_model(0, latent_dim=16)
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3)
    z, a = _synthetic_batch(8, 16)
    P.predictor_loss(m(z, a), z).backward(); opt.step()
    assert np.array_equal(enc._proj, proj_before)       # encoder bytes unchanged
    assert P.assert_encoder_frozen(enc)["trainable_params"] == 0
    with pytest.raises(AssertionError):
        P.assert_encoder_frozen(_GradEncoder())         # a grad-carrying encoder is refused


# 6 -----------------------------------------------------------------------
def test_06_one_step_reduces_loss_on_learnable_batch():
    torch.manual_seed(0)
    d = 16
    m = P.build_model(0, latent_dim=d)
    z, a = _synthetic_batch(64, d, seed=1)
    target = z + 0.3 * P.normalize_action(a).mean(dim=1, keepdim=True)  # learnable structure
    opt = torch.optim.AdamW(m.parameters(), lr=1e-3)
    before = float(P.predictor_loss(m(z, a), target).detach())
    opt.zero_grad(); P.predictor_loss(m(z, a), target).backward(); opt.step()
    after = float(P.predictor_loss(m(z, a), target).detach())
    assert after < before


# 7 -----------------------------------------------------------------------
def test_07_overfit_tiny_batch():
    torch.manual_seed(0)
    d = 16
    m = P.build_model(0, latent_dim=d)
    z, a = _synthetic_batch(8, d, seed=3)
    rng = np.random.default_rng(5)
    target = torch.tensor(rng.standard_normal((8, d)).astype(np.float32))
    opt = torch.optim.AdamW(m.parameters(), lr=3e-3)
    before = float(P.predictor_loss(m(z, a), target).detach())
    for _ in range(400):
        opt.zero_grad(); P.predictor_loss(m(z, a), target).backward(); opt.step()
    after = float(P.predictor_loss(m(z, a), target).detach())
    assert after < 0.25 * before


# 8 -----------------------------------------------------------------------
def test_08_copy_last_calculation():
    z_t = np.array([[1.0, 0.0], [1.0, 0.0]])
    z_next = np.array([[1.0, 0.0], [0.0, 1.0]])
    e = P.copy_last_error(z_t, z_next)
    assert e[0] == pytest.approx(0.0, abs=1e-9)     # identical -> 0
    assert e[1] == pytest.approx(1.0, abs=1e-9)     # orthogonal -> 1


# 9 -----------------------------------------------------------------------
def test_09_pss_calculation():
    assert P.pss(0.5, 1.0) == pytest.approx(0.5)
    assert P.pss(0.0, 1.0) == pytest.approx(1.0)
    assert math.isnan(P.pss(0.5, 0.0))              # zero denominator -> nan


# 10 ----------------------------------------------------------------------
def test_10_adi_calculation():
    assert P.adi(0.5, 1.0) == pytest.approx(0.5)
    assert math.isnan(P.adi(0.5, 0.0))


# 11 ----------------------------------------------------------------------
def test_11_action_shuffle_determinism():
    a = np.arange(20).reshape(10, 2).astype(float)
    s1 = P.shuffle_actions(a, 42)
    s2 = P.shuffle_actions(a, 42)
    s3 = P.shuffle_actions(a, 43)
    assert np.array_equal(s1, s2)
    assert not np.array_equal(s1, s3)
    assert sorted(s1[:, 0].tolist()) == sorted(a[:, 0].tolist())   # a permutation


# 12/13/14 ----------------------------------------------------------------
def test_12_train_data_uses_only_train_layouts():
    tr = D.generate_train_replay(LM, n_per_layout=2)
    train_ids = set(D.layout_ids_by_split(LM, "train"))
    assert set(tr.layout_ids) <= train_ids
    assert len(train_ids) == 28


def test_13_validation_layouts_absent_from_training():
    tr = D.generate_train_replay(LM, n_per_layout=2)
    val_ids = set(D.layout_ids_by_split(LM, "validation"))
    assert set(tr.layout_ids).isdisjoint(val_ids)


def test_14_test_layouts_absent_from_training_and_validation():
    tr = D.generate_train_replay(LM, n_per_layout=2)
    test_ids = set(D.layout_ids_by_split(LM, "test"))
    val_ids = set(D.layout_ids_by_split(LM, "validation"))
    assert set(tr.layout_ids).isdisjoint(test_ids)
    assert val_ids.isdisjoint(test_ids)
    assert test_ids == {"layout_016", "layout_021", "layout_024",
                        "layout_028", "layout_033", "layout_039"}


# 15 ----------------------------------------------------------------------
def test_15_checkpoint_selected_by_validation_cosine_error():
    hist = [(1000, 0.5), (2000, 0.3), (3000, 0.31), (4000, 0.29), (5000, 0.40)]
    assert P.select_checkpoint(hist) == 3          # lowest error at 4000


# 16 ----------------------------------------------------------------------
def test_16_plateau_logic():
    # too few evaluations -> not plateaued
    assert P.is_plateaued([0.5] * (cfg.MIN_VALIDATION_EVALS - 1)) is False
    # long run with a big recent improvement -> not plateaued
    improving = [1.0 * (0.9 ** i) for i in range(cfg.MIN_VALIDATION_EVALS + 5)]
    assert P.is_plateaued(improving) is False
    # flat tail after enough evals -> plateaued
    flat = [0.5] * (cfg.MIN_VALIDATION_EVALS + cfg.PLATEAU_WINDOW + 2)
    assert P.is_plateaued(flat) is True


# 16b ---------------------------------------------------------------------
def test_16b_noisy_plateau_stops_against_best_baseline():
    """A genuinely-plateaued but noisy curve MUST be detected (PREREG §9.9).

    The best validation error (0.300) is established at index 16; every later evaluation
    oscillates in [0.300, 0.312] and never beats that best by >= 1%. Against the best-so-far
    baseline the last 10 evals all show < 1% improvement -> plateaued. This is deterministic
    (hand-built curve, no RNG).
    """
    descend = [0.60, 0.55, 0.50, 0.46, 0.42, 0.39, 0.37, 0.35,
               0.34, 0.33, 0.32, 0.315, 0.310, 0.305, 0.302, 0.301, 0.300]
    noisy_plateau = [0.305, 0.311, 0.301, 0.309, 0.300, 0.308, 0.302,
                     0.311, 0.300, 0.307, 0.303, 0.310, 0.301, 0.309, 0.300]
    curve = descend + noisy_plateau
    assert len(curve) >= cfg.MIN_VALIDATION_EVALS           # ~32 evals; >= 20 guard satisfied

    # The frozen (best-baseline) rule recognizes the plateau...
    assert P.is_plateaued(curve) is True

    # ...whereas the old vs-previous-eval baseline would NOT have (regression guard): at least
    # one neighbor-to-neighbor drop in the window is >= 1%, purely from noise.
    window = curve[-cfg.PLATEAU_WINDOW:]
    prev = curve[-cfg.PLATEAU_WINDOW - 1:-1]
    max_consecutive_drop = max((pr - cur) / pr for cur, pr in zip(window, prev))
    assert max_consecutive_drop >= cfg.PLATEAU_REL_IMPROVEMENT


# 16c ---------------------------------------------------------------------
def test_16c_still_improving_curve_does_not_stop():
    """A curve still improving by > 1% per eval MUST NOT be called plateaued (PREREG §9.9)."""
    improving = [0.5 * (0.985 ** i)                          # ~1.5% drop per eval, monotone
                 for i in range(cfg.MIN_VALIDATION_EVALS + cfg.PLATEAU_WINDOW + 2)]
    assert P.is_plateaued(improving) is False


# 17 ----------------------------------------------------------------------
def _synthetic_encoded(n, d, seed=0, with_bins=True):
    rng = np.random.default_rng(seed)
    z_t = rng.standard_normal((n, d))
    actions = np.stack([rng.uniform(-cfg.TURN_SUPPORT, cfg.TURN_SUPPORT, n),
                        rng.uniform(cfg.FORWARD_MIN, cfg.FORWARD_MAX, n)], 1)
    z_next = z_t + 0.1 * rng.standard_normal((n, d))
    regimes = rng.choice(cfg.REGIME_ORDER, n)
    bins = rng.choice(cfg.ACTION_BIN_LABELS, n) if with_bins else np.array([None] * n, object)
    lids = rng.choice(["layout_006", "layout_009"], n)
    return D.EncodedTransitions(z_t, z_next, actions,
                                np.asarray(regimes, object), np.asarray(bins, object),
                                np.asarray(lids, object))


def test_17_five_seed_orchestration():
    assert len(cfg.TRAINING_SEEDS) == 5
    train = _synthetic_encoded(400, 16, seed=1)
    val = _synthetic_encoded(300, 16, seed=2)
    tc = TP.TrainConfig(max_steps=20, val_interval=10, min_val_evals=1, plateau_window=1,
                        batch_size=32, seeds=(0, 1, 2))
    with tempfile.TemporaryDirectory() as d:
        res = TP.run_training(train, val, out_dir=d, encoder_prov={"class": "synthetic"},
                              layout_manifest_sha256="x", eval_manifest_sha256="y",
                              train_data_sha256="z", tc=tc, make_plots=False)
        assert len(res["content"]["seeds"]) == 3
        for f in ("predictor_experiment_manifest.json", "validation_results.json",
                  "predictor_checkpoints.json"):
            assert os.path.exists(os.path.join(d, f))
        # checkpoints exist per seed
        for s in (0, 1, 2):
            assert os.path.exists(os.path.join(d, f"checkpoint_seed{s}.pt"))


# 18 ----------------------------------------------------------------------
def test_18_train_only_ecopy_floor():
    assert cfg.ecopy_floor(0.01) == pytest.approx(max(1e-4, 0.10 * 0.01))   # = 1e-3
    assert cfg.ecopy_floor(1e-6) == pytest.approx(1e-4)                     # abs floor wins


# 19 ----------------------------------------------------------------------
def test_19_action_balanced_macro_averaging():
    # Build cells with a known PSS per (regime,bin) but UNEVEN counts, so equal-weight
    # macro-average differs from the natural (pooled) average.
    regimes, bins, e_model, e_copy = [], [], [], []
    for r in cfg.REGIME_ORDER:
        for j, b in enumerate(cfg.ACTION_BIN_LABELS):
            count = 100 if (b == "left_slow") else 10       # imbalance
            for _ in range(count):
                regimes.append(r); bins.append(b)
                e_copy.append(1.0)
                e_model.append(0.2 if b == "left_slow" else 0.8)  # PSS 0.8 vs 0.2
    out = P.cell_metrics(np.array(e_model), np.array(e_copy),
                         np.array(regimes), np.array(bins))
    for r in cfg.REGIME_ORDER:
        ab = out["action_balanced_regime_pss"][r]
        nat = out["natural_frequency_regime_pss"][r]
        # equal weight: mean of [0.8, 0.2, 0.2, 0.2, 0.2, 0.2] = 0.3
        assert ab == pytest.approx((0.8 + 0.2 * 5) / 6, abs=1e-9)
        assert nat != pytest.approx(ab, abs=1e-3)          # pooled differs under imbalance


# 20 ----------------------------------------------------------------------
def test_20_natural_frequency_is_secondary():
    enc = _synthetic_encoded(300, 16, seed=9)
    m = P.build_model(0, latent_dim=16)
    metrics = TP.evaluate_encoded(m, enc, action_shuffle_seed=1)
    assert "action_balanced_regime_pss" in metrics
    assert "natural_frequency_regime_pss" in metrics
    assert "no_action_ablation" in metrics
    # the ablation is explicitly labelled descriptive, not the gate
    assert "NOT the action-shuffle gate" in metrics["no_action_ablation"]["note"]


# 21 ----------------------------------------------------------------------
def _C(gap, ci):
    return P.RegimeContrast("c", gap, ci)


def test_21_mechanical_verdict_examples():
    supported = P.h1_verdict(gates_all_pass=True, interior_vs_near=_C(0.1, 0.02),
                             near_vs_border=_C(0.1, 0.02), n_seeds_ordering_holds=5,
                             n_seeds_total=5)
    assert supported["verdict"] == "h1_supported"

    partial = P.h1_verdict(gates_all_pass=True, interior_vs_near=_C(0.1, 0.02),
                           near_vs_border=_C(0.01, -0.02), n_seeds_ordering_holds=5,
                           n_seeds_total=5)
    assert partial["verdict"] == "h1_partially_supported"

    not_sup = P.h1_verdict(gates_all_pass=True, interior_vs_near=_C(0.0, -0.1),
                           near_vs_border=_C(-0.1, -0.2), n_seeds_ordering_holds=1,
                           n_seeds_total=5)
    assert not_sup["verdict"] == "h1_not_supported"

    incon = P.h1_verdict(gates_all_pass=False, interior_vs_near=_C(0.1, 0.02),
                         near_vs_border=_C(0.1, 0.02), n_seeds_ordering_holds=5,
                         n_seeds_total=5)
    assert incon["verdict"] == "inconclusive"

    # supported requires seed consistency too
    few_seeds = P.h1_verdict(gates_all_pass=True, interior_vs_near=_C(0.1, 0.02),
                             near_vs_border=_C(0.1, 0.02), n_seeds_ordering_holds=3,
                             n_seeds_total=5)
    assert few_seeds["verdict"] == "h1_not_supported"


# 22 ----------------------------------------------------------------------
def test_22_test_command_refuses_without_frozen_prereg(tmp_path):
    not_frozen = tmp_path / "P.md"
    not_frozen.write_text("**Status:** **NOT YET FROZEN.** later.\n", encoding="utf-8")
    with pytest.raises(E.TestLockError):
        E.guard_frozen_preregistration(str(not_frozen))
    frozen = tmp_path / "F.md"
    frozen.write_text("**Status:** **FROZEN** (2026-07-14).\n", encoding="utf-8")
    E.guard_frozen_preregistration(str(frozen))     # does not raise


# 23 ----------------------------------------------------------------------
def test_23_test_command_refuses_mismatched_manifest_hashes():
    with pytest.raises(E.TestLockError):
        E.guard_manifest_hash(LM, "deadbeef", "layout_manifest")
    E.guard_manifest_hash(LM, LM["manifest_sha256"], "layout_manifest")   # matching ok


# 24 ----------------------------------------------------------------------
def test_24_test_command_refuses_missing_ecopy_floor():
    with pytest.raises(E.TestLockError):
        E.guard_experiment_manifest({"content": {"e_copy_floor": {}}})
    good = {"content": {"e_copy_floor": {"value": 1e-3, "train_only": True}}}
    assert E.guard_experiment_manifest(good) == pytest.approx(1e-3)


# 25 ----------------------------------------------------------------------
def test_25_test_command_refuses_dirty_tree_unless_overridden():
    with pytest.raises(E.TestLockError):
        E._refuse_if_dirty(" M some_file.py\n", allow_dirty=False)
    E._refuse_if_dirty(" M some_file.py\n", allow_dirty=True)     # override ok
    E._refuse_if_dirty("", allow_dirty=False)                    # clean ok


# 26 ----------------------------------------------------------------------
def test_26_no_label_enters_predictor_inputs():
    m = P.build_model(0)
    # only 2 action scalars enter the action encoder; only z_t + encoded action enter trunk.
    assert m.action_encoder[0].in_features == 2
    assert m.trunk[0].in_features == cfg.LATENT_DIM + cfg.ACTION_ENCODER_HIDDEN
    # forward accepts exactly (z_t, action) and nothing else
    import inspect
    params = list(inspect.signature(m.forward).parameters)
    assert params == ["z_t", "action"]


# 27 ----------------------------------------------------------------------
def test_27_no_near_object_rotation_dependency():
    # No CODE-level dependency: 'near_object' / 'rotation' must not appear as identifiers
    # (Name / attribute / function / keyword). Docstrings that document the EXCLUSION are
    # fine, so we inspect the AST, not raw text.
    import ast
    import seed_world.predictor as pm
    import seed_world.predictor_data as dm
    import seed_world.train_predictor as trm
    forbidden = {"near_object", "rotation", "near_object_rotation"}
    for mod in (pm, dm, trm):
        tree = ast.parse(open(mod.__file__, encoding="utf-8").read())
        idents = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                idents.add(node.id)
            elif isinstance(node, ast.Attribute):
                idents.add(node.attr)
            elif isinstance(node, ast.keyword) and node.arg:
                idents.add(node.arg)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                idents.add(node.name)
        assert forbidden.isdisjoint(idents), f"{mod.__name__} references {forbidden & idents}"


# 28 ----------------------------------------------------------------------
def test_28_existing_world_semantics_unchanged():
    from seed_world.world import DEFAULT_FOV_DEG, DEFAULT_N_RAYS
    assert DEFAULT_FOV_DEG == 100.0 and DEFAULT_N_RAYS == 64
    from seed_world.confirmatory import WORLD_W, WORLD_H
    assert WORLD_W == 20.0 and WORLD_H == 20.0
