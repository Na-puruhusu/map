"""Original Kar98k model and animation definition (all numbers in millimetres).

Model space: +X right, +Y up, -Z forward (muzzle), +Z towards the shooter.
The barrel bore axis is the Z axis through the origin.
"""
import numpy as np

from anim_common import inspect_bolt
from gunlib import Clip, Model, add_box, add_loft, add_screw, add_tube

TEXTURE = "textures/gun/kar98k.png"

# Values that must agree with the Java side (GunDefs.java); checked by the generator.
FIRE_CYCLE_TICKS = 24
RELOAD_TICKS = 60
DRAW_TICKS = 14
MAGAZINE = 5

SIGHT_Y = 23.0  # height of the sight line above the bore axis
REAR_SIGHT_Z = -138.0

WRIST = np.array([0.0, -36.0, 128.0])     # where the right hand grips the stock
FORE = np.array([0.0, -34.0, -245.0])     # where the left hand supports the forestock
KNOB = np.array([60.0, -33.0, 58.0])      # bolt handle knob


def knob_offset(rot_z, back):
    """Hand offset (relative to its grip pose) that keeps the fist on the bolt knob."""
    a = np.radians(rot_z)
    k = np.array([KNOB[0] * np.cos(a) - KNOB[1] * np.sin(a),
                  KNOB[0] * np.sin(a) + KNOB[1] * np.cos(a), KNOB[2] + back])
    return k - WRIST


def build():
    m = Model(TEXTURE)

    root = m.bone("root")
    gun = m.bone("gun", "root")
    trigger = m.bone("trigger", "gun", pivot=(0, -30, 28))
    bolt = m.bone("bolt", "gun", pivot=(0, 0, 0))
    casing = m.bone("casing", "gun", pivot=(0, 8, 30), hidden=True)
    clip = m.bone("clip", "gun", pivot=(0, 40, 20), hidden=True)
    rounds = m.bone("rounds", "clip", pivot=(0, 40, 20))
    flash = m.bone("flash", "gun", pivot=(0, 0, -626), emissive=True, hidden=True)
    arm_r = m.bone("arm_r", "root", pivot=tuple(WRIST))
    hand_r_grip = m.bone("hand_r_grip", "arm_r", pivot=tuple(WRIST))
    hand_r_fist = m.bone("hand_r_fist", "arm_r", pivot=tuple(WRIST), hidden=True)
    arm_l = m.bone("arm_l", "root", pivot=tuple(FORE))

    # ------------------------------------------------------------------ barrel
    add_tube(m, gun, (0, 0, -622), (0, 0, -62), 6.5, 10.5, 24, "steel")
    add_tube(m, gun, (0, 0, -622), (0, 0, -606), 8.0, 8.0, 24, "steel_worn")      # muzzle crown
    # front sight base + blade + hood
    add_box(m, gun, (-5.5, 5.5, -602), (5.5, 9.5, -580), "steel")
    add_box(m, gun, (-1.0, 9.5, -596), (1.0, SIGHT_Y + 2.0, -593), "steel_bright")
    add_box(m, gun, (-10.5, 24.5, -612), (10.5, 28.0, -576), "steel")
    add_box(m, gun, (-11.0, 7.0, -612), (-8.0, 28.0, -576), "steel")
    add_box(m, gun, (8.0, 7.0, -612), (11.0, 28.0, -576), "steel")
    # nose cap with bayonet lug
    add_box(m, gun, (-13.0, -23.0, -506), (13.0, 9.5, -470), "steel_worn", hide=("south",))
    add_box(m, gun, (-5.0, -33.0, -500), (5.0, -23.0, -476), "steel")
    add_box(m, gun, (-3.0, -31.0, -506), (3.0, -25.0, -500), "black")
    # barrel bands
    for z0, z1 in ((-352.0, -337.0), (-452.0, -437.0)):
        add_box(m, gun, (-19.5, -33.0, z0), (19.5, 9.6, z1), "steel_worn")
    add_box(m, gun, (-2.0, -41.0, -350.0), (2.0, -33.0, -340.0), "steel_bright")   # swivel
    # -------------------------------------------------------------- rear sight
    add_box(m, gun, (-9.0, 6.0, -196), (9.0, 14.0, -126), "steel")
    add_box(m, gun, (-6.5, 14.0, -182), (6.5, 16.5, -136), "steel_bright")        # leaf
    add_box(m, gun, (-6.5, 16.5, -146), (-1.8, SIGHT_Y + 1.0, -138), "steel_bright")
    add_box(m, gun, (1.8, 16.5, -146), (6.5, SIGHT_Y + 1.0, -138), "steel_bright")
    add_box(m, gun, (-7.5, 14.0, -168), (7.5, 19.0, -158), "steel")                # slider
    # --------------------------------------------------------------- stock wood
    # forestock (barrel channel: top at bore axis height)
    add_loft(m, gun, [(-506, -1.5, -24, 13.5), (-440, -1.0, -26, 15.0),
                      (-300, 0.0, -31, 17.0), (-120, 0.0, -38, 18.5)], "wood")
    # handguard over the barrel
    add_loft(m, gun, [(-336, 16.5, 0.0, 13.8), (-250, 17.5, 0.0, 14.8),
                      (-124, 19.0, 0.0, 16.2)], "wood")
    # buttstock
    add_loft(m, gun, [(86, -8.0, -58, 17.5), (130, -9.0, -63, 16.5), (190, -8.0, -66, 16.0),
                      (250, -3.0, -77, 16.5), (330, 6.0, -87, 17.5), (420, 12.0, -100, 17.5),
                      (462, 14.0, -106, 17.0)], "wood")
    add_box(m, gun, (-17.2, -108, 462), (17.2, 15.5, 468), "steel_worn")            # butt plate
    add_box(m, gun, (-2.5, -50, 255), (2.5, -42, 262), "steel_bright")              # swivel
    # ---------------------------------------------------------------- receiver
    add_tube(m, gun, (0, 0, -128), (0, 0, -64), 19.5, 19.5, 24, "steel")           # ring
    add_tube(m, gun, (0, 0, -64), (0, 0, 84), 17.5, 17.5, 24, "steel_worn")
    add_box(m, gun, (-16.5, -46, -58), (16.5, -12, 48), "steel_worn",
            decals={"east": {"text": "KAR98K 1943", "size": 4.2, "x": 0.5, "y": 0.5},
                    "west": {"text": "WW2 ARMS", "size": 4.2, "x": 0.5, "y": 0.5}})               # mag well
    add_box(m, gun, (-14, -64, -54), (14, -46, 46), "steel")                         # floorplate bulge
    add_box(m, gun, (-14.5, -66, -50), (14.5, -63, 42), "steel_bright")
    # trigger guard
    add_box(m, gun, (-1.6, -66, 40), (1.6, -62, 98), "steel")
    add_box(m, gun, (-1.6, -64, 94), (1.6, -28, 98), "steel")
    # clip guide bridge on top
    add_box(m, gun, (-18, 16, 30), (18, 22, 62), "steel_worn")
    add_box(m, gun, (-18, 16, -4), (-12, 28, 10), "steel")
    add_box(m, gun, (12, 16, -4), (18, 28, 10), "steel")
    # ------------------------------------------------------------------ trigger
    add_box(m, trigger, (-2.0, -45, 24), (2.0, -27, 29), "steel_bright",
            rot=(-18, 0, 0), rot_center=(0, -28, 26))
    # -------------------------------------------------------------------- bolt
    add_tube(m, bolt, (0, 0, -34), (0, 0, 64), 9.5, 9.5, 24, "steel_bright", grain=(0, 0, 1))
    add_tube(m, bolt, (0, 0, 64), (0, 0, 136), 11.5, 11.5, 24, "steel_worn")        # shroud
    add_tube(m, bolt, (0, 0, 136), (0, 0, 150), 6.5, 6.5, 16, "black")              # cocking piece
    add_box(m, bolt, (-15, 6.0, 122), (15, 10.0, 134), "black")                      # safety wing
    # handle: stem to the right, bend down, knob
    add_box(m, bolt, (9, -3.5, 54), (66, 3.5, 61), "steel_bright", grain=(1, 0, 0))
    add_box(m, bolt, (59, -26, 54), (66, 3.5, 61), "steel_bright")
    add_tube(m, bolt, (62.5, -50, 57.5), (62.5, -24, 57.5), 10.5, 8.0, 16, "steel_worn")
    # ------------------------------------------------------- fine detail
    for sx in (-1, 1):
        add_screw(m, gun, (sx * 16.5, -29, -44), (sx, 0, 0))                       # action screws
        add_screw(m, gun, (sx * 16.5, -29, 36), (sx, 0, 0))
        add_screw(m, gun, (sx * 17.1, -50, 278), (sx, 0, 0), r=1.8)               # sling-slot escutcheon
        add_box(m, gun, (sx * 17.0 - 0.4, -50, 270), (sx * 17.0 + 0.4, -44, 292), "black")
        add_screw(m, gun, (sx * 8, -4, 468), (0, 0, 1), r=2.4)                     # butt plate screws
        add_screw(m, gun, (sx * 8, -96, 468), (0, 0, 1), r=2.4)
    add_screw(m, gun, (0, -58, 62), (0, -1, 0), r=2.2)                              # trigger guard screws
    add_screw(m, gun, (0, -66, 62), (0, -1, 0), r=2.2)
    for i in range(7):                                                                # leaf graduations
        zz = -180.0 + i * 6.0
        add_box(m, gun, (-5.0, 16.5, zz), (5.0, 16.9, zz + 0.7), "black")
    for z0 in (8.0, 20.0, 32.0):                                                      # bolt body rings
        add_tube(m, bolt, (0, 0, z0), (0, 0, z0 + 1.6), 10.3, 10.3, 24, "steel_worn")
    add_tube(m, gun, (0, 0, -500), (0, 0, -490), 9.6, 9.6, 24, "steel_worn")           # barrel shoulder
    add_tube(m, gun, (0, 0, -300), (0, 0, -292), 9.9, 9.9, 24, "steel_worn")
    # ----------------------------------------------------------- ejected casing
    add_tube(m, casing, (0, 8, 0), (0, 8, 36), 5.9, 5.9, 16, "brass", grain=(0, 0, 1))
    add_tube(m, casing, (0, 8, -8), (0, 8, 0), 4.2, 5.9, 16, "brass")
    add_tube(m, casing, (0, 8, 36), (0, 8, 38.5), 6.9, 6.9, 16, "brass")
    # -------------------------------------------------------- stripper clip
    add_box(m, clip, (-12, 20, 60), (12, 84, 63), "steel_bright")                    # strap
    add_box(m, clip, (-12, 20, 56), (-9, 84, 60), "steel_bright")
    add_box(m, clip, (9, 20, 56), (12, 84, 60), "steel_bright")
    for i in range(5):
        y = 27 + i * 12.0
        x = 3.0 if i % 2 else -3.0
        add_tube(m, rounds, (x, y, 12), (x, y, 52), 5.9, 5.9, 16, "brass")
        add_tube(m, rounds, (x, y, -26), (x, y, 12), 4.1, 5.5, 16, "brass")
        add_tube(m, rounds, (x, y, -48), (x, y, -26), 0.8, 3.9, 16, "copper")
        add_tube(m, rounds, (x, y, 52), (x, y, 54.5), 6.9, 6.9, 16, "brass")
    # ------------------------------------------------------------- muzzle flash
    for rot in ((0, 0, 0), (0, 0, 90), (0, 0, 45), (0, 0, 135)):
        add_box(m, flash, (-34, -34, -652), (34, 34, -651.9), "flash", rot=rot,
                rot_center=(0, 0, -652), hide=("south", "up", "down", "east", "west"))
    add_box(m, flash, (-3, -3, -740), (3, 3, -628), "flash", hide=("north", "south"))
    # ------------------------------------------------------------- right arm
    # everything is authored relative to the wrist; the forearm runs back and down
    add_tube(m, arm_r, (52, -52, 150), (150, -178, 470), 33, 40, 16, "sleeve")
    add_tube(m, arm_r, (46, -46, 134), (58, -58, 166), 36, 36, 16, "cuff")
    # gripping hand: palm on the right of the wrist, fingers wrapped underneath
    add_box(m, hand_r_grip, (17.5, -66, 100), (40, -8, 150), "glove", grain=(0, 1, 0))
    for k in range(4):
        z0 = 102 + k * 12.5
        add_box(m, hand_r_grip, (-18.5, -78, z0), (28, -66, z0 + 11), "glove", grain=(1, 0, 0))
        add_box(m, hand_r_grip, (-21.5, -76, z0 + 0.5), (-18.5, -40, z0 + 10.5), "glove",
                grain=(0, 1, 0))
    add_box(m, hand_r_grip, (-19, -22, 96), (21, -6, 108), "glove", grain=(1, 0, 0),
            rot=(0, 0, 0))                                                            # thumb
    # fist: authored AT THE WRIST like the grip hand. The animation moves the arm by
    # (target - wrist), so the fist ends up around whatever it is sent to (knob, clip).
    add_box(m, hand_r_fist, (-24, -69, 110), (26, -19, 148), "glove")
    for k in range(4):
        z0 = 110 + k * 9.5
        add_box(m, hand_r_fist, (-30, -75, z0), (-24, -23, z0 + 8.5), "glove", grain=(0, 1, 0))
    add_box(m, hand_r_fist, (-20, -23, 106), (22, -11, 132), "glove")
    # ------------------------------------------------------------- left arm
    add_tube(m, arm_l, (-18, -52, -228), (-150, -176, 150), 32, 40, 16, "sleeve")
    add_tube(m, arm_l, (-18, -50, -240), (-26, -56, -214), 35, 35, 16, "cuff")
    # cupped hand under the forestock, thumb along the side
    add_box(m, arm_l, (-30, -62, -268), (22, -40, -226), "glove", grain=(1, 0, 0))
    for k in range(4):
        z0 = -268 + k * 10.5
        add_box(m, arm_l, (16, -62, z0), (30, -8, z0 + 9.5), "glove", grain=(0, 1, 0))
    add_box(m, arm_l, (-36, -52, -258), (-28, -10, -232), "glove", grain=(0, 1, 0))

    m.view = {
        "hip": {"pos": [150, -125, -470], "rot": [0, 5, 0], "scale": 1.35},
        "ads": {"pos": [0, round(-(SIGHT_Y + 4.0) * 1.25, 2), round(-290 * 1.25, 2)], "rot": [0, 0, 0],
                "scale": 1.25},
        "sprint": {"pos": [60, -250, -420], "rot": [22, 42, -12], "scale": 1.45},
        "draw": {"pos": [200, -420, -330], "rot": [-55, 8, 16], "scale": 1.45},
        "gui": {"pos": [0, 0, 0], "rot": [0, 0, 0], "scale": 1.0},
    }
    return m


# ---------------------------------------------------------------- animation
def _on(c, bone, t_on, t_off=None):
    """Make a bone visible from t_on (to t_off); invisible otherwise."""
    c.key(bone, "scale", 0.0, (0, 0, 0), "step")
    c.key(bone, "scale", t_on, (1, 1, 1), "step")
    if t_off is not None:
        c.key(bone, "scale", t_off, (0, 0, 0), "step")


def build_animations():
    clips = {}

    # ---------------------------------------------------------------- idle
    c = Clip(5.0, loop=True)
    for t, dy, rx in ((0, 0, 0), (1.5, 0.9, 0.12), (2.5, 0.2, 0.02), (4.0, 0.9, 0.10), (5.0, 0, 0)):
        c.key("root", "pos", t, (0, dy, 0))
        c.key("root", "rot", t, (rx, 0, 0))
    clips["idle"] = c

    # ---------------------------------------------------- fire + bolt cycle
    L = FIRE_CYCLE_TICKS / 20.0
    c = Clip(L)
    # recoil of the whole rifle
    c.key("gun", "pos", 0.00, (0, 0, 0))
    c.key("gun", "pos", 0.04, (0, 3, 42), "out")
    c.key("gun", "pos", 0.30, (0, 0, 6), "smooth")
    c.key("gun", "pos", 0.45, (0, 0, 0))
    c.key("gun", "rot", 0.00, (0, 0, 0))
    c.key("gun", "rot", 0.04, (-6.0, 0, 0.6), "out")
    c.key("gun", "rot", 0.32, (-1.0, 0, 0), "smooth")
    c.key("gun", "rot", 0.5, (0, 0, 0))
    c.key("trigger", "rot", 0.0, (0, 0, 0))
    c.key("trigger", "rot", 0.015, (-16, 0, 0), "out")
    c.key("trigger", "rot", 0.5, (-16, 0, 0))
    c.key("trigger", "rot", 0.7, (0, 0, 0))
    _on(c, "flash", 0.0, 0.06)
    # right hand: grip -> knob -> grip
    for t, v in ((0.00, np.zeros(3)), (0.30, np.zeros(3)), (0.48, knob_offset(0, 0)),
                 (0.52, knob_offset(0, 0)), (0.62, knob_offset(82, 0)),
                 (0.76, knob_offset(82, 66)), (0.90, knob_offset(82, 66)),
                 (1.00, knob_offset(82, 0)), (1.10, knob_offset(0, 0)),
                 (1.18, np.zeros(3))):
        c.key("arm_r", "pos", t, v, "smooth")
    c.key("hand_r_grip", "scale", 0.0, (1, 1, 1), "step")
    c.key("hand_r_grip", "scale", 0.40, (0, 0, 0), "step")
    c.key("hand_r_grip", "scale", 1.12, (1, 1, 1), "step")
    c.key("hand_r_fist", "scale", 0.0, (0, 0, 0), "step")
    c.key("hand_r_fist", "scale", 0.40, (1, 1, 1), "step")
    c.key("hand_r_fist", "scale", 1.12, (0, 0, 0), "step")
    # bolt: unlock, pull, push, lock
    c.key("bolt", "rot", 0.00, (0, 0, 0))
    c.key("bolt", "rot", 0.50, (0, 0, 0))
    c.key("bolt", "rot", 0.62, (0, 0, 82), "smooth")
    c.key("bolt", "rot", 1.00, (0, 0, 82))
    c.key("bolt", "rot", 1.10, (0, 0, 0), "smooth")
    c.key("bolt", "pos", 0.00, (0, 0, 0))
    c.key("bolt", "pos", 0.62, (0, 0, 0))
    c.key("bolt", "pos", 0.76, (0, 0, 66), "out")
    c.key("bolt", "pos", 0.90, (0, 0, 66))
    c.key("bolt", "pos", 1.00, (0, 0, 0), "in")
    # casing ejected up and to the right
    c.key("casing", "scale", 0.0, (0, 0, 0), "step")
    c.key("casing", "scale", 0.70, (1, 1, 1), "step")
    c.key("casing", "scale", 1.02, (0, 0, 0), "step")
    c.key("casing", "pos", 0.70, (0, 0, 0))
    c.key("casing", "pos", 1.00, (230, 190, 120), "out")
    c.key("casing", "rot", 0.70, (0, 0, 0))
    c.key("casing", "rot", 1.00, (260, 90, 410), "linear")
    clips["fire"] = c

    # ---------------------------------------------------------------- dry fire
    c = Clip(0.25)
    c.key("trigger", "rot", 0.0, (0, 0, 0))
    c.key("trigger", "rot", 0.03, (-16, 0, 0), "out")
    c.key("trigger", "rot", 0.12, (-16, 0, 0))
    c.key("trigger", "rot", 0.25, (0, 0, 0))
    c.key("gun", "rot", 0.0, (0, 0, 0))
    c.key("gun", "rot", 0.03, (-0.7, 0, 0), "out")
    c.key("gun", "rot", 0.25, (0, 0, 0))
    clips["dry"] = c

    # ---------------------------------------------------------------- reload
    L = RELOAD_TICKS / 20.0
    c = Clip(L)
    hk = KNOB - WRIST                                       # right hand on the bolt knob
    hold = np.array([1.0, -96.0, 71.0])                     # clip position minus arm offset (fist centre at the wrist)
    pouch_clip = np.array([175.0, -150.0, 230.0])           # clip position at the ammo pouch
    hover_clip = np.array([0.0, 62.0, 0.0])                 # above the charger guide
    strip_clip = np.array([110.0, 120.0, 0.0])              # clip pulled away after loading
    # whole-rifle posture: tilt toward the player to look into the action
    c.key("gun", "rot", 0.0, (0, 0, 0))
    c.key("gun", "rot", 0.30, (-4, -8, -7), "smooth")
    c.key("gun", "rot", 2.55, (-4, -8, -7))
    c.key("gun", "rot", 2.95, (0, 0, 0), "smooth")
    c.key("gun", "pos", 0.0, (0, 0, 0))
    c.key("gun", "pos", 0.30, (-10, 14, 24), "smooth")
    c.key("gun", "pos", 2.55, (-10, 14, 24))
    c.key("gun", "pos", 2.95, (0, 0, 0), "smooth")
    # hand swap: grip <-> fist
    c.key("hand_r_grip", "scale", 0.0, (1, 1, 1), "step")
    c.key("hand_r_grip", "scale", 0.30, (0, 0, 0), "step")
    c.key("hand_r_grip", "scale", 2.88, (1, 1, 1), "step")
    c.key("hand_r_fist", "scale", 0.0, (0, 0, 0), "step")
    c.key("hand_r_fist", "scale", 0.30, (1, 1, 1), "step")
    c.key("hand_r_fist", "scale", 2.88, (0, 0, 0), "step")
    # right arm path (clip positions are converted to arm offsets)
    seq = [(0.00, np.zeros(3)), (0.28, np.zeros(3)), (0.46, knob_offset(0, 0)),
           (0.52, knob_offset(0, 0)), (0.64, knob_offset(82, 0)), (0.84, knob_offset(82, 66)),
           (0.98, knob_offset(82, 66)),
           (1.12, pouch_clip - hold), (1.28, pouch_clip - hold),
           (1.80, hover_clip - hold), (2.00, -hold), (2.30, -hold),
           (2.48, strip_clip - hold), (2.62, knob_offset(82, 66)),
           (2.78, knob_offset(82, 0)), (2.90, knob_offset(0, 0)), (2.98, np.zeros(3))]
    for t, v in seq:
        c.key("arm_r", "pos", t, v)
    # bolt open / closed
    c.key("bolt", "rot", 0.00, (0, 0, 0))
    c.key("bolt", "rot", 0.50, (0, 0, 0))
    c.key("bolt", "rot", 0.64, (0, 0, 82), "smooth")
    c.key("bolt", "rot", 2.78, (0, 0, 82))
    c.key("bolt", "rot", 2.90, (0, 0, 0), "smooth")
    c.key("bolt", "pos", 0.00, (0, 0, 0))
    c.key("bolt", "pos", 0.64, (0, 0, 0))
    c.key("bolt", "pos", 0.84, (0, 0, 66), "out")
    c.key("bolt", "pos", 2.62, (0, 0, 66))
    c.key("bolt", "pos", 2.78, (0, 0, 0), "in")
    # clip with five rounds follows the hand; rounds are pushed down into the magazine
    c.key("clip", "scale", 0.0, (0, 0, 0), "step")
    c.key("clip", "scale", 1.12, (1, 1, 1), "step")
    c.key("clip", "scale", 2.58, (0, 0, 0), "step")
    for t, v in ((1.12, pouch_clip), (1.28, pouch_clip), (1.80, hover_clip),
                 (2.00, (0, 0, 0)), (2.30, (0, 0, 0)), (2.48, strip_clip)):
        c.key("clip", "pos", t, v)
    c.key("rounds", "pos", 0.0, (0, 0, 0))
    c.key("rounds", "pos", 2.02, (0, 0, 0))
    c.key("rounds", "pos", 2.30, (0, -62, 0), "smooth")
    c.key("rounds", "scale", 0.0, (1, 1, 1), "step")
    c.key("rounds", "scale", 2.32, (0, 0, 0), "step")
    clips["reload"] = c

    # ------------------------------------------------------------------ draw
    L = DRAW_TICKS / 20.0
    c = Clip(L)
    c.key("gun", "rot", 0.0, (0, 0, 0))
    c.key("gun", "rot", 0.35, (3, 0, 0), "out")
    c.key("gun", "rot", L, (0, 0, 0))
    clips["draw"] = c

    c, insp_cues = inspect_bolt(knob_offset)
    clips["inspect"] = c

    # Sound cues: played on the client when the clip passes time t (seconds).
    cues = {
        "inspect": insp_cues,
        "fire": [(0.60, "bolt_open"), (1.00, "bolt_close"), (1.10, "brass_drop")],
        "reload": [(0.64, "bolt_open"), (1.95, "clip_load"), (2.22, "round_push"),
                   (2.78, "bolt_close")],
        "draw": [(0.0, "draw")],
        "dry": [(0.03, "dry_click")],
    }
    return {"format": 1, "clips": {k: v.finish() for k, v in clips.items()},
            "cues": {k: [{"t": t, "sound": n} for t, n in v] for k, v in cues.items()}}
