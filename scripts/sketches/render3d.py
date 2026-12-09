"""3D exercise loops: a sculpted human (signed-distance shapes blended into one body) rendered by
ray marching with soft shadows, ambient occlusion, skin wrap lighting and a 3/4 perspective camera.
Units are centimetres; y is up; the athlete faces +x; +z is the side nearer the camera.
Poses come from the same keyframes and IK as the 2D version (render.py / moves.py)."""
import math, os, sys, subprocess, shutil
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import solve, timeline, ik, THIGH, SHIN, TORSO, UARM, FARM, ANK_Y, FLOOR, ang_dir

# ---------------------------------------------------------------- math
def v3(*a): return np.array(a, dtype=np.float32)
def nrm(a): return a / (np.linalg.norm(a) + 1e-9)

def to3(p, z):
    """2D pose space (x right, y down, floor 236) -> 3D cm (y up, floor 0)."""
    return v3(p[0], FLOOR - p[1], z)

# SDF primitives, all vectorised over P (N,3)
def sd_round_cone(P, a, b, r1, r2):
    ba = b - a; l2 = float(ba @ ba) + 1e-9; rr = r1 - r2; a2 = l2 - rr * rr; il2 = 1.0 / l2
    pa = P - a
    y = pa @ ba; z = y - l2
    x2v = pa * l2 - y[:, None] * ba[None, :]
    x2 = np.einsum("ij,ij->i", x2v, x2v)
    y2 = y * y * l2; z2 = z * z * l2
    k = np.sign(rr) * rr * rr * x2
    d = np.where(np.sign(z) * a2 * z2 > k, np.sqrt(x2 + z2) * il2 - r2,
        np.where(np.sign(y) * a2 * y2 < k, np.sqrt(x2 + y2) * il2 - r1,
                 (np.sqrt(np.maximum(x2 * a2 * il2, 0)) + y * rr) * il2 - r1))
    return d

def sd_ellipsoid(P, c, axes, r):
    """axes: 3x3 rows = local unit axes; r = radii along them."""
    q = (P - c) @ axes.T
    k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / (r * r), axis=1)
    return k0 * (k0 - 1.0) / (k1 + 1e-9)

def sd_cyl(P, a, b, r):  # capped cylinder between a and b
    ba = b - a; pa = P - a; baba = float(ba @ ba)
    paba = pa @ ba
    x = np.linalg.norm(pa * baba - paba[:, None] * ba[None, :], axis=1) - r * baba
    y = np.abs(paba - baba * 0.5) - baba * 0.5
    x2 = x * x; y2 = y * y * baba
    d = np.where(np.maximum(x, y) < 0, -np.minimum(x2, y2), np.where(x > 0, x2, 0) + np.where(y > 0, y2, 0))
    return np.sign(d) * np.sqrt(np.abs(d)) / baba

def sd_box(P, c, axes, h, r=0.0):
    q = np.abs((P - c) @ axes.T) - (h - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(np.max(q, axis=1), 0) - r

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)

def frame_axes(u, hint=(0, 0, 1)):
    u = nrm(u); h = v3(*hint)
    if abs(float(u @ h)) > 0.9: h = v3(1, 0, 0)
    w = nrm(np.cross(u, h)); v = np.cross(w, u)
    return np.stack([u, v, w])

# ---------------------------------------------------------------- materials
MAT = {
    "skin": (v3(0.80, 0.53, 0.38), 0.22, 0.35), "shirt": (v3(0.20, 0.23, 0.28), 0.08, 0.0),
    "shorts": (v3(0.07, 0.075, 0.09), 0.10, 0.0), "shoe": (v3(0.90, 0.91, 0.93), 0.35, 0.0),
    "sole": (v3(0.16, 0.17, 0.19), 0.1, 0.0), "hair": (v3(0.10, 0.07, 0.05), 0.3, 0.0),
    "iron": (v3(0.10, 0.105, 0.115), 0.55, 0.0), "steel": (v3(0.62, 0.64, 0.67), 0.9, 0.0),
    "pad": (v3(0.09, 0.09, 0.10), 0.25, 0.0), "eye": (v3(0.05, 0.04, 0.04), 0.6, 0.0),
}
MAT_NAMES = list(MAT)

# ---------------------------------------------------------------- body
HIP_W, SH_W = 9.5, 17.5
REGIONS = ["none", "torso", "head", "arm", "arm2", "leg", "leg2"]
def tag(items, region): return [(k, a, m, g, region) for (k, a, m, g) in items]

def build_scene(j, M, k):
    """j: 2D joints from solve(); returns list of (kind, args, material, blend_group)."""
    S = []
    zn, zf = 1.0, -1.0
    def P(name, z): return to3(j[name], z)
    ax2 = j["tdir"]; up = nrm(v3(ax2[0], -ax2[1], 0))          # torso axis (hip -> shoulder)
    hipc = to3(j["hip"], 0); shc = to3(j["sh"], 0)
    # chest direction: rotate torso axis toward facing side (or up/down for lying poses)
    fwd = nrm(v3(up[1], -up[0], 0))
    if fwd[0] < -0.01 or (abs(fwd[0]) <= 0.01 and fwd[1] < 0): fwd = -fwd
    if M.get("face_up") and fwd[1] < 0: fwd = -fwd
    if M.get("face_down") and fwd[1] > 0: fwd = -fwd
    if M.get("face_up"): fwd = fwd if fwd[1] > 0 else -fwd
    side = v3(0, 0, 1)
    L = float(np.linalg.norm(shc - hipc))
    T = lambda t, f=0.0, s=0.0: hipc + up * (L * t) + fwd * f + side * s
    tax = np.stack([fwd, up, side])                                # ellipsoid axes
    # --- torso: pelvis, abdomen, chest, lats, traps, glutes
    S += tag([("ell", (T(0.08, -0.5), tax, v3(10.5, 9.5, 13.5)), "shorts", 5),
          ("ell", (T(0.0, -5.0, 6.0), tax, v3(7.5, 8.0, 7.0)), "shorts", 5),
          ("ell", (T(0.0, -5.0, -6.0), tax, v3(7.5, 8.0, 7.0)), "shorts", 5),
          ("ell", (T(0.38, 0.5), tax, v3(8.2, 12.0, 13.0)), "shirt", 5),
          ("ell", (T(0.72, 1.8), tax, v3(10.0, 12.5, 16.0)), "shirt", 5),
          ("ell", (T(0.66, -2.5), tax, v3(9.0, 12.0, 17.0)), "shirt", 5),
          ("rcone", (T(0.97, -1, -SH_W + 3), T(0.97, -1, SH_W - 3), 6.5, 6.5), "shirt", 5)], "torso")
    # --- neck & head
    hd = to3(j["head"], 0); neck_top = hd - up * 6
    S += tag([("rcone", (T(0.98), neck_top, 5.6, 5.0), "skin", 0)], "head")
    hax = frame_axes(nrm(hd - shc))
    hfwd = nrm(fwd - (fwd @ hax[0]) * hax[0]); hside = np.cross(hax[0], hfwd)
    hfr = np.stack([hfwd, hax[0], hside])
    S += tag([("ell", (hd, hfr, v3(10.0, 11.5, 9.0)), "skin", 1),
          ("ell", (hd + hfwd * 4.5 - hax[0] * 6.5, hfr, v3(5.5, 5.0, 7.0)), "skin", 1),            # jaw
          ("rcone", (hd + hfwd * 9.0 + hax[0] * 0.5, hd + hfwd * 11.2 - hax[0] * 2.5, 1.3, 1.6), "skin", 1),  # nose
          ("ell", (hd - hfwd * 0.5 + hside * 8.6, hfr, v3(2.2, 3.4, 1.4)), "skin", 1),            # ears
          ("ell", (hd - hfwd * 0.5 - hside * 8.6, hfr, v3(2.2, 3.4, 1.4)), "skin", 1),
          ("ell", (hd - hfwd * 2.6 + hax[0] * 3.4, hfr, v3(9.6, 9.8, 9.5)), "hair", 1),          # hair cap
          ("ell", (hd + hfwd * 8.2 + hax[0] * 1.5 + hside * 3.4, hfr, v3(0.7, 0.75, 1.0)), "eye", 1),
          ("ell", (hd + hfwd * 8.2 + hax[0] * 1.5 - hside * 3.4, hfr, v3(0.7, 0.75, 1.0)), "eye", 1)], "head")
    # --- arms
    def arm(sfx, z):
        g = M.get("grip", SH_W - 4)
        s = T(0.95, -0.5, z * (SH_W - 1)); e = P("el" + sfx, z * (SH_W - 1 + (g - SH_W + 4) * 0.55)); h = P("ha" + sfx, z * g)
        u = nrm(e - s); fu = nrm(h - e)
        out = [("ell", (s + u * 2, frame_axes(u), v3(9, 7.2, 7.2)), "shirt", 0),                    # deltoid in sleeve
               ("rcone", (s + u * 3, s + u * 15, 6.6, 6.0), "shirt", 0),                            # sleeve
               ("rcone", (s + u * 10, e, 5.4, 4.2), "skin", 0),
               ("ell", (lerp3(s, e, 0.55) + fwd * 1.2, frame_axes(u), v3(9, 4.4, 4.6)), "skin", 0),  # biceps
               ("rcone", (e, h - fu * 3, 4.6, 3.0), "skin", 0),
               ("ell", (lerp3(e, h, 0.3), frame_axes(fu), v3(7.5, 4.8, 4.4)), "skin", 0),          # forearm belly
               ("ell", (h + fu * 1.5, frame_axes(fu), v3(5.0, 2.8, 4.2)), "skin", 0)]               # hand
        return out, h
    near_arm, hn = arm("", zn); far_arm, hf = arm("2", zf)
    S += tag(near_arm, "arm") + tag(far_arm, "arm2")
    # --- legs
    def leg(sfx, z):
        kk, aa, tt = "knee" + sfx, "ank" + sfx, "toe" + sfx
        if kk not in j:  # pose defines one leg only: the other leg mirrors it on the far side
            kk, aa, tt = "knee", "ank", "toe"
        hp = T(0.02, 0.5, z * HIP_W); kn = P(kk, z * HIP_W); an = P(aa, z * (HIP_W - 1)); to = P(tt, z * (HIP_W - 1))
        u = nrm(kn - hp); su = nrm(an - kn)
        heel = an - nrm(to - an) * 5.5 - v3(0, 2.5, 0)
        return [("rcone", (hp, hp + u * 22, 9.6, 8.6), "shorts", 0),                               # shorts leg
                ("rcone", (hp + u * 14, kn, 8.0, 5.4), "skin", 0),
                ("ell", (lerp3(hp, kn, 0.62) + fwd * 0.5, frame_axes(u), v3(14, 7.8, 7.6)), "skin", 0),  # quads
                ("rcone", (kn, an, 5.0, 3.4), "skin", 0),
                ("ell", (lerp3(kn, an, 0.3) - nrm(np.cross(su, side)) * -1.5, frame_axes(su), v3(10, 5.4, 4.8)), "skin", 0),  # calf
                ("rcone", (an + v3(0, 1, 0), an, 4.4, 4.6), "shoe", 2),
                ("rcone", (heel, to, 4.6, 3.8), "shoe", 2),
                ("rcone", (heel - v3(0, 2.4, 0), to - v3(0, 2.4, 0), 4.2, 3.6), "sole", 2)]
    S += tag(leg("", zn), "leg") + tag(leg("2", zf), "leg2")
    # --- equipment
    eq = M.get("eq", {})
    if eq.get("plate"):
        c2 = j["ha"] if eq["plate"] == "hand" else eq["plate"](j)
        c = to3(c2, 0)
        a, b = c + v3(0, 0, -82), c + v3(0, 0, 82)
        S += [("cyl", (a, b, 1.4), "steel", 3)]
        for zz in (-1, 1):
            S += [("cyl", (c + v3(0, 0, zz * 52), c + v3(0, 0, zz * 58), 22.5), "iron", 3),
                  ("cyl", (c + v3(0, 0, zz * 58), c + v3(0, 0, zz * 61), 16.0), "iron", 3),
                  ("cyl", (c + v3(0, 0, zz * 48), c + v3(0, 0, zz * 52), 3.0), "steel", 3)]
    def dumbbell(h, z):
        S.extend([("cyl", (h + v3(0, 0, -7.5), h + v3(0, 0, 7.5), 1.5), "steel", 3),
                  ("cyl", (h + v3(0, 0, 6), h + v3(0, 0, 13), 6.8), "iron", 3),
                  ("cyl", (h + v3(0, 0, -13), h + v3(0, 0, -6), 6.8), "iron", 3)])
    if eq.get("db"): dumbbell(hn + v3(0, 0, 1.0), 1)
    if eq.get("db2"): dumbbell(hf - v3(0, 0, 1.0), -1)
    if eq.get("bench"):
        S += [("box", (v3(100, 33, 0), np.eye(3, dtype=np.float32), v3(76, 5, 15), 4.0), "pad", 4),
              ("box", (v3(50, 14, 0), np.eye(3, dtype=np.float32), v3(3, 14, 12), 1.0), "steel", 4),
              ("box", (v3(152, 14, 0), np.eye(3, dtype=np.float32), v3(3, 14, 12), 1.0), "steel", 4)]
    if eq.get("pullbar"):
        S += [("cyl", (v3(105, FLOOR - 34, -60), v3(105, FLOOR - 34, 60), 1.8), "steel", 4),
              ("cyl", (v3(105, -2, -60), v3(105, FLOOR - 34, -60), 2.6), "steel", 4),
              ("cyl", (v3(105, -2, 60), v3(105, FLOOR - 34, 60), 2.6), "steel", 4)]
    return [e if len(e) == 5 else (*e, "none") for e in S]

def lerp3(a, b, t): return a + (b - a) * t

def build_front(k):
    """Front-view keyframes (lateral raise, jumping jacks) posed in 3D: arms and legs move in the y-z plane."""
    hy = FLOOR - k["hip_y"]; spread = k["spread"]; arm = math.radians(k["arm"]); bend = math.radians(k.get("bend", 10))
    lift = -k.get("lift", 0)
    j = {}
    hip = v3(100, hy + lift, 0)
    S = []
    up = v3(0, 1, 0); fwd = v3(1, 0, 0); side = v3(0, 0, 1)
    L = TORSO; T = lambda t, f=0.0, s=0.0: hip + up * (L * t) + fwd * f + side * s
    tax = np.stack([fwd, up, side])
    S += [("ell", (T(0.08, -0.5), tax, v3(10.5, 9.5, 13.5)), "shorts", 5),
          ("ell", (T(0.0, -5.0, 6.0), tax, v3(7.5, 8.0, 7.0)), "shorts", 5),
          ("ell", (T(0.0, -5.0, -6.0), tax, v3(7.5, 8.0, 7.0)), "shorts", 5),
          ("ell", (T(0.38, 0.5), tax, v3(8.2, 12.0, 13.0)), "shirt", 5),
          ("ell", (T(0.72, 1.8), tax, v3(10.0, 12.5, 16.0)), "shirt", 5),
          ("ell", (T(0.66, -2.5), tax, v3(9.0, 12.0, 17.0)), "shirt", 5),
          ("rcone", (T(0.97, -1, -SH_W + 3), T(0.97, -1, SH_W - 3), 6.5, 6.5), "shirt", 5),
          ("rcone", (T(0.98), T(1.22), 5.6, 5.0), "skin", 0)]
    S = tag(S, "torso")
    hd = T(1.0) + up * 19; hfr = np.stack([fwd, up, side])
    S += tag([("ell", (hd, hfr, v3(10.0, 11.5, 9.0)), "skin", 1),
          ("ell", (hd + fwd * 4.5 - up * 6.5, hfr, v3(5.5, 5.0, 7.0)), "skin", 1),
          ("rcone", (hd + fwd * 9.0 + up * 0.5, hd + fwd * 11.2 - up * 2.5, 1.3, 1.6), "skin", 1),
          ("ell", (hd - fwd * 0.5 + side * 8.6, hfr, v3(2.2, 3.4, 1.4)), "skin", 1),
          ("ell", (hd - fwd * 0.5 - side * 8.6, hfr, v3(2.2, 3.4, 1.4)), "skin", 1),
          ("ell", (hd - fwd * 2.6 + up * 3.4, hfr, v3(9.6, 9.8, 9.5)), "hair", 1),
          ("ell", (hd + fwd * 8.2 + up * 1.5 + side * 3.4, hfr, v3(0.7, 0.75, 1.0)), "eye", 1),
          ("ell", (hd + fwd * 8.2 + up * 1.5 - side * 3.4, hfr, v3(0.7, 0.75, 1.0)), "eye", 1)], "head")
    for z in (1, -1):
        ar, lr = ("arm", "leg") if z == 1 else ("arm2", "leg2")
        n0 = len(S)
        s = T(0.95, -0.5, z * (SH_W - 1))
        u = nrm(v3(0, -math.cos(arm), z * math.sin(arm)))
        e = s + u * UARM
        a2 = arm - bend if k["arm"] < 120 else arm + bend * 0.3
        fu = nrm(v3(0.15 if k["arm"] < 120 else 0, -math.cos(a2), z * math.sin(a2)))
        h = e + fu * FARM
        S += [("ell", (s + u * 2, frame_axes(u), v3(9, 7.2, 7.2)), "shirt", 0), ("rcone", (s + u * 3, s + u * 15, 6.6, 6.0), "shirt", 0),
              ("rcone", (s + u * 10, e, 5.4, 4.2), "skin", 0), ("ell", (lerp3(s, e, 0.55) + fwd * 1.2, frame_axes(u), v3(9, 4.4, 4.6)), "skin", 0),
              ("rcone", (e, h - fu * 3, 4.6, 3.0), "skin", 0), ("ell", (lerp3(e, h, 0.3), frame_axes(fu), v3(7.5, 4.8, 4.4)), "skin", 0),
              ("ell", (h + fu * 1.5, frame_axes(fu), v3(5.0, 2.8, 4.2)), "skin", 0)]
        S[n0:] = tag(S[n0:], ar)
        if k.get("db"):
            S += [("cyl", (h - v3(7.5, 0, 0), h + v3(7.5, 0, 0), 1.5), "steel", 3),
                  ("cyl", (h + v3(6, 0, 0), h + v3(13, 0, 0), 6.8), "iron", 3), ("cyl", (h - v3(13, 0, 0), h - v3(6, 0, 0), 6.8), "iron", 3)]
        n1 = len(S)
        hp = T(0.02, 0.5, z * HIP_W)
        an = v3(100, ANK_Y_3 + max(0, lift), z * (HIP_W + spread))
        kn = lerp3(hp, an, 0.5) + v3(2.5, 0, z * 1.5)
        to = an + v3(19, -6.5 + 0, z * 2)
        heel = an - v3(5.5, 2.5, 0)
        S += [("rcone", (hp, hp + nrm(kn - hp) * 22, 9.6, 8.6), "shorts", 0), ("rcone", (hp + nrm(kn - hp) * 14, kn, 8.0, 5.4), "skin", 0),
              ("ell", (lerp3(hp, kn, 0.62), frame_axes(nrm(kn - hp)), v3(14, 7.8, 7.6)), "skin", 0),
              ("rcone", (kn, an, 5.0, 3.4), "skin", 0), ("ell", (lerp3(kn, an, 0.3) - fwd * 1.5, frame_axes(nrm(an - kn)), v3(10, 5.4, 4.8)), "skin", 0),
              ("rcone", (an + v3(0, 1, 0), an, 4.4, 4.6), "shoe", 2), ("rcone", (heel, to, 4.6, 3.8), "shoe", 2),
              ("rcone", (heel - v3(0, 2.4, 0), to - v3(0, 2.4, 0), 4.2, 3.6), "sole", 2)]
        S[n1:] = tag(S[n1:], lr)
    return [e if len(e) == 5 else (*e, "none") for e in S]

ANK_Y_3 = FLOOR - ANK_Y

# ---------------------------------------------------------------- SDF eval
BLEND = {0: 1.6, 1: 0.8, 2: 0.6, 3: 0.0, 4: 0.0, 5: 5.0}

def scene_sdf(P, S, want_mat=False, want_region=False):
    groups = {}
    for ent in S:
        kind, args, mat, g = ent[:4]; reg = ent[4] if len(ent) > 4 else "none"
        if kind == "rcone": d = sd_round_cone(P, *args)
        elif kind == "ell": d = sd_ellipsoid(P, *args)
        elif kind == "cyl": d = sd_cyl(P, *args)
        else: d = sd_box(P, *args)
        groups.setdefault(g, []).append((d, mat, reg))
    best = None; bestm = None
    for g, items in groups.items():
        k = BLEND[g]
        dg = items[0][0]
        for d, _, _ in items[1:]: dg = smin(dg, d, k) if k > 0 else np.minimum(dg, d)
        if want_mat or want_region:
            # material: hard-closest primitive in the group (hair & eyes win on the head)
            stack = np.stack([d - (0.5 if m == "eye" else 0.35 if m == "hair" else 0) for d, m, _ in items])
            idx = np.argmin(stack, axis=0)
            mats = np.array([MAT_NAMES.index(m) for _, m, _ in items])[idx]
            regs = np.array([REGIONS.index(r) for _, _, r in items])[idx]
        best_prev = best
        best = dg if best is None else np.minimum(best, dg)
        if want_mat or want_region:
            if bestm is None: bestm, bestr = mats, regs
            else:
                take = dg <= best + 1e-6
                bestm = np.where(take, mats, bestm); bestr = np.where(take, regs, bestr)
    if want_region: return best, bestm, bestr
    return (best, bestm) if want_mat else best

# ---------------------------------------------------------------- render
def look_at(eye, target):
    f = nrm(target - eye); r = nrm(np.cross(f, v3(0, 1, 0))); u = np.cross(r, f)
    return f, r, u

def render_frame(S, cam, W, H, bbox_c, bbox_r):
    eye, target, fov = cam
    f, r, u = look_at(eye, target)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    sx = (xs + 0.5) / W * 2 - 1; sy = 1 - (ys + 0.5) / H * 2
    t = math.tan(math.radians(fov) / 2)
    D = f[None, None, :] + r[None, None, :] * (sx * t * W / H)[..., None] + u[None, None, :] * (sy * t)[..., None]
    D = (D / np.linalg.norm(D, axis=2, keepdims=True)).reshape(-1, 3)
    N = D.shape[0]
    # bounding sphere
    oc = eye - bbox_c; b = D @ oc; c = float(oc @ oc) - bbox_r * bbox_r
    disc = b * b - c
    hitsphere = disc > 0
    t0 = np.where(hitsphere, -b - np.sqrt(np.maximum(disc, 0)), 1e9)
    t1 = np.where(hitsphere, -b + np.sqrt(np.maximum(disc, 0)), 0)
    tt = np.maximum(t0, 0.0)
    active = np.where(hitsphere)[0]
    hit = np.zeros(N, bool); T = tt.copy()
    for _ in range(90):
        if active.size == 0: break
        Pp = eye + D[active] * T[active, None]
        d = scene_sdf(Pp, S)
        T[active] += d * 0.9
        done = d < 0.02 * (1 + T[active] * 0.002)
        hit[active[done]] = True
        gone = T[active] > t1[active]
        active = active[~(done | gone)]
    # floor plane y=0
    tf = np.where(D[:, 1] < -1e-4, -eye[1] / D[:, 1], 1e9)
    floor = (~hit) & (tf < 1e8)
    rgb = np.zeros((N, 3), np.float32); alpha = np.zeros(N, np.float32)
    KEY = nrm(v3(0.55, 0.9, 0.75)); FILL = nrm(v3(-0.8, 0.3, 0.3)); RIM = nrm(v3(-0.6, 0.5, -0.8))
    idx = np.where(hit)[0]
    if idx.size:
        Pp = eye + D[idx] * T[idx, None]
        e = 0.08
        kxyy, kyyx, kyxy, kxxx = v3(1, -1, -1), v3(-1, -1, 1), v3(-1, 1, -1), v3(1, 1, 1)
        n = (kxyy * scene_sdf(Pp + kxyy * e, S)[:, None] + kyyx * scene_sdf(Pp + kyyx * e, S)[:, None]
             + kyxy * scene_sdf(Pp + kyxy * e, S)[:, None] + kxxx * scene_sdf(Pp + kxxx * e, S)[:, None])
        n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
        _, m = scene_sdf(Pp, S, want_mat=True)
        base = np.stack([MAT[MAT_NAMES[i]][0] for i in range(len(MAT_NAMES))])[m]
        spec_k = np.array([MAT[MAT_NAMES[i]][1] for i in range(len(MAT_NAMES))], np.float32)[m]
        sss = np.array([MAT[MAT_NAMES[i]][2] for i in range(len(MAT_NAMES))], np.float32)[m]
        # soft shadow toward key light
        sh = soft_shadow(Pp + n * 0.3, KEY, S)
        # ambient occlusion
        ao = np.ones(idx.size, np.float32)
        for i, hstep in enumerate((1.0, 2.5, 5.0, 9.0)):
            dd = scene_sdf(Pp + n * hstep, S)
            ao -= np.clip(hstep - dd, 0, None) / hstep * (0.55 / (i + 1))
        ao = np.clip(ao, 0.25, 1)
        ndl = n @ KEY
        diff = np.clip((ndl + sss) / (1 + sss), 0, 1) * sh
        fill = np.clip(n @ FILL, 0, 1) * 0.28
        sky = (0.5 + 0.5 * n[:, 1]) * 0.30
        rim = np.clip(n @ RIM, 0, 1) ** 2 * 0.35
        V = -D[idx]; Hh = nrm_rows(KEY[None, :] + V)
        spec = np.clip(np.einsum("ij,ij->i", n, Hh), 0, 1) ** 40 * spec_k * sh
        col = base * (diff * 1.05 + fill + sky * ao)[:, None] * (0.55 + 0.45 * ao)[:, None] + (rim * ao)[:, None] * v3(0.55, 0.62, 0.75) + spec[:, None] * v3(1, 0.97, 0.92)
        # skin warmth in shadow (subsurface tint)
        col += (sss * (1 - sh) * 0.08)[:, None] * v3(0.6, 0.15, 0.08)
        rgb[idx] = col; alpha[idx] = 1
    fidx = np.where(floor)[0]
    if fidx.size:
        Pf = eye + D[fidx] * tf[fidx, None]
        near = np.linalg.norm(Pf - bbox_c, axis=1) < bbox_r * 1.6
        fi = fidx[near]; Pf = Pf[near]
        if fi.size:
            s = soft_shadow(Pf + v3(0, 0.05, 0), KEY, S, k=10)
            ao = np.ones(fi.size, np.float32)
            for i, hstep in enumerate((2.0, 6.0, 14.0)):
                dd = scene_sdf(Pf + v3(0, hstep, 0), S)
                ao -= np.clip(hstep - dd, 0, None) / hstep * (0.5 / (i + 1))
            occl = np.clip(1 - (s * 0.6 + 0.4 * np.clip(ao, 0, 1)), 0, 1)
            alpha[fi] = occl * 0.55
            rgb[fi] = 0.0
    return rgb.reshape(H, W, 3), alpha.reshape(H, W)

def nrm_rows(a): return a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-9)

def soft_shadow(P, L, S, k=8.0):
    res = np.ones(P.shape[0], np.float32); t = np.full(P.shape[0], 0.5, np.float32)
    active = np.arange(P.shape[0])
    for _ in range(28):
        if active.size == 0: break
        d = scene_sdf(P[active] + L[None, :] * t[active, None], S)
        res[active] = np.minimum(res[active], k * d / t[active])
        t[active] += np.clip(d, 0.6, 12)
        keep = (d > 0.01) & (t[active] < 220)
        res[active[d <= 0.01]] = 0
        active = active[keep]
    return np.clip(res, 0, 1)

def save_png(path, rgb, alpha):
    from PIL import Image  # noqa
    img = np.dstack([np.clip(rgb ** (1 / 2.2), 0, 1) * 255, alpha * 255]).astype(np.uint8)
    Image.fromarray(img, "RGBA").save(path)
