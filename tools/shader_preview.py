"""Render a gun with the *real* in-game PBR shader (gun_pbr.vsh/.fsh) in headless Chromium (WebGL2).

    python3 tools/shader_preview.py <gun> <view> <clip> <time> <out.png> [preset] [w h]

preset: day | dusk | night | cave. The GLSL sources are the same files the mod ships; only the
#version line is swapped for WebGL2, so this also catches GLSL compile errors.
"""
import base64
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import gunlib  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "src/main/resources/assets/ww2arms"

PRESETS = {
    "day": dict(sun=(-0.35, 0.78, 0.5), sun_col=(0.80, 0.76, 0.68), zenith=(0.47, 0.65, 1.0),
                horizon=(0.75, 0.85, 1.0), sky=240, block=0),
    "dusk": dict(sun=(-0.8, 0.18, 0.3), sun_col=(0.85, 0.5, 0.28), zenith=(0.25, 0.3, 0.55),
                 horizon=(0.9, 0.55, 0.35), sky=200, block=0),
    "night": dict(sun=(0.0, 0.6, 0.5), sun_col=(0.03, 0.04, 0.08), zenith=(0.02, 0.03, 0.08),
                  horizon=(0.05, 0.06, 0.12), sky=96, block=0),
    "cave": dict(sun=(0.0, 1.0, 0.0), sun_col=(0.0, 0.0, 0.0), zenith=(0.1, 0.1, 0.1),
                 horizon=(0.1, 0.1, 0.1), sky=16, block=200),
}


def scene(model_json, pose, root_view, light):
    mats = gunlib.bone_matrices(model_json, pose)
    root = gunlib.view_matrix(*root_view)
    tex_w, tex_h = model_json["texSize"]
    pos, col, uv, lit, nrm = [], [], [], [], []
    for b in model_json["bones"]:
        m = root @ mats[b["name"]]
        if abs(np.linalg.det(m[:3, :3])) < 1e-6:
            continue
        nm = np.linalg.inv(m[:3, :3]).T
        emissive = b.get("emissive")
        for q in b["quads"]:
            if len(q) < 39:
                raise SystemExit("model json has no PBR data; run gen_gun_models.py")
            p = np.array(q[:20]).reshape(4, 5)
            vn = np.array(q[23:35]).reshape(4, 3)
            t = np.array(q[35:38])
            w = q[38]
            P = (np.hstack([p[:, :3], np.ones((4, 1))]) @ m.T)[:, :3]
            N = (vn @ nm.T)
            N /= np.linalg.norm(N, axis=1, keepdims=True)
            T = m[:3, :3] @ t
            T /= np.linalg.norm(T)
            tc = [int(round((T[0] * 0.5 + 0.5) * 255)), int(round((T[1] * 0.5 + 0.5) * 255)),
                  int(round((T[2] * 0.5 + 0.5) * 255)), 255 if w > 0 else 0]
            for tri in ((0, 1, 2), (0, 2, 3)):
                for k in tri:
                    pos.append(P[k])
                    nrm.append(N[k])
                    uv.append((p[k, 3] / tex_w, p[k, 4] / tex_h))
                    col.append(tc)
                    lit.append((240, 240) if emissive else light)
    return (np.array(pos, np.float32), np.array(nrm, np.float32), np.array(uv, np.float32),
            np.array(col, np.uint8), np.array(lit, np.int32))


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def png_b64(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


def main():
    gun, view, clip, t, out = sys.argv[1:6]
    preset = sys.argv[6] if len(sys.argv) > 6 else "day"
    width = int(sys.argv[7]) if len(sys.argv) > 7 else 960
    height = int(sys.argv[8]) if len(sys.argv) > 8 else 540
    pr = PRESETS[preset]
    mj = json.loads((ASSETS / f"gunmodels/{gun}.json").read_text())
    anim = json.loads((ASSETS / f"gunmodels/{gun}.anim.json").read_text())
    pose = gunlib.eval_clip(anim, clip, float(t)) if clip != "-" else {}
    v = mj["view"][view]
    P, N, UV, C, L = scene(mj, pose, (v["pos"], v["rot"], v["scale"]), (pr["block"], pr["sky"]))
    shader_dir = ASSETS / "shaders/core"
    vsh = (shader_dir / "gun_pbr.vsh").read_text()
    fsh = (shader_dir / "gun_pbr.fsh").read_text()
    head = "#version 300 es\nprecision highp float;\nprecision highp int;\nprecision highp sampler2D;\n"
    vsh = vsh.replace("#version 150\n", head)
    fsh = fsh.replace("#version 150\n", head)
    sun = np.array(pr["sun"], dtype=np.float32)
    sun /= np.linalg.norm(sun)
    tex = mj["texture"].replace("textures/gun/", "").replace(".png", "")
    data = dict(
        vsh=vsh, fsh=fsh, count=len(P), w=width, h=height, fov=70.0,
        pos=b64(P), nrm=b64(N), uv=b64(UV), col=b64(C), lit=b64(L),
        albedo=png_b64(ASSETS / f"textures/gun/{tex}.png"),
        normal=png_b64(ASSETS / f"textures/gun/{tex}_n.png"),
        spec=png_b64(ASSETS / f"textures/gun/{tex}_s.png"),
        sun=sun.tolist(), sun_col=pr["sun_col"], zenith=pr["zenith"], horizon=pr["horizon"],
    )
    html = (Path(__file__).parent / "shader_preview.html").read_text()
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                     "--ignore-gpu-blocklist", "--use-gl=angle"])
        page = br.new_page(viewport={"width": width, "height": height})
        logs = []
        page.on("console", lambda m: logs.append(m.text))
        page.on("pageerror", lambda e: logs.append("PAGEERROR " + str(e)))
        page.set_content(html)
        page.evaluate("d => window.run(d)", data)
        page.wait_for_function("window.done === true", timeout=120000)
        url = page.evaluate("window.result")
        br.close()
    for l in logs:
        print("[browser]", l)
    if not url:
        raise SystemExit("render failed")
    Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).save(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
