"""Animation helpers shared by the gun definitions: retiming and the inspect clips."""
import numpy as np

from gunlib import Clip


def retime(anim, clip_name, new_length):
    """Stretch/compress one clip (and its sound cues) to new_length seconds."""
    clip = anim["clips"][clip_name]
    f = new_length / clip["length"]
    for ch in clip["bones"].values():
        for keys in ch.values():
            for k in keys:
                k[0] = round(k[0] * f, 4)
    clip["length"] = round(new_length, 4)
    for cue in anim["cues"].get(clip_name, []):
        cue["t"] = round(cue["t"] * f, 4)


def inspect_bolt(knob_offset):
    """Look the rifle over, then cycle the bolt once (bolt-action guns)."""
    G = np.array([-14.0, 12.0, 66.0])
    c = Clip(3.4)
    c.key("gun", "pos", 0.0, (0, 0, 0))
    c.key("gun", "pos", 0.55, G, "smooth")
    c.key("gun", "pos", 2.7, G)
    c.key("gun", "pos", 3.3, (0, 0, 0), "smooth")
    c.key("gun", "rot", 0.0, (0, 0, 0))
    c.key("gun", "rot", 0.55, (-5, -16, 9), "smooth")
    c.key("gun", "rot", 1.5, (-7, -24, 16), "smooth")
    c.key("gun", "rot", 2.7, (-5, -14, 8), "smooth")
    c.key("gun", "rot", 3.3, (0, 0, 0), "smooth")
    c.key("arm_l", "pos", 0.0, (0, 0, 0))
    c.key("arm_l", "pos", 0.55, G, "smooth")
    c.key("arm_l", "pos", 2.7, G)
    c.key("arm_l", "pos", 3.3, (0, 0, 0), "smooth")
    for t, v in ((0.0, np.zeros(3)), (0.55, G), (0.95, G),
                 (1.12, knob_offset(0, 0) + G), (1.18, knob_offset(0, 0) + G),
                 (1.30, knob_offset(82, 0) + G), (1.50, knob_offset(82, 66) + G),
                 (1.62, knob_offset(82, 66) + G), (1.82, knob_offset(82, 0) + G),
                 (1.94, knob_offset(0, 0) + G), (2.10, G), (2.7, G), (3.3, np.zeros(3))):
        c.key("arm_r", "pos", t, v, "smooth")
    c.key("hand_r_grip", "scale", 0.0, (1, 1, 1), "step")
    c.key("hand_r_grip", "scale", 1.0, (0, 0, 0), "step")
    c.key("hand_r_grip", "scale", 2.05, (1, 1, 1), "step")
    c.key("hand_r_fist", "scale", 0.0, (0, 0, 0), "step")
    c.key("hand_r_fist", "scale", 1.0, (1, 1, 1), "step")
    c.key("hand_r_fist", "scale", 2.05, (0, 0, 0), "step")
    c.key("bolt", "rot", 0.0, (0, 0, 0))
    c.key("bolt", "rot", 1.18, (0, 0, 0))
    c.key("bolt", "rot", 1.30, (0, 0, 82), "smooth")
    c.key("bolt", "rot", 1.82, (0, 0, 82))
    c.key("bolt", "rot", 1.94, (0, 0, 0), "smooth")
    c.key("bolt", "pos", 0.0, (0, 0, 0))
    c.key("bolt", "pos", 1.30, (0, 0, 0))
    c.key("bolt", "pos", 1.50, (0, 0, 66), "out")
    c.key("bolt", "pos", 1.62, (0, 0, 66))
    c.key("bolt", "pos", 1.82, (0, 0, 0), "in")
    cues = [(1.30, "bolt_open"), (1.88, "bolt_close"), (0.05, "draw")]
    return c, cues


def inspect_semi(travel, cue="garand_bolt"):
    """Look the rifle over, then draw the op rod back and let it go (semi-auto guns)."""
    G = np.array([-14.0, 12.0, 66.0])
    c = Clip(3.0)
    for bone in ("gun", "arm_l", "arm_r"):
        c.key(bone, "pos", 0.0, (0, 0, 0))
        c.key(bone, "pos", 0.55, G, "smooth")
        c.key(bone, "pos", 2.4, G)
        c.key(bone, "pos", 2.95, (0, 0, 0), "smooth")
    c.key("gun", "rot", 0.0, (0, 0, 0))
    c.key("gun", "rot", 0.55, (-5, -16, 9), "smooth")
    c.key("gun", "rot", 1.4, (-7, -26, 16), "smooth")
    c.key("gun", "rot", 2.4, (-5, -14, 8), "smooth")
    c.key("gun", "rot", 2.95, (0, 0, 0), "smooth")
    c.key("bolt", "pos", 0.0, (0, 0, 0))
    c.key("bolt", "pos", 1.2, (0, 0, 0))
    c.key("bolt", "pos", 1.55, (0, 0, travel), "out")
    c.key("bolt", "pos", 1.75, (0, 0, travel))
    c.key("bolt", "pos", 1.88, (0, 0, 0), "in")
    cues = [(0.05, "draw"), (1.88, cue)]
    return c, cues
