"""Tests for the instinct layer (``seed_world.instinct``) and its wiring.

These lock the instinct/audit architecture landed 2026-07-07:

  * ``instinct.py`` is the **authoritative** source of preinstalled behavior and
    self-validates at import (an impossible value fails loudly).
  * ``INSTINCT_MANIFEST``'s hash is a **stable forensic fingerprint** — same
    manifest, same hash; change a rule, the hash changes.
  * The policy path is **local by construction** (Gate A / INSTINCT.md): it runs
    on the agent's own randomness alone and imports no world/perception, so it
    *cannot* read the full world object, god-view coordinates, or object IDs.
  * The provenance reaches the **replay header** (via ``scripts/generate_replay``).

It also guards the boundary the refactor must NOT cross: the collision **contact
epsilon** is world geometry and stays in ``world.py`` (it did not migrate here).
"""

import ast
import copy
import importlib.util
import inspect
import json
import os
import subprocess
import sys

import pytest

from seed_world import instinct
from seed_world import world as world_mod


_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _module_source(mod):
    with open(mod.__file__, encoding="utf-8") as fh:
        return fh.read()


def _imported_roots(source):
    """Top-level package names imported by a module (via AST, not substring)."""
    tree = ast.parse(source)
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


# --------------------------------------------------------------------------
# 1. Self-validation
# --------------------------------------------------------------------------

def test_self_validation_passes():
    # Importing the module already ran _validate(); calling again must not raise.
    instinct._validate()


def test_self_validation_rejects_impossible_value():
    # An impossible instinct value must fail loudly (here: MAX_FORWARD < MIN_FORWARD).
    original = instinct.MAX_FORWARD
    try:
        instinct.MAX_FORWARD = instinct.MIN_FORWARD - 0.1
        with pytest.raises(AssertionError):
            instinct._validate()
    finally:
        instinct.MAX_FORWARD = original
    instinct._validate()  # restored -> passes again


def test_manifest_declares_locality_and_no_global_state():
    m = instinct.INSTINCT_MANIFEST
    assert m["locality_gate"] is True
    assert m["uses_global_state"] is False       # MUST be False in v0.1
    assert m["version"] == instinct.INSTINCT_VERSION
    assert m["policy_source"] == instinct.POLICY_SOURCE
    assert m["rules"], "manifest must declare at least one rule"
    # Every rule excludes every forbidden global source.
    for rule in m["rules"]:
        for forbidden in instinct._FORBIDDEN_GLOBAL_INFORMATION:
            assert forbidden in rule["excluded_information"]
        assert rule["local_information"]


# --------------------------------------------------------------------------
# 2. Manifest hash: deterministic, and sensitive to any rule change
# --------------------------------------------------------------------------

def test_manifest_hash_is_deterministic():
    h1 = instinct.manifest_hash()
    h2 = instinct.manifest_hash()
    assert h1 == h2
    assert len(h1) == 64 and all(c in "0123456789abcdef" for c in h1)  # sha256 hex
    # Same content via a deep copy -> identical hash (content, not identity).
    assert instinct.manifest_hash(copy.deepcopy(instinct.INSTINCT_MANIFEST)) == h1


def test_manifest_hash_changes_when_a_parameter_changes():
    base = instinct.manifest_hash()
    m = copy.deepcopy(instinct.INSTINCT_MANIFEST)
    # Change the surface-clearance parameter inside its rule.
    for rule in m["rules"]:
        if "surface_clearance" in rule["parameters"]:
            rule["parameters"]["surface_clearance"] += 0.1
    assert instinct.manifest_hash(m) != base


def test_manifest_hash_changes_when_version_or_rule_name_changes():
    base = instinct.manifest_hash()
    m = copy.deepcopy(instinct.INSTINCT_MANIFEST)
    m["version"] = "9.9"
    assert instinct.manifest_hash(m) != base

    m2 = copy.deepcopy(instinct.INSTINCT_MANIFEST)
    m2["rules"][0]["name"] = m2["rules"][0]["name"] + "_renamed"
    assert instinct.manifest_hash(m2) != base


# --------------------------------------------------------------------------
# 3. Gate A — the policy path is local by construction (no-leakage)
# --------------------------------------------------------------------------

class _OnlyUniformRNG:
    """An RNG exposing ONLY ``uniform``; any other attribute access raises.

    If ``random_walk_action`` reached for anything beyond its own randomness
    (a world, a percept, a pose), it would trip ``__getattr__`` and fail here.
    """

    def __init__(self):
        self.calls = 0

    def uniform(self, low, high):
        self.calls += 1
        return (low + high) / 2.0

    def __getattr__(self, name):  # only fires for attributes not found normally
        raise AttributeError(
            f"instinct policy reached for forbidden rng attribute {name!r}")


def test_random_walk_action_takes_only_rng():
    params = list(inspect.signature(instinct.random_walk_action).parameters)
    assert params == ["rng"], (
        "the policy must consume only the agent's own randomness; a world / "
        "percept / pose parameter would be a Gate 2 (locality) leak")


def test_random_walk_action_runs_on_local_state_alone():
    rng = _OnlyUniformRNG()
    turn, forward = instinct.random_walk_action(rng)
    assert rng.calls == 2                         # exactly two uniform draws
    assert isinstance(turn, float) and isinstance(forward, float)
    # Values fall inside the declared instinct ranges.
    import math
    assert -math.radians(instinct.MAX_TURN_DEG) <= turn <= math.radians(instinct.MAX_TURN_DEG)
    assert instinct.MIN_FORWARD <= forward <= instinct.MAX_FORWARD


def test_instinct_imports_no_world_or_perception():
    # The structural guarantee behind Gate A: instinct.py cannot read world
    # geometry / god-view / object IDs because it never imports the modules that
    # hold them. (Checked via AST so docstring mentions of "world" don't count.)
    roots = _imported_roots(_module_source(instinct))
    assert "seed_world" not in roots
    assert "world" not in roots and "perception" not in roots


# --------------------------------------------------------------------------
# 4. Boundary: the collision contact epsilon stayed in world.py
# --------------------------------------------------------------------------

def test_contact_epsilon_stayed_in_world():
    # It is world geometry, not instinct — it must NOT have migrated.
    assert hasattr(world_mod, "_CONTACT_EPS")
    assert world_mod._CONTACT_EPS == pytest.approx(1.0e-6)


def test_instinct_defines_no_contact_epsilon():
    leaked = [n for n in dir(instinct) if "CONTACT" in n.upper()]
    assert leaked == [], f"contact epsilon must not live in instinct.py, found {leaked}"


# --------------------------------------------------------------------------
# 5. Wiring into replay generation + the data contract
# --------------------------------------------------------------------------

def _load_generate_replay():
    path = os.path.join(_REPO_ROOT, "scripts", "generate_replay.py")
    spec = importlib.util.spec_from_file_location("generate_replay_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod, path


def test_generate_replay_imports_standoff_and_does_not_redefine_it():
    mod, path = _load_generate_replay()
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    tree = ast.parse(src)

    # (a) No local (re)definition of any preinstalled-behavior constant.
    assigned = set()
    for node in tree.body:                       # module-level statements only
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    assigned.add(t.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            assigned.add(node.target.id)
    for forbidden in ("SURFACE_CLEARANCE", "MAX_TURN_DEG", "MIN_FORWARD", "MAX_FORWARD"):
        assert forbidden not in assigned, (
            f"generate_replay must import {forbidden} from instinct, not redefine it")

    # (b) It imports SURFACE_CLEARANCE from seed_world.instinct.
    imported_clear = any(
        isinstance(n, ast.ImportFrom) and n.module == "seed_world.instinct"
        and any(a.name == "SURFACE_CLEARANCE" for a in n.names)
        for n in ast.walk(tree))
    assert imported_clear

    # (c) The value the script uses IS the instinct value.
    assert mod.SURFACE_CLEARANCE == instinct.SURFACE_CLEARANCE


def test_generate_replay_writes_the_three_provenance_fields(tmp_path):
    out = tmp_path / "run.json"
    result = subprocess.run(
        [sys.executable, os.path.join(_REPO_ROOT, "scripts", "generate_replay.py"),
         "--steps", "3", "--seed", "0", "--out", str(out)],
        capture_output=True, text=True)
    assert result.returncode == 0, result.stderr

    doc = json.loads(out.read_text(encoding="utf-8"))
    header = doc["header"]
    assert header["instinct_version"] == instinct.INSTINCT_VERSION
    assert header["instinct_manifest_hash"] == instinct.manifest_hash()
    assert header["policy_source"] == instinct.POLICY_SOURCE
    assert header["policy_source"] == "instinct.random_walk_with_surface_clearance"
    # Provenance is header-only; the per-step contract is untouched.
    assert len(doc["steps"]) == 3
    assert set(doc["steps"][0].keys()) == {"step", "pose", "distances"}
