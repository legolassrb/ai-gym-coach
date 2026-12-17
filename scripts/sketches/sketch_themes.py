"""Theme-styled sketch panels for the app's pencil-sketch mode.
    python3 scripts/sketches/sketch_themes.py frontend/sketches                 # all movements, all themes
    python3 scripts/sketches/sketch_themes.py --themes=main,cyber frontend/sketches squat
Needs numpy and Pillow (about 45 s per movement for all nine themes). Writes
<out>/<theme>/<movement>-1.webp (start) and -2.webp (finish).

One 3D G-buffer per pose (depth, normals, material, body region, lighting, floor shadow), drawn
nine ways: Main (pencil on graphite), Cyberpunk (neon line art), Pastel (coloured pencil), Forest
(sepia ink on parchment), Brutalist (marker + halftone comic), Frost (fine ink on grid paper),
Synthwave (neon outline over a striped sun and grid floor), Sunset (warm gouache with a sun halo)
and OLED (white line on true black). The muscles a movement works are picked out in the theme accent."""
import math, os, sys, time
import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import solve
from render3d import (build_scene, build_front, scene_sdf, soft_shadow, look_at, nrm_rows, v3, nrm,
                      MAT_NAMES, REGIONS)
from moves import MOVES
from build3d import fit_camera, scenes_for
from sketch import PANELS, KNEEL, sobel, noise

WORKS = {  # body regions each movement trains (highlighted in the accent)
    "squat": ["leg"], "hinge": ["leg", "torso"], "lunge": ["leg"], "horizontal_press": ["arm", "torso"],
    "vertical_press": ["arm"], "push_up": ["arm", "torso"], "horizontal_pull": ["arm", "torso"],
    "vertical_pull": ["arm", "torso"], "curl": ["arm"], "triceps": ["arm"], "lateral_raise": ["arm"],
    "calf": ["leg"], "core": ["torso"], "carry": ["arm", "torso"], "cardio": ["leg"], "mobility": ["torso"],
    "general": ["leg"],
}

def hexrgb(h): h = h.lstrip("#"); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)

THEMES = {
    "main":   dict(paper="#1B1D21", paper_var=0.035, ink="#E9EBEE", line=0.95, width=1, hatch="#C9CDD3", hatch_a=0.42,
                   accent="#C6F432", accent_mode="wash", accent_a=0.78, shadow_a=0.35),
    "cyber":  dict(paper="#0A0812", paper_var=0.02, ink="#00F0FF", line=1.0, width=1, hatch="#FF2BD6", hatch_a=0.38,
                   accent="#FF2BD6", accent_mode="glowfill", accent_a=0.5, glow=5, grid="#00F0FF", scan=True, shadow_a=0.3),
    "pastel": dict(paper="#FCF8FF", paper_var=0.03, ink="#3B3354", line=0.82, width=1, hatch="#7C6BA8", hatch_a=0.3,
                   accent="#8E6FE6", accent_mode="hatch", accent_a=0.55, shadow_a=0.28,
                   wash={"skin": "#F7D3BC", "shirt": "#CDB9F5", "shorts": "#A9E3CD", "hair": "#8C7AA8", "iron": "#B8AEC9",
                         "pad": "#B8AEC9", "shoe": "#FFFFFF", "sole": "#B8AEC9", "steel": "#E0DBEA"}, wash_a=0.75),
    "forest": dict(paper="#EEE3CC", paper_var=0.018, ink="#4A3424", line=0.92, width=1, hatch="#6B4E35", hatch_a=0.45,
                   accent="#C98F3E", accent_mode="wash", accent_a=0.5, vignette=0.22, shadow_a=0.38,
                   wash={"shirt": "#9DB09F", "shorts": "#6E8574"}, wash_a=0.35),
    "brutal": dict(paper="#FFE14D", paper_var=0.0, ink="#111111", line=1.0, width=5, hatch="#111111", hatch_a=0.9,
                   halftone=True, accent="#FF5C39", accent_mode="fill", accent_a=1.0, drop=True, shadow_a=0.9,
                   wash={"skin": "#FFFFFF", "shirt": "#FFFFFF", "shoe": "#FFFFFF", "steel": "#FFFFFF", "shorts": "#111111",
                         "hair": "#111111", "iron": "#111111", "pad": "#111111", "sole": "#111111"}, wash_a=1.0),
    "frost":  dict(paper="#F5F9FC", paper_var=0.012, ink="#0F2233", line=0.9, width=1, hatch="#2F6BFF", hatch_a=0.32,
                   accent="#2F6BFF", accent_mode="hatch", accent_a=0.8, grid="#9EB9D6", shadow_a=0.25),
    "synth":  dict(paper="#1C0B33", paper_var=0.015, ink="#FF4FB0", line=1.0, width=1, hatch="#9B5CF0", hatch_a=0.45,
                   accent="#FF9E3D", accent_mode="glowfill", accent_a=0.62, glow=4, sun=True, shadow_a=0.4,
                   wash={"skin": "#3A1660", "shirt": "#2A1050", "shorts": "#2A1050", "shoe": "#3A1660", "iron": "#2A1050",
                         "pad": "#2A1050", "steel": "#3A1660", "sole": "#2A1050", "hair": "#2A1050"}, wash_a=0.92),
    "sunset": dict(paper="#FBF0E2", paper_var=0.03, ink="#4A2A1C", line=0.88, width=1, hatch="#B5573A", hatch_a=0.34,
                   accent="#D9653B", accent_mode="wash", accent_a=0.62, halo="#F7C9A3", shadow_a=0.32,
                   wash={"skin": "#F2CFB3", "shirt": "#F4B08F", "shorts": "#7E9C8C", "hair": "#6B4232", "iron": "#A8836E",
                         "pad": "#A8836E", "shoe": "#FFF8EF", "sole": "#A8836E", "steel": "#E3D3C4"}, wash_a=0.7),
    "mono":   dict(paper="#000000", paper_var=0.0, ink="#FFFFFF", line=1.0, width=1, hatch="#FFFFFF", hatch_a=0.36,
                   accent="#FFFFFF", accent_mode="fill", accent_a=0.94, ink_on_accent="#000000", shadow_a=0.3),
}

def gbuffer(S, cam, W, H, bc, br):
    eye, target, fov = cam
    f, r, u = look_at(eye, target)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    sx = (xs + 0.5) / W * 2 - 1; sy = 1 - (ys + 0.5) / H * 2
    t = math.tan(math.radians(fov) / 2)
    D = f[None, None, :] + r[None, None, :] * (sx * t * W / H)[..., None] + u[None, None, :] * (sy * t)[..., None]
    D = (D / np.linalg.norm(D, axis=2, keepdims=True)).reshape(-1, 3); N = D.shape[0]
    oc = eye - bc; b = D @ oc; c = float(oc @ oc) - br * br; disc = b * b - c; hs = disc > 0
    T = np.where(hs, np.maximum(-b - np.sqrt(np.maximum(disc, 0)), 0), 0).astype(np.float32)
    t1 = np.where(hs, -b + np.sqrt(np.maximum(disc, 0)), 0)
    active = np.where(hs)[0]; hit = np.zeros(N, bool)
    for _ in range(90):
        if active.size == 0: break
        d = scene_sdf(eye + D[active] * T[active, None], S); T[active] += d * 0.9
        done = d < 0.02 * (1 + T[active] * 0.002); hit[active[done]] = True
        active = active[~(done | (T[active] > t1[active]))]
    depth = np.where(hit, T, np.nan); nor = np.zeros((N, 3), np.float32)
    mat = np.full(N, -1); reg = np.zeros(N, int); lum = np.ones(N, np.float32); fsh = np.zeros(N, np.float32)
    KEY = nrm(v3(0.55, 0.9, 0.75)); idx = np.where(hit)[0]
    if idx.size:
        P = eye + D[idx] * T[idx, None]; e = 0.08
        ks = [v3(1, -1, -1), v3(-1, -1, 1), v3(-1, 1, -1), v3(1, 1, 1)]
        n = nrm_rows(sum(k * scene_sdf(P + k * e, S)[:, None] for k in ks))
        _, m, rg = scene_sdf(P, S, want_region=True)
        sh = soft_shadow(P + n * 0.3, KEY, S); ao = np.ones(idx.size, np.float32)
        for i, hstep in enumerate((1.0, 3.0, 7.0)):
            ao -= np.clip(hstep - scene_sdf(P + n * hstep, S), 0, None) / hstep * (0.5 / (i + 1))
        lum[idx] = np.clip(0.18 + 0.82 * np.clip(n @ KEY, 0, 1) * sh, 0, 1) * np.clip(0.6 + 0.4 * ao, 0, 1)
        nor[idx] = n; mat[idx] = m; reg[idx] = rg
    tf = np.where(D[:, 1] < -1e-4, -eye[1] / D[:, 1], 1e9); fl = np.where((~hit) & (tf < 1e8))[0]
    if fl.size:
        Pf = eye + D[fl] * tf[fl, None]; near = np.linalg.norm(Pf - bc, axis=1) < br * 1.5; fi = fl[near]
        if fi.size: fsh[fi] = np.clip(1 - soft_shadow(Pf[near] + v3(0, 0.05, 0), KEY, S, k=10), 0, 1)
    R = lambda a: a.reshape(H, W)
    return dict(hit=R(hit), depth=R(depth), nor=nor.reshape(H, W, 3), mat=R(mat), reg=R(reg), lum=R(lum), fsh=R(fsh))

def dilate(a, size):
    if size <= 1: return a
    img = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(size))
    return np.asarray(img, np.float32) / 255

def gblur(a, r):
    img = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))
    return np.asarray(img, np.float32) / 255

def stylize(gb, theme, works, seed=1):
    th = THEMES[theme]; hit = gb["hit"]; H, W = hit.shape
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    jit = (noise(H, W, 24, seed) - 0.5) * 6
    # outlines
    d = np.where(hit, gb["depth"], np.nanmax(gb["depth"]) * 1.3 if np.any(hit) else 1)
    e_depth = np.clip(sobel(np.log(d)) * 14, 0, 1)
    e_norm = np.clip(sum(sobel(gb["nor"][..., i]) for i in range(3)) * 0.55, 0, 1) * hit
    e_mat = np.clip(sobel(gb["mat"].astype(np.float32)) * 3, 0, 1) * hit
    e_sil = np.clip(sobel(hit.astype(np.float32)) * 0.7, 0, 1)
    edges = np.maximum.reduce([e_depth, np.clip((e_norm - 0.45) * 1.6, 0, 1) * 0.55, e_mat * 0.85, e_sil])
    edges = np.clip((edges - 0.22) * 1.7, 0, 1)
    if th["width"] > 1:  # marker: bold outer silhouette, medium inner lines
        sil = dilate(np.clip(e_sil * 2, 0, 1), th["width"] + 2); edges = np.maximum(dilate(edges, th["width"] - 2), sil)
    else:
        edges = np.maximum(edges * (0.65 + 0.35 * noise(H, W, 10, seed + 3)), np.roll(np.roll(edges, 1, 0), -1, 1) * 0.35)
    lines = np.clip(edges, 0, 1) * th["line"]
    # tone + masks
    mats = gb["mat"]; tone_m = np.zeros((H, W), np.float32)
    base_tone = {"skin": -0.05, "shirt": 0.2, "shorts": 0.5, "shoe": -0.2, "sole": 0.45, "hair": 0.45,
                 "iron": 0.5, "steel": 0.05, "pad": 0.5, "eye": 0.9}
    for i, name in enumerate(MAT_NAMES): tone_m[mats == i] = base_tone[name]
    if "wash" in th: tone_m *= 0.4  # colour carries the clothing, hatching only the shadows
    tone = np.clip((1 - gb["lum"]) * 0.75 - 0.12 + tone_m * 0.8, 0, 1) * hit
    workmask = np.zeros((H, W), bool)
    for wr in works:
        for rname in (wr, wr + "2") if wr in ("arm", "leg") else (wr,):
            workmask |= gb["reg"] == REGIONS.index(rname)
    skinish = np.isin(mats, [MAT_NAMES.index(m) for m in ("skin", "shirt", "shorts")])
    workmask &= hit & skinish
    # paper
    paper = hexrgb(th["paper"])[None, None, :] * (1 + (noise(H, W, 3, seed + 11)[..., None] - 0.5) * th["paper_var"] * 2
                                                  + (noise(H, W, 60, seed + 13)[..., None] - 0.5) * th["paper_var"])
    out = np.broadcast_to(paper, (H, W, 3)).copy()
    if th.get("vignette"):
        r = np.hypot((xs - W / 2) / (W / 2), (ys - H / 2) / (H / 2)); out *= (1 - th["vignette"] * np.clip(r - 0.55, 0, 1))[..., None]
        blot = gblur((noise(H, W, 40, seed + 21) > 0.86).astype(np.float32), 10) * 0.035
        out *= (1 - blot)[..., None]
    if th.get("grid"):
        g = hexrgb(th["grid"]); step = 26 if theme == "frost" else 34
        gl = ((xs % step) < 1.2) | ((ys % step) < 1.2)
        a = 0.22 if theme == "frost" else 0.07
        out = np.where(gl[..., None], out * (1 - a) + g * a, out)
    if th.get("halo"):  # warm low sun behind the figure
        r = np.hypot((xs - W * 0.5) / W, (ys - H * 0.58) / H)
        h = np.clip(1 - r / 0.42, 0, 1) ** 1.6 * 0.75
        out = out * (1 - h[..., None]) + hexrgb(th["halo"])[None, None, :] * h[..., None]
    if th.get("sun"):  # synthwave: purple sky, striped sun, perspective grid floor
        top, hor = hexrgb("#160828"), hexrgb("#4A1466"); hy = H * 0.74
        k = np.clip(ys / hy, 0, 1)[..., None]
        out = np.where((ys < hy)[..., None], top * (1 - k) + hor * k, hexrgb("#12061F"))
        cx, cy, rad = W * 0.5, H * 0.5, W * 0.3
        inside = np.hypot(xs - cx, ys - cy) < rad
        sk = np.clip((ys - (cy - rad)) / (2 * rad), 0, 1)[..., None]
        suncol = hexrgb("#FFD23F") * (1 - sk) + hexrgb("#FF3E8A") * sk
        gap = ((ys > cy) & (((ys - cy) / (H * 0.035)) % 1 < 0.28 + (ys - cy) / (rad * 2.4))).astype(bool)
        m = (inside & ~gap & (ys < hy)).astype(np.float32)
        m = gblur(m, 0.7)[..., None] * 0.55
        out = out * (1 - m) + suncol * m
        g = np.zeros((H, W), np.float32); fy = ys - hy
        flo = fy > 0
        # horizontal lines spaced geometrically, verticals converge at the vanishing point
        z = np.where(flo, (H * 0.9) / np.maximum(fy, 1), 0)
        g = np.where(flo & ((z % 1.0) < 0.07 * np.clip(fy / 40, 0.3, 1.5) + 0.02), 1.0, 0.0)
        vx = (xs - cx) / np.maximum(fy, 1) * 12
        g = np.maximum(g, np.where(flo & (np.abs(vx - np.round(vx)) < 0.04 * 12 / np.maximum(fy, 1) * 10), 1.0, 0.0))
        g = gblur(g.astype(np.float32), 0.6) * np.clip(fy / (H * 0.09), 0, 1)
        out = out * (1 - (g * 0.55)[..., None]) + hexrgb("#FF3EA5") * (g * 0.55)[..., None]
        out = out + hexrgb("#FF3EA5") * gblur(g, 3)[..., None] * 0.25
        hl = np.exp(-((ys - hy) / 2.0) ** 2) * 0.8
        out = out * (1 - hl[..., None]) + hexrgb("#FF9E3D") * hl[..., None]
    def over(col, alpha):
        nonlocal out
        out = out * (1 - alpha[..., None]) + hexrgb(col)[None, None, :] * alpha[..., None] if isinstance(col, str) else out * (1 - alpha[..., None]) + col * alpha[..., None]
    # comic drop shadow (brutalist)
    if th.get("drop"):
        sil = np.roll(np.roll(hit.astype(np.float32), 9, 0), 9, 1) * (~hit)
        over("#111111", sil)
    # floor shadow
    fs = np.clip((gb["fsh"] - 0.15) * 1.8, 0, 1) * (~hit)
    a = math.radians(-20); v = (xs * math.cos(a) + ys * math.sin(a) + jit * 1.5) / 8
    fh = np.clip(1 - np.abs((v - np.floor(v)) - 0.5) * 2 * 4, 0, 1)
    if th.get("halftone"):
        over("#111111", halftone(xs, ys, fs * 0.8, 9) * th["shadow_a"])
    else:
        over(th["hatch"], fh * fs * th["shadow_a"])
    # colour washes (coloured pencil / ink wash / flat comic fill)
    if "wash" in th:
        grain = 0.75 + 0.25 * noise(H, W, 2, seed + 5) if theme != "brutal" else 1.0
        for i, name in enumerate(MAT_NAMES):
            if name in th["wash"]:
                m = (mats == i).astype(np.float32) * hit
                if theme != "brutal": m = gblur(m, 0.8)
                over(th["wash"][name], m * th["wash_a"] * grain)
    # accent on worked muscles
    wm = workmask.astype(np.float32)
    if theme != "brutal": wm = gblur(wm, 1.0)
    mode = th["accent_mode"]
    if mode == "fill": over(th["accent"], wm * th["accent_a"])
    elif mode == "wash": over(th["accent"], wm * th["accent_a"] * (0.8 + 0.2 * noise(H, W, 6, seed + 9)))
    elif mode == "glowfill": over(th["accent"], gblur(wm, 2) * th["accent_a"])
    # shading: hatching or halftone
    if th.get("halftone"):
        over("#111111", halftone(xs, ys, np.clip(tone - 0.2, 0, 1) * 1.1, 8) * th["hatch_a"] * hit)
    else:
        def hatch(angle, period, thr):
            a = math.radians(angle); v = (xs * math.cos(a) + ys * math.sin(a) + jit) / period
            return np.clip(1 - np.abs((v - np.floor(v)) - 0.5) * 2 * (period / 1.7), 0, 1) * np.clip((tone - thr) * 3.5, 0, 1)
        h = np.maximum.reduce([hatch(38, 6.5, 0.28) * 0.42, hatch(-48, 7.5, 0.52) * 0.38, hatch(5, 8.5, 0.74) * 0.34])
        h *= (0.75 + 0.25 * noise(H, W, 30, seed + 7)) / 0.42
        over(th["hatch"], np.clip(h * th["hatch_a"], 0, 1))
        if mode == "hatch":
            a = math.radians(52); v = (xs * math.cos(a) + ys * math.sin(a) + jit) / th.get("accent_period", 4.2)
            st = np.clip(1 - np.abs((v - np.floor(v)) - 0.5) * 2 * 2.2, 0, 1)
            over(th["accent"], st * wm * th["accent_a"])
    # lines (with neon glow for cyberpunk)
    if th.get("glow"):
        g = gblur(lines, th["glow"]) * 1.6
        out = out + hexrgb(th["ink"])[None, None, :] * np.clip(g, 0, 1)[..., None] * 0.55
        out = out + hexrgb(th["accent"])[None, None, :] * gblur(wm * 0.6, 6)[..., None] * 0.25
    if th.get("ink_on_accent"):
        la = np.clip(lines, 0, 1); onw = np.clip(wm * 1.2, 0, 1)
        over(th["ink"], la * (1 - onw)); over(th["ink_on_accent"], la * onw)
    else:
        over(th["ink"], np.clip(lines, 0, 1))
    if th.get("scan"):
        out *= (1 - 0.12 * ((ys % 3) < 1))[..., None]
    return np.clip(out, 0, 1)

def halftone(xs, ys, tone, cell):
    a = math.radians(45); u = xs * math.cos(a) + ys * math.sin(a); v = -xs * math.sin(a) + ys * math.cos(a)
    fu = (u / cell) - np.floor(u / cell) - 0.5; fv = (v / cell) - np.floor(v / cell) - 0.5
    dist = np.hypot(fu, fv); rad = np.sqrt(np.clip(tone, 0, 1)) * 0.62
    return np.clip((rad - dist) * cell * 1.2, 0, 1)

def panel_scenes(name):
    M = MOVES[name]; a, b, _ = PANELS[name]
    key = lambda i: dict(KNEEL) if i == "kneel" else M["keys"][i]
    return M, [build_front(key(i)) if M.get("view") == "front" else build_scene(solve(key(i), M), M, key(i)) for i in (a, b)]

def render(name, outdir, themes=None, size=360, ss=2):
    M, (s1, s2) = panel_scenes(name)
    _, all_scenes = scenes_for(name)
    cam, bc, br = fit_camera(M, all_scenes + [s1, s2], aspect=1.0)
    R = size * ss
    for n, S in enumerate((s1, s2), 1):
        gb = gbuffer(S, cam, R, R, bc, br)
        for th in (themes or THEMES):
            img = stylize(gb, th, WORKS[name], seed=n * 17 + len(name))
            im = Image.fromarray((img * 255).astype(np.uint8)).resize((size, size), Image.LANCZOS)
            os.makedirs(os.path.join(outdir, th), exist_ok=True)
            im.save(os.path.join(outdir, th, f"{name}-{n}.webp"), quality=82)

if __name__ == "__main__":
    args = sys.argv[1:]; themes = None
    if args and args[0].startswith("--themes="): themes = args[0][9:].split(","); args = args[1:]
    out = args[0]
    for name in (args[1:] or PANELS):
        t = time.time(); render(name, out, themes); print(name, f"{time.time() - t:.0f}s", flush=True)
