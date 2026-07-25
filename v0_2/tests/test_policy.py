"""Policy tests — exact v0.1 random-walk inheritance and structural isolation (§5)."""

import math
import os

import numpy as np
import pytest

from seed_world import policy


def test_action_ranges_and_draw_order():
    rng = np.random.default_rng(0)
    for _ in range(1000):
        turn, forward = policy.random_walk_action(rng)
        assert -math.radians(20.0) <= turn <= math.radians(20.0)
        assert 0.2 <= forward <= 0.6


def test_determinism_same_seed_same_sequence():
    a = [policy.random_walk_action(np.random.default_rng(7)) for _ in range(1)]
    b = [policy.random_walk_action(np.random.default_rng(7)) for _ in range(1)]
    assert a == b
    s1 = np.random.default_rng(42)
    s2 = np.random.default_rng(42)
    seq1 = [policy.random_walk_action(s1) for _ in range(50)]
    seq2 = [policy.random_walk_action(s2) for _ in range(50)]
    assert seq1 == seq2


def test_draw_order_is_turn_then_forward():
    # With a shared stream, turn consumes the first draw, forward the second. Reproduce the
    # exact draws to pin the order (changing it would change every seeded trajectory).
    rng = np.random.default_rng(123)
    turn, forward = policy.random_walk_action(rng)
    ref = np.random.default_rng(123)
    exp_turn = float(ref.uniform(-math.radians(20.0), math.radians(20.0)))
    exp_forward = float(ref.uniform(0.2, 0.6))
    assert turn == exp_turn and forward == exp_forward


def test_policy_imports_neither_world_nor_perception():
    # Structural Gate-2 isolation: the policy source IMPORTS no world/perception module, so
    # the action cannot depend on anything the agent could not itself produce. Checked via
    # the AST (actual imports), not prose — the docstring may mention these words.
    import ast

    src = open(policy.__file__, encoding="utf-8").read()
    forbidden = {"geometry", "world", "perception", "binocular", "raycasting",
                 "render", "encoder", "pipeline", "pose", "collision"}
    imported = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
            imported.update(f"{node.module}.{a.name}" for a in node.names)
    for name in imported:
        leaf = name.split(".")[-1]
        assert leaf not in forbidden, f"policy must not import {name!r}"


def test_policy_manifest_hash_is_deterministic_and_sensitive():
    h1 = policy.manifest_hash()
    h2 = policy.manifest_hash()
    assert h1 == h2
    tampered = dict(policy.POLICY_MANIFEST)
    tampered["parameters"] = {**policy.POLICY_MANIFEST["parameters"], "max_turn_deg": 21.0}
    assert policy.manifest_hash(tampered) != h1
