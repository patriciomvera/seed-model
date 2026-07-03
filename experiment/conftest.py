"""Make the ``seed_world`` package importable when running pytest.

Ensures the ``experiment/`` directory (this file's directory) is on sys.path,
so ``import seed_world.world`` works regardless of the current directory.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
