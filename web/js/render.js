/* render.js — canvas drawing for the Seed World Model replay.
 *
 * Two views, both DERIVED (never stored): the god-view (top-down ground truth)
 * and the horizon strip (what the agent perceives). The strip reproduces the
 * Python HorizonRenderer EXACTLY using the params + formulas from the replay
 * header (REPLAY_SCHEMA.md §2.3 / §4).
 *
 * Exposes a single global: `Render`.
 */
const Render = (() => {
  "use strict";

  // Warm single hue for the horizon (RGB at full nearness; scaled by nearness
  // for a monochromatic ramp). The agent perceives distance ONLY, so the strip
  // carries no object/wall color — one hue, varying by nearness alone.
  const STRIP_HUE = [232, 190, 130];
  // Cool accent for the agent/measurement in the god view.
  const ACCENT = "#79b4c4";
  const RAY_RGB = "121, 180, 196";        // accent, used at low alpha for rays

  // ---- distance -> nearness (mirror of Python distance_to_nearness) --------
  function nearness(d, render) {
    const R = render.render_range;
    const k = Math.max(render.knee_frac * R, 1e-12);
    const dc = Math.min(Math.max(d, 0), R);
    switch (render.mapping) {
      case "linear":  return 1 - dc / R;
      case "inverse": return k / (k + dc);
      case "log":
      default:        return 1 - Math.log1p(dc / k) / Math.log1p(R / k);
    }
  }

  // ---- ray angle (bin-center; mirror of REPLAY_SCHEMA §4) ------------------
  function rayAngle(i, heading, sensor) {
    const fov = (sensor.fov_deg * Math.PI) / 180;
    const offset = -fov / 2 + ((i + 0.5) * fov) / sensor.n_rays;
    return heading + offset;
  }

  // ---- god-view coordinate transform (fit world, y-up -> canvas y-down) ----
  function fitTransform(world, w, h, pad) {
    const s = Math.min((w - 2 * pad) / world.width, (h - 2 * pad) / world.height);
    const ox = (w - world.width * s) / 2;
    const oy = (h - world.height * s) / 2;
    return {
      s,
      x: (wx) => ox + wx * s,
      y: (wy) => h - (oy + wy * s), // flip so world-up is screen-up
    };
  }

  // ---- god view ------------------------------------------------------------
  function godView(ctx, dims, header, state, trail) {
    const { w, h } = dims;
    const world = header.world;
    const sensor = header.sensor;
    ctx.clearRect(0, 0, w, h);

    const pad = 18;
    const t = fitTransform(world, w, h, pad);

    // Outer wall (the perceptible boundary).
    ctx.lineWidth = 1.25;
    ctx.strokeStyle = "#39424e";
    ctx.strokeRect(t.x(0), t.y(world.height), world.width * t.s, world.height * t.s);

    // Static objects — visually distinct here (ground-truth view only).
    for (const obj of world.objects) {
      ctx.beginPath();
      obj.vertices.forEach(([vx, vy], i) => {
        const px = t.x(vx), py = t.y(vy);
        if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      });
      ctx.closePath();
      ctx.fillStyle = "rgba(121, 180, 196, 0.10)";
      ctx.fill();
      ctx.lineWidth = 1;
      ctx.strokeStyle = "rgba(121, 180, 196, 0.55)";
      ctx.stroke();
    }

    // Fading trail (actual logged path).
    if (trail && trail.length > 1) {
      for (let i = 1; i < trail.length; i++) {
        const a = trail[i - 1], b = trail[i];
        ctx.beginPath();
        ctx.moveTo(t.x(a.x), t.y(a.y));
        ctx.lineTo(t.x(b.x), t.y(b.y));
        ctx.lineWidth = 1;
        ctx.strokeStyle = `rgba(201, 206, 214, ${0.03 + 0.22 * (i / trail.length)})`;
        ctx.stroke();
      }
    }

    const ax = t.x(state.x), ay = t.y(state.y);

    // Faint FOV cone.
    const fov = (sensor.fov_deg * Math.PI) / 180;
    let maxD = 0;
    for (const d of state.distances) if (d > maxD && d < sensor.max_range) maxD = d;
    const coneR = maxD * t.s;
    const a0 = state.heading - fov / 2, a1 = state.heading + fov / 2;
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    // arc in screen space: screen y is flipped, so negate angles.
    ctx.arc(ax, ay, coneR, -a1, -a0);
    ctx.closePath();
    ctx.fillStyle = "rgba(121, 180, 196, 0.05)";
    ctx.fill();

    // Rays (derived from pose + distances + sensor).
    for (let i = 0; i < state.distances.length; i++) {
      const ang = rayAngle(i, state.heading, sensor);
      const d = state.distances[i];
      const ex = t.x(state.x + Math.cos(ang) * d);
      const ey = t.y(state.y + Math.sin(ang) * d);
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(ex, ey);
      ctx.lineWidth = 0.75;
      ctx.strokeStyle = `rgba(${RAY_RGB}, 0.16)`;
      ctx.stroke();
    }

    // Agent glyph + heading indicator.
    const hx = ax + Math.cos(state.heading) * 15;
    const hy = ay - Math.sin(state.heading) * 15;
    ctx.beginPath();
    ctx.moveTo(ax, ay);
    ctx.lineTo(hx, hy);
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = ACCENT;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(ax, ay, 4.5, 0, Math.PI * 2);
    ctx.fillStyle = ACCENT;
    ctx.fill();
    ctx.lineWidth = 1;
    ctx.strokeStyle = "#0c0e12";
    ctx.stroke();
  }

  // ---- horizon strip (exact reproduction of the Python render) -------------
  // Offscreen buffer at the native render resolution, then scaled to display.
  let _buf = null, _bufCtx = null, _bufImg = null;

  function ensureBuffer(W, H) {
    if (_buf && _buf.width === W && _buf.height === H) return;
    _buf = document.createElement("canvas");
    _buf.width = W;
    _buf.height = H;
    _bufCtx = _buf.getContext("2d");
    _bufImg = _bufCtx.createImageData(W, H);
  }

  function horizon(ctx, dims, header, distances) {
    const R = header.render;
    const W = R.width, H = R.height;
    ensureBuffer(W, H);

    // Nearness per ray (index 0 = agent's RIGHT), then reverse to left->right
    // so the agent's left is on the left of the image (SCHEMA ordering — NOT
    // mirrored), matching Python's distances[::-1] before column interpolation.
    const nRays = distances.length;
    const nlr = new Float64Array(nRays);
    for (let i = 0; i < nRays; i++) {
      nlr[nRays - 1 - i] = nearness(distances[i], R);
    }

    const data = _bufImg.data;
    for (let c = 0; c < W; c++) {
      // np.interp of nlr (sampled at (i+0.5)/nRays) onto column (c+0.5)/W.
      const x = ((c + 0.5) / W) * nRays - 0.5;
      let n;
      if (x <= 0) n = nlr[0];
      else if (x >= nRays - 1) n = nlr[nRays - 1];
      else { const i0 = Math.floor(x), f = x - i0; n = nlr[i0] * (1 - f) + nlr[i0 + 1] * f; }

      const half = R.min_thickness + (1 - R.min_thickness) * n;
      const intensity = R.min_opacity + (1 - R.min_opacity) * n;
      const edge = R.edge_softness * (1 - n) + 2 / H;

      for (let r = 0; r < H; r++) {
        const y = ((r + 0.5) / H) * 2 - 1;
        const band = 0.5 * (1 - Math.tanh((Math.abs(y) - half) / edge));
        const v = intensity * band; // [0,1]
        const idx = (r * W + c) * 4;
        data[idx]     = STRIP_HUE[0] * v;
        data[idx + 1] = STRIP_HUE[1] * v;
        data[idx + 2] = STRIP_HUE[2] * v;
        data[idx + 3] = 255;
      }
    }
    _bufCtx.putImageData(_bufImg, 0, 0);

    ctx.clearRect(0, 0, dims.w, dims.h);
    ctx.imageSmoothingEnabled = true;
    ctx.drawImage(_buf, 0, 0, W, H, 0, 0, dims.w, dims.h);
  }

  return { godView, horizon, nearness, rayAngle };
})();
