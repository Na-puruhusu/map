#!/usr/bin/env python3
"""Render one frame of a gun animation with the software renderer (development helper).

  python3 tools/preview_clip.py <gun> <view> <clip|-> <time> <out.png> [width height]

view: hip / ads / sprint / draw (see Model.view).  clip '-' = rest pose (idle at t=0).
Example: python3 tools/preview_clip.py kar98k hip fire 0.7 /tmp/x.png 960 540
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_gun_models  # noqa: E402
import gunlib  # noqa: E402


def main():
    gun, view, clip, t, out = sys.argv[1:6]
    w, h = (int(sys.argv[6]), int(sys.argv[7])) if len(sys.argv) >= 8 else (960, 540)
    mod = gen_gun_models.GUNS[gun]
    model = mod.build()
    anim = mod.build_animations()
    atlas, _ = gunlib.build_atlas(model, 1024)
    mj = gunlib.export_model(model, 1024)
    pose = gunlib.eval_clip(anim, "idle", 0.0)
    if clip != "-":
        pose.update(gunlib.eval_clip(anim, clip, float(t)))
    v = mj["view"][view]
    root = (np.array(v["pos"], float), np.array(v["rot"], float), float(v.get("scale", 1.0)))
    gunlib.render_preview(mj, atlas, pose, root, w, h).save(out)


if __name__ == "__main__":
    main()
