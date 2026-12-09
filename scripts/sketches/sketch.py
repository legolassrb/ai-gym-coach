"""Pencil-sketch comic panels: the 3D athlete rendered as graphite line art with hatching on paper.
Uses the ray-marched scene from render3d.py to get depth, normals, materials and lighting, then
draws outlines from depth/normal/material breaks and shades with directional hatching."""
import math, os, sys
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import solve, timeline
from render3d import (build_scene, build_front, scene_sdf, soft_shadow, look_at, nrm_rows, v3, nrm,
                      MAT_NAMES)
from moves import MOVES
from build3d import fit_camera, scenes_for

# extra darkness per material (pencil pressure for clothing / equipment)
TONE = {"skin": -0.05, "shirt": 0.2, "shorts": 0.5, "shoe": -0.2, "sole": 0.45, "hair": 0.45,
        "iron": 0.5, "steel": 0.05, "pad": 0.5, "eye": 0.9}

def gbuffer(S, cam, W, H, bc, br):
    eye, target, fov = cam
    f, r, u = look_at(eye, target)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    sx = (xs + 0.5) / W * 2 - 1; sy = 1 - (ys + 0.5) / H * 2
    t = math.tan(math.radians(fov) / 2)
    D = f[None, None, :] + r[None, None, :] * (sx * t * W / H)[..., None] + u[None, None, :] * (sy * t)[..., None]
    D = (D / np.linalg.norm(D, axis=2, keepdims=True)).reshape(-1, 3)
    N = D.shape[0]
    oc = eye - bc; b = D @ oc; c = float(oc @ oc) - br * br; disc = b * b - c
    hs = disc > 0
    T = np.where(hs, np.maximum(-b - np.sqrt(np.maximum(disc, 0)), 0), 0).astype(np.float32)
    t1 = np.where(hs, -b + np.sqrt(np.maximum(disc, 0)), 0)
    active = np.where(hs)[0]; hit = np.zeros(N, bool)
    for _ in range(90):
        if active.size == 0: break
        d = scene_sdf(eye + D[active] * T[active, None], S)
        T[active] += d * 0.9
        done = d < 0.02 * (1 + T[active] * 0.002); hit[active[done]] = True
        active = active[~(done | (T[active] > t1[active]))]
    depth = np.where(hit, T, np.nan); nor = np.zeros((N, 3), np.float32); mat = np.full(N, -1)
    lum = np.ones(N, np.float32); floor_sh = np.zeros(N, np.float32)
    KEY = nrm(v3(0.55, 0.9, 0.75))
    idx = np.where(hit)[0]
    if idx.size:
        P = eye + D[idx] * T[idx, None]; e = 0.08
        ks = [v3(1, -1, -1), v3(-1, -1, 1), v3(-1, 1, -1), v3(1, 1, 1)]
        n = sum(k * scene_sdf(P + k * e, S)[:, None] for k in ks); n = nrm_rows(n)
        _, m = scene_sdf(P, S, want_mat=True)
        sh = soft_shadow(P + n * 0.3, KEY, S)
        ao = np.ones(idx.size, np.float32)
        for i, hstep in enumerate((1.0, 3.0, 7.0)):
            ao -= np.clip(hstep - scene_sdf(P + n * hstep, S), 0, None) / hstep * (0.5 / (i + 1))
        diff = np.clip(n @ KEY, 0, 1) * sh
        lum[idx] = np.clip(0.18 + 0.82 * diff, 0, 1) * np.clip(0.6 + 0.4 * ao, 0, 1)
        nor[idx] = n; mat[idx] = m
    # floor shadow
    tf = np.where(D[:, 1] < -1e-4, -eye[1] / D[:, 1], 1e9)
    fl = np.where((~hit) & (tf < 1e8))[0]
    if fl.size:
        Pf = eye + D[fl] * tf[fl, None]
        near = np.linalg.norm(Pf - bc, axis=1) < br * 1.5
        fi = fl[near]
        if fi.size:
            s = soft_shadow(Pf[near] + v3(0, 0.05, 0), KEY, S, k=10)
            floor_sh[fi] = np.clip(1 - s, 0, 1)
    sh_ = (H, W)
    return hit.reshape(sh_), depth.reshape(sh_), nor.reshape(H, W, 3), mat.reshape(sh_), lum.reshape(sh_), floor_sh.reshape(sh_)

def sobel(a):
    p = np.pad(a, 1, mode="edge")
    gx = (p[:-2, 2:] + 2 * p[1:-1, 2:] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[1:-1, :-2] + p[2:, :-2])
    gy = (p[2:, :-2] + 2 * p[2:, 1:-1] + p[2:, 2:]) - (p[:-2, :-2] + 2 * p[:-2, 1:-1] + p[:-2, 2:])
    return np.hypot(gx, gy)

def blur(a, r):
    img = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255

def noise(H, W, scale, seed):
    rng = np.random.default_rng(seed)
    small = rng.random((max(2, H // scale), max(2, W // scale))).astype(np.float32)
    return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255

def sketch(gb, seed=1):
    hit, depth, nor, mat, lum, fsh = gb
    H, W = hit.shape
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    jit = (noise(H, W, 24, seed) - 0.5) * 6
    # ---- outlines: silhouette, depth breaks, creases, material (clothing) edges
    d = np.where(hit, depth, np.nanmax(depth) * 1.3 if np.any(hit) else 1)
    dl = np.log(d)
    e_depth = np.clip(sobel(dl) * 14, 0, 1)
    e_norm = np.clip(sum(sobel(nor[..., i]) for i in range(3)) * 0.55, 0, 1) * hit
    e_mat = np.clip(sobel(mat.astype(np.float32)) * 3, 0, 1) * hit
    e_sil = np.clip(sobel(hit.astype(np.float32)) * 0.7, 0, 1)
    edges = np.maximum.reduce([e_depth, np.clip((e_norm - 0.45) * 1.6, 0, 1) * 0.55, e_mat * 0.85, e_sil])
    edges = np.clip((edges - 0.22) * 1.7, 0, 1)
    # sketchy: a second, offset, lighter stroke and broken pressure along the line
    shifted = np.roll(np.roll(edges, 1, 0), -1, 1)
    pressure = 0.65 + 0.35 * noise(H, W, 10, seed + 3)
    lines = np.clip(np.maximum(edges * pressure, shifted * 0.35), 0, 1)
    # ---- tone with material pressure
    mtone = np.zeros_like(lum)
    for i, name in enumerate(MAT_NAMES): mtone[mat == i] = TONE[name]
    tone = np.clip((1 - lum) * 0.75 - 0.12 + mtone * 0.8, 0, 1) * hit
    # ---- hatching (three directions as it gets darker)
    def hatch(angle, period, thr):
        a = math.radians(angle)
        v = (xs * math.cos(a) + ys * math.sin(a) + jit) / period
        stroke = np.clip(1 - np.abs((v - np.floor(v)) - 0.5) * 2 * (period / 1.7), 0, 1)
        return stroke * np.clip((tone - thr) * 3.5, 0, 1)
    h = np.maximum.reduce([hatch(38, 6.5, 0.28) * 0.42, hatch(-48, 7.5, 0.52) * 0.38, hatch(5, 8.5, 0.74) * 0.34])
    h *= 0.75 + 0.25 * noise(H, W, 30, seed + 7)
    # floor shadow: loose hatching
    fs = np.clip((fsh - 0.15) * 1.8, 0, 1) * (~hit)
    def hatch_f(angle, period):
        a = math.radians(angle); v = (xs * math.cos(a) + ys * math.sin(a) + jit * 1.5) / period
        return np.clip(1 - np.abs((v - np.floor(v)) - 0.5) * 2 * (period / 2.0), 0, 1)
    fh = hatch_f(-20, 8) * fs * 0.45
    ink = np.clip(np.maximum.reduce([lines * 0.92, h, fh]), 0, 1)
    # ---- paper
    paper = 0.965 + (noise(H, W, 3, seed + 11) - 0.5) * 0.05 + (noise(H, W, 60, seed + 13) - 0.5) * 0.03
    paper_rgb = np.dstack([paper * 0.99, paper * 0.975, paper * 0.94])
    graphite = np.array([0.20, 0.205, 0.22], np.float32)
    out = paper_rgb * (1 - ink[..., None]) + graphite * ink[..., None]
    return np.clip(out, 0, 1)

PANELS = {  # (start keyframe, finish keyframe, captions)
    "squat": (0, 1, ("Stand tall, bar on upper back", "Hips back & down to parallel")),
    "hinge": (0, 1, ("Bar over mid-foot, flat back", "Stand up, hips through")),
    "lunge": (0, 2, ("Stand, dumbbells at sides", "Step back, knee near floor")),
    "horizontal_press": (0, 1, ("Arms locked over shoulders", "Lower to the lower chest")),
    "vertical_press": (0, 2, ("Bar at the collarbones", "Press overhead, lock out")),
    "push_up": (0, 1, ("Straight plank, hands under shoulders", "Chest to just above the floor")),
    "horizontal_pull": (0, 1, ("Hinge ~45°, arms long", "Pull bar to lower ribs")),
    "vertical_pull": (0, 1, ("Dead hang", "Chin over the bar")),
    "curl": (0, 1, ("Arms long, elbows at sides", "Curl to the shoulders")),
    "triceps": (0, 1, ("Dumbbell overhead", "Lower behind the head")),
    "lateral_raise": (0, 1, ("Dumbbells at sides", "Raise to shoulder height")),
    "calf": (0, 1, ("Heels down", "Up on the balls of the feet")),
    "core": ("kneel", 0, ("Forearms down, knees down", "Lift into a straight plank, hold")),
    "carry": (0, 4, ("Stand tall, weights at sides", "Walk with short, steady steps")),
    "cardio": (0, 4, ("Drive the knee", "Switch, swing the arms")),
    "mobility": (1, 2, ("Reach tall overhead", "Fold forward, soft knees")),
    "general": (0, 2, ("Feet together", "Jump wide, arms overhead")),
}
KNEEL = dict(hip=(112, 199), torso=85, ank=(36, 229), knee_pref=(0, 1), toe=(22, 233), hand=(214, 231), elbow_pref=(0, 1), grip=10)

def panel_scenes(name):
    M = MOVES[name]; a, b, _ = PANELS[name]
    def key(i): return dict(KNEEL) if i == "kneel" else M["keys"][i]
    out = []
    for i in (a, b):
        k = key(i)
        out.append(build_front(k) if M.get("view") == "front" else build_scene(solve(k, M), M, k))
    return M, out

def render_panels(name, outdir, size=360, ss=2):
    M, (s1, s2) = panel_scenes(name)
    _, all_scenes = scenes_for(name)
    cam, bc, br = fit_camera(M, all_scenes + [s1, s2], aspect=1.0)
    R = size * ss
    for n, S in enumerate((s1, s2), 1):
        gb = gbuffer(S, cam, R, R, bc, br)
        img = sketch(gb, seed=n * 17 + len(name))
        im = Image.fromarray((img * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS)
        im.save(os.path.join(outdir, f"{name}-{n}.webp"), quality=82)
        im.save(os.path.join(outdir, f"{name}-{n}.png"))

if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    import time
    for name in (sys.argv[2:] or PANELS):
        t = time.time(); render_panels(name, out); print(name, f"{time.time() - t:.0f}s", flush=True)
