"""Stage B inheritance tests — the ported v0.1 values must still match their sources.

``v0_2`` is self-contained and never imports ``experiment/``, so the executable v0.1 values
are *ported* into ``stage_b_config``. These tests re-read the frozen v0.1 sources (by parsing
them, not importing them) and fail if a ported constant, formula, or mechanic ever drifts
from the code that produced the final v0.1 result.
"""

import ast
import os

import pytest

from seed_world import stage_b_config as cfg

_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_V0_1 = os.path.join(_REPO, "experiment", "seed_world")
_PREDICTOR = os.path.join(_V0_1, "predictor.py")
_PRED_CFG = os.path.join(_V0_1, "predictor_config.py")
_TRAINER = os.path.join(_V0_1, "train_predictor.py")


def _literals(path):
    """Module-level ``NAME: type = <literal>`` / ``NAME = <literal>`` assignments."""
    tree = ast.parse(open(path, encoding="utf-8").read())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            target, value = node.target.id, node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1 \
                and isinstance(node.targets[0], ast.Name):
            target, value = node.targets[0].id, node.value
        else:
            continue
        try:
            out[target] = ast.literal_eval(value)
        except (ValueError, TypeError, SyntaxError):
            pass
    return out


def _source_of(path, name):
    tree = ast.parse(open(path, encoding="utf-8").read())
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name == name:
            return ast.unparse(node)
    raise AssertionError(f"{name} not found in {path}")


@pytest.fixture(scope="module")
def v01():
    if not os.path.isfile(_PRED_CFG):
        pytest.skip("v0.1 reference tree unavailable")
    return _literals(_PRED_CFG)


# --------------------------------------------------------------------------- constants

def test_architecture_constants_match_executable_v0_1(v01):
    assert cfg.ACTION_ENCODER_HIDDEN == v01["ACTION_ENCODER_HIDDEN"] == 32
    assert cfg.TRUNK_HIDDEN == v01["TRUNK_HIDDEN"] == 512
    assert cfg.ACTION_DIM == v01["ACTION_DIM"] == 2
    assert cfg.LATENT_DIM_PER_EYE == v01["LATENT_DIM"] == 384


def test_optimizer_and_budget_constants_match_executable_v0_1(v01):
    assert cfg.LEARNING_RATE == v01["LEARNING_RATE"]
    assert cfg.WEIGHT_DECAY == v01["WEIGHT_DECAY"]
    assert cfg.BATCH_SIZE == v01["BATCH_SIZE"]
    assert cfg.GRAD_CLIP_NORM == v01["GRAD_CLIP_NORM"]
    assert cfg.MAX_OPTIMIZER_STEPS == v01["MAX_OPTIMIZER_STEPS"]
    assert cfg.VALIDATION_INTERVAL_STEPS == v01["VALIDATION_INTERVAL_STEPS"]
    assert cfg.MIN_VALIDATION_EVALS == v01["MIN_VALIDATION_EVALS"]
    assert cfg.PLATEAU_WINDOW == v01["PLATEAU_WINDOW"]
    assert cfg.PLATEAU_REL_IMPROVEMENT == v01["PLATEAU_REL_IMPROVEMENT"]


def test_loss_weight_is_the_complete_executable_composite(v01):
    """v0.1 trains on cosine + 0.10*MSE; the MSE term must not be silently dropped."""
    assert cfg.LOSS_MSE_WEIGHT == v01["LOSS_MSE_WEIGHT"] == 0.10
    src = _source_of(_PREDICTOR, "predictor_loss")
    assert "cosine_distance" in src and "latent_mse" in src and "LOSS_MSE_WEIGHT" in src
    assert cfg.loss_definition()["mse_weight"] == 0.10
    assert "0.10*MSE" in cfg.loss_definition()["training_loss"].replace(" ", "")


def test_optimizer_family_is_adamw_in_executable_v0_1():
    src = _source_of(_TRAINER, "train_one_seed")
    assert "torch.optim.AdamW" in src
    assert cfg.OPTIMIZER == "AdamW"
    assert "clip_grad_norm_" in src
    # batching: randint with replacement from a seed-controlled generator
    assert "torch.randint" in src and "generator=gen" in src


def test_action_support_matches_the_v0_2_policy_that_generated_the_corpus():
    from seed_world import policy
    assert cfg.MAX_TURN_DEG == policy.MAX_TURN_DEG == 20.0
    assert cfg.FORWARD_MIN == policy.MIN_FORWARD == 0.2
    assert cfg.FORWARD_MAX == policy.MAX_FORWARD == 0.6
    # ... and the v0.1 instinct values the v0.1 normalization was built from
    inst = _literals(os.path.join(_V0_1, "instinct.py"))
    assert (inst["MAX_TURN_DEG"], inst["MIN_FORWARD"], inst["MAX_FORWARD"]) == \
        (cfg.MAX_TURN_DEG, cfg.FORWARD_MIN, cfg.FORWARD_MAX)


# --------------------------------------------------------------------------- formulas

def test_adi_preserves_the_executed_v0_1_formula_not_the_planned_one():
    """Executable v0.1 normalizes ADI by E_shuffle, not by E_copy. Preserve that."""
    src = _source_of(_PREDICTOR, "adi")
    assert "1.0 - e_true_action / e_action_shuffle" in src.replace("  ", " ")
    from seed_world import stage_b_model as M
    # numerically identical to the v0.1 function on the same inputs
    assert M.adi(0.4, 0.8) == pytest.approx(1.0 - 0.4 / 0.8)
    # and NOT the (E_shuffle - E_model)/E_copy variant
    assert M.adi(0.4, 0.8) != pytest.approx((0.8 - 0.4) / 1.0)
    assert "E_shuffle" in cfg.loss_definition()["adi"]


def test_pss_preserves_the_executed_v0_1_formula():
    src = _source_of(_PREDICTOR, "pss")
    assert "1.0 - e_model / e_copy" in src.replace("  ", " ")
    from seed_world import stage_b_model as M
    assert M.pss(0.4, 0.8) == pytest.approx(1.0 - 0.4 / 0.8)


def test_checkpoint_metric_is_cosine_only_in_executable_v0_1():
    """v0.1 selects and stops on validation COSINE error, not on the composite loss."""
    src = _source_of(_TRAINER, "_val_cosine_error")
    assert "cosine_distance" in src
    assert "latent_mse" not in src and "predictor_loss" not in src
    assert "COSINE" in cfg.loss_definition()["checkpoint_and_plateau_metric"].upper()


def test_plateau_and_selection_are_ported_verbatim():
    from seed_world import stage_b_model as M
    for name in ("is_plateaued", "select_checkpoint"):
        v01_src = _source_of(_PREDICTOR, name)
        v02_src = ast.unparse(ast.parse(
            "".join(__import__("inspect").getsource(getattr(M, name)))))
        # compare the executable bodies, ignoring docstrings and comments
        def body(src):
            fn = ast.parse(src).body[0]
            stmts = fn.body[1:] if (isinstance(fn.body[0], ast.Expr)
                                    and isinstance(fn.body[0].value, ast.Constant)) \
                else fn.body
            return ast.unparse(ast.Module(body=stmts, type_ignores=[]))
        assert body(v01_src) == body(v02_src), f"{name} drifted from v0.1"


def test_cosine_distance_and_mse_are_ported_verbatim():
    from seed_world import stage_b_model as M
    import inspect
    for name in ("cosine_distance", "latent_mse", "_cos_dist_np"):
        v01_src = _source_of(_PREDICTOR, name)
        v02_src = inspect.getsource(getattr(M, name))

        def body(src):
            fn = ast.parse(src).body[0]
            stmts = fn.body[1:] if (isinstance(fn.body[0], ast.Expr)
                                    and isinstance(fn.body[0].value, ast.Constant)) \
                else fn.body
            return ast.unparse(ast.Module(body=stmts, type_ignores=[]))
        assert body(v01_src) == body(v02_src), f"{name} drifted from v0.1"


def test_model_topology_matches_v0_1_except_for_the_latent_width():
    v01_src = _source_of(_PREDICTOR, "ResidualActionForwardModel")
    for fragment in ("nn.Linear(cfg.ACTION_DIM, h), nn.GELU()",
                     "nn.Linear(self.latent_dim + h, t), nn.GELU(), nn.LayerNorm(t)",
                     "nn.Linear(t, t), nn.GELU(), nn.LayerNorm(t)",
                     "nn.Linear(t, self.latent_dim)"):
        assert fragment.replace(" ", "") in v01_src.replace(" ", ""), fragment
    import inspect
    from seed_world import stage_b_model as M
    v02_src = inspect.getsource(M.BinocularResidualActionForwardModel)
    for fragment in ("nn.Linear(cfg.ACTION_DIM, h), nn.GELU()",
                     "nn.Linear(self.latent_dim + h, t), nn.GELU(), nn.LayerNorm(t)",
                     "nn.Linear(t, t), nn.GELU(), nn.LayerNorm(t)",
                     "nn.Linear(t, self.latent_dim)"):
        assert fragment.replace(" ", "") in v02_src.replace(" ", ""), fragment


def test_seed_list_is_the_stage_b_contract_list_not_the_v0_1_list(v01):
    assert cfg.STAGE_B_SEEDS == (0, 1, 2)
    assert tuple(v01["TRAINING_SEEDS"]) == (0, 1, 2, 3, 4)   # v0.1 used five
