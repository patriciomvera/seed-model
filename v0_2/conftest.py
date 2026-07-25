"""Make the v0.2 ``seed_world`` package importable when running pytest.

Ensures this directory (``v0_2/``) is on sys.path, so ``import seed_world.morphology``
resolves to the v0.2 package regardless of the current directory. Mirrors
``experiment/conftest.py`` from v0.1.

The v0.2 package is fully self-contained: it never imports from the frozen v0.1
``experiment/seed_world`` tree. Keeping ``v0_2/`` (and NOT the repo root) on the path
is what makes ``seed_world`` unambiguously resolve to the v0.2 code.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
