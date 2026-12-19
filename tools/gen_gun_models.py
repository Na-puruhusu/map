#!/usr/bin/env python3
"""Generate the original animated gun models (geometry, texture, animations, previews).

Outputs (all committed):
  src/main/resources/assets/ww2arms/gunmodels/<id>.json        geometry read by the Java renderer
  src/main/resources/assets/ww2arms/gunmodels/<id>.anim.json   animation clips
  src/main/resources/assets/ww2arms/textures/gun/<id>.png      painted texture atlas
  src/main/resources/assets/ww2arms/models/item/<id>.json      builtin/entity item model
  docs/preview/<id>_*.png                                      software-rendered previews

Numbers shared with the game (cycle/reload ticks, magazine) are read from GunDefs.java; if
they disagree with the definition here the script stops without writing anything.

Usage (repo root):
  python3 tools/gen_gun_models.py            write everything
  python3 tools/gen_gun_models.py --check    CI: fail if committed JSON is stale
  python3 tools/gen_gun_models.py --no-preview
Requires: numpy, Pillow.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import gunlib  # noqa: E402
import garand_def  # noqa: E402
import bolt_rifle  # noqa: E402
import kar98k_def  # noqa: E402

ROOT = HERE.parent
ASSETS = ROOT / "src/main/resources/assets/ww2arms"
GUNDEFS = ROOT / "src/main/java/com/napuruhusu/ww2arms/item/GunDefs.java"
PREVIEW = ROOT / "docs/preview"

GUNS = {"kar98k": kar98k_def, "m1_garand": garand_def, **bolt_rifle.MODULES}

MANIFEST = HERE / "assets_manifest.json"


def check_manifest_lists_models():
    listed = set(json.loads(MANIFEST.read_text(encoding="utf-8")).get("custom_models", []))
    if listed != set(GUNS):
        sys.exit(f"ERROR: custom_models in assets_manifest.json {sorted(listed)} "
                 f"!= guns in gen_gun_models.py {sorted(GUNS)}")


def java_numbers(gun_id):
    src = GUNDEFS.read_text(encoding="utf-8")
    m = re.search(r'new GunDef\("%s",\s*Nation\.[A-Z_]+,\s*"[a-z0-9_]+",\s*[0-9.]+f,\s*'
                  r'(\d+),\s*[0-9.]+,\s*[0-9.]+,\s*(\d+),\s*(\d+)\)' % re.escape(gun_id), src)
    if not m:
        sys.exit(f"ERROR: could not parse GunDef for {gun_id} in GunDefs.java")
    return {"cycle": int(m.group(1)), "magazine": int(m.group(2)), "reload": int(m.group(3))}


def check_consistency(gun_id, mod):
    j = java_numbers(gun_id)
    want = {"cycle": mod.FIRE_CYCLE_TICKS, "magazine": mod.MAGAZINE, "reload": mod.RELOAD_TICKS}
    errors = [f"{k}: java={j[k]} model={want[k]}" for k in want if j[k] != want[k]]
    model = mod.build()
    anim = mod.build_animations()
    bones = set(model.bones)
    for clip_name, clip in anim["clips"].items():
        for bone in clip["bones"]:
            if bone not in bones:
                errors.append(f"clip {clip_name} animates unknown bone {bone}")
    for need in ("fire", "reload", "draw", "idle", "dry"):
        if need not in anim["clips"]:
            errors.append(f"missing clip {need}")
    if abs(anim["clips"]["fire"]["length"] - mod.FIRE_CYCLE_TICKS / 20.0) > 1e-6:
        errors.append("fire clip length != cycle ticks")
    if abs(anim["clips"]["reload"]["length"] - mod.RELOAD_TICKS / 20.0) > 1e-6:
        errors.append("reload clip length != reload ticks")
    if errors:
        print(f"Consistency check for {gun_id} FAILED, nothing was written:", file=sys.stderr)
        for e in errors:
            print("  - " + e, file=sys.stderr)
        sys.exit(1)
    return model, anim


def json_text(data, indent=None):
    return json.dumps(data, ensure_ascii=False, indent=indent, separators=(",", ":")
                      if indent is None else None) + "\n"


def item_model_json():
    return {"parent": "builtin/entity"}


def outputs_for(gun_id, mod):
    model, anim = check_consistency(gun_id, mod)
    atlas, texels = gunlib.build_atlas(model, 2048)
    model_json = gunlib.export_model(model, 2048)
    files = {
        ASSETS / f"gunmodels/{gun_id}.json": ("text", json_text(model_json)),
        ASSETS / f"gunmodels/{gun_id}.anim.json": ("text", json_text(anim)),
        ASSETS / f"models/item/{gun_id}.json": ("text", json_text(item_model_json(), indent=2)),
        ASSETS / f"textures/gun/{gun_id}.png": ("png", Image.fromarray(atlas)),
        ASSETS / f"textures/gun/{gun_id}.png.mcmeta": ("text", json_text({"texture": {"blur": True}}, indent=2)),
        ASSETS / f"textures/gun/{gun_id}_n.png": ("png", Image.fromarray(model.pbr[0])),
        ASSETS / f"textures/gun/{gun_id}_n.png.mcmeta": ("text", json_text({"texture": {"blur": True}}, indent=2)),
        ASSETS / f"textures/gun/{gun_id}_s.png": ("png", Image.fromarray(model.pbr[1])),
        ASSETS / f"textures/gun/{gun_id}_s.png.mcmeta": ("text", json_text({"texture": {"blur": True}}, indent=2)),
    }
    return files, model_json, anim, atlas, texels


def write_files(files):
    for path, (kind, content) in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if kind == "text":
            path.write_text(content, encoding="utf-8", newline="\n")
        else:
            content.save(path, optimize=True)


def json_close(a, b, tol=0.02):
    """Structural equality with a small tolerance for floats (libm differences)."""
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tol
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(json_close(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(json_close(x, y, tol) for x, y in zip(a, b))
    return a == b


def check_files(files):
    stale = []
    for path, (kind, content) in files.items():
        if not path.exists():
            stale.append(f"missing: {path.relative_to(ROOT)}")
        elif kind == "text":
            if not json_close(json.loads(path.read_text(encoding="utf-8")), json.loads(content)):
                stale.append(f"differs: {path.relative_to(ROOT)}")
        else:  # texture pixels are not compared (noise may differ between library versions)
            with Image.open(path) as im:
                if im.size != content.size:
                    stale.append(f"size differs: {path.relative_to(ROOT)}")
    if stale:
        print("Generated gun models are out of date. Run tools/gen_gun_models.py and "
              "commit the result:", file=sys.stderr)
        for s in stale:
            print("  - " + s, file=sys.stderr)
        sys.exit(1)
    print(f"OK: {len(files)} gun model files are up to date")


# ------------------------------------------------------------------- previews
def lerp(a, b, f):
    return np.array(a, dtype=float) * (1 - f) + np.array(b, dtype=float) * f


def view_of(model_json, state):
    v = model_json["view"][state]
    return (np.array(v["pos"], float), np.array(v["rot"], float), float(v.get("scale", 1.0)))


def sheet(frames, cols, labels):
    from PIL import ImageDraw
    w, h = frames[0].size
    rows = (len(frames) + cols - 1) // cols
    out = Image.new("RGB", (w * cols, h * rows), (20, 20, 20))
    for i, im in enumerate(frames):
        x, y = (i % cols) * w, (i // cols) * h
        out.paste(im, (x, y))
        ImageDraw.Draw(out).text((x + 6, y + 4), labels[i], fill=(255, 255, 255))
    return out


def make_previews(gun_id, model_json, anim, atlas):
    PREVIEW.mkdir(parents=True, exist_ok=True)
    W, H = 480, 270
    idle = gunlib.eval_clip(anim, "idle", 0.0)
    hip = view_of(model_json, "hip")
    ads = view_of(model_json, "ads")

    # static side view without arms
    side_view = (np.array([0, -20, -820.0]), np.array([0, -90.0, 0]), 1.0)
    side = gunlib.render_preview(model_json, atlas, idle, side_view, 960, 400,
                                 hide_bones=("arm_r", "arm_l", "flash", "clip", "casing"))
    side.save(PREVIEW / f"{gun_id}_side.png")

    frames = [
        gunlib.render_preview(model_json, atlas, idle, hip, W, H),
        gunlib.render_preview(model_json, atlas, idle, ads, W, H),
        gunlib.render_preview(model_json, atlas, idle, view_of(model_json, "sprint"), W, H),
        gunlib.render_preview(model_json, atlas, idle, view_of(model_json, "draw"), W, H),
    ]
    sheet(frames, 2, ["hip", "ads", "sprint", "draw start"]).save(PREVIEW / f"{gun_id}_poses.png")

    def clip_sheet(name, times, view, filename):
        imgs = [gunlib.render_preview(model_json, atlas, gunlib.eval_clip(anim, name, t), view, W, H)
                for t in times]
        sheet(imgs, 3, [f"{name} t={t:.2f}s" for t in times]).save(PREVIEW / filename)

    clip_sheet("fire", [0.02, 0.2, 0.55, 0.70, 0.82, 1.06], hip, f"{gun_id}_fire_hip.png")
    clip_sheet("fire", [0.02, 0.2, 0.55, 0.70, 0.82, 1.06], ads, f"{gun_id}_fire_ads.png")
    clip_sheet("reload", [0.2, 0.75, 1.2, 1.8, 2.15, 2.5], hip, f"{gun_id}_reload.png")


def main():
    args = sys.argv[1:]
    check_manifest_lists_models()
    for gun_id, mod in GUNS.items():
        files, model_json, anim, atlas, texels = outputs_for(gun_id, mod)
        if "--check" in args:
            check_files(files)
            continue
        write_files(files)
        quads = sum(len(b["quads"]) for b in model_json["bones"])
        print(f"{gun_id}: {quads} quads, {texels:.2f} texels/mm, "
              f"{(ASSETS / f'gunmodels/{gun_id}.json').stat().st_size // 1024} KiB geometry")
        if "--no-preview" not in args:
            make_previews(gun_id, model_json, anim, atlas)
            print(f"previews -> {PREVIEW.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
