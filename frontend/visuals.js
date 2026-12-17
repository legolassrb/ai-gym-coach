// Exercise visuals: the theme-styled animated figure (default) or a two-panel pencil sketch
// (start -> finish) drawn in the style of the selected theme. The choice is per device, like the
// theme. Sketches exist for every movement type and every theme; they are rendered by
// scripts/sketches/ into frontend/sketches/<theme>/<movement>-<1|2>.webp.
import { figureSvg, FIGURE_MOVEMENTS } from "./figures.js";

const KEY = "gc.visuals";
const THEMES = ["main", "cyber", "pastel", "forest", "brutal", "frost", "synth", "sunset", "mono"];
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

// Short coaching captions for the two panels.
const CAPTIONS = {
  squat: ["Stand tall, bar on upper back", "Hips back & down to parallel"],
  hinge: ["Bar over mid-foot, flat back", "Stand up, hips through"],
  lunge: ["Stand, dumbbells at sides", "Step back, knee near the floor"],
  horizontal_press: ["Arms locked over shoulders", "Lower to the lower chest"],
  vertical_press: ["Bar at the collarbones", "Press overhead, lock out"],
  push_up: ["Straight plank, hands under shoulders", "Chest just above the floor"],
  horizontal_pull: ["Hinge ~45°, arms long", "Pull the bar to the lower ribs"],
  vertical_pull: ["Dead hang", "Chin over the bar"],
  curl: ["Arms long, elbows at sides", "Curl to the shoulders"],
  triceps: ["Dumbbell overhead", "Lower behind the head"],
  lateral_raise: ["Dumbbells at sides", "Raise to shoulder height"],
  calf: ["Heels down", "Up on the balls of the feet"],
  core: ["Forearms down, knees down", "Lift into a straight plank, hold"],
  carry: ["Stand tall, weights at sides", "Walk with short, steady steps"],
  cardio: ["Drive the knee", "Switch, swing the arms"],
  mobility: ["Reach tall overhead", "Fold forward, soft knees"],
  general: ["Feet together", "Jump wide, arms overhead"],
};

// "real" is the stored value (kept from the earlier "Real person" option) for the sketch mode.
export function getVisuals() {
  try { return localStorage.getItem(KEY) === "real" ? "real" : "figure"; } catch { return "figure"; }
}
export function setVisuals(v) {
  try { localStorage.setItem(KEY, v === "real" ? "real" : "figure"); } catch {}
}
export const hasSketch = (movement) => FIGURE_MOVEMENTS.includes(movement);

function theme() {
  const t = document.documentElement.getAttribute("data-theme");
  return THEMES.includes(t) ? t : "main";
}
const src = (movement, n) => `sketches/${theme()}/${movement}-${n}.webp`;

const ARROW = '<svg class="sketch-arrow" viewBox="0 0 26 40" aria-hidden="true"><path d="M3 21 C 9 18, 14 22, 21 19"/><path d="M15 13 L22 19 L15 26"/></svg>';

/** Two numbered panels, start -> finish, in the current theme's sketch style. */
export function sketchCard(movement, label) {
  const m = hasSketch(movement) ? movement : "general";
  const [c1, c2] = CAPTIONS[m];
  const panel = (n, cap) => `<figure class="sketch-panel p${n}">
      <div class="sketch-frame"><img src="${src(m, n)}" alt="${esc(label)}: ${n === 1 ? "start" : "finish"}, ${esc(cap)}" width="360" height="360" /><span class="sketch-num" aria-hidden="true">${n}</span></div>
      <figcaption>${esc(cap)}</figcaption></figure>`;
  return `<div class="sketch-strip" data-move="${esc(m)}" data-label="${esc(label)}">${panel(1, c1)}${ARROW}${panel(2, c2)}</div>
    <div class="sketch-foot"><button class="btn-ghost small-btn" data-action="visuals" data-v="figure">Show figure</button></div>`;
}

// If a sketch can't load (offline before it was ever viewed), show the animated figure instead.
if (typeof document !== "undefined") {
  document.addEventListener("error", (e) => {
    const strip = e.target.closest?.(".sketch-strip");
    if (!strip || e.target.tagName !== "IMG") return;
    if (strip.nextElementSibling?.classList.contains("sketch-foot")) strip.nextElementSibling.remove();
    const head = strip.parentElement?.querySelector(".ex-head");
    if (head && !head.querySelector("svg.fig")) head.insertAdjacentHTML("afterbegin", figureSvg(strip.dataset.move, { label: strip.dataset.label }));
    strip.remove();
  }, true);
}

/** The two choices shown in Settings. */
export function visualsPicker() {
  const v = getVisuals();
  return `<div class="visual-opts" role="radiogroup" aria-label="Exercise visuals">
      <button class="visual-opt" role="radio" data-action="visuals" data-v="figure" aria-checked="${v === "figure"}">
        ${figureSvg("squat", { label: "Animated figure preview" })}
        <strong>Animated figure</strong><span class="muted">Moves, in your theme’s colours</span></button>
      <button class="visual-opt" role="radio" data-action="visuals" data-v="real" aria-checked="${v === "real"}">
        <span class="sketch-prev"><img src="${src("squat", 1)}" alt="" /><img src="${src("squat", 2)}" alt="" /></span>
        <strong>Pencil sketch</strong><span class="muted">Start → finish, drawn in your theme’s style</span></button>
    </div>
    <p class="muted">Both work offline once viewed. The History list always uses the figure.</p>`;
}
