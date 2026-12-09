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
export const hasClip = (movement) => Object.prototype.hasOwnProperty.call(CLIPS, movement);
export const clipCount = () => Object.keys(CLIPS).length;

/** Real-person clip for the live workout, with a credit line and a switch back to the figure.
 *  The play button starts as "Play" and only switches to "Pause" once the video really plays,
 *  so a phone that blocks autoplay (e.g. iOS Low Power Mode) shows a working Play button. */
export function clipCard(movement, label) {
  const c = CLIPS[movement];
  return `<figure class="clip" data-action="clip-toggle" data-move="${esc(movement)}" data-label="${esc(label)}">
      <video src="clips/${esc(c.file)}" poster="clips/${esc(c.poster)}" muted loop playsinline webkit-playsinline preload="auto"${REDUCED ? "" : " autoplay"}
        aria-label="${esc(label)}: demonstration clip"></video>
      <span class="clip-tag">Real person</span>
      <button class="clip-play" data-action="clip-toggle" aria-label="Play clip">${PLAY}</button>
    </figure>
    <div class="clip-foot">
      <span class="muted">Clip: <a href="${esc(c.page)}" target="_blank" rel="noopener">${esc(c.credit)}</a></span>
      <button class="btn-ghost small-btn" data-action="visuals" data-v="figure">Show figure</button>
    </div>`;
}

/** Play or pause the clip in this .clip figure (called from the app's click handler). */
export function toggleClip(el) {
  const video = el.closest(".clip")?.querySelector("video");
  if (!video) return;
  if (video.paused) { video.muted = true; video.play().catch(() => {}); } else video.pause();
}

function syncButton(video) {
  const btn = video.closest(".clip")?.querySelector(".clip-play");
  if (!btn) return;
  const playing = !video.paused;
  btn.innerHTML = playing ? PAUSE : PLAY;
  btn.setAttribute("aria-label", `${playing ? "Pause" : "Play"} clip`);
}

// Media events don't bubble, so listen in the capture phase on the document. This keeps working
// when render() replaces the view's HTML.
if (typeof document !== "undefined") {
  document.addEventListener("playing", (e) => { if (e.target.closest?.(".clip")) syncButton(e.target); }, true);
  document.addEventListener("pause", (e) => { if (e.target.closest?.(".clip")) syncButton(e.target); }, true);
  // A clip that can't load (offline and never viewed, missing file, unsupported) falls back to the figure.
  document.addEventListener("error", (e) => {
    const fig = e.target.closest?.(".clip");
    if (!fig || e.target.tagName !== "VIDEO") return;
    fig.nextElementSibling?.classList.contains("clip-foot") && fig.nextElementSibling.remove();
    const head = fig.parentElement?.querySelector(".ex-head");
    if (head && !head.querySelector("svg.fig")) head.insertAdjacentHTML("afterbegin", figureSvg(fig.dataset.move, { label: fig.dataset.label }));
    fig.remove();
  }, true);
  // iOS sometimes ignores the autoplay attribute on videos added with innerHTML: nudge new clips.
  const kick = () => {
    if (REDUCED) return;
    document.querySelectorAll(".clip video").forEach((v) => {
      if (v.dataset.kicked) return;
      v.dataset.kicked = "1"; v.muted = true; v.play().catch(() => {});
    });
  };
  const start = () => new MutationObserver(kick).observe(document.body, { childList: true, subtree: true });
  if (document.body) start(); else document.addEventListener("DOMContentLoaded", start);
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
