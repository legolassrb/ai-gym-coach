"""Realistic-person exercise loops.

A shaded human figure (skin, t-shirt, shorts, shoes, hair, face) is posed with fixed bone
lengths: keyframes give hip/shoulder positions, torso angle and hand/foot targets, and two-bone
IK places elbows and knees, so limbs never stretch. Keyframes are eased with exercise tempo
(slow lowering, short pause, faster lift). Each frame is an SVG rendered by rsvg-convert; frames
become an animated WebP (transparent, for the app) and a GIF (preview).
"""
import math, os, subprocess, sys, json, shutil

# ---------------- skeleton ----------------
SHIN, THIGH, TORSO, UARM, FARM, NECK = 46, 47, 56, 33, 30, 19
FLOOR = 236
ANK_Y = 227

def add(a, b): return (a[0] + b[0], a[1] + b[1])
def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def mul(a, k): return (a[0] * k, a[1] * k)
def length(a): return math.hypot(a[0], a[1])
def norm(a):
    l = length(a) or 1
    return (a[0] / l, a[1] / l)
def lerp(a, b, t): return a + (b - a) * t
def lerp2(a, b, t): return (lerp(a[0], b[0], t), lerp(a[1], b[1], t))
def ang_dir(deg):  # degrees from vertical-up, + = toward +x (facing direction)
    r = math.radians(deg)
    return (math.sin(r), -math.cos(r))

def ik(A, T, l1, l2, pref):
    """Two-bone IK: joint between A and T; pick the solution pointing most along pref."""
    d = sub(T, A); dist = length(d)
    dist = max(min(dist, l1 + l2 - 0.01), abs(l1 - l2) + 0.01)
    base = math.atan2(d[1], d[0])
    a = math.acos(max(-1, min(1, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist))))
    c1 = add(A, (l1 * math.cos(base + a), l1 * math.sin(base + a)))
    c2 = add(A, (l1 * math.cos(base - a), l1 * math.sin(base - a)))
    mid = add(A, mul(norm(d), l1 * 0.5))
    s1 = (c1[0] - mid[0]) * pref[0] + (c1[1] - mid[1]) * pref[1]
    s2 = (c2[0] - mid[0]) * pref[0] + (c2[1] - mid[1]) * pref[1]
    joint = c1 if s1 >= s2 else c2
    end = add(joint, mul(norm(sub(T, joint)), l2))
    return joint, end

# ---------------- poses ----------------
def solve(k, M):
    """Keyframe dict -> joint positions."""
    j = {}
    tdir = ang_dir(k["torso"])
    if "line" in k:  # rigid straight body (push-up, plank): ankle + angle above horizontal, head toward +x
        ank = k["line"][0]; th = math.radians(k["line"][1])
        d = (math.cos(th), -math.sin(th))
        j["ank"] = ank; j["knee"] = add(ank, mul(d, SHIN)); j["hip"] = add(j["knee"], mul(d, THIGH))
        j["sh"] = add(j["hip"], mul(d, TORSO)); tdir = d
        j["toe"] = k.get("toe", add(ank, (-6, 8)))
    else:
        if "sh" in k: j["sh"] = k["sh"]; j["hip"] = sub(k["sh"], mul(tdir, TORSO))
        else: j["hip"] = k["hip"]; j["sh"] = add(k["hip"], mul(tdir, TORSO))
        legpref = k.get("knee_pref", (1, 0))
        if "ank" in k:
            j["knee"], j["ank"] = ik(j["hip"], k["ank"], THIGH, SHIN, legpref)
        else:  # hanging legs by angles
            ta, sa = k.get("legs", (180, 200))
            j["knee"] = add(j["hip"], mul(ang_dir(ta), THIGH)); j["ank"] = add(j["knee"], mul(ang_dir(sa), SHIN))
        j["toe"] = k.get("toe", add(j["ank"], (19, 7)))
        if "ank2" in k:
            j["knee2"], j["ank2"] = ik(j["hip"], k["ank2"], THIGH, SHIN, k.get("knee2_pref", legpref))
            j["toe2"] = k.get("toe2", add(j["ank2"], (19, 7)))
        elif "legs2" in k:
            ta, sa = k["legs2"]
            j["knee2"] = add(j["hip"], mul(ang_dir(ta), THIGH)); j["ank2"] = add(j["knee2"], mul(ang_dir(sa), SHIN))
            j["toe2"] = add(j["ank2"], (19, 7))
    j["tdir"] = tdir
    # arms
    def arm(sfx, hand_key, ang_key, pref):
        sh = add(j["sh"], k.get("sh_off" + sfx, (0, 0)))
        if hand_key in k:
            el, ha = ik(sh, k[hand_key], UARM, FARM, k.get("elbow_pref" + sfx, pref))
        else:
            ua, fa = k.get(ang_key, (178, 176))
            el = add(sh, mul(ang_dir(ua), UARM)); ha = add(el, mul(ang_dir(fa), FARM))
        j["el" + sfx], j["ha" + sfx] = el, ha
    arm("", "hand", "arm", k.get("elbow_pref", (-1, 1)))
    arm("2", "hand2" if "hand2" in k else "hand", "arm2" if "arm2" in k else "arm", k.get("elbow_pref", (-1, 1)))
    j["head"] = add(j["sh"], mul(ang_dir(math.degrees(math.atan2(tdir[0], -tdir[1])) + k.get("head_tilt", 0)), NECK))
    return j

def interp_key(a, b, t):
    out = {}
    for key in a:
        if key not in b: out[key] = a[key]; continue
        va, vb = a[key], b[key]
        if isinstance(va, (int, float)): out[key] = lerp(va, vb, t)
        elif isinstance(va, tuple) and len(va) == 2 and all(isinstance(x, (int, float)) for x in va): out[key] = lerp2(va, vb, t)
        elif key == "line": out[key] = (lerp2(va[0], vb[0], t), lerp(va[1], vb[1], t))
        else: out[key] = va if t < 0.5 else vb
    return out

def ease(t, kind):
    if kind == "lin": return t
    if kind == "in": return t * t
    if kind == "out": return 1 - (1 - t) ** 2
    return t * t * (3 - 2 * t)  # inout

def timeline(M, fps):
    """M['seq'] = [(key_index, seconds_to_reach, ease), ...] cycling; M['hold'] per step optional."""
    keys = M["keys"]; frames = []
    cur = M["seq"][0][0]
    steps = M["seq"][1:] + [M["seq"][0]]
    for nxt, secs, kind in steps:
        n = max(1, round(secs * fps))
        for i in range(n):
            t = ease(i / n, kind)
            frames.append(interp_key(keys[cur], keys[nxt], t) if nxt != cur else dict(keys[cur]))
        cur = nxt
    return frames

# ---------------- drawing ----------------
PAL = dict(
    skin=("#E2AC86", "#C78C67", "#94603F"), shirt=("#5A6472", "#3A424E", "#1F242C"),
    shorts=("#3A3E46", "#1E2126", "#0C0D10"), shoe=("#FFFFFF", "#E6E9ED", "#AAB1BA"),
    hair=("#4A3A30", "#2A201A", "#150F0B"),
)
def darker(hexc, k):
    c = int(hexc[1:], 16); r, g, b = c >> 16, (c >> 8) & 255, c & 255
    return "#%02X%02X%02X" % (int(r * k), int(g * k), int(b * k))

class Canvas:
    def __init__(self): self.defs = []; self.body = []; self.n = 0
    def grad(self, p1, p2, stops):
        self.n += 1; gid = f"g{self.n}"
        st = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
        self.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" x2="{p2[0]:.1f}" y2="{p2[1]:.1f}">{st}</linearGradient>')
        return f"url(#{gid})"
    def add(self, s): self.body.append(s)

LIGHT = norm((-0.55, -1.0))  # light from upper left

def capsule_path(A, B, ra, rb):
    """Tapered capsule: side quad plus round ends, as one path; every piece is wound the same
    way (counter-clockwise on screen) so nonzero filling merges them without holes."""
    d = norm(sub(B, A)); n = (-d[1], d[0])
    p = [add(A, mul(n, ra)), add(B, mul(n, rb)), add(B, mul(n, -rb)), add(A, mul(n, -ra))]
    area = sum(p[i][0] * p[(i + 1) % 4][1] - p[(i + 1) % 4][0] * p[i][1] for i in range(4))
    if area > 0: p.reverse()
    f = lambda q: f"{q[0]:.1f} {q[1]:.1f}"
    circ = lambda c, r: f"M{c[0] - r:.1f} {c[1]:.1f}a{r} {r} 0 1 0 {2 * r:.1f} 0a{r} {r} 0 1 0 {-2 * r:.1f} 0Z"
    return "M" + "L".join(f(q) for q in p) + "Z" + circ(A, ra) + circ(B, rb)

def limb(cv, A, B, ra, rb, pal, shade=1.0, bulge=None):
    """Shaded tapered limb; bulge=(t, r) adds a muscle belly."""
    if A is None or B is None: return
    cols = [darker(c, shade) for c in pal]
    d = norm(sub(B, A)); n = (-d[1], d[0])
    if n[0] * LIGHT[0] + n[1] * LIGHT[1] < 0: n = mul(n, -1)
    r = max(ra, rb, bulge[1] if bulge else 0)
    mid = lerp2(A, B, 0.5)
    fill = cv.grad(add(mid, mul(n, r)), add(mid, mul(n, -r)), [(0, cols[0]), (0.42, cols[1]), (1, cols[2])])
    if bulge:
        t, rm = bulge; M = lerp2(A, B, t)
        cv.add(f'<path d="{capsule_path(A, M, ra, rm)}" fill="{fill}"/><path d="{capsule_path(M, B, rm, rb)}" fill="{fill}"/>')
    else:
        cv.add(f'<path d="{capsule_path(A, B, ra, rb)}" fill="{fill}"/>')

def torso_shape(cv, hip, sh, front, shade=1.0, pal=None):
    """Torso outline with chest, waist, glutes and upper back; front = unit normal toward chest."""
    ax = norm(sub(sh, hip)); L = length(sub(sh, hip))
    prof_f = [(0, 12.5), (0.3, 12), (0.62, 15.5), (0.82, 17), (1, 12)]
    prof_b = [(0, 13.5), (0.18, 13), (0.4, 11.5), (0.7, 14.5), (0.92, 14), (1, 10)]
    pts_f = [add(add(hip, mul(ax, L * t)), mul(front, w)) for t, w in prof_f]
    pts_b = [add(add(hip, mul(ax, L * t)), mul(front, -w)) for t, w in prof_b]
    pts = pts_f + list(reversed(pts_b))
    # smooth closed path (Catmull-Rom -> Bezier)
    def cr(p0, p1, p2, p3):
        c1 = add(p1, mul(sub(p2, p0), 1 / 6)); c2 = sub(p2, mul(sub(p3, p1), 1 / 6))
        return f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}"
    nP = len(pts); d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(nP):
        d += cr(pts[i - 1], pts[i], pts[(i + 1) % nP], pts[(i + 2) % nP])
    cols = [darker(c, shade) for c in (pal or PAL["shirt"])]
    nl = front if front[0] * LIGHT[0] + front[1] * LIGHT[1] > 0 else mul(front, -1)
    mid = lerp2(hip, sh, 0.5)
    fill = cv.grad(add(mid, mul(nl, 16)), add(mid, mul(nl, -16)), [(0, cols[0]), (0.45, cols[1]), (1, cols[2])])
    cv.add(f'<path d="{d} Z" fill="{fill}"/>')
    return d

def head_side(cv, c, up, front):
    """Head in profile: skull, hair, ear, nose, eye, brow."""
    r = 12.5
    sk = PAL["skin"]
    g = cv.grad(add(c, mul(LIGHT, r)), add(c, mul(LIGHT, -r)), [(0, sk[0]), (0.5, sk[1]), (1, sk[2])])
    cv.add(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r}" fill="{g}"/>')
    # jaw/chin
    chin = add(add(c, mul(front, 7)), mul(up, -9))
    cv.add(f'<circle cx="{chin[0]:.1f}" cy="{chin[1]:.1f}" r="5.5" fill="{g}"/>')
    # nose
    nb = add(add(c, mul(front, r - 1)), mul(up, -1)); nt = add(nb, add(mul(front, 4), mul(up, -2.5)))
    nb2 = add(nb, mul(up, -5))
    cv.add(f'<path d="M{nb[0]:.1f} {nb[1]:.1f} L{nt[0]:.1f} {nt[1]:.1f} L{nb2[0]:.1f} {nb2[1]:.1f} Z" fill="{sk[1]}"/>')
    # hair: back and top
    hc = PAL["hair"]
    hg = cv.grad(add(c, mul(LIGHT, r)), add(c, mul(LIGHT, -r)), [(0, hc[0]), (0.5, hc[1]), (1, hc[2])])
    p0 = add(add(c, mul(front, 9)), mul(up, 8)); p1 = add(add(c, mul(front, -2)), mul(up, 14))
    p2 = add(add(c, mul(front, -13)), mul(up, 4)); p3 = add(add(c, mul(front, -11)), mul(up, -6))
    q = add(c, mul(up, 3))
    cv.add(f'<path d="M{p0[0]:.1f} {p0[1]:.1f} Q{p1[0]:.1f} {p1[1]:.1f} {p2[0]:.1f} {p2[1]:.1f} L{p3[0]:.1f} {p3[1]:.1f} Q{q[0]:.1f} {q[1]:.1f} {p0[0]:.1f} {p0[1]:.1f} Z" fill="{hg}"/>')
    # ear
    e = add(add(c, mul(front, -2)), mul(up, -1))
    cv.add(f'<ellipse cx="{e[0]:.1f}" cy="{e[1]:.1f}" rx="2.6" ry="3.6" fill="{sk[1]}" stroke="{sk[2]}" stroke-width="0.8" transform="rotate({math.degrees(math.atan2(up[0], -up[1])):.1f} {e[0]:.1f} {e[1]:.1f})"/>')
    # eye + brow
    ey = add(add(c, mul(front, 7.5)), mul(up, 2))
    cv.add(f'<circle cx="{ey[0]:.1f}" cy="{ey[1]:.1f}" r="1.3" fill="#1A1412"/>')
    b1 = add(ey, add(mul(up, 3), mul(front, -2.5))); b2 = add(ey, add(mul(up, 3.6), mul(front, 2.5)))
    cv.add(f'<path d="M{b1[0]:.1f} {b1[1]:.1f} L{b2[0]:.1f} {b2[1]:.1f}" stroke="{hc[1]}" stroke-width="1.4" stroke-linecap="round"/>')

def shoe(cv, ank, toe, shade=1.0):
    if ank is None: return
    d = norm(sub(toe, ank)); heel = sub(ank, mul(d, 6))
    limb(cv, heel, toe, 6.2, 5.2, PAL["shoe"], shade)
    n = (-d[1], d[0])
    if n[1] < 0: n = mul(n, -1)
    s1 = add(heel, mul(n, 5.4)); s2 = add(toe, mul(n, 4.6))
    cv.add(f'<path d="M{s1[0]:.1f} {s1[1]:.1f} L{s2[0]:.1f} {s2[1]:.1f}" stroke="{darker("#3A3F47", shade)}" stroke-width="2.4" stroke-linecap="round"/>')

def hand(cv, p, shade=1.0):
    if p is None: return
    sk = [darker(c, shade) for c in PAL["skin"]]
    g = cv.grad(add(p, mul(LIGHT, 5)), add(p, mul(LIGHT, -5)), [(0, sk[0]), (1, sk[2])])
    cv.add(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="5.2" fill="{g}"/>')

def plate(cv, c, r=21):
    g = cv.grad(add(c, mul(LIGHT, r)), add(c, mul(LIGHT, -r)), [(0, "#4A5059"), (0.5, "#2A2F36"), (1, "#15181C")])
    cv.add(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r}" fill="{g}"/>'
           f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r - 3}" fill="none" stroke="#3F454E" stroke-width="1.2"/>'
           f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="{r * 0.55:.1f}" fill="none" stroke="#353A42" stroke-width="1"/>'
           f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="4.2" fill="#B9C0C8"/><circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="1.8" fill="#6B727B"/>')

def dumbbell(cv, c):
    g = cv.grad(add(c, mul(LIGHT, 9)), add(c, mul(LIGHT, -9)), [(0, "#5A616B"), (1, "#1C2025")])
    cv.add(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="9" fill="{g}"/><circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="5" fill="none" stroke="#454B54" stroke-width="1"/><circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="2" fill="#9AA1AA"/>')

def bench(cv):
    g = cv.grad((0, 196), (0, 208), [(0, "#4A4F58"), (0.3, "#2B2F36"), (1, "#16191D")])
    cv.add(f'<rect x="26" y="197" width="150" height="11" rx="5" fill="{g}"/>'
           f'<rect x="44" y="208" width="6" height="28" fill="#8C939C"/><rect x="152" y="208" width="6" height="28" fill="#8C939C"/>'
           f'<rect x="36" y="232" width="22" height="4" rx="2" fill="#6E757E"/><rect x="144" y="232" width="22" height="4" rx="2" fill="#6E757E"/>')

def pullbar(cv):
    cv.add('<rect x="20" y="31" width="168" height="6" rx="3" fill="#9AA1AA"/><rect x="20" y="31" width="168" height="2" rx="1" fill="#C9CFD6"/>'
           '<rect x="18" y="31" width="6" height="210" fill="#7E858E" opacity="0.55"/><rect x="184" y="31" width="6" height="210" fill="#7E858E" opacity="0.55"/>')

def floor_shadow(cv, xs):
    lo, hi = min(xs) - 14, max(xs) + 14; cx = (lo + hi) / 2; rx = (hi - lo) / 2
    cv.defs.append('<radialGradient id="fs"><stop offset="0" stop-color="#000" stop-opacity="0.32"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>')
    cv.add(f'<ellipse cx="{cx:.1f}" cy="{FLOOR + 1}" rx="{rx:.1f}" ry="5" fill="url(#fs)"/>')

def draw_side(j, M, k):
    cv = Canvas()
    eq = M.get("eq", {})
    if eq.get("pullbar"): pullbar(cv)
    if eq.get("bench"): bench(cv)
    if M.get("floor", True):
        xs = [j["toe"][0], j["ank"][0] - 8] + ([j["toe2"][0], j["ank2"][0] - 8] if "ank2" in j else [])
        if eq.get("bench"): xs += [30, 175]
        if "line" in k: xs += [j["ha"][0], j["el"][0]]
        floor_shadow(cv, xs)
    front = (j["tdir"][1] * -1, j["tdir"][0]) if False else (-j["tdir"][1], j["tdir"][0])
    front = (front[0] * -1, front[1] * -1) if (front[0] * 1 + 0 < 0 and M.get("face", 1) == 1 and abs(front[0]) > 0.2) else front
    # simpler: chest normal = axis rotated toward facing side, flipped for face-up poses
    ax = j["tdir"]; front = (-ax[1], ax[0])
    if front[0] < -0.01 or (abs(front[0]) <= 0.01 and front[1] > 0): front = mul(front, -1)
    if M.get("face_up"): front = mul(front, -1) if front[1] > 0 else front
    if M.get("face_down"): front = mul(front, -1) if front[1] < 0 else front
    up = ax
    far, near = 0.78, 1.0
    # far side: arm2, leg2
    if eq.get("db2"): pass
    limb(cv, j["sh"], j["el2"], 7.2, 5.6, PAL["skin"], far, bulge=(0.45, 7.8))
    limb(cv, j["el2"], j["ha2"], 5.6, 4.0, PAL["skin"], far, bulge=(0.3, 6.2))
    hand(cv, j["ha2"], far)
    if eq.get("db2"): dumbbell(cv, j["ha2"])
    if "knee2" in j:
        limb(cv, j["hip"], j["knee2"], 11.5, 7.5, PAL["skin"], far, bulge=(0.4, 12))
        limb(cv, j["knee2"], j["ank2"], 7.2, 4.6, PAL["skin"], far, bulge=(0.3, 8))
        shoe(cv, j["ank2"], j["toe2"], far)
        limb(cv, j["hip"], lerp2(j["hip"], j["knee2"], 0.42), 12.6, 11.4, PAL["shorts"], far)
    # near leg
    limb(cv, j["hip"], j["knee"], 11.5, 7.5, PAL["skin"], near, bulge=(0.4, 12))
    limb(cv, j["knee"], j["ank"], 7.2, 4.6, PAL["skin"], near, bulge=(0.3, 8))
    shoe(cv, j["ank"], j["toe"], near)
    # neck, torso, shorts
    limb(cv, j["sh"], j["head"], 5.6, 5.0, PAL["skin"], 0.95)
    torso_shape(cv, j["hip"], j["sh"], front)
    limb(cv, j["hip"], lerp2(j["hip"], j["knee"], 0.42), 12.8, 11.6, PAL["shorts"])
    cv.add(f'<path d="{capsule_path(sub(j["hip"], mul(ax, 1)), add(j["hip"], mul(ax, 8)), 13.2, 13.4)}" fill="{PAL["shorts"][1]}"/>')
    head_side(cv, j["head"], up, front)
    # bar behind near arm for presses/rows
    if eq.get("plate"): plate(cv, j["ha"] if eq["plate"] == "hand" else eq["plate"](j))
    # near arm (sleeve over upper arm)
    limb(cv, j["sh"], j["el"], 7.4, 5.8, PAL["skin"], near, bulge=(0.45, 8.2))
    limb(cv, j["sh"], lerp2(j["sh"], j["el"], 0.42), 9.2, 8.0, PAL["shirt"])
    limb(cv, j["el"], j["ha"], 5.8, 4.1, PAL["skin"], near, bulge=(0.3, 6.4))
    hand(cv, j["ha"])
    if eq.get("db"): dumbbell(cv, j["ha"])
    return cv

# ---------------- front view (lateral raise, jumping jacks) ----------------
def draw_front(k):
    cv = Canvas()
    cx = k.get("cx", 100); hy = k["hip_y"]; spread = k["spread"]; arm = k["arm"]; bend = k.get("bend", 12)
    hipL, hipR = (cx - 9, hy), (cx + 9, hy)
    ankL, ankR = (cx - 9 - spread, ANK_Y + k.get("lift", 0)), (cx + 9 + spread, ANK_Y + k.get("lift", 0))
    kneeL, _ = ik(hipL, ankL, THIGH, SHIN, (-1, 0)); kneeR, _ = ik(hipR, ankR, THIGH, SHIN, (1, 0))
    sh_y = hy - TORSO; shL, shR = (cx - 19, sh_y + 4), (cx + 19, sh_y + 4)
    floor_shadow(cv, [ankL[0] - 6, ankR[0] + 6])
    for hp, kn, an, sgn in ((hipL, kneeL, ankL, -1), (hipR, kneeR, ankR, 1)):
        limb(cv, hp, kn, 11, 7.5, PAL["skin"], 0.95 if sgn < 0 else 1, bulge=(0.4, 11.5))
        limb(cv, kn, an, 7, 4.8, PAL["skin"], 0.95 if sgn < 0 else 1, bulge=(0.3, 7.6))
        toe = add(an, (sgn * 4, 7)); limb(cv, sub(an, (0, 2)), toe, 6.5, 6, PAL["shoe"])
    # shorts
    cv.add(f'<path d="M{cx - 22} {hy - 14} L{cx + 22} {hy - 14} L{cx + 24 + spread * 0.25} {hy + 20} L{cx + 2} {hy + 22} L{cx} {hy + 8} L{cx - 2} {hy + 22} L{cx - 24 - spread * 0.25} {hy + 20} Z" fill="{cv.grad((cx - 24, 0), (cx + 24, 0), [(0, PAL["shorts"][2]), (0.4, PAL["shorts"][0]), (1, PAL["shorts"][2])])}"/>')
    # arms (raised angle from straight down: 0 = down, 90 = horizontal, 170 = overhead)
    for sh, sgn in ((shL, -1), (shR, 1)):
        a = math.radians(arm); d1 = (sgn * math.sin(a), math.cos(a))
        el = add(sh, mul(d1, UARM)); a2 = math.radians(arm - bend * (1 if arm < 120 else -0.3)); d2 = (sgn * math.sin(a2), math.cos(a2))
        ha = add(el, mul(d2, FARM))
        limb(cv, sh, el, 7.4, 5.8, PAL["skin"], bulge=(0.45, 8))
        limb(cv, el, ha, 5.8, 4.1, PAL["skin"], bulge=(0.3, 6.2)); hand(cv, ha)
        if k.get("db"): dumbbell(cv, ha)
        limb(cv, sh, lerp2(sh, el, 0.4), 9.4, 8.2, PAL["shirt"])
    # torso (front): shoulders -> waist -> hips
    t = f'M{cx - 23} {sh_y + 2} Q{cx} {sh_y - 6} {cx + 23} {sh_y + 2} L{cx + 19} {sh_y + 30} Q{cx + 15} {hy - 12} {cx + 19} {hy - 6} L{cx - 19} {hy - 6} Q{cx - 15} {hy - 12} {cx - 19} {sh_y + 30} Z'
    cv.add(f'<path d="{t}" fill="{cv.grad((cx - 24, 0), (cx + 24, 0), [(0, PAL["shirt"][0]), (0.45, PAL["shirt"][1]), (1, PAL["shirt"][2])])}"/>')
    cv.add(f'<path d="M{cx - 6} {sh_y - 1} Q{cx} {sh_y + 6} {cx + 6} {sh_y - 1}" fill="none" stroke="{PAL["shirt"][2]}" stroke-width="1.6"/>')
    # neck + head
    hc = (cx, sh_y - 19)
    limb(cv, (cx, sh_y), hc, 5.6, 5.2, PAL["skin"])
    sk = PAL["skin"]; g = cv.grad((cx - 12, hc[1] - 12), (cx + 12, hc[1] + 12), [(0, sk[0]), (0.5, sk[1]), (1, sk[2])])
    cv.add(f'<ellipse cx="{cx - 12.5}" cy="{hc[1] + 1}" rx="2.4" ry="3.6" fill="{sk[1]}"/><ellipse cx="{cx + 12.5}" cy="{hc[1] + 1}" rx="2.4" ry="3.6" fill="{sk[2]}"/>')
    cv.add(f'<ellipse cx="{cx}" cy="{hc[1]}" rx="11.5" ry="13" fill="{g}"/>')
    hg = PAL["hair"]
    cv.add(f'<path d="M{cx - 12} {hc[1] - 1} Q{cx - 12} {hc[1] - 15} {cx} {hc[1] - 15} Q{cx + 12} {hc[1] - 15} {cx + 12} {hc[1] - 1} Q{cx + 6} {hc[1] - 9} {cx} {hc[1] - 8} Q{cx - 6} {hc[1] - 9} {cx - 12} {hc[1] - 1} Z" fill="{hg[1]}"/>')
    cv.add(f'<circle cx="{cx - 4.3}" cy="{hc[1] + 1}" r="1.3" fill="#1A1412"/><circle cx="{cx + 4.3}" cy="{hc[1] + 1}" r="1.3" fill="#1A1412"/>'
           f'<path d="M{cx} {hc[1] + 2} L{cx - 1.6} {hc[1] + 6.5} L{cx + 1.2} {hc[1] + 6.8}" fill="none" stroke="{sk[2]}" stroke-width="1"/>'
           f'<path d="M{cx - 3} {hc[1] + 9.2} Q{cx} {hc[1] + 10.4} {cx + 3} {hc[1] + 9.2}" fill="none" stroke="#7A4A35" stroke-width="1"/>')
    return cv, [ankL[0] - 12, ankR[0] + 12, shL[0] - 70, shR[0] + 70, hc[1] - 16]

# ---------------- render ----------------
def frame_svg(cv, vb, W, H):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="{vb[0]:.1f} {vb[1]:.1f} {vb[2]:.1f} {vb[3]:.1f}">'
            f'<defs>{"".join(cv.defs)}</defs>{"".join(cv.body)}</svg>')

def bbox_side(j, M):
    pts = [j[k] for k in ("head", "sh", "hip", "knee", "ank", "toe", "el", "ha", "el2", "ha2") if k in j]
    pts += [j[k] for k in ("knee2", "ank2", "toe2") if k in j]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    pad = 17
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    if M.get("eq", {}).get("plate"): y0 -= 10; x1 += 6
    if M.get("eq", {}).get("bench"): x0 = min(x0, 22); x1 = max(x1, 180)
    if M.get("eq", {}).get("pullbar"): y0 = min(y0, 24)
    if M.get("floor", True): y1 = max(y1, FLOOR + 8)
    return x0, y0, x1, y1

def render_movement(name, M, outdir, fps=20, W=400, H=300, scale=2):
    if M.get("view") == "front":
        frames = timeline(M, fps)
        drawn = [draw_front(k) for k in frames]
        cvs = [d[0] for d in drawn]
        ex = [d[1] for d in drawn]
        x0 = min(e[2] for e in ex); x1 = max(e[3] for e in ex); y0 = min(e[4] for e in ex) - 6; y1 = FLOOR + 8
        x0 = min(x0, min(e[0] for e in ex)); x1 = max(x1, max(e[1] for e in ex))
    else:
        frames = timeline(M, fps)
        js = [solve(k, M) for k in frames]
        cvs = [draw_side(j, M, k) for j, k in zip(js, frames)]
        boxes = [bbox_side(j, M) for j in js]
        x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes); x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
    # fit 4:3
    w, h = x1 - x0, y1 - y0
    if w / h < 4 / 3: nw = h * 4 / 3; x0 -= (nw - w) / 2; w = nw
    else: nh = w * 3 / 4; y0 -= (nh - h) * 0.75; h = nh
    vb = (x0, y0, w, h)
    tmp = os.path.join(outdir, f"_{name}"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    for i, cv in enumerate(cvs):
        p = os.path.join(tmp, f"{i:03d}.svg")
        open(p, "w").write(frame_svg(cv, vb, W * scale, H * scale))
        subprocess.run(["rsvg-convert", p, "-o", p[:-4] + ".png"], check=True)
    n = len(cvs)
    pat = os.path.join(tmp, "%03d.png")
    webp = os.path.join(outdir, f"{name}.webp"); gif = os.path.join(outdir, f"{name}.gif"); still = os.path.join(outdir, f"{name}.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", pat, "-vf", f"scale={W}:{H}:flags=lanczos",
                    "-c:v", "libwebp_anim", "-lossless", "0", "-quality", "72", "-loop", "0", "-pix_fmt", "yuva420p", webp], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", pat, "-filter_complex",
                    f"color=c=#E9ECEF:s={W*scale}x{H*scale}[bg];[bg][0:v]overlay=shortest=1,scale={W}:{H}:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
                    "-loop", "0", gif], check=True)
    # still: the "working" position (frame at the end of the first move)
    mid = M.get("still", n // 3)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(tmp, f"{mid:03d}.png"), "-vf", f"scale={W}:{H}:flags=lanczos", still], check=True)
    shutil.rmtree(tmp)
    return n / fps
