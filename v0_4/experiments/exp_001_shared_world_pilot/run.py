"""Current EXP-001 entry point; archived simplified evidence remains in results/."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from v0_4.experiments.exp_001_shared_world_pilot.corrected.run import main

if __name__ == '__main__':
    main()
