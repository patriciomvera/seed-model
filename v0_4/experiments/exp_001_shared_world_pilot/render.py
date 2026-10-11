"""Render the corrected validated cohort; original SVG remains archived unchanged."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from v0_4.experiments.exp_001_shared_world_pilot.corrected.render import render

if __name__ == '__main__':
    render()
