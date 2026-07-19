/* replay.js — load + parse the replay JSON and drive frame-by-frame playback.
 *
 * Reads real field names from the file (REPLAY_SCHEMA v0.1): header{world,
 * sensor, render, ray_ordering, trajectory_source} + steps[{step, pose, distances}].
 * Motion is continuous — poses (and distances) are interpolated between logged
 * steps so nothing snaps frame-to-frame.
 */
(() => {
  "use strict";

  // Replay path — easy to swap later via ?replay=... query param.
  const params = new URLSearchParams(location.search);
  const REPLAY_PATH = params.get("replay") || "public/replays/example_run.json";

  const PLAYBACK_STEPS_PER_SEC = 12;   // logged steps advanced per second
  const TRAIL_STEPS = 44;              // length of the fading god-view trail

  const el = {
    godview: document.getElementById("godview"),
    horizon: document.getElementById("horizon"),
    playpause: document.getElementById("playpause"),
    scrub: document.getElementById("scrub"),
    readout: document.getElementById("readout"),
    caption: document.getElementById("caption"),
    error: document.getElementById("error-banner"),
  };

  const state = {
    header: null,
    steps: null,
    nSteps: 0,
    t: 0,               // continuous position in step units [0, nSteps-1]
    playing: false,
    scrubbing: false,
    lastFrame: 0,
    godCtx: null,
    horizonCtx: null,
    godDims: { w: 0, h: 0 },
    horizonDims: { w: 0, h: 0 },
  };

  // ---- error surface -------------------------------------------------------
  function showError(html) {
    el.error.hidden = false;
    el.error.innerHTML = html;
  }

  // Surface any runtime error rather than leaving a silently blank canvas.
  window.addEventListener("error", (e) => {
    showError(`Runtime error — the visualization stopped.<br />` +
      `<span style="color:var(--muted)">${e.message}</span>`);
  });
  window.addEventListener("unhandledrejection", (e) => {
    showError(`Unhandled error — the visualization stopped.<br />` +
      `<span style="color:var(--muted)">${e.reason && e.reason.message || e.reason}</span>`);
  });

  // ---- high-DPI canvas sizing ---------------------------------------------
  function sizeCanvas(canvas, dimsOut) {
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    const w = Math.max(1, Math.round(rect.width));
    const h = Math.max(1, Math.round(rect.height));
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    const ctx = canvas.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    dimsOut.w = w;
    dimsOut.h = h;
    return ctx;
  }

  function resize() {
    if (!state.header) return;
    state.godCtx = sizeCanvas(el.godview, state.godDims);
    state.horizonCtx = sizeCanvas(el.horizon, state.horizonDims);
    if (window.Latent) Latent.resize();
    draw();
  }

  // ---- interpolation -------------------------------------------------------
  function lerp(a, b, f) { return a + (b - a) * f; }
  function lerpAngle(a, b, f) {
    const d = Math.atan2(Math.sin(b - a), Math.cos(b - a)); // shortest arc
    return a + d * f;
  }

  function sampleAt(t) {
    // Clamp indices so playback can never read past the ends of steps[].
    const i0 = Math.min(Math.max(Math.floor(t), 0), state.nSteps - 1);
    const i1 = Math.min(i0 + 1, state.nSteps - 1);
    const f = t - i0;
    const a = state.steps[i0].pose, b = state.steps[i1].pose;
    const da = state.steps[i0].distances, db = state.steps[i1].distances;
    const distances = new Array(da.length);
    for (let k = 0; k < da.length; k++) distances[k] = lerp(da[k], db[k], f);
    return {
      x: lerp(a.x, b.x, f),
      y: lerp(a.y, b.y, f),
      heading: lerpAngle(a.heading, b.heading, f),
      distances,
    };
  }

  function trailPoints(t) {
    const end = Math.floor(t);
    const pts = [];
    for (let i = Math.max(0, end - TRAIL_STEPS); i <= end; i++) {
      pts.push({ x: state.steps[i].pose.x, y: state.steps[i].pose.y });
    }
    pts.push(sampleAt(t)); // current interpolated position
    return pts;
  }

  // ---- draw ----------------------------------------------------------------
  function draw() {
    const s = sampleAt(state.t);
    Render.godView(state.godCtx, state.godDims, state.header, s, trailPoints(state.t));
    Render.horizon(state.horizonCtx, state.horizonDims, state.header, s.distances);

    const idx = Math.min(state.nSteps - 1, Math.round(state.t));
    el.readout.textContent = `step ${idx + 1} / ${state.nSteps}`;
    if (!state.scrubbing) el.scrub.value = String(state.t);

    // Drive the latent panel's playhead from the same clock (normalized position;
    // the error trace is its own held-out replay, synced by progress not by pose).
    if (window.Latent) {
      Latent.setPlayhead(state.nSteps > 1 ? state.t / (state.nSteps - 1) : 0);
    }
  }

  // ---- animation loop ------------------------------------------------------
  function loop(now) {
    if (state.playing && !state.scrubbing) {
      // Cap dt so a throttled/backgrounded tab (large gap) can't fling the
      // playhead far past the end in one frame.
      const dt = Math.min((now - state.lastFrame) / 1000, 0.1);
      state.t += dt * PLAYBACK_STEPS_PER_SEC;
      if (state.t >= state.nSteps - 1) state.t = 0; // loop back to start
      draw();
    }
    state.lastFrame = now;
    requestAnimationFrame(loop);
  }

  // ---- controls ------------------------------------------------------------
  function setPlaying(p) {
    state.playing = p;
    el.playpause.textContent = p ? "⏸" : "▶";
  }

  function wireControls() {
    el.playpause.addEventListener("click", () => setPlaying(!state.playing));

    el.scrub.addEventListener("input", () => {
      state.scrubbing = true;
      state.t = parseFloat(el.scrub.value);
      draw();
    });
    const endScrub = () => { state.scrubbing = false; };
    el.scrub.addEventListener("change", endScrub);
    el.scrub.addEventListener("pointerup", endScrub);
    el.scrub.addEventListener("mouseup", endScrub);

    window.addEventListener("resize", resize);
  }

  // ---- caption (honest note from the data) ---------------------------------
  function setCaption(header) {
    const src = header.trajectory_source || "unknown";
    el.caption.innerHTML =
      `The god view and horizon are a <strong>random-walk perceptual-loop demo</strong> — v0.1 ` +
      `has no learned policy (trajectory source from the replay header: <strong>${src}</strong>). ` +
      `The horizon is monochromatic because the agent perceives distance only and cannot tell an ` +
      `object from a wall. The <strong>latent panel</strong> shows the trained predictor's real ` +
      `one-step error in DINOv2 space on a held-out layout — H1 <strong>partially supported</strong>, ` +
      `not confirmed.`;
  }

  // ---- validation ----------------------------------------------------------
  function validate(data) {
    if (!data || typeof data !== "object") throw new Error("replay is not a JSON object");
    if (!data.header || !Array.isArray(data.steps)) throw new Error("missing header or steps[]");
    const h = data.header;
    for (const key of ["world", "sensor", "render"]) {
      if (!h[key]) throw new Error(`header.${key} is missing`);
    }
    if (data.steps.length === 0) throw new Error("steps[] is empty");
    const nr = h.sensor.n_rays;
    if (data.steps[0].distances.length !== nr) {
      throw new Error(`distances length ${data.steps[0].distances.length} != n_rays ${nr}`);
    }
  }

  // ---- boot ----------------------------------------------------------------
  async function boot() {
    let data;
    try {
      const resp = await fetch(REPLAY_PATH, { cache: "no-cache" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status} ${resp.statusText}`);
      data = await resp.json();
      validate(data);
    } catch (err) {
      showError(
        `Could not load the replay from <code>${REPLAY_PATH}</code>.<br />` +
        `<span style="color:var(--muted)">${err.message}</span><br />` +
        `If you opened this file directly, serve it over HTTP instead ` +
        `(e.g. <code>python -m http.server</code> in <code>web/</code>) or deploy it.`
      );
      return;
    }

    state.header = data.header;
    state.steps = data.steps;
    state.nSteps = data.steps.length;
    state.t = 0;

    el.scrub.max = String(state.nSteps - 1);
    el.scrub.step = "0.001";
    setCaption(state.header);
    wireControls();
    if (window.Latent) Latent.init();   // load + draw the real prediction-error panel
    resize();          // sizes canvases + first draw
    setPlaying(true);
    state.lastFrame = performance.now();
    requestAnimationFrame(loop);
  }

  boot();
})();
