"""Export the fixed EXP-005 body in simulator coordinates for offline replays."""

from v0_4.seed_model.embodiment import Body


def body_geometry(body: Body) -> dict:
    """Body frame in world units, +x forward and +y to the larva's left."""
    return {
        "version": 1,
        "units": "world",
        "length": body.length,
        "width": body.width,
        "vertices": [list(point) for point in body.local_vertices()],
        "eyes": [[eye.forward, eye.lateral] for eye in body.eyes()],
        "mouth": [body.mouth_forward, 0.0, body.mouth_radius],
    }


def fixed_geometry(config) -> dict:
    """Check the capture settings used by allocate_prey against the body model."""
    body = config.body
    if (config.mouth_forward, config.mouth_radius) != (body.mouth_forward, body.mouth_radius):
        raise ValueError("The capture settings disagree with the body geometry.")
    return body_geometry(body)


# The canvas uses a downward y axis. Only the eye marker sizes and ink styles
# are illustrative. All anchors, the polygon and the mouth circle use world units.
DRAW_BODY_JS = """
function drawBody(ctx, geometry, px, py, heading, unit, color) {
  const {vertices, eyes, mouth} = geometry;
  ctx.save();
  ctx.translate(px, py);
  ctx.rotate(-heading);
  ctx.scale(unit, -unit);
  ctx.beginPath();
  ctx.moveTo(...vertices[0]);
  for (const point of vertices.slice(1)) ctx.lineTo(...point);
  ctx.closePath();
  ctx.fillStyle = color;
  ctx.fill();

  ctx.beginPath();
  ctx.arc(...mouth, 0, Math.PI * 2);
  ctx.lineWidth = 1 / unit;
  ctx.strokeStyle = '#ffdf9c';
  ctx.stroke();

  for (const [x, y] of eyes) {
    ctx.beginPath();
    ctx.arc(x, y, geometry.width * 0.16, 0, Math.PI * 2);
    ctx.fillStyle = '#0a2736';
    ctx.fill();
    ctx.strokeStyle = '#fcfdf2';
    ctx.stroke();
  }
  ctx.restore();
}
"""
