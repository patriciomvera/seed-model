"""Documentation-consistency tests for the v0.1 geometric-continuity alignment.

These are STATIC checks over the committed documentation and the substrate notebook: they
read text and assert structure. They never import, build, train, or execute the predictor
(which does not exist yet). Each test maps to one requirement of the pre-registration
alignment task (§15): it fails if the stale lexical-tier v0.1 formulation returns, if a
`[SPECIFY BEFORE FREEZE]` marker reappears in the preregistration, if the two documents
disagree about H1, if the frozen sensor/encoder drift, if the exploratory `near_object ×
rotation` warning or the confirmatory commitments/decision-categories go missing, if the
substrate-phase-complete flag is dropped, or if the status is set to FROZEN by this task.
"""

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
PREREG = (ROOT / "PREREGISTRATION.md").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
NOTEBOOK = (ROOT / "experiment" / "colab" / "swm_dinov2_substrate_gate.ipynb").read_text(
    encoding="utf-8")

# The stale v0.1 lexical-acquisition tier ordering, in any spacing/casing.
STALE_TIER_ORDERING = re.compile(
    r"native\s*<\s*coherent[\s-]*overextension\s*<\s*far[\s-]*disjunctive", re.I)
PSS_ORDERING = re.compile(
    r"PSS_interior\s*>\s*PSS_near_surface\s*>\s*PSS_border_occlusion")


# 1 -----------------------------------------------------------------------
def test_preregistration_has_no_specify_before_freeze_marker():
    assert "[SPECIFY BEFORE FREEZE]" not in PREREG


# 2 -----------------------------------------------------------------------
def test_stale_lexical_tier_ordering_is_not_active_h1():
    assert not STALE_TIER_ORDERING.search(PREREG)
    assert not STALE_TIER_ORDERING.search(README)
    # The registered v0.1 error ordering IS the geometric one.
    assert re.search(r"E_interior\s*<\s*E_near_surface\s*<\s*E_border_occlusion", PREREG)


# 3 -----------------------------------------------------------------------
def test_readme_and_preregistration_agree_about_h1():
    # Both documents state the identical geometric-continuity PSS ordering as H1.
    assert PSS_ORDERING.search(PREREG), "PREREG missing the geometric PSS ordering"
    assert PSS_ORDERING.search(README), "README missing the geometric PSS ordering"
    for doc in (PREREG, README):
        assert "border_occlusion" in doc


# 4 -----------------------------------------------------------------------
def test_two_boundaries_is_not_current_v01():
    assert "two boundaries" not in README
    # If it survives anywhere in the prereg, it must be explicitly deferred/future.
    for m in re.finditer(r".{0,80}two boundaries.{0,140}", PREREG, re.S):
        seg = m.group(0).lower()
        assert any(k in seg for k in ("defer", "v0.2", "future")), seg


# 5 -----------------------------------------------------------------------
def test_sensor_is_100deg_64rays():
    assert re.search(r"FOV\s*=\s*100", PREREG)
    assert re.search(r"n_rays\s*=\s*64", PREREG)
    # No other frontal FOV / ray count is registered as the v0.1 sensor.
    assert not re.search(r"FOV\s*=\s*(?!100)\d", PREREG)
    assert not re.search(r"n_rays\s*=\s*(?!64)\d", PREREG)
    assert "64 rays" in README and "100" in README


# 6 -----------------------------------------------------------------------
def test_encoder_is_frozen_dinov2_small_cls_384():
    for doc in (PREREG, README):
        assert "DINOv2-small" in doc
        assert "CLS" in doc
        assert "384" in doc
    assert re.search(r"encoder_gradients\s*=\s*disabled", PREREG)


# 7 -----------------------------------------------------------------------
def test_near_object_rotation_exploratory_warning_present():
    for doc in (PREREG, README):
        assert re.search(r"near_object\s*[x×]\s*rotation", doc), "missing near_object x rotation"
        assert "exploratory" in doc.lower()
    # The prereg explicitly bars it from the confirmatory verdict.
    assert re.search(r"exploratory context only", PREREG, re.I)


# 8 -----------------------------------------------------------------------
def test_decision_categories_present():
    for cat in ("h1_supported", "h1_partially_supported", "h1_not_supported",
                "inconclusive"):
        assert cat in PREREG, f"missing decision category {cat}"


# 9 -----------------------------------------------------------------------
def test_confirmatory_gates_present():
    checks = {
        "global PSS gate": r"PSS_test\s*>=\s*0\.10",
        "action-dependence (ADI) gate": r"ADI\s*>=\s*0\.05",
        "E_copy dynamic-range gate": r"E_copy_test\s*>=\s*E_copy_floor",
        "generalization gate": r"PSS_test\s*>=\s*PSS_validation",
        "plateau / adequate-training gate": r"plateau_window",
        "layout split gate": r"70%\s*train",
    }
    for name, pat in checks.items():
        assert re.search(pat, PREREG), f"missing {name}"


# 10 ----------------------------------------------------------------------
def test_minimum_five_test_layouts_commitment_present():
    assert re.search(r"minimum\s*5\s*test layouts", PREREG, re.I)


# 11 ----------------------------------------------------------------------
def test_action_balanced_primary_reporting_present():
    assert "action-balanced" in PREREG.lower()
    # It is the estimate that determines the verdict.
    assert re.search(r"action-balanced.{0,80}determines the\s+(registered\s+)?H1 verdict",
                     PREREG, re.S | re.I)


# 12 ----------------------------------------------------------------------
def test_lexical_tiers_are_not_an_active_v01_independent_variable():
    # The v0.1 independent variable is the geometric regime.
    assert re.search(r"[Ii]ndependent variable.{0,160}geometric", PREREG, re.S)
    # And lexical tiers are explicitly marked NOT the active v0.1 independent variable.
    assert re.search(r"not.{0,60}active v0\.1 independent variable", PREREG, re.S)


# 13 ----------------------------------------------------------------------
def test_substrate_diagnostic_phase_complete_is_preserved():
    assert re.search(r"substrate_diagnostic_phase_complete\s*=\s*true", PREREG, re.I)
    # The completed substrate notebook still carries the flag (not reopened).
    assert "substrate_diagnostic_phase_complete" in NOTEBOOK


# 14 ----------------------------------------------------------------------
def test_status_is_frozen_with_freeze_record():
    # The preregistration is now FROZEN (predictor-freeze commit) and carries the freeze
    # record (infra commit + manifest hashes + locked test-layout IDs).
    status_line = next(l for l in PREREG.splitlines() if l.startswith("**Status:**"))
    assert "FROZEN" in status_line and "NOT YET FROZEN" not in status_line
    assert "532136c" in PREREG
    assert "Freeze record" in PREREG
    for lid in ("layout_016", "layout_021", "layout_024", "layout_028", "layout_033",
                "layout_039"):
        assert lid in PREREG


# extra: the notebook markers were resolved too (repo-wide cleanliness).
def test_notebook_has_no_specify_before_freeze_marker():
    assert "SPECIFY BEFORE FREEZE" not in NOTEBOOK
