"""Compare E14 trajectories across platforms without relaxing the archival test."""

import gzip
import json
import math
import unittest

from v0_5.experiments.exp_005_memory_relay.replicate import pair, pilot, sim


class HistoricalBehavior(unittest.TestCase):
    def test_e14(self):
        """Only the continuous coordinates and angles allow a numerical tolerance."""
        root = sim.HERE / "results"
        original = json.loads(gzip.decompress((root / "traces/E14.json.gz").read_bytes()))
        forks = json.loads(gzip.decompress((root / "E14-branches.json.gz").read_bytes()))
        row = json.loads(pilot.encoded(pair(sim.cases()[14])))
        self.assertEqual(row["historical"], 27)
        for arm in "YU":
            base = next(x for x in original if x["arm"] == arm and not x["delay"])
            fork = next(x["run"] for x in forks
                        if x["intervention"] == "location" and x["run"]["arm"] == arm)
            self.compare_frames(row["base"][arm], base)
            self.compare_frames(row["branches"][arm + "27"], fork)

    def compare_frames(self, actual, archived):
        self.assertEqual(actual["opening"], archived["opening"])
        self.assertEqual(actual["initial"], archived["initial"])
        for a, b in zip(actual["frames"], archived["frames"], strict=True):
            self.assertEqual(a.keys(), b.keys())
            for key in b:
                if key in ("pose", "prey"):
                    self.coordinates(a[key], b[key])
                elif key in ("issued", "effective"):
                    self.coordinates(a[key][0], b[key][0])
                    self.assertEqual(a[key][1], b[key][1])
                else:
                    self.assertEqual(a[key], b[key], (key, b["t"]))

    def coordinates(self, a, b):
        if isinstance(b, list):
            for x, y in zip(a, b, strict=True):
                self.coordinates(x, y)
        elif b is None:
            self.assertIsNone(a)
        else:
            self.assertTrue(math.isclose(a, b, rel_tol=0, abs_tol=1e-12), (a, b))


if __name__ == "__main__":
    unittest.main()
