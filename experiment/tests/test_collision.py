"""Collision + slide tests for seed_world.world.

These pin the movement instrument that keeps the perceptual stream clean: the
(point) agent must never cross a surface, never end a step inside an object, and
never leave the world. Walls (the world box) and object edges are one unified
collision system, so both are exercised here. The tangent-projection test is the
load-bearing one -- it proves the slide is a genuine projection onto an angled
edge, not a disguised axis clamp and not a stuck agent.

Assumption under test (v0.1, revisitable): the agent is a POINT with no body
radius. Collision means "does not cross an edge / does not end inside a polygon",
and the default clearance is a tiny numerical contact epsilon.
"""

import math

import numpy as np
import pytest

from seed_world.world import (
    Agent,
    DEMO_SCENE,
    World,
    slide_move,
    square,
    triangle,
)

# Default contact epsilon behaviour: the agent stops a hair before a surface, so
# "just before x = 10" reads as ~9.999999. Assertions allow for that gap.
CONTACT_TOL = 1e-4


# ---------------------------------------------------------------------------
# 1. Walls: straight into a wall stops (does not cross), preserving the old
#    "can't leave the plane" guarantee as a special case of the new system.
# ---------------------------------------------------------------------------

def test_straight_into_wall_stops_without_crossing():
    world = World(10.0, 10.0)                       # empty box
    agent = Agent(x=9.0, y=5.0, heading=0.0)        # facing +x, at the east wall
    moved = agent.moved_forward_sliding(5.0, world)  # would reach x=14 unclamped

    assert moved.x < 10.0                            # never crosses the wall
    assert moved.x == pytest.approx(10.0, abs=CONTACT_TOL)  # stops just before it
    assert moved.y == pytest.approx(5.0, abs=CONTACT_TOL)   # no lateral drift
    assert world.contains(moved.x, moved.y)


# ---------------------------------------------------------------------------
# 2. Objects: straight into an interior object stops before it -- the agent
#    never ends inside the polygon (the bug this whole change fixes).
# ---------------------------------------------------------------------------

def test_straight_into_object_does_not_end_inside_it():
    world = World(10.0, 10.0, objects=(square(center=(5.0, 5.0), size=2.0),))
    #   square spans x,y in [4, 6]; near face at x = 4.
    agent = Agent(x=1.0, y=5.0, heading=0.0)        # facing +x, dead at the square
    moved = agent.moved_forward_sliding(100.0, world)  # far more than enough to pass

    assert not world.point_inside_any_object(moved.x, moved.y)
    assert moved.x < 4.0                             # stopped before the near face
    assert moved.x == pytest.approx(4.0, abs=CONTACT_TOL)
    assert world.contains(moved.x, moved.y)


# ---------------------------------------------------------------------------
# 3. Diagonal into an axis-aligned surface slides: the tangential coordinate
#    keeps advancing while the blocked one is pinned just before the wall.
# ---------------------------------------------------------------------------

def test_diagonal_into_axis_aligned_wall_slides():
    world = World(10.0, 10.0)
    agent = Agent(x=9.0, y=5.0, heading=math.pi / 4.0)  # +x/+y at the east wall
    moved = agent.moved_forward_sliding(5.0, world)

    # Blocked coordinate (x) pinned just before the wall; free coordinate (y)
    # keeps advancing along the wall's (vertical) tangent.
    assert moved.x < 10.0
    assert moved.x == pytest.approx(10.0, abs=CONTACT_TOL)
    assert moved.y > 5.0 + 1.0                       # genuinely slid, not stuck
    assert world.contains(moved.x, moved.y)


# ---------------------------------------------------------------------------
# 4. Angled edge: the displacement is PARALLEL to the triangle edge's tangent.
#    This is the test that distinguishes real tangent projection from an axis
#    clamp (which would give an axis-aligned displacement) or a stuck agent
#    (zero displacement). We start a hair off the edge so the pre-contact
#    advance is negligible and the displacement is essentially the slide.
# ---------------------------------------------------------------------------

def test_angled_triangle_edge_slides_along_tangent():
    # A triangle with a genuinely slanted edge V0->V1 (slope != 0, != inf).
    v0, v1, v2 = (10.165, 12.75), (8.0, 16.5), (5.835, 12.75)
    world = World(20.0, 20.0, objects=(triangle([v0, v1, v2]),))

    a = np.array(v0)
    b = np.array(v1)
    edge = b - a                                     # tangent direction of V0->V1
    t_hat = edge / np.linalg.norm(edge)
    # Outward normal (away from the centroid), so we approach the edge from
    # outside the polygon.
    normal = np.array([edge[1], -edge[0]], dtype=float)
    normal /= np.linalg.norm(normal)
    centroid = np.array([(v0[0] + v1[0] + v2[0]) / 3.0,
                         (v0[1] + v1[1] + v2[1]) / 3.0])
    midpoint = (a + b) / 2.0
    if np.dot(normal, midpoint - centroid) < 0.0:
        normal = -normal

    # Start just outside the edge; head obliquely INTO it (a bit of normal, mostly
    # tangent) so contact happens almost immediately and the rest is pure slide.
    start = midpoint + normal * 1e-4
    heading_vec = -normal * 0.3 + t_hat * 1.0
    heading = math.atan2(heading_vec[1], heading_vec[0])
    agent = Agent(x=float(start[0]), y=float(start[1]), heading=heading)

    moved = agent.moved_forward_sliding(2.0, world)
    disp = np.array([moved.x - start[0], moved.y - start[1]])

    # (a) It actually moved (not stuck against the edge).
    assert np.linalg.norm(disp) > 0.5

    # (b) The displacement is parallel to the edge tangent: the perpendicular
    #     component (via the 2D cross product) is ~zero relative to |disp||edge|.
    cross = abs(disp[0] * edge[1] - disp[1] * edge[0])
    assert cross / (np.linalg.norm(disp) * np.linalg.norm(edge)) < 1e-3

    # (c) It is NOT an axis clamp: both components are substantial and the slope
    #     matches the (non-axis) edge slope. This is what rules out a disguised
    #     clamp masquerading as tangent projection.
    assert abs(disp[0]) > 0.1 and abs(disp[1]) > 0.1
    assert disp[1] / disp[0] == pytest.approx(edge[1] / edge[0], rel=1e-2)

    # And the agent is still outside the triangle.
    assert not world.point_inside_any_object(moved.x, moved.y)


# ---------------------------------------------------------------------------
# 5. Invariants hold over a long random walk (both eps-only and a demo standoff):
#    always in bounds, never inside any object polygon.
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("clearance", [1e-6, 0.3])
def test_invariants_hold_over_long_random_walk(clearance):
    world = DEMO_SCENE.world
    agent = DEMO_SCENE.spawn_agent()
    rng = np.random.default_rng(0)

    for step in range(2000):
        agent = agent.turned(float(rng.uniform(-0.35, 0.35)))
        agent = agent.moved_forward_sliding(
            float(rng.uniform(0.2, 0.6)), world, clearance=clearance)
        assert world.contains(agent.x, agent.y), (step, agent)
        assert not world.point_inside_any_object(agent.x, agent.y), (step, agent)


# ---------------------------------------------------------------------------
# 6. Slide resolves in bounded time -- no infinite loop -- even when driven
#    straight into a corner from every direction.
# ---------------------------------------------------------------------------

def test_slide_into_corner_terminates_and_stays_valid():
    world = World(10.0, 10.0)
    for heading in np.linspace(0.0, 2.0 * math.pi, 64, endpoint=False):
        agent = Agent(x=9.99, y=9.99, heading=float(heading))  # in the NE corner
        moved = agent.moved_forward_sliding(5.0, world)         # jam into the corner
        assert world.contains(moved.x, moved.y)
        assert moved.x <= 10.0 and moved.y <= 10.0


# ---------------------------------------------------------------------------
# 7. Exhausted-iteration fallback: forcing max_iters low must still leave the
#    agent at a VALID position (never apply an unchecked move past a surface).
# ---------------------------------------------------------------------------

def test_exhausted_iterations_leaves_agent_valid():
    world = World(10.0, 10.0, objects=(square(center=(5.0, 5.0), size=2.0),))
    # Drive many oblique shots into corners/edges with only a single iteration
    # allowed, so the slide budget is deliberately exhausted every time.
    rng = np.random.default_rng(1)
    for _ in range(200):
        agent = Agent(
            x=float(rng.uniform(0.5, 9.5)),
            y=float(rng.uniform(0.5, 9.5)),
            heading=float(rng.uniform(0.0, 2.0 * math.pi)),
        )
        # Skip accidental spawns inside the object (not a valid start pose).
        if world.point_inside_any_object(agent.x, agent.y):
            continue
        moved = agent.moved_forward_sliding(20.0, world, max_iters=1)
        assert world.contains(moved.x, moved.y)
        assert not world.point_inside_any_object(moved.x, moved.y)


# ---------------------------------------------------------------------------
# 8. Degenerate: aiming exactly at a vertex has no unique tangent, but must not
#    divide by zero or crash -- it deterministically slides along one edge.
# ---------------------------------------------------------------------------

def test_aiming_exactly_at_vertex_does_not_crash():
    world = World(10.0, 10.0, objects=(square(center=(5.0, 5.0), size=2.0),))
    # Square's SW corner is (4, 4); aim exactly at it from (2, 2).
    agent = Agent(x=2.0, y=2.0, heading=math.atan2(2.0, 2.0))
    moved = agent.moved_forward_sliding(10.0, world)

    assert (moved.x, moved.y) != (2.0, 2.0)          # it moved / slid
    assert world.contains(moved.x, moved.y)
    assert not world.point_inside_any_object(moved.x, moved.y)


# ---------------------------------------------------------------------------
# Unit-level guards for the geometry helpers the invariant relies on.
# ---------------------------------------------------------------------------

def test_point_in_polygon_helper():
    sq = square(center=(5.0, 5.0), size=2.0)         # spans [4, 6] x [4, 6]
    assert sq.contains_point(5.0, 5.0)               # center inside
    assert not sq.contains_point(3.0, 5.0)           # left of the square
    assert not sq.contains_point(7.0, 5.0)           # right of the square
    assert not sq.contains_point(0.0, 0.0)           # far outside


def test_slide_move_free_function_matches_method():
    world = World(10.0, 10.0)
    agent = Agent(x=9.0, y=5.0, heading=math.pi / 4.0)
    dx, dy = agent.direction
    fx, fy = slide_move(world, agent.x, agent.y, dx * 5.0, dy * 5.0)
    moved = agent.moved_forward_sliding(5.0, world)
    assert (fx, fy) == pytest.approx((moved.x, moved.y), abs=1e-12)
