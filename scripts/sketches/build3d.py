"""Render the 3D exercise loops.
    python3 build3d.py OUT_DIR [movement ...]          # full quality (animated WebP + still PNG + GIF preview)
    python3 build3d.py --sheet OUT_DIR [movement ...]  # quick 6-frame contact sheet per movement
"""
import math, os, sys, shutil, subprocess, time
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import solve, timeline
from render3d import build_scene, build_front, render_frame, look_at, v3, nrm
from moves import MOVES

FPS = 20

def scenes_for(name):
    M = MOVES[name]; frames = timeline(M, FPS)
    if M.get("view") == "front": return M, [build_front(k) for k in frames]
    return M, [build_scene(solve(k, M), M, k) for k in frames]

def prim_points(S):
    pts = []
    for kind, args, *_ in S:
        if kind == "rcone": pts += [(args[0], args[2]), (args[1], args[3])]
        elif kind == "ell": pts.append((args[0], float(np.max(args[2]))))
        elif kind == "cyl": pts += [(args[0], args[2]), (args[1], args[2])]
        else: pts.append((args[0], float(np.linalg.norm(args[2]))))
    return pts

def fit_camera(M, scenes, aspect=4 / 3):
    az = math.radians(M.get("cam_az", 66 if M.get("view") == "front" else 36))
    elev = M.get("cam_elev", 0.30)
    pts = [p for S in scenes[:: max(1, len(scenes) // 12)] for p in prim_points(S)]
    c = np.mean([p for p, _ in pts], axis=0).astype(np.float32); c[1] = max(c[1], 60)
    dist = 420.0
    target = c.copy()
    tanf = math.tan(math.radians(16))
    for _ in range(3):
        eye = target + v3(dist * math.sin(az), dist * elev, dist * math.cos(az))
        f, r, u = look_at(eye, target)
        xs, ys = [], []
        for p, rad in pts:
            d = p - eye; z = float(d @ f)
            x = float(d @ r) / (z * tanf); y = float(d @ u) / (z * tanf); m = rad / (z * tanf)
            xs += [x - m, x + m]; ys += [y - m, y + m]
        # include the floor shadow region below the lowest point
        x0, x1, y0, y1 = min(xs), max(xs), min(ys) - 0.10, max(ys)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        zc = float((target - eye) @ f)
        target = target + r * (cx * tanf * zc) + u * (cy * tanf * zc)
        s = max((x1 - x0) / (2 * aspect), (y1 - y0) / 2) * 1.10
        tanf *= s
    eye = target + v3(dist * math.sin(az), dist * elev, dist * math.cos(az))
    fov = math.degrees(2 * math.atan(tanf))
    bc = np.mean([p for p, _ in pts], axis=0).astype(np.float32)
    br = max(float(np.linalg.norm(p - bc)) + rad for p, rad in pts) + 4
    return (eye, target, fov), bc, br

def render_all(name, out, W=400, H=300, ss=1.25, sheet=False):
    M, scenes = scenes_for(name)
    cam, bc, br = fit_camera(M, scenes)
    RW, RH = int(W * ss), int(H * ss)
    tmp = os.path.join(out, f"_{name}"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    idx = [int(len(scenes) * t) for t in (0, 0.17, 0.33, 0.5, 0.67, 0.83)] if sheet else range(len(scenes))
    if sheet: RW, RH = 240, 180
    t0 = time.time()
    for n, i in enumerate(idx):
        rgb, a = render_frame(scenes[i], cam, RW, RH, bc, br)
        img = Image.fromarray(np.dstack([np.clip(rgb ** (1 / 2.2), 0, 1) * 255, a * 255]).astype(np.uint8), "RGBA")
        if not sheet: img = img.resize((W, H), Image.LANCZOS)
        img.save(os.path.join(tmp, f"{n:03d}.png"))
    if sheet:
        tiles = [Image.open(os.path.join(tmp, f"{n:03d}.png")) for n in range(len(idx))]
        sh = Image.new("RGBA", (240 * 6, 180), (233, 236, 239, 255))
        for n, t in enumerate(tiles): sh.alpha_composite(t, (240 * n, 0))
        sh.convert("RGB").save(os.path.join(out, f"{name}_sheet.png")); shutil.rmtree(tmp)
        print(f"{name}: sheet {time.time() - t0:.0f}s", flush=True); return
    pat = os.path.join(tmp, "%03d.png")
    webp, gif, still = (os.path.join(out, f"{name}.{e}") for e in ("webp", "gif", "png"))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", pat, "-c:v", "libwebp_anim", "-lossless", "0",
                    "-quality", "78", "-loop", "0", "-pix_fmt", "yuva420p", webp], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", pat, "-filter_complex",
                    f"color=c=#E9ECEF:s={W}x{H}[bg];[bg][0:v]overlay=shortest=1,split[a][b];[a]palettegen=max_colors=160[p];[b][p]paletteuse=dither=bayer:bayer_scale=3",
                    "-loop", "0", gif], check=True)
    shutil.copy(os.path.join(tmp, f"{M.get('still', len(scenes) // 3):03d}.png"), still)
    shutil.rmtree(tmp)
    print(f"{name}: {len(scenes)} frames in {time.time() - t0:.0f}s, webp {os.path.getsize(webp) // 1024} KB", flush=True)

if __name__ == "__main__":
    args = sys.argv[1:]; sheet = args[0] == "--sheet"
    if sheet: args = args[1:]
    out = args[0]; os.makedirs(out, exist_ok=True)
    for name in (args[1:] or MOVES): render_all(name, out, sheet=sheet)
