/* latent.js — the latent panel: real one-step prediction error in DINOv2 space.
 *
 * Loads public/replays/prediction_error_sequence.json (produced by the Colab
 * visualization pass over a HELD-OUT test layout with the real DINOv2 encoder +
 * a frozen checkpoint) and draws the model's per-step cosine error against the
 * copy-last (persistence) baseline — the PSS story, shown honestly:
 *
 *   • model error trace, points colored by geometric regime;
 *   • copy-last error as a dashed reference line (model-vs-persistence);
 *   • a playhead synced to the god-view / horizon animation;
 *   • the real held-out test PSS (0.61) and the "H1 partially supported" verdict,
 *     read from the file — never inflated, never "confirmed".
 *
 * Exposes one global: `Latent`. If the JSON is absent (the Colab pass has not run
 * yet), the panel degrades to an honest "awaiting data" note instead of failing.
 * No localStorage / sessionStorage.
 */
const Latent = (() => {
  "use strict";

  const DATA_PATH = "/swm/public/replays/prediction_error_sequence.json";

  // Regime palette — the site's three accent hues, ordered as a difficulty ramp
  // (cool interior → sand near-surface → warm border). Absolute error follows
  // this geometric gradient even though PSS does not (the v0.1 dissociation).
  const REGIME_COLOR = {
    interior:     "#79b4c4",   // cool accent — open view, lowest absolute error
    near_surface: "#e0be82",   // warm sand
    border:       "#d98a7a",   // warm red — occluding silhouette, highest error
  };
  const REGIME_LABEL = {
    interior: "interior", near_surface: "near-surface", border: "border",
  };
  const MUTED = "#7c8595";
  const GRID = "#262c35";
  const COPY_LINE = "rgba(201, 206, 214, 0.55)";

  const el = {
    canvas: null, legend: null, stats: null,
  };

  const state = {
    ctx: null,
    dims: { w: 0, h: 0 },
    data: null,        // { header, steps }
    loaded: false,
    failed: false,
    yMax: 1,
    playIdx: 0,
  };

  // ---- high-DPI sizing (mirrors replay.js sizeCanvas) ----------------------
  function sizeCanvas() {
    const c = el.canvas;
    const dpr = window.devicePixelRatio || 1;
    const rect = c.getBoundingClientRect();
    const w = Math.max(1, Math.round(rect.width));
    const h = Math.max(1, Math.round(rect.height));
    c.width = w * dpr;
    c.height = h * dpr;
    const ctx = c.getContext("2d");
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    state.ctx = ctx;
    state.dims.w = w;
    state.dims.h = h;
  }

  // ---- plot geometry -------------------------------------------------------
  const PAD = { l: 36, r: 12, t: 12, b: 24 };

  function plotBox() {
    const { w, h } = state.dims;
    return {
      x: PAD.l, y: PAD.t,
      w: Math.max(1, w - PAD.l - PAD.r),
      h: Math.max(1, h - PAD.t - PAD.b),
    };
  }

  function xAt(i, box) {
    const n = state.data.steps.length;
    if (n <= 1) return box.x + box.w / 2;
    return box.x + (i / (n - 1)) * box.w;
  }
  function yAt(v, box) {
    const f = Math.min(Math.max(v / state.yMax, 0), 1);
    return box.y + (1 - f) * box.h;   // 0 at bottom, yMax at top
  }

  // ---- draw ----------------------------------------------------------------
  function drawPending(message) {
    const ctx = state.ctx;
    if (!ctx) return;
    const { w, h } = state.dims;
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = MUTED;
    ctx.font = "12px ui-monospace, Menlo, Consolas, monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(message, w / 2, h / 2);
    ctx.textAlign = "start";
  }

  function draw() {
    if (!state.loaded) {
      drawPending(state.failed
        ? "awaiting real prediction-error data — run the Colab pass"
        : "loading…");
      return;
    }
    const ctx = state.ctx;
    const { w, h } = state.dims;
    const steps = state.data.steps;
    const box = plotBox();
    ctx.clearRect(0, 0, w, h);

    // Y gridlines + labels (0 and yMax) — restrained.
    ctx.strokeStyle = GRID;
    ctx.fillStyle = MUTED;
    ctx.lineWidth = 1;
    ctx.font = "10px ui-monospace, Menlo, Consolas, monospace";
    ctx.textBaseline = "middle";
    for (const v of [0, state.yMax]) {
      const y = yAt(v, box);
      ctx.beginPath();
      ctx.moveTo(box.x, y);
      ctx.lineTo(box.x + box.w, y);
      ctx.stroke();
      ctx.textAlign = "right";
      ctx.fillText(v.toFixed(2), box.x - 6, y);
    }
    // Y axis title.
    ctx.save();
    ctx.translate(11, box.y + box.h / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.textAlign = "center";
    ctx.fillText("cosine error", 0, 0);
    ctx.restore();
    // X axis title.
    ctx.textAlign = "center";
    ctx.textBaseline = "alphabetic";
    ctx.fillText("step (held-out replay)", box.x + box.w / 2, h - 6);

    // Copy-last (persistence) reference line — dashed, muted.
    ctx.setLineDash([4, 3]);
    ctx.strokeStyle = COPY_LINE;
    ctx.lineWidth = 1.25;
    ctx.beginPath();
    steps.forEach((s, i) => {
      const x = xAt(i, box), y = yAt(s.copy_cosine_error, box);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.setLineDash([]);

    // Model error trace — thin connecting line, then regime-colored points.
    ctx.strokeStyle = "rgba(201, 206, 214, 0.28)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    steps.forEach((s, i) => {
      const x = xAt(i, box), y = yAt(s.model_cosine_error, box);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.stroke();

    steps.forEach((s, i) => {
      const x = xAt(i, box), y = yAt(s.model_cosine_error, box);
      ctx.beginPath();
      ctx.arc(x, y, 2.1, 0, Math.PI * 2);
      ctx.fillStyle = REGIME_COLOR[s.regime] || MUTED;
      ctx.fill();
    });

    // Playhead + highlighted current point.
    const idx = Math.min(Math.max(state.playIdx, 0), steps.length - 1);
    const px = xAt(idx, box);
    ctx.strokeStyle = "rgba(121, 180, 196, 0.5)";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(px, box.y);
    ctx.lineTo(px, box.y + box.h);
    ctx.stroke();

    const cur = steps[idx];
    const cy = yAt(cur.model_cosine_error, box);
    ctx.beginPath();
    ctx.arc(px, cy, 4.5, 0, Math.PI * 2);
    ctx.fillStyle = REGIME_COLOR[cur.regime] || MUTED;
    ctx.fill();
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = "#0c0e12";
    ctx.stroke();

    updateStats(cur);
  }

  // ---- legend + numbers ----------------------------------------------------
  function buildLegend() {
    if (!el.legend) return;
    const order = (state.data.header.regime_order) ||
      ["interior", "near_surface", "border"];
    const items = order.map((r) =>
      `<span class="lg-item"><i class="lg-dot" style="background:${REGIME_COLOR[r] || MUTED}"></i>` +
      `${REGIME_LABEL[r] || r}</span>`).join("");
    el.legend.innerHTML =
      items +
      `<span class="lg-item"><i class="lg-dash"></i>copy-last</span>`;
  }

  function fmt(v) {
    return (v === null || v === undefined) ? "—" : Number(v).toFixed(3);
  }

  function updateStats(cur) {
    if (!el.stats) return;
    const H = state.data.header;
    const ctx = H.context || {};
    const pss = (ctx.test_pss !== undefined) ? Number(ctx.test_pss).toFixed(2) : "—";
    const verdictRaw = ctx.h1_verdict || "";
    const verdict = verdictRaw === "h1_partially_supported"
      ? "H1 partially supported"
      : (verdictRaw || "—");
    const commit = (H.repo_commit || "").slice(0, 7);
    const prov = [
      H.layout_id ? `layout ${H.layout_id} (held-out)` : null,
      (H.checkpoint_seed !== undefined) ? `seed ${H.checkpoint_seed}` : null,
      commit ? `commit ${commit}` : null,
    ].filter(Boolean).join(" · ");

    el.stats.innerHTML =
      `<div class="lt-headline">` +
      `<span class="lt-pss" title="Predictive Skill Score on the locked test split (1 − E_model/E_copy)">` +
      `PSS <strong>${pss}</strong> <span class="lt-dim">held-out test</span></span>` +
      `<span class="lt-verdict">${verdict}</span></div>` +
      `<div class="lt-readout">step <strong>${cur.step}</strong> · ` +
      `<span style="color:${REGIME_COLOR[cur.regime] || MUTED}">${REGIME_LABEL[cur.regime] || cur.regime}</span> · ` +
      `model <strong>${fmt(cur.model_cosine_error)}</strong> · ` +
      `copy-last ${fmt(cur.copy_cosine_error)}</div>` +
      (prov ? `<div class="lt-prov" title="Provenance of the real prediction data">${prov}</div>` : "");
  }

  // ---- public API ----------------------------------------------------------
  function resize() {
    if (!el.canvas) return;
    sizeCanvas();
    draw();
  }

  // frac in [0, 1] from the main animation → index into the error sequence.
  function setPlayhead(frac) {
    if (!state.loaded) return;
    const n = state.data.steps.length;
    const f = Math.min(Math.max(frac, 0), 1);
    state.playIdx = Math.round(f * (n - 1));
    draw();
  }

  async function load() {
    try {
      const resp = await fetch(DATA_PATH, { cache: "no-cache" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      const data = await resp.json();
      if (!data || !Array.isArray(data.steps) || data.steps.length === 0) {
        throw new Error("empty or malformed prediction-error sequence");
      }
      state.data = data;
      let mx = 0;
      for (const s of data.steps) {
        mx = Math.max(mx, s.model_cosine_error || 0, s.copy_cosine_error || 0);
      }
      state.yMax = Math.max(0.02, mx * 1.08);
      state.loaded = true;
      state.failed = false;
      buildLegend();
    } catch (err) {
      // Expected before the Colab pass has produced + committed the JSON.
      state.failed = true;
      state.loaded = false;
      if (el.stats) {
        el.stats.innerHTML =
          `<div class="lt-headline"><span class="lt-verdict">H1 partially supported</span></div>` +
          `<div class="lt-prov">real prediction-error data not present yet — ` +
          `it is generated by the Colab visualization pass.</div>`;
      }
    }
    draw();
  }

  function init() {
    el.canvas = document.getElementById("latent");
    el.legend = document.getElementById("latent-legend");
    el.stats = document.getElementById("latent-stats");
    if (!el.canvas) return;               // panel not present — nothing to do
    sizeCanvas();
    drawPending("loading…");
    load();
  }

  return { init, resize, setPlayhead };
})();

// Expose the panel to replay.js and initialize it once the DOM is ready.
window.Latent = Latent;

if (document.readyState === "loading") {
  document.addEventListener(
    "DOMContentLoaded",
    () => Latent.init(),
    { once: true }
  );
} else {
  Latent.init();
}