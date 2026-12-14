"""Compare the replay geometry with the contact polygon, eyes and mouth."""

from dataclasses import replace
import json
import shutil
import subprocess
import unittest

import numpy as np

from v0_4.reference.moving_prey import mouth_center
from v0_4.reference.pose import BodyPose
from v0_4.seed_model.embodiment import Body
from v0_5.experiments.exp_005_memory_relay.morphology import (
    DRAW_BODY_JS, body_geometry, fixed_geometry,
)
from v0_5.experiments.exp_005_memory_relay.relay import arena, scene
from v0_5.experiments.exp_005_memory_relay.replicate import replica, sim


class ReplayGeometry(unittest.TestCase):
    def test_fixed_profiles(self):
        configs = [sim.setup(replica(0), arm, 0)[0] for arm in "UY"]
        configs.extend(arena.birth(scene(35, "A"), side)[0] for side in "BC")
        for cfg in configs:
            self.assertEqual(fixed_geometry(cfg), body_geometry(Body()))
            with self.assertRaises(ValueError):
                fixed_geometry(replace(cfg, mouth_forward=cfg.mouth_forward / 2))
            with self.assertRaises(ValueError):
                fixed_geometry(replace(cfg, mouth_radius=cfg.mouth_radius / 2))

    def test_custom_body(self):
        body = Body(length=1.4, width=.52, outline_half_segments=20,
                    mouth_forward_ratio=.45, mouth_radius_ratio=.08)
        data = json.loads(json.dumps(body_geometry(body), allow_nan=False))
        self.assertEqual(data["vertices"], [list(v) for v in body.local_vertices()])
        self.assertEqual(data["eyes"], [[e.forward, e.lateral] for e in body.eyes()])
        self.assertEqual(data["mouth"], [body.mouth_forward, 0, body.mouth_radius])

    @unittest.skipUnless(shutil.which("node"), "Node.js is optional for the canvas check")
    def test_canvas_matches_simulator(self):
        # Record the coordinates sent to Canvas at arbitrary zoom and heading.
        body = Body(length=1.2, width=.42)
        pose = BodyPose(3.5, 2.75, -1.2)
        unit = 23
        args = [body_geometry(body), pose.x * unit, -pose.y * unit, pose.heading, unit]
        script = DRAW_BODY_JS + """
const points = [], circles = [];
let tx, ty, theta, sx, sy;
function project(x, y) {
  return [tx + sx*x*Math.cos(theta) - sy*y*Math.sin(theta),
          ty + sx*x*Math.sin(theta) + sy*y*Math.cos(theta)];
}
const canvas = {
  translate(x,y){ tx=x; ty=y; }, rotate(t){ theta=t; }, scale(x,y){ sx=x; sy=y; },
  moveTo(x,y){ points.push(project(x,y)); }, lineTo(x,y){ points.push(project(x,y)); },
  arc(x,y,r){ circles.push([...project(x,y),r*sx]); },
  save(){}, restore(){}, beginPath(){}, closePath(){}, fill(){}, stroke(){}
};
drawBody(canvas, ...JSON.parse(process.argv[1]), '#85f3d1');
console.log(JSON.stringify([points,circles]));
"""
        points, circles = json.loads(subprocess.check_output(
            ["node", "-e", script, json.dumps(args)], timeout=10))
        scale = np.array([unit, -unit])
        np.testing.assert_allclose(points, body.polygon(pose).vertices * scale)
        np.testing.assert_allclose(circles[0][:2], mouth_center(pose, body.mouth_forward) * scale)
        self.assertAlmostEqual(circles[0][2], body.mouth_radius * unit)
        np.testing.assert_allclose([c[:2] for c in circles[1:]],
                                   [eye.origin * scale for eye in pose.eyes(body)])


if __name__ == "__main__":
    unittest.main()
