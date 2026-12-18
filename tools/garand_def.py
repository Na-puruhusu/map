"""Original M1 Garand model and animation definition (all numbers in millimetres).

Model space: +X right, +Y up, -Z forward (muzzle), +Z towards the shooter.
The barrel bore axis is the Z axis through the origin.

Hands are authored AT THE WRIST / FORE point: the animation moves an arm by
(target - wrist), so the fist ends up around whatever it is sent to.
"""
import numpy as np

from anim_common import inspect_semi
from gunlib import Clip, Model, add_box, add_loft, add_screw, add_tube

TEXTURE = "textures/gun/m1_garand.png"

# Values that must agree with the Java side (GunDefs.java); checked by the generator.
FIRE_CYCLE_TICKS = 8
RELOAD_TICKS = 50
DRAW_TICKS = 14
MAGAZINE = 8

SIGHT_Y = 31.0                                   # height of the sight line above the bore axis
APERTURE_Z = 83.0
WRIST = np.array([0.0, -42.0, 152.0])            # right hand on the pistol grip
FORE = np.array([0.0, -40.0, -250.0])            # left hand under the forestock
HANDLE = np.array([36.0, 0.0, 57.0])             # operating rod handle
CLIP_CENTER = np.array([0.0, -12.0, 20.0])       # centre of the en-bloc clip in its loaded position
BOLT_TRAVEL = 75.0


def _rel(p, origin):
    return tuple(np.asarray(p, dtype=float) + origin)


def box_rel(m, bone, origin, lo, hi, material, **kw):
    add_box(m, bone, _rel(lo, origin), _rel(hi, origin), material, **kw)


def tube_rel(m, bone, origin, p0, p1, r0, r1, n, material, **kw):
    add_tube(m, bone, _rel(p0, origin), _rel(p1, origin), r0, r1, n, material, **kw)


def build():
    m = Model(TEXTURE)

    m.bone("root")
    gun = m.bone("gun", "root")
    trigger = m.bone("trigger", "gun", pivot=(0, -34, 88))
    bolt = m.bone("bolt", "gun", pivot=(0, 0, 0))
    casing = m.bone("casing", "gun", pivot=(14, 8, 40), hidden=True)
    clip = m.bone("clip", "gun", pivot=tuple(CLIP_CENTER), hidden=True)
    flash = m.bone("flash", "gun", pivot=(0, 0, -640), emissive=True, hidden=True)
    arm_r = m.bone("arm_r", "root", pivot=tuple(WRIST))
    hand_r_grip = m.bone("hand_r_grip", "arm_r", pivot=tuple(WRIST))
    hand_r_fist = m.bone("hand_r_fist", "arm_r", pivot=tuple(WRIST), hidden=True)
    arm_l = m.bone("arm_l", "root", pivot=tuple(FORE))

    # ------------------------------------------------------------------ barrel
    add_tube(m, gun, (0, 0, -640), (0, 0, -75), 6.8, 10.0, 24, "steel")
    add_tube(m, gun, (0, 0, -640), (0, 0, -625), 8.2, 8.2, 24, "steel_worn")        # muzzle
    # front sight: base, blade and the two protecting ears
    add_box(m, gun, (-7, 6, -604), (7, 10.5, -566), "steel")
    add_box(m, gun, (-0.9, 10.5, -588), (0.9, SIGHT_Y + 0.5, -585), "steel_bright")
    add_box(m, gun, (-11.5, 6, -606), (-8.5, SIGHT_Y + 5, -566), "steel")
    add_box(m, gun, (8.5, 6, -606), (11.5, SIGHT_Y + 5, -566), "steel")
    # gas cylinder under the barrel, with its lock and bayonet lug
    add_tube(m, gun, (0, -14.5, -596), (0, -14.5, -300), 7.2, 7.2, 16, "steel_worn")
    add_tube(m, gun, (0, -14.5, -612), (0, -14.5, -584), 9.2, 9.2, 16, "steel")
    add_box(m, gun, (-4, -30, -600), (4, -22, -580), "steel")
    # lower band with sling swivel
    add_box(m, gun, (-21, -34, -436), (21, 12, -420), "steel_worn")
    add_box(m, gun, (-2, -44, -436), (2, -34, -424), "steel_bright")
    # ------------------------------------------------------------------- wood
    add_loft(m, gun, [(-330, 14, -2, 15.5), (-200, 18, -2, 16.3), (-80, 22, -2, 17.0)], "wood")   # handguard
    add_loft(m, gun, [(-436, -2, -40, 14), (-330, -2, -46, 16), (-200, -2, -52, 17),
                      (-80, -6, -60, 18), (30, -14, -62, 18), (150, -12, -62, 18.5),
                      (190, -10, -64, 17.5)], "wood")                                   # forestock
    add_loft(m, gun, [(190, -10, -64, 17.5), (250, -6, -76, 17), (330, 4, -90, 17.5),
                      (420, 10, -102, 17.5), (470, 13, -108, 17)], "wood")               # buttstock
    add_box(m, gun, (-17.5, -112, 469), (17.5, 16, 475), "steel_worn")                  # butt plate
    # ---------------------------------------------------------------- receiver
    add_tube(m, gun, (0, 0, -125), (0, 0, -70), 19.5, 19.5, 24, "steel")
    add_box(m, gun, (-16.5, -30, -70), (16.5, 16, 130), "steel_worn",
            decals={"east": {"text": "U.S. RIFLE CAL. .30 M1", "size": 4.6, "x": 0.55, "y": 0.78},
                    "west": {"text": "WW2 ARMS", "size": 4.6, "x": 0.5, "y": 0.78}})
    add_box(m, gun, (-12, 16, -60), (12, 22, 110), "steel")
    add_box(m, gun, (16.4, -4, -5), (16.8, 16, 72), "black")                            # ejection port
    # rear aperture sight on the receiver, windage knob on the right
    add_box(m, gun, (-6, 16, 40), (6, 22, 96), "steel")
    add_box(m, gun, (-2.5, 22, APERTURE_Z - 2), (2.5, 28, APERTURE_Z + 2), "steel")
    add_box(m, gun, (-7, 34, APERTURE_Z - 3), (7, 38, APERTURE_Z + 3), "steel_bright")  # aperture ring
    add_box(m, gun, (-7, 24, APERTURE_Z - 3), (7, 28, APERTURE_Z + 3), "steel_bright")
    add_box(m, gun, (-7, 28, APERTURE_Z - 3), (-3, 34, APERTURE_Z + 3), "steel_bright")
    add_box(m, gun, (3, 28, APERTURE_Z - 3), (7, 34, APERTURE_Z + 3), "steel_bright")
    add_tube(m, gun, (7, 26, APERTURE_Z), (16, 26, APERTURE_Z), 5.0, 5.0, 16, "steel_worn")
    # trigger guard
    add_box(m, gun, (-1.6, -72, 50), (1.6, -68, 146), "steel")
    add_box(m, gun, (-1.6, -68, 50), (1.6, -30, 54), "steel")
    add_box(m, gun, (-1.6, -68, 142), (1.6, -30, 146), "steel")
    add_box(m, trigger, (-2, -58, 86), (2, -34, 91), "steel_bright",
            rot=(-18, 0, 0), rot_center=(0, -36, 88))
    # ------------------------------------------------------- fine detail
    for sx in (-1, 1):
        add_screw(m, gun, (sx * 16.5, -20, 110), (sx, 0, 0))                       # receiver pins
        add_screw(m, gun, (sx * 16.5, -20, -55), (sx, 0, 0))
        add_screw(m, gun, (sx * 8, -4, 475), (0, 0, 1), r=2.4)                     # butt plate screws
        add_screw(m, gun, (sx * 8, -100, 475), (0, 0, 1), r=2.4)
    add_screw(m, gun, (0, -72, 70), (0, -1, 0), r=2.2)                              # guard screws
    add_screw(m, gun, (0, -72, 130), (0, -1, 0), r=2.2)
    add_screw(m, gun, (-3, -14.5, -300), (-1, 0, 0), r=2.0)                         # gas cylinder cap
    for i in range(6):                                                                # aperture elevation marks
        add_box(m, gun, (-5.0, 16.5, 46 + i * 7.0), (-4.0, 16.9, 46.7 + i * 7.0), "black")
    add_tube(m, gun, (0, 0, -300), (0, 0, -292), 10.4, 10.4, 24, "steel_worn")      # barrel shoulder
    # ------------------------------------------- bolt carrier, operating rod, handle
    add_tube(m, bolt, (19, 3, -190), (19, 3, 52), 3.4, 3.4, 12, "steel_bright", grain=(0, 0, 1))
    add_box(m, bolt, (16.85, 0, 0), (17.5, 14, 44), "steel_bright")                      # visible in the port
    add_box(m, bolt, (16, -4, 50), (34, 4, 62), "steel_bright", grain=(1, 0, 0))
    add_tube(m, bolt, (33, 0, 56), (42, 0, 56), 9.0, 10.0, 16, "steel_worn")
    # ----------------------------------------------------------- ejected case
    add_tube(m, casing, (14, 8, 10), (14, 8, 73), 5.9, 5.9, 12, "brass", grain=(0, 0, 1), caps=(False, True))
    add_tube(m, casing, (14, 8, -4), (14, 8, 10), 4.2, 5.9, 12, "brass", caps=(True, False))
    add_tube(m, casing, (14, 8, 73), (14, 8, 75.5), 6.9, 6.9, 12, "brass")
    # ------------------------------------------- en-bloc clip with eight rounds
    add_box(m, clip, (-15, -54, -6), (-12.5, 22, 56), "steel_bright")
    add_box(m, clip, (12.5, -54, -6), (15, 22, 56), "steel_bright")
    add_box(m, clip, (-12.5, -54, 53), (12.5, 22, 56), "steel_bright")
    for i in range(8):
        y = -46.0 + i * 8.9
        x = 3.2 if i % 2 else -3.2
        add_tube(m, clip, (x, y, -8), (x, y, 53), 5.6, 5.6, 12, "brass", caps=(False, True))
        add_tube(m, clip, (x, y, -24), (x, y, -8), 3.9, 5.6, 12, "brass", caps=(False, False))
        add_tube(m, clip, (x, y, -50), (x, y, -24), 1.0, 3.9, 12, "copper", caps=(False, False))
    # ------------------------------------------------------------ muzzle flash
    for rot in ((0, 0, 0), (0, 0, 90), (0, 0, 45), (0, 0, 135)):
        add_box(m, flash, (-34, -34, -668), (34, 34, -667.9), "flash", rot=rot,
                rot_center=(0, 0, -668), hide=("south", "up", "down", "east", "west"))
    add_box(m, flash, (-3, -3, -756), (3, 3, -644), "flash", hide=("north", "south"))
    # --------------------------------------------------------------- right arm
    tube_rel(m, arm_r, WRIST, (52, -16, 22), (150, -142, 342), 33, 40, 16, "sleeve")
    tube_rel(m, arm_r, WRIST, (46, -10, 6), (58, -22, 38), 36, 36, 16, "cuff")
    box_rel(m, hand_r_grip, WRIST, (17.5, -30, -28), (40, 28, 22), "glove", grain=(0, 1, 0))
    for k in range(4):
        z0 = -26 + k * 12.5
        box_rel(m, hand_r_grip, WRIST, (-18.5, -42, z0), (28, -30, z0 + 11), "glove", grain=(1, 0, 0))
        box_rel(m, hand_r_grip, WRIST, (-21.5, -40, z0 + 0.5), (-18.5, -4, z0 + 10.5), "glove",
                grain=(0, 1, 0))
    box_rel(m, hand_r_grip, WRIST, (-19, 14, -32), (21, 30, -20), "glove", grain=(1, 0, 0))   # thumb
    box_rel(m, hand_r_fist, WRIST, (-24, -33, -18), (26, 17, 20), "glove")
    for k in range(4):
        z0 = -18 + k * 9.5
        box_rel(m, hand_r_fist, WRIST, (-30, -39, z0), (-24, 13, z0 + 8.5), "glove", grain=(0, 1, 0))
    box_rel(m, hand_r_fist, WRIST, (-20, 13, -22), (22, 25, 4), "glove")
    # ---------------------------------------------------------------- left arm
    tube_rel(m, arm_l, FORE, (-18, -18, 17), (-150, -142, 395), 32, 40, 16, "sleeve")
    tube_rel(m, arm_l, FORE, (-18, -16, 5), (-26, -22, 31), 35, 35, 16, "cuff")
    box_rel(m, arm_l, FORE, (-30, -28, -23), (22, -6, 19), "glove", grain=(1, 0, 0))
    for k in range(4):
        z0 = -23 + k * 10.5
        box_rel(m, arm_l, FORE, (16, -28, z0), (30, 26, z0 + 9.5), "glove", grain=(0, 1, 0))
    box_rel(m, arm_l, FORE, (-36, -18, -13), (-28, 24, 13), "glove", grain=(0, 1, 0))

    m.view = {
        "hip": {"pos": [150, -125, -470], "rot": [0, 5, 0], "scale": 1.35},
        "ads": {"pos": [0, round(-SIGHT_Y * 1.25, 2), -300], "rot": [0, 0, 0], "scale": 1.25},
        "sprint": {"pos": [60, -250, -420], "rot": [22, 42, -12], "scale": 1.45},
        "draw": {"pos": [200, -420, -330], "rot": [-55, 8, 16], "scale": 1.45},
        "gui": {"pos": [0, 0, 0], "rot": [0, 0, 0], "scale": 1.0},
    }
    return m


# ---------------------------------------------------------------- animation
def _arm_for_clip(clip_pos):
    """Arm offset that puts the fist on the en-bloc clip when the clip bone is at clip_pos."""
    return np.asarray(clip_pos, dtype=float) + CLIP_CENTER - WRIST


def _arm_to(point):
    return np.asarray(point, dtype=float) - WRIST


def _fire_clip(last):
    L = FIRE_CYCLE_TICKS / 20.0
    c = Clip(L)
    c.key("gun", "pos", 0.00, (0, 0, 0))
    c.key("gun", "pos", 0.03, (0, 2, 26), "out")
    c.key("gun", "pos", 0.22, (0, 0, 4))
    c.key("gun", "pos", L, (0, 0, 0))
    c.key("gun", "rot", 0.00, (0, 0, 0))
    c.key("gun", "rot", 0.03, (-4.0, 0, 0.4), "out")
    c.key("gun", "rot", 0.25, (-0.6, 0, 0))
    c.key("gun", "rot", L, (0, 0, 0))
    c.key("trigger", "rot", 0.0, (0, 0, 0))
    c.key("trigger", "rot", 0.012, (-16, 0, 0), "out")
    c.key("trigger", "rot", 0.30, (-16, 0, 0))
    c.key("trigger", "rot", L, (0, 0, 0))
    c.key("flash", "scale", 0.0, (0, 0, 0), "step")
    c.key("flash", "scale", 0.0001, (1, 1, 1), "step")
    c.key("flash", "scale", 0.05, (0, 0, 0), "step")
    # the action cycles by itself: op rod and bolt carrier slide back, then forward
    c.key("bolt", "pos", 0.00, (0, 0, 0))
    c.key("bolt", "pos", 0.02, (0, 0, 0))
    c.key("bolt", "pos", 0.07, (0, 0, BOLT_TRAVEL), "out")
    if last:  # after the last round the bolt stays locked open
        c.key("bolt", "pos", L, (0, 0, BOLT_TRAVEL))
    else:
        c.key("bolt", "pos", 0.10, (0, 0, BOLT_TRAVEL))
        c.key("bolt", "pos", 0.22, (0, 0, 0), "in")
    # case flies out of the port, up and to the right
    c.key("casing", "scale", 0.0, (0, 0, 0), "step")
    c.key("casing", "scale", 0.06, (1, 1, 1), "step")
    c.key("casing", "scale", 0.36, (0, 0, 0), "step")
    c.key("casing", "pos", 0.06, (0, 0, 0))
    c.key("casing", "pos", 0.36, (260, 190, 80), "out")
    c.key("casing", "rot", 0.06, (0, 0, 0))
    c.key("casing", "rot", 0.36, (300, 100, 420), "linear")
    if last:  # the empty clip is thrown out of the top of the receiver with its famous ping
        c.key("clip", "scale", 0.0, (0, 0, 0), "step")
        c.key("clip", "scale", 0.035, (1, 1, 1), "step")
        c.key("clip", "scale", L - 0.001, (0, 0, 0), "step")
        c.key("clip", "pos", 0.035, (0, 0, 0))
        c.key("clip", "pos", 0.38, (45, 300, -30), "out")
        c.key("clip", "rot", 0.035, (0, 0, 0))
        c.key("clip", "rot", 0.38, (140, 30, 260), "linear")
    return c


def build_animations():
    clips = {}

    c = Clip(5.0, loop=True)
    for t, dy, rx in ((0, 0, 0), (1.5, 0.9, 0.12), (2.5, 0.2, 0.02), (4.0, 0.9, 0.10), (5.0, 0, 0)):
        c.key("root", "pos", t, (0, dy, 0))
        c.key("root", "rot", t, (rx, 0, 0))
    clips["idle"] = c

    clips["fire"] = _fire_clip(last=False)
    clips["fire_last"] = _fire_clip(last=True)

    # bolt locked open on an empty rifle (static pose, applied while the magazine is empty)
    c = Clip(0.1)
    c.key("bolt", "pos", 0.0, (0, 0, BOLT_TRAVEL))
    clips["empty"] = c

    c = Clip(0.25)
    c.key("trigger", "rot", 0.0, (0, 0, 0))
    c.key("trigger", "rot", 0.03, (-16, 0, 0), "out")
    c.key("trigger", "rot", 0.12, (-16, 0, 0))
    c.key("trigger", "rot", 0.25, (0, 0, 0))
    c.key("gun", "rot", 0.0, (0, 0, 0))
    c.key("gun", "rot", 0.03, (-0.7, 0, 0), "out")
    c.key("gun", "rot", 0.25, (0, 0, 0))
    clips["dry"] = c

    # ------------------------------------------------------------------ reload
    L = RELOAD_TICKS / 20.0
    c = Clip(L)
    pouch = np.array([160.0, -150.0, 140.0])       # clip bone position at the ammo pouch
    hover = np.array([0.0, 110.0, 0.0])            # above the open receiver
    loaded = np.zeros(3)
    c.key("gun", "rot", 0.0, (0, 0, 0))
    c.key("gun", "rot", 0.30, (-4, -8, -7))
    c.key("gun", "rot", 2.0, (-4, -8, -7))
    c.key("gun", "rot", 2.4, (0, 0, 0))
    c.key("gun", "pos", 0.0, (0, 0, 0))
    c.key("gun", "pos", 0.30, (-10, 14, 24))
    c.key("gun", "pos", 2.0, (-10, 14, 24))
    c.key("gun", "pos", 2.4, (0, 0, 0))
    c.key("hand_r_grip", "scale", 0.0, (1, 1, 1), "step")
    c.key("hand_r_grip", "scale", 0.30, (0, 0, 0), "step")
    c.key("hand_r_grip", "scale", 2.12, (1, 1, 1), "step")
    c.key("hand_r_fist", "scale", 0.0, (0, 0, 0), "step")
    c.key("hand_r_fist", "scale", 0.30, (1, 1, 1), "step")
    c.key("hand_r_fist", "scale", 2.12, (0, 0, 0), "step")
    arm = [(0.00, np.zeros(3)), (0.28, np.zeros(3)),
           (0.75, _arm_for_clip(pouch)), (0.85, _arm_for_clip(pouch)),
           (1.10, _arm_for_clip(hover)), (1.30, _arm_for_clip(loaded)),
           (1.48, _arm_to(HANDLE)), (1.56, _arm_to(HANDLE)),
           (1.62, _arm_to(HANDLE) + np.array([0, -9, 0])), (1.78, _arm_to(HANDLE)),
           (2.15, np.zeros(3))]
    for t, v in arm:
        c.key("arm_r", "pos", t, v)
    # the bolt is held open until the clip is in, then slams home when released
    c.key("bolt", "pos", 0.0, (0, 0, BOLT_TRAVEL))
    c.key("bolt", "pos", 1.58, (0, 0, BOLT_TRAVEL))
    c.key("bolt", "pos", 1.66, (0, 0, 0), "in")
    c.key("clip", "scale", 0.0, (0, 0, 0), "step")
    c.key("clip", "scale", 0.70, (1, 1, 1), "step")
    c.key("clip", "scale", 1.34, (0, 0, 0), "step")
    for t, v in ((0.70, pouch), (0.85, pouch), (1.10, hover), (1.30, loaded)):
        c.key("clip", "pos", t, v)
    clips["reload"] = c

    c = Clip(DRAW_TICKS / 20.0)
    c.key("gun", "rot", 0.0, (0, 0, 0))
    c.key("gun", "rot", 0.35, (3, 0, 0), "out")
    c.key("gun", "rot", DRAW_TICKS / 20.0, (0, 0, 0))
    clips["draw"] = c

    c, insp_cues = inspect_semi(BOLT_TRAVEL)
    clips["inspect"] = c
    cues = {
        "inspect": insp_cues,
        "fire": [(0.20, "garand_bolt"), (0.33, "brass_drop")],
        "fire_last": [(0.04, "garand_ping"), (0.33, "brass_drop")],
        "reload": [(1.20, "garand_clip_in"), (1.58, "garand_release"), (1.66, "garand_bolt")],
        "draw": [(0.0, "draw")],
        "dry": [(0.03, "dry_click")],
    }
    return {"format": 1, "clips": {k: v.finish() for k, v in clips.items()},
            "cues": {k: [{"t": t, "sound": n} for t, n in v] for k, v in cues.items()}}
