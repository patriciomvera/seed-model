"""Check the local replay against the simulation without requiring the raw archive."""
import json
import unittest

from v0_5.experiments.exp_005_memory_relay.render_turns import HERE, render


def payload(html):
    rows, shape = html.split("const records=", 1)[1].split(", geometry=", 1)
    return json.loads(rows), json.loads(shape.split(";", 1)[0])


class TwoTurns(unittest.TestCase):
    def test_original_and_single_draw_copies(self):
        current, geometry = payload(render())
        archive, archived_geometry = payload((HERE / "Seed-L3-035.html").read_text("utf8"))
        self.assertEqual(geometry, archived_geometry)
        self.assertEqual(len(current), 35)
        for j, expected in enumerate((281, 255, 256)):
            self.assertEqual([t for t, rows in enumerate(current, 247) if rows[j][6]], [expected])
            for rows, reference in zip(current, archive, strict=True):
                row, ref = rows[j], reference[j]
                self.assertEqual(row[1:], ref[1:])
                for a, b in zip(row[0][:3], ref[0][:3], strict=True):
                    self.assertAlmostEqual(a, b, delta=0.0011)
                for section in (3, 4):
                    for a, b in zip(row[0][section], ref[0][section], strict=True):
                        for x, y in zip(a, b, strict=True):
                            self.assertAlmostEqual(x, y, delta=0.0101)


if __name__ == "__main__":
    unittest.main()
