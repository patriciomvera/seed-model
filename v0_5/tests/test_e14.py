"""Regression checks for the public E14 replay and browser calculation."""
import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from v0_5.demos.e14 import build, verify_turn

HERE = Path(__file__).resolve().parents[1] / "demos/e14"
ROOT = HERE.parents[2]


@pytest.fixture(scope="module")
def page():
    return build.build()


def test_page_explains_selection_and_intervention(page):
    assert "How little does an organism need to learn from experience?" in page
    visible = page.split("<details>", 1)[0]
    assert "11 selected pairs" in visible and "Only one changed survival" in visible
    assert "Technical sheet" in visible and "github.com/patriciomvera/seed-model" in visible
    assert "/*TRACE*/" not in page and "/*MODES*/" not in page


def test_all_four_lives_are_rebuilt_from_source(page, tmp_path):
    (tmp_path / "index.html").write_text(page, encoding="utf-8")
    script = tmp_path / "verify_e14.py"
    shutil.copyfile(HERE / script.name, script)
    result = subprocess.run([sys.executable, "-B", str(script), str(ROOT)], check=True,
                            capture_output=True, text=True)
    assert "Verified all four replays" in result.stdout


def test_opposite_turns_and_asymmetric_survival():
    root = ROOT / "v0_5/experiments/exp_003_yolk/results"
    records = json.loads((root / "followup.json").read_bytes())
    observed = {(r["arm"], r["intervention"]): (r["turn27"] > 0, r["next_capture"],
                r["captures"], r["active"], r["survived"]) for r in records
                if r["intervention"] in ("location", "factual")}
    assert observed == {
        ("U", "factual"): (True, 39, 7, 398, False),
        ("U", "location"): (False, 42, 41, 1024, True),
        ("Y", "factual"): (False, 42, 36, 1024, True),
        ("Y", "location"): (True, 39, 39, 1024, True),
    }


def test_browser_and_reference_agree_including_arrival_circle(page):
    assert verify_turn.compare(page, ROOT) == 34_384
