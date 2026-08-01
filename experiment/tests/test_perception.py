"""Tests for seed_world.perception: render layer + encoder seam.

Covers the render layer (shape/dtype, near vs far contrast, mapping
monotonicity, ray ordering not mirrored) and the encoder seam (declared
embedding_dim respected, encoders swap without changing the pipeline signature).
"""

import os
import sys

import numpy as np
import pytest

from seed_world.perception import (
    DEFAULT_MAPPING,
    Encoder,
    HorizonRenderer,
    MAPPINGS,
    PerceptEmbedding,
    StubEncoder,
    DINOv2Encoder,
    distance_to_nearness,
    perceive_embedding,
)
from seed_world.world import (
    Agent,
    Percept,
    Sensor,
    World,
    perceive,
    square,
)

R = 30.0  # render reference distance used across render-layer tests


def make_percept(distances) -> Percept:
    """Build a minimal Percept from a raw distance vector (aux fields are dummy)."""
    d = np.asarray(distances, dtype=float)
    n = d.shape[0]
    return Percept(
        distances=d,
        ray_angles=np.zeros(n),
        hit_mask=np.ones(n, dtype=bool),
        hit_points=np.zeros((n, 2)),
    )


# --------------------------------------------------------------------------
# Render layer
# --------------------------------------------------------------------------

def test_render_output_shape_and_dtype():
    r = HorizonRenderer(height=48, width=160, render_range=R)
    img = r.render(make_percept(np.full(64, 10.0)))
    assert img.shape == (48, 160)
    assert img.dtype == np.float32
    assert img.min() >= 0.0 and img.max() <= 1.0


def test_near_object_thicker_and_more_opaque_than_far_wall():
    """A near band carries more 'ink' (thickness x opacity) than a far one."""
    r = HorizonRenderer(height=64, width=128, render_range=R, mapping="log")
    # Left half of the FOV near (distance 3), right half far (distance 28).
    # distances[0] = agent's right, so index 0..31 = right, 32..63 = left.
    d = np.empty(64)
    d[:32] = 28.0   # agent's right -> far
    d[32:] = 3.0    # agent's left  -> near
    img = r.render(make_percept(d))

    left_ink = img[:, : img.shape[1] // 2].sum()
    right_ink = img[:, img.shape[1] // 2 :].sum()
    # Near is on the agent's left -> left image half must carry more ink.
    assert left_ink > right_ink * 1.5

    # And peak column intensity is higher for the near side.
    assert img[:, : img.shape[1] // 2].max() > img[:, img.shape[1] // 2 :].max()


@pytest.mark.parametrize("mapping", MAPPINGS)
def test_mapping_is_monotonic_decreasing(mapping):
    d = np.linspace(0.0, R, 50)
    n = distance_to_nearness(d, render_range=R, mapping=mapping)
    assert np.all(np.diff(n) <= 1e-9)          # never increases with distance
    assert n[0] == pytest.approx(1.0, abs=1e-6)  # nearest -> 1
    assert np.all((n >= 0.0) & (n <= 1.0))


def test_log_mapping_compresses_far_expands_near():
    """Default (log): a near gap produces a bigger nearness change than a far gap."""
    near = distance_to_nearness(np.array([2.0, 4.0]), render_range=R, mapping="log")
    far = distance_to_nearness(np.array([R - 4.0, R - 2.0]), render_range=R, mapping="log")
    near_gap = abs(near[0] - near[1])
    far_gap = abs(far[0] - far[1])
    assert near_gap > far_gap


def test_ray_ordering_not_mirrored():
    """A near feature on the agent's RIGHT must render on the image's RIGHT."""
    r = HorizonRenderer(height=32, width=96, render_range=R, mapping="log")
    w = r.width

    # Near only on the agent's right: distances[0] is the rightmost ray.
    d_right = np.full(64, 28.0)
    d_right[:8] = 2.0
    img_right = r.render(make_percept(d_right))
    assert img_right[:, w // 2 :].sum() > img_right[:, : w // 2].sum()

    # Near only on the agent's left: distances[-1] is the leftmost ray.
    d_left = np.full(64, 28.0)
    d_left[-8:] = 2.0
    img_left = r.render(make_percept(d_left))
    assert img_left[:, : w // 2].sum() > img_left[:, w // 2 :].sum()


def test_no_hit_renders_faint():
    """A no-hit distance (>= render_range) maps to near-zero ink."""
    r = HorizonRenderer(height=32, width=64, render_range=R)
    img = r.render(make_percept(np.full(64, 1000.0)))  # sentinel-scale distances
    # Only the min-opacity/min-thickness floor should show -> very little ink.
    assert img.mean() < 0.05


def test_render_layer_imports_no_torch():
    """The render/stub path must not pull in torch (heavy ML dep stays out).

    Checked in a FRESH subprocess: the in-process ``sys.modules`` is polluted by other test
    modules that legitimately use torch (the predictor), so isolation is required to assert
    the property that actually matters — importing/using the render layer imports no torch.

    The child inherits neither ``conftest.py``'s ``sys.path`` insertion nor a useful cwd, so
    ``experiment/`` is passed explicitly via ``PYTHONPATH``. Without it the child fails with
    ``ModuleNotFoundError: seed_world`` whenever pytest is invoked from the repository root —
    an infrastructure failure that says nothing about the render/torch boundary this test
    exists to protect.
    """
    import os
    import pathlib
    import subprocess

    experiment_dir = str(pathlib.Path(__file__).resolve().parents[1])
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [experiment_dir] + ([env["PYTHONPATH"]] if env.get("PYTHONPATH") else []))
    code = (
        "import sys, numpy as np\n"
        "from seed_world.perception import HorizonRenderer, StubEncoder\n"
        "from seed_world.world import Agent, World, perceive, Sensor\n"
        "p = perceive(World(20, 20), Agent(5, 5, 0.0), Sensor())\n"
        "HorizonRenderer(render_range=28.0).render(p)\n"
        "StubEncoder().encode(np.zeros((16, 16), dtype=np.float32))\n"
        "assert 'torch' not in sys.modules, 'render/stub path pulled in torch'\n"
    )
    subprocess.check_call([sys.executable, "-c", code], env=env)


# --------------------------------------------------------------------------
# Encoder seam
# --------------------------------------------------------------------------

@pytest.mark.parametrize("dim", [16, 64, 384])
def test_stub_encoder_respects_declared_embedding_dim(dim):
    enc = StubEncoder(embedding_dim=dim)
    assert enc.embedding_dim == dim
    emb = enc.encode(np.random.default_rng(1).random((64, 224)).astype(np.float32))
    assert emb.shape == (dim,)
    assert emb.dtype == np.float32


def test_stub_encoder_is_deterministic_and_size_agnostic():
    enc = StubEncoder(embedding_dim=32)
    img = np.random.default_rng(3).random((50, 111)).astype(np.float32)
    e1 = enc.encode(img)
    e2 = StubEncoder(embedding_dim=32).encode(img)     # same seed -> same proj
    assert np.array_equal(e1, e2)
    # Different image size still yields the declared dim.
    assert enc.encode(np.zeros((13, 200), dtype=np.float32)).shape == (32,)


def test_stub_encoder_is_an_encoder():
    assert isinstance(StubEncoder(), Encoder)


def test_swapping_encoders_does_not_change_pipeline_signature():
    """Same perceive_embedding call works for any Encoder; output length tracks it."""
    world = World(width=20.0, height=20.0, objects=(square((14.0, 10.0), 3.0),))
    agent = Agent(x=6.0, y=10.0, heading=0.0)

    class TinyEncoder(Encoder):
        @property
        def embedding_dim(self) -> int:
            return 7

        def encode(self, image: np.ndarray) -> np.ndarray:
            return image.reshape(-1)[:7].astype(np.float32)

    for enc in (StubEncoder(embedding_dim=128), StubEncoder(embedding_dim=50),
                TinyEncoder()):
        out = perceive_embedding(world, agent, encoder=enc)
        assert isinstance(out, PerceptEmbedding)
        # Downstream reads encoder.embedding_dim, never a hardcoded size.
        assert out.embedding.shape == (enc.embedding_dim,)


def test_perceive_embedding_closes_the_loop_end_to_end():
    world = World(width=20.0, height=20.0, objects=(square((14.0, 10.0), 3.0),))
    agent = Agent(x=6.0, y=8.0, heading=0.3)
    out = perceive_embedding(world, agent)

    assert isinstance(out.percept, Percept)
    assert out.image.ndim == 2 and out.image.dtype == np.float32
    assert out.embedding.shape == (StubEncoder().embedding_dim,)
    # Auto render_range = world diagonal gives real contrast (not washed out).
    assert out.image.max() > 0.3
    assert out.image.min() < 0.2


def test_default_renderer_uses_world_diagonal_for_contrast():
    """Auto render_range must beat naively reusing the huge sensor.max_range.

    The failure of R=1000 on a small world is that DIFFERENT distances all map to
    ~1 nearness, so columns look alike -- washed out. Measure that as the spread
    of per-column peak intensity ACROSS columns (horizontal contrast).
    """
    world = World(width=20.0, height=20.0, objects=(square((14.0, 10.0), 3.0),))
    agent = Agent(x=6.0, y=10.0, heading=0.0)  # faces the square: distances vary
    auto = perceive_embedding(world, agent)  # R = diagonal ~= 28
    washed = perceive_embedding(
        world, agent,
        renderer=HorizonRenderer(render_range=Sensor().max_range),  # R = 1000
    )

    def horizontal_contrast(img):
        return float(img.max(axis=0).std())  # variation of column peaks

    assert horizontal_contrast(auto.image) > 3.0 * horizontal_contrast(washed.image)


def test_dinov2_encoder_declares_the_reference_contract():
    # The real frozen encoder (ported verbatim from the training notebook) exposes the
    # DINOv2-small CLS contract at the class level -- checkable without loading weights.
    assert issubclass(DINOv2Encoder, Encoder)
    assert DINOv2Encoder.embedding_dim == 384
    assert DINOv2Encoder.is_reference_geometry is True
    assert DINOv2Encoder.model_id == "facebook/dinov2-small"
    assert DINOv2Encoder.embedding_type == "CLS"
    assert DINOv2Encoder.frozen is True


def test_dinov2_to_pil_normalizes_grayscale_and_float_images():
    # _to_pil is pure preprocessing (no model load): a 2-D grayscale float image in [0, 1]
    # becomes a 3-channel uint8 RGB image scaled to [0, 255] -- the exact notebook transform.
    from PIL import Image
    gray = np.zeros((64, 224), dtype=np.float32)
    gray[:, 100] = 1.0                                  # a bright column in [0, 1] float
    pil = DINOv2Encoder._to_pil(gray)
    assert isinstance(pil, Image.Image) and pil.mode == "RGB"
    arr = np.asarray(pil)
    assert arr.shape == (64, 224, 3) and arr.dtype == np.uint8
    assert arr[:, 100, :].max() == 255                  # 1.0 float scaled to 255
    assert int(arr[:, 0, :].max()) == 0


# Real-weight integration check (downloads facebook/dinov2-small). Opt-in so the suite stays
# hermetic/fast; the equivalence + param_sha256 identity were verified out-of-band.
@pytest.mark.skipif(os.environ.get("SWM_RUN_DINOV2") != "1",
                    reason="downloads real DINOv2 weights; set SWM_RUN_DINOV2=1 to run")
def test_dinov2_encoder_encodes_384d_and_matches_recorded_param_sha256():
    import hashlib
    enc = DINOv2Encoder(device="cpu")
    emb = enc.encode(np.zeros((64, 224), dtype=np.float32))
    assert emb.shape == (384,) and emb.dtype == np.float32 and np.isfinite(emb).all()
    h = hashlib.sha256()
    for p in enc.parameters():
        h.update(p.detach().cpu().numpy().tobytes())
    assert h.hexdigest() == "00d67c46744d443a117fb5fd8ddbd2fef3b9430862a1b6ddb4f65bb5952409a4"


def test_renderer_rejects_bad_mapping():
    with pytest.raises(ValueError):
        HorizonRenderer(mapping="sigmoid")
