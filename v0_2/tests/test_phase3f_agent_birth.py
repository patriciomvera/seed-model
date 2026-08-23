"""The agent's birth is a function of its registered seed, and nothing else.

Until 2026-08-23 it was not. ``build_agent`` constructed the integrator *before* any
``torch.manual_seed`` call, so the GRU cell drew from whatever ambient global torch RNG state
the process happened to have reached. The predictor and value head seeded explicitly and were
already reproducible; the integrator was not, and because the integrator shapes every belief,
its drift carried into every downstream hash. Two identical calls in one process produced two
different organisms, and a fresh process produced a third.

These tests pin the property from every direction it can fail: repetition, ambient state,
construction order, process boundaries, and the caller's own stream. They deliberately do
**not** pin the resulting hash values to the historical local probe's — that organism was a
one-off draw from ambient state and cannot be reconstructed, and searching for a seed that
reproduced it would be fitting the initialisation to a result.
"""

from __future__ import annotations

import subprocess
import sys
import textwrap

import pytest
import torch

from seed_world import phase3f_agent as HAG
from seed_world import phase3f_config as p3f
from seed_world import phase3f_energy_agent as AG
from seed_world import phase3f_energy_config as cfg
from seed_world import phase3f_integrator as IN

CONDITIONS = (cfg.CONDITION_TWO_EYE, cfg.CONDITION_SINGLE_EYE,
              cfg.CONDITION_STATELESS_TWO_EYE)


def _hash(module) -> str:
    from seed_world.stage_b_model import state_dict_sha256
    return state_dict_sha256(module.state_dict())


# ---------------------------------------------------------------------------
# Repeated construction.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("condition", CONDITIONS)
def test_repeated_construction_is_identical(condition):
    a = _hash(IN.build_integrator(condition, seed=7))
    b = _hash(IN.build_integrator(condition, seed=7))
    c = _hash(IN.build_integrator(condition, seed=7))
    assert a == b == c


@pytest.mark.parametrize("condition", CONDITIONS)
def test_an_unseeded_construction_is_still_reproducible(condition):
    """No caller may fall back to ambient state, so the default is a constant."""
    assert _hash(IN.build_integrator(condition)) == _hash(IN.build_integrator(condition))
    assert _hash(IN.build_integrator(condition)) == \
        _hash(IN.build_integrator(condition, seed=IN.DEFAULT_INTEGRATOR_SEED))


def test_repeated_agents_are_identical():
    a = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()
    b = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()
    assert a == b


# ---------------------------------------------------------------------------
# Ambient RNG state, and construction order.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("condition", CONDITIONS)
def test_ambient_rng_state_cannot_reach_the_integrator(condition):
    torch.manual_seed(1)
    a = _hash(IN.build_integrator(condition, seed=3))
    torch.manual_seed(999_999)
    b = _hash(IN.build_integrator(condition, seed=3))
    _ = torch.randn(10_000)
    c = _hash(IN.build_integrator(condition, seed=3))
    assert a == b == c, "the integrator still reads ambient global RNG"


def test_ambient_rng_state_cannot_reach_the_agent():
    torch.manual_seed(1)
    a = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()
    torch.manual_seed(4242)
    b = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()
    _ = torch.randn(50_000)
    c = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()
    assert a == b == c


def test_construction_order_does_not_change_any_agent():
    """Building other agents first must not shift the one built last."""
    solo = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()

    AG.build_agent(cfg.CONDITION_SINGLE_EYE, 3)
    AG.build_agent(cfg.CONDITION_STATELESS_TWO_EYE, 1)
    AG.build_agent(cfg.CONDITION_TWO_EYE, 2)
    after = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()
    assert solo == after

    # And the reverse order reaches the same three organisms.
    forward = [AG.build_agent(c, 0).state_hashes() for c in CONDITIONS]
    backward = [AG.build_agent(c, 0).state_hashes() for c in reversed(CONDITIONS)]
    assert forward == list(reversed(backward))


# ---------------------------------------------------------------------------
# The caller's own stream.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("condition", CONDITIONS)
def test_construction_does_not_alter_the_callers_rng_state(condition):
    before = torch.get_rng_state().clone()
    IN.build_integrator(condition, seed=11)
    assert torch.equal(torch.get_rng_state(), before), \
        "building an integrator shifted the caller's stream"


def test_the_stream_after_construction_yields_the_same_draws():
    """Stated as a consequence, because that is what downstream code would notice."""
    torch.manual_seed(5)
    expected = torch.randn(8)

    torch.manual_seed(5)
    IN.build_integrator(cfg.CONDITION_TWO_EYE, seed=11)
    assert torch.equal(torch.randn(8), expected)


def test_the_predictor_and_value_head_keep_their_established_seeding():
    """They were already deterministic; this correction must not disturb them.

    Their recorded initial hashes in the committed original local probe are the check, so
    "unchanged" is measured against a committed artifact rather than against a rerun.
    """
    import json
    import os
    from seed_world import phase3f_energy_run as RUN
    from seed_world import phase3f_artifacts as ART

    original = ART.read(os.path.join(RUN.original_probe_dir(), RUN.RESULT_FILE))
    start = original["content"]["conditions"][cfg.CONDITION_TWO_EYE]["state_hashes"]["start"]
    fresh = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()

    assert fresh["forward_model"] == start["forward_model"] == \
        "af10d9980a7bc093e62a2a8474a583ccadabb91784a890335df382b653df8da1"
    assert fresh["value"] == start["value"] == \
        "543448857138d798786b6e2901f7283f0bf22e9441386b597dfdfc9277ae68e0"
    # The integrator is a new, reproducible organism. The historical one was a one-off draw
    # from ambient state and is deliberately not reconstructed.
    assert fresh["integrator"] != start["integrator"]
    assert json.dumps(fresh)  # scalars only, serializable


# ---------------------------------------------------------------------------
# Across process boundaries.
# ---------------------------------------------------------------------------

_CHILD = textwrap.dedent("""
    import sys
    sys.path.insert(0, sys.argv[1])
    import torch
    if sys.argv[2] != "none":
        torch.manual_seed(int(sys.argv[2]))
        _ = torch.randn(int(sys.argv[2]) % 977)
    from seed_world import phase3f_energy_agent as AG
    from seed_world import phase3f_energy_config as cfg
    h = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()
    print(h["integrator"], h["forward_model"], h["value"])
""")


def _child(root, ambient):
    out = subprocess.run([sys.executable, "-c", _CHILD, root, str(ambient)],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def test_fresh_processes_agree_with_each_other_and_with_this_one(tmp_path):
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    here = AG.build_agent(cfg.CONDITION_TWO_EYE, 0).state_hashes()
    mine = f"{here['integrator']} {here['forward_model']} {here['value']}"

    results = {_child(root, ambient) for ambient in ("none", 1, 12345)}
    assert len(results) == 1, f"processes disagreed: {results}"
    assert results.pop() == mine, "a fresh process disagreed with this one"


# ---------------------------------------------------------------------------
# The distribution and the architecture are untouched.
# ---------------------------------------------------------------------------

def test_the_architecture_and_parameter_counts_are_unchanged():
    """The 2026-08-17 capacity matching is carried through the correction untouched."""
    counts = {c: IN.build_integrator(c).parameter_count() for c in CONDITIONS}
    dims = {c: IN.build_integrator(c).belief_dim for c in CONDITIONS}
    assert counts == {cfg.CONDITION_TWO_EYE: 791_040,
                      cfg.CONDITION_SINGLE_EYE: 790_128,
                      cfg.CONDITION_STATELESS_TWO_EYE: 790_528}
    assert dims == {cfg.CONDITION_TWO_EYE: 256,
                    cfg.CONDITION_SINGLE_EYE: 354,
                    cfg.CONDITION_STATELESS_TWO_EYE: 256}
    two = IN.build_integrator(cfg.CONDITION_TWO_EYE)
    assert isinstance(two.cell, torch.nn.GRUCell)
    assert two.recurrent is True


def test_the_initialisation_distribution_is_the_modules_own():
    """A GRUCell's own reset_parameters draws U(-1/sqrt(h), 1/sqrt(h)); nothing overrides it."""
    import math
    module = IN.build_integrator(cfg.CONDITION_TWO_EYE, seed=0)
    bound = 1.0 / math.sqrt(256)
    for name, p in module.named_parameters():
        assert float(p.detach().min()) >= -bound - 1e-6, name
        assert float(p.detach().max()) <= bound + 1e-6, name
    # A different seed is a different draw from the same distribution, not a different one.
    other = IN.build_integrator(cfg.CONDITION_TWO_EYE, seed=1)
    assert _hash(other) != _hash(module)
    for p, q in zip(module.parameters(), other.parameters()):
        assert p.shape == q.shape


def test_the_retired_condition_is_still_refused():
    for retired in p3f.RETIRED_CONDITIONS:
        with pytest.raises(IN.IntegratorError, match="retired"):
            IN.build_integrator(retired)
        with pytest.raises(IN.IntegratorError, match="retired"):
            IN.build_integrator(retired, seed=0)


def test_the_historical_agent_path_is_deterministic_too():
    """The superseded path shares the integrator module and inherits the correction."""
    a = HAG.build_agent(p3f.CONDITION_HUNGER_TWO_EYE, 0)
    b = HAG.build_agent(p3f.CONDITION_HUNGER_TWO_EYE, 0)
    assert a.state_hashes() == b.state_hashes()
    torch.manual_seed(31337)
    c = HAG.build_agent(p3f.CONDITION_HUNGER_TWO_EYE, 0)
    assert a.state_hashes() == c.state_hashes()


def test_no_scientific_parameter_moved():
    assert cfg.settings_sha256() == \
        "5c4275b15f591d77843f4d7cd385e592d85c9c3a61e7ca995fafdf0ce9177c97"
