// Animated, themed exercise figures. Replaces the static stick-figure sketches.
// One realistic figure (body, hair, t-shirt, shorts, shoes) is built from ~14 body points.
// Each movement stores two poses (a = start, b = end); the figure eases between them.
// Colours come from CSS variables in figures.css, so switching theme needs no re-render.

const MOVES = {"squat":{"hi":["leg","torso"],"a":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[84.0,110.0],"ha":[90.0,94.0]},"b":{"head":[126.0,120.0],"sh":[116.0,138.0],"hip":[84.0,190.0],"knee":[136.0,196.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[104.0,156.0],"ha":[110.0,140.0]},"eqA":{"plate":[92,94]},"eqB":{"plate":[112,140]}},"hinge":{"hi":["leg","torso"],"a":{"head":[146.0,106.0],"sh":[128.0,120.0],"hip":[78.0,170.0],"knee":[122.0,200.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[128.0,160.0],"ha":[127.0,205.0]},"b":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[104.0,125.0],"ha":[106.0,162.0]},"eqA":{"plate":[127,215]},"eqB":{"plate":[106,170]}},"lunge":{"hi":["leg","leg2"],"a":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"knee2":[98.0,190.0],"ank2":[96.0,234.0],"toe2":[118.0,236.0],"el":[104.0,125.0],"ha":[106.0,160.0]},"b":{"head":[104.0,86.0],"sh":[102.0,104.0],"hip":[100.0,160.0],"knee":[140.0,194.0],"ank":[140.0,234.0],"toe":[162.0,236.0],"knee2":[82.0,224.0],"ank2":[50.0,224.0],"toe2":[40.0,236.0],"el":[104.0,140.0],"ha":[106.0,174.0]},"eqA":{"db":[106,160]},"eqB":{"db":[106,174]}},"horizontal_press":{"hi":["arm","torso"],"a":{"head":[162.0,164.0],"sh":[140.0,170.0],"hip":[62.0,170.0],"knee":[36.0,178.0],"ank":[32.0,234.0],"toe":[50.0,236.0],"el":[142.0,130.0],"ha":[142.0,94.0]},"b":{"head":[162.0,164.0],"sh":[140.0,170.0],"hip":[62.0,170.0],"knee":[36.0,178.0],"ank":[32.0,234.0],"toe":[50.0,236.0],"el":[118.0,176.0],"ha":[140.0,146.0]},"eqA":{"bench":true,"plate":[142,94]},"eqB":{"bench":true,"plate":[140,146]}},"vertical_press":{"hi":["arm"],"a":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[112.0,120.0],"ha":[116.0,90.0]},"b":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[110.0,58.0],"ha":[106.0,28.0]},"eqA":{"plate":[116,90]},"eqB":{"plate":[106,28]}},"push_up":{"hi":["arm","torso"],"a":{"head":[182.0,166.0],"sh":[160.0,178.0],"hip":[100.0,202.0],"knee":[68.0,216.0],"ank":[36.0,230.0],"toe":[28.0,236.0],"el":[160.0,206.0],"ha":[160.0,234.0]},"b":{"head":[182.0,204.0],"sh":[160.0,214.0],"hip":[102.0,220.0],"knee":[68.0,226.0],"ank":[36.0,230.0],"toe":[28.0,236.0],"el":[136.0,210.0],"ha":[160.0,234.0]},"eqA":{},"eqB":{}},"horizontal_pull":{"hi":["arm","torso"],"a":{"head":[136.0,82.0],"sh":[115.0,100.0],"hip":[55.0,140.0],"knee":[72.0,186.0],"ank":[60.0,232.0],"toe":[82.0,234.0],"el":[118.0,140.0],"ha":[120.0,180.0]},"b":{"head":[136.0,82.0],"sh":[115.0,100.0],"hip":[55.0,140.0],"knee":[72.0,186.0],"ank":[60.0,232.0],"toe":[82.0,234.0],"el":[88.0,110.0],"ha":[110.0,142.0]},"eqA":{"plate":[120,180]},"eqB":{"plate":[110,142]}},"vertical_pull":{"hi":["arm","arm2","torso"],"a":{"head":[100.0,78.0],"sh":[100.0,98.0],"hip":[100.0,154.0],"knee":[100.0,198.0],"ank":[100.0,236.0],"toe":[100.0,236.0],"el":[92.0,66.0],"ha":[86.0,34.0],"el2":[108.0,66.0],"ha2":[114.0,34.0]},"b":{"head":[100.0,18.0],"sh":[100.0,44.0],"hip":[100.0,100.0],"knee":[100.0,144.0],"ank":[100.0,184.0],"toe":[100.0,184.0],"el":[70.0,54.0],"ha":[84.0,34.0],"el2":[130.0,54.0],"ha2":[116.0,34.0]},"eqA":{"hbar":true},"eqB":{"hbar":true}},"curl":{"hi":["arm"],"a":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[104.0,125.0],"ha":[106.0,165.0]},"b":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[104.0,130.0],"ha":[130.0,104.0]},"eqA":{"db":[106,165]},"eqB":{"db":[130,104]}},"core":{"hi":["torso"],"a":{"head":[182.0,178.0],"sh":[160.0,190.0],"hip":[104.0,204.0],"knee":[70.0,216.0],"ank":[36.0,230.0],"toe":[28.0,236.0],"el":[158.0,234.0],"ha":[190.0,234.0]},"b":{"head":[182.0,178.0],"sh":[160.0,190.0],"hip":[104.0,198.0],"knee":[70.0,213.0],"ank":[36.0,230.0],"toe":[28.0,236.0],"el":[158.0,234.0],"ha":[190.0,234.0]},"eqA":{},"eqB":{}},"triceps":{"hi":["arm"],"a":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[100.0,46.0],"ha":[112.0,18.0]},"b":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[100.0,46.0],"ha":[82.0,70.0]},"eqA":{"db":[112,18]},"eqB":{"db":[82,70]}},"lateral_raise":{"hi":["arm","arm2"],"a":{"head":[100.0,70.0],"sh":[100.0,90.0],"hip":[100.0,148.0],"knee":[92.0,192.0],"ank":[90.0,236.0],"toe":[90.0,236.0],"knee2":[108.0,192.0],"ank2":[110.0,236.0],"toe2":[110.0,236.0],"el":[88.0,124.0],"ha":[86.0,158.0],"el2":[112.0,124.0],"ha2":[114.0,158.0]},"b":{"head":[100.0,70.0],"sh":[100.0,90.0],"hip":[100.0,148.0],"knee":[92.0,192.0],"ank":[90.0,236.0],"toe":[90.0,236.0],"knee2":[108.0,192.0],"ank2":[110.0,236.0],"toe2":[110.0,236.0],"el":[64.0,98.0],"ha":[38.0,100.0],"el2":[136.0,98.0],"ha2":[162.0,100.0]},"eqA":{"db":[86,158],"db2":[114,158]},"eqB":{"db":[38,100],"db2":[162,100]}},"calf":{"hi":["leg"],"a":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[104.0,125.0],"ha":[106.0,160.0]},"b":{"head":[106.0,58.0],"sh":[102.0,76.0],"hip":[100.0,133.0],"knee":[102.0,178.0],"ank":[104.0,222.0],"toe":[124.0,236.0],"el":[104.0,113.0],"ha":[106.0,148.0]},"eqA":{},"eqB":{}},"carry":{"hi":["arm","torso"],"a":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[110.0,190.0],"ank":[118.0,234.0],"toe":[138.0,236.0],"knee2":[92.0,192.0],"ank2":[80.0,230.0],"toe2":[94.0,236.0],"el":[102.0,125.0],"ha":[103.0,162.0],"el2":[100.0,125.0],"ha2":[101.0,162.0]},"b":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[92.0,192.0],"ank":[80.0,230.0],"toe":[94.0,236.0],"knee2":[110.0,190.0],"ank2":[118.0,234.0],"toe2":[138.0,236.0],"el":[102.0,125.0],"ha":[103.0,162.0],"el2":[100.0,125.0],"ha2":[101.0,162.0]},"eqA":{"db":[103,162],"db2":[101,162]},"eqB":{"db":[103,162],"db2":[101,162]}},"cardio":{"hi":["leg","leg2"],"a":{"head":[114.0,76.0],"sh":[108.0,94.0],"hip":[100.0,150.0],"knee":[126.0,178.0],"ank":[116.0,220.0],"toe":[134.0,224.0],"knee2":[86.0,196.0],"ank2":[64.0,214.0],"toe2":[58.0,232.0],"el":[122.0,116.0],"ha":[138.0,100.0],"el2":[88.0,118.0],"ha2":[82.0,140.0]},"b":{"head":[114.0,76.0],"sh":[108.0,94.0],"hip":[100.0,150.0],"knee":[86.0,196.0],"ank":[64.0,214.0],"toe":[58.0,232.0],"knee2":[126.0,178.0],"ank2":[116.0,220.0],"toe2":[134.0,224.0],"el":[88.0,118.0],"ha":[82.0,140.0],"el2":[122.0,116.0],"ha2":[138.0,100.0]},"eqA":{},"eqB":{}},"mobility":{"hi":["torso"],"a":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[104.0,125.0],"ha":[106.0,160.0],"el2":[98.0,125.0],"ha2":[96.0,160.0]},"b":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[106.0,50.0],"ha":[110.0,18.0],"el2":[98.0,50.0],"ha2":[94.0,18.0]},"eqA":{},"eqB":{}},"general":{"hi":["leg"],"a":{"head":[106.0,70.0],"sh":[102.0,88.0],"hip":[100.0,145.0],"knee":[102.0,190.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[104.0,125.0],"ha":[106.0,160.0]},"b":{"head":[112.0,86.0],"sh":[106.0,104.0],"hip":[92.0,160.0],"knee":[118.0,196.0],"ank":[100.0,234.0],"toe":[122.0,236.0],"el":[130.0,104.0],"ha":[156.0,102.0]},"eqA":{},"eqB":{}}};

const r1 = (v) => Math.round(v * 10) / 10;
const circ = (c, r) => c ? `M${r1(c[0] - r)} ${r1(c[1])}a${r} ${r} 0 1 0 ${r1(2 * r)} 0a${r} ${r} 0 1 0 ${r1(-2 * r)} 0Z` : "";
// Tapered limb: two end circles joined by a quad, all wound the same way so overlaps merge (nonzero fill).
function cap(A, B, ra, rb) {
  if (!A || !B) return "";
  const dx = B[0] - A[0], dy = B[1] - A[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L;
  let p = [[A[0] + nx * ra, A[1] + ny * ra], [B[0] + nx * rb, B[1] + ny * rb], [B[0] - nx * rb, B[1] - ny * rb], [A[0] - nx * ra, A[1] - ny * ra]];
  let area = 0;
  for (let i = 0; i < 4; i++) { const a = p[i], b = p[(i + 1) % 4]; area += a[0] * b[1] - b[0] * a[1]; }
  if (area > 0) p.reverse();
  return "M" + p.map((q) => `${r1(q[0])} ${r1(q[1])}`).join("L") + "Z" + circ(A, ra) + circ(B, rb);
}
const lerp = (A, B, t) => (A && B) ? [A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t] : null;

// Returns { partKey: pathData } for one frame. P(k) gives a body point, eq gives equipment positions.
function geometry(P, hi, eq) {
  const hip = P("hip"), sh = P("sh"), hd = P("head"), o = {};
  const leg = (kn, an, to, s) => {
    o["thigh" + s] = cap(hip, kn, 11, 8); o["shin" + s] = cap(kn, an, 7.5, 5);
    o["shoe" + s] = (an && to) ? cap(lerp(to, an, 1.25), to, 5.6, 4.4) : "";
    o["shorts" + s] = cap(hip, lerp(hip, kn, 0.58), 13.5, 11.5);
  };
  const arm = (el, ha, s) => {
    o["upper" + s] = cap(sh, el, 7, 5.5); o["fore" + s] = cap(el, ha, 5, 3.8); o["hand" + s] = circ(ha, 4.6);
    o["sleeve" + s] = cap(sh, lerp(sh, el, 0.45), 8.6, 7.6);
  };
  leg(P("knee"), P("ank"), P("toe"), "");
  // Far leg: its own pose when given, otherwise the near leg shifted back a little so both legs show.
  const mirrored = !P("knee2");
  const back = (q) => q && [q[0] - 5, q[1] - 1];
  if (mirrored) leg(back(P("knee")), back(P("ank")), back(P("toe")), "2");
  else leg(P("knee2"), P("ank2"), P("toe2"), "2");
  arm(P("el"), P("ha"), ""); arm(P("el2"), P("ha2"), "2");
  o.neck = cap(sh, lerp(sh, hd, 0.6), 5.5, 5.2);
  o.torso = cap(hip, sh, 13, 16.5);
  o.hair = circ([hd[0] - 2.2, hd[1] - 2.2], 12.6);
  o.face = circ([hd[0] + 1, hd[1] + 0.8], 11.6);
  const has = (k) => hi.includes(k);
  o.hiTorso = has("torso") ? o.torso : "";
  o.hiArm = has("arm") ? o.upper + o.fore : "";
  o.hiArm2 = has("arm2") ? o.upper2 + o.fore2 : "";
  o.hiLeg = has("leg") ? o.thigh + o.shin : "";
  o.hiLeg2 = has("leg2") || (mirrored && has("leg")) ? o.thigh2 + o.shin2 : "";
  o.silhouette = ["thigh2", "shin2", "shoe2", "shorts2", "upper2", "fore2", "hand2", "sleeve2", "thigh", "shin", "shoe", "shorts", "neck", "torso", "hair", "face", "upper", "fore", "hand", "sleeve"].map((k) => o[k]).join("");
  o.plate = circ(eq.plate, 21); o.plateHole = circ(eq.plate, 5);
  const db = (q) => q ? cap([q[0] - 12, q[1] + 5], [q[0] + 12, q[1] - 5], 7, 7) : "";
  o.db = db(eq.db) + db(eq.db2);
  o.hbar = eq.hbar ? cap([50, 34], [150, 34], 3.5, 3.5) : "";
  o.bench = eq.bench ? cap([42, 189], [168, 189], 7, 7) + cap([60, 196], [60, 234], 3, 3) + cap([150, 196], [150, 234], 3, 3) : "";
  return o;
}

function frame(key, p) {
  const m = MOVES[key] ?? MOVES.general;
  const L = (a, b) => (a && b) ? [a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p] : null;
  const eq = { plate: L(m.eqA.plate, m.eqB.plate), db: L(m.eqA.db, m.eqB.db), db2: L(m.eqA.db2, m.eqB.db2), hbar: !!m.eqA.hbar, bench: !!m.eqA.bench };
  return geometry((k) => L(m.a[k], m.b[k]), m.hi, eq);
}

// Draw order (back to front) and the CSS class of each part. "b" = far-side limb, drawn darker.
const LAYERS = [
  ["bench", "bench"],
  ["silhouette", "sil sil-shadow"], ["silhouette", "sil sil-outline"],
  ["silhouette", "sil sil-holo-line"], ["silhouette", "sil sil-holo-bg"], ["silhouette", "sil sil-holo-fill"],
  ["thigh2", "part skin b"], ["shin2", "part skin b"], ["shoe2", "part shoe b"], ["shorts2", "part shorts b"],
  ["upper2", "part skin b"], ["fore2", "part skin b"], ["hand2", "part skin b"], ["sleeve2", "part shirt b"],
  ["hiLeg2", "hi"], ["hiArm2", "hi"],
  ["thigh", "part skin"], ["shin", "part skin"], ["shoe", "part shoe"], ["shorts", "part shorts"], ["hiLeg", "hi"],
  ["neck", "part skin"], ["torso", "part shirt"], ["hiTorso", "hi"], ["hair", "part hair"], ["face", "part skin"],
  ["hbar", "equip"],
  ["upper", "part skin"], ["fore", "part skin"], ["hand", "part skin"], ["sleeve", "part shirt"], ["hiArm", "hi"],
  ["plate", "equip"], ["plateHole", "hole"], ["db", "equip"],
];

const escAttr = (v) => String(v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

const REDUCED = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;

/** SVG markup for an exercise. animate=false draws the finished position (use for small/list items). */
export function figureSvg(movement, { size = "", animate = true, label = "" } = {}) {
  const key = MOVES[movement] ? movement : "general";
  const d = frame(key, 1);
  const paths = LAYERS.map(([k, cls]) => `<path class="${cls}" data-k="${k}" d="${d[k] || ""}"${cls.includes("sil-shadow") ? ' transform="translate(4 4)"' : ""}/>`).join("");
  const anim = animate && !REDUCED ? ` data-anim="1" data-i="${Object.keys(MOVES).indexOf(key)}"` : "";
  return `<svg class="fig ${size}" viewBox="-91 -6 382 252" data-move="${key}"${anim} role="img" aria-label="${escAttr(label || key.replace(/_/g, " "))}">
    <path class="floor" d="M-80 237 L280 237"/>${paths}</svg>`;
}

// One shared loop updates every animated figure on screen. The phase comes from the clock and the
// movement (data-i), so a figure keeps its place in the rep when render() rebuilds the view. It looks them up each frame,
// so it keeps working when render() replaces the view's HTML.
let last = 0;
function loop(now) {
  requestAnimationFrame(loop);
  if (document.hidden || now - last < 33) return; // ~30 fps is plenty
  last = now;
  const figs = document.querySelectorAll("svg.fig[data-anim]");
  if (!figs.length) return;
  const t = now / 1000;
  figs.forEach((svg) => {
    const q = 0.5 - 0.5 * Math.cos(2 * Math.PI * (t / 2.6 + Number(svg.dataset.i || 0) * 0.09));
    const p = Math.min(1, Math.max(0, (q - 0.08) / 0.84)); // short hold at each end of the rep
    const d = frame(svg.dataset.move, p);
    svg.querySelectorAll("path[data-k]").forEach((el) => el.setAttribute("d", d[el.dataset.k] || ""));
  });
}
if (!REDUCED && typeof requestAnimationFrame === "function") requestAnimationFrame(loop);

export const FIGURE_MOVEMENTS = Object.keys(MOVES);

// Keyword fallback for exercises without a movement tag (older history, manual logs). First match wins.
const RULES = [
  ["mobility", /stretch|mobility|yoga|foam|cat.?cow|warm.?up/],
  ["cardio", /\brun|jog|sprint|bike|cycl|rower|rowing machine|erg\b|elliptical|jump|burpee|skip|rope|cardio|stair/],
  ["calf", /calf|calves/],
  ["hinge", /deadlift|\brdl\b|romanian|good morning|hip thrust|glute bridge|swing|leg curl|hamstring|back extension|hyperextension/],
  ["lunge", /lunge|split squat|step.?up|bulgarian/],
  ["squat", /squat|leg press|hack|leg extension|wall sit/],
  ["vertical_pull", /pull.?up|chin.?up|pulldown|pull.?down|lat\b/],
  ["horizontal_pull", /row|face pull|reverse fly/],
  ["curl", /curl/],
  ["triceps", /tricep|pushdown|push.?down|skull|dip|kickback|overhead extension/],
  ["core", /plank|crunch|sit.?up|\babs?\b|core|dead bug|hollow|russian|leg raise|pallof|bird dog|rollout|twist/],
  ["lateral_raise", /lateral|raise|fly|flye|rear delt|shrug/],
  ["vertical_press", /overhead|shoulder press|military|\bohp\b|arnold|push press|landmine press/],
  ["push_up", /push.?up|press.?up/],
  ["horizontal_press", /bench|chest press|incline|decline|floor press|dumbbell press|press/],
  ["carry", /carry|farmer|suitcase|walk|kettlebell/],
];

export function movementFor(name, movement) {
  if (movement && MOVES[movement]) return movement;
  const n = String(name ?? "").toLowerCase();
  return RULES.find(([, re]) => re.test(n))?.[0] ?? "general";
}
