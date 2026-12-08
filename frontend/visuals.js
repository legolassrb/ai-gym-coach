// Exercise visuals: the animated figure (default) or a short real-person clip.
// The choice is per device (like the theme). Clips are optional: any movement without one
// keeps showing the figure, so the app works before any clip is installed and offline.
import { figureSvg } from "./figures.js";
import { CLIPS } from "./clips/manifest.js";

const KEY = "gc.visuals";
const REDUCED = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

export const PLAY = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M7 4.5v15l13-7.5z"/></svg>';
export const PAUSE = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><rect x="6" y="5" width="4" height="14" rx="1"/><rect x="14" y="5" width="4" height="14" rx="1"/></svg>';

export function getVisuals() {
  try { return localStorage.getItem(KEY) === "real" ? "real" : "figure"; } catch { return "figure"; }
}
export function setVisuals(v) {
  try { localStorage.setItem(KEY, v === "real" ? "real" : "figure"); } catch {}
}
export const hasClip = (movement) => Object.hasOwn(CLIPS, movement);
export const clipCount = () => Object.keys(CLIPS).length;

/** Real-person clip for the live workout, with a credit line and a switch back to the figure. */
export function clipCard(movement, label) {
  const c = CLIPS[movement];
  return `<figure class="clip">
      <video src="clips/${esc(c.file)}" poster="clips/${esc(c.poster)}" muted loop playsinline preload="metadata"${REDUCED ? "" : " autoplay"}
        aria-label="${esc(label)}: demonstration clip"></video>
      <span class="clip-tag">Real person</span>
      <button class="clip-play" data-action="clip-toggle" aria-label="${REDUCED ? "Play" : "Pause"} clip">${REDUCED ? PLAY : PAUSE}</button>
    </figure>
    <div class="clip-foot">
      <span class="muted">Clip: <a href="${esc(c.page)}" target="_blank" rel="noopener">${esc(c.credit)}</a></span>
      <button class="btn-ghost small-btn" data-action="visuals" data-v="figure">Show figure</button>
    </div>`;
}

/** The two choices shown in Settings. */
export function visualsPicker() {
  const v = getVisuals();
  const n = clipCount();
  const sample = Object.keys(CLIPS)[0];
  const realPreview = sample
    ? `<img class="clip-prev" src="clips/${esc(CLIPS[sample].poster)}" alt="" />`
    : `<span class="clip-prev empty" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M10 9.5v5l4.5-2.5z"/></svg></span>`;
  return `<div class="visual-opts" role="radiogroup" aria-label="Exercise visuals">
      <button class="visual-opt" role="radio" data-action="visuals" data-v="figure" aria-checked="${v === "figure"}">
        ${figureSvg("squat", { label: "Animated figure preview" })}
        <strong>Animated figure</strong><span class="muted">Follows your theme · works offline</span></button>
      <button class="visual-opt" role="radio" data-action="visuals" data-v="real" aria-checked="${v === "real"}">
        ${realPreview}
        <strong>Real person</strong><span class="muted">Filmed demo · downloads once, then cached</span></button>
    </div>
    <p class="muted">${n ? `${n} of 16 movement types ${n === 1 ? "has" : "have"} a clip; the others show the figure.` : "No clips are installed yet, so the figure is shown until they're added."}</p>`;
}
