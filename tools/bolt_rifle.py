"""Parametric bolt-action rifles built on the Kar98k rig.

The arms, hands, clip, casing, flash and all animations come from kar98k_def (so every
rifle shares the same hand positions); only the rifle itself (bones gun / trigger / bolt)
is generated again from a Spec. Animations are retimed to each gun's own cycle/reload ticks.
"""
import copy
from types import SimpleNamespace

import numpy as np

import kar98k_def as K
from anim_common import retime
from gunlib import add_box, add_loft, add_screw, add_tube

SIGHT_Y = K.SIGHT_Y


def spec(**kw):
    base = dict(
        id="", cycle=24, reload=60, mag=5,
        muzzle=-622.0, r_muz=6.5, r_breech=10.5,
        front="hood",            # hood | ears | post
        nose="cap",              # cap | bare
        bands=((-352.0, -337.0), (-452.0, -437.0)),
        stock_front=-506.0,      # z where the forestock wood starts
        hand_front=-336.0,       # z where the top handguard starts
        rear="leaf",             # leaf | ladder | peep
        rear_z=-138.0,
        magazine="flush",        # flush | box | fixed
        handle="bent",           # bent | diag
        dust_cover=False,
        butt_z=462.0,
        wood=1.0,                # tint of the stock wood
        mark_e="", mark_w="",
        ring=19.5,               # receiver ring radius
        recv=17.5,               # receiver tube radius
    )
    base.update(kw)
    return SimpleNamespace(**base)


def _front_sight(m, gun, s):
    z = s.muzzle + 20.0
    if s.front == "hood":
        add_box(m, gun, (-5.5, 5.5, z), (5.5, 9.5, z + 22), "steel")
        add_box(m, gun, (-1.0, 9.5, z + 6), (1.0, SIGHT_Y + 2.0, z + 9), "steel_bright")
        add_box(m, gun, (-10.5, 24.5, z - 10), (10.5, 28.0, z + 26), "steel")
        add_box(m, gun, (-11.0, 7.0, z - 10), (-8.0, 28.0, z + 26), "steel")
        add_box(m, gun, (8.0, 7.0, z - 10), (11.0, 28.0, z + 26), "steel")
    elif s.front == "ears":
        add_box(m, gun, (-6.5, 5.0, z), (6.5, 9.5, z + 30), "steel")
        add_box(m, gun, (-0.9, 9.5, z + 10), (0.9, SIGHT_Y + 2.0, z + 13), "steel_bright")
        add_box(m, gun, (-10.5, 5.0, z + 2), (-7.5, SIGHT_Y + 6.0, z + 28), "steel")
        add_box(m, gun, (7.5, 5.0, z + 2), (10.5, SIGHT_Y + 6.0, z + 28), "steel")
    else:  # post
        add_box(m, gun, (-5.0, 5.5, z + 4), (5.0, 9.5, z + 24), "steel")
        add_box(m, gun, (-1.4, 9.5, z + 10), (1.4, SIGHT_Y + 2.5, z + 15), "steel_bright")


def _rear_sight(m, gun, s):
    z = s.rear_z
    if s.rear == "peep":  # aperture on the receiver bridge
        add_box(m, gun, (-9.0, 16.0, z - 14), (9.0, 22.0, z + 14), "steel")
        add_box(m, gun, (-6.0, 22.0, z - 3), (6.0, SIGHT_Y - 6.0, z + 3), "steel")
        add_box(m, gun, (-6.0, SIGHT_Y + 2.0, z - 3), (6.0, SIGHT_Y + 6.0, z + 3), "steel_bright")
        add_box(m, gun, (-6.0, SIGHT_Y - 6.0, z - 3), (-2.2, SIGHT_Y + 2.0, z + 3), "steel_bright")
        add_box(m, gun, (2.2, SIGHT_Y - 6.0, z - 3), (6.0, SIGHT_Y + 2.0, z + 3), "steel_bright")
        return
    add_box(m, gun, (-9.0, 6.0, z - 58), (9.0, 14.0, z + 12), "steel")                   # base
    add_box(m, gun, (-6.5, 14.0, z - 44), (6.5, 16.5, z + 2), "steel_bright")            # leaf
    add_box(m, gun, (-6.5, 16.5, z - 8), (-1.8, SIGHT_Y + 1.0, z), "steel_bright")        # notch
    add_box(m, gun, (1.8, 16.5, z - 8), (6.5, SIGHT_Y + 1.0, z), "steel_bright")
    add_box(m, gun, (-7.5, 14.0, z - 30), (7.5, 19.0, z - 20), "steel")                   # slider
    if s.rear == "ladder":
        for dz in (-40.0, -26.0):
            add_box(m, gun, (-6.8, 16.5, z + dz), (-5.2, 21.0, z + dz + 5), "steel")
            add_box(m, gun, (5.2, 16.5, z + dz), (6.8, 21.0, z + dz + 5), "steel")
    for i in range(6):                                                                        # graduations
        zz = z - 42.0 + i * 6.0
        add_box(m, gun, (-5.0, 16.5, zz), (5.0, 16.9, zz + 0.7), "black")


def _bolt_handle(m, bolt, s):
    if s.handle == "diag":  # swept handle, as on the Lee-Enfield / MAS 36
        add_box(m, bolt, (9, -3.5, 54), (40, 3.5, 61), "steel_bright", grain=(1, 0, 0))
        add_box(m, bolt, (36, -3.5, 54), (50, 3.5, 61), "steel_bright", rot=(0, 0, -30),
                rot_center=(40, 0, 57.5), grain=(1, 0, 0))
        add_box(m, bolt, (50, -20, 54), (58, -2.0, 61), "steel_bright")
    else:
        add_box(m, bolt, (9, -3.5, 54), (66, 3.5, 61), "steel_bright", grain=(1, 0, 0))
        add_box(m, bolt, (59, -26, 54), (66, 3.5, 61), "steel_bright")
    add_tube(m, bolt, (62.5, -50, 57.5), (62.5, -24, 57.5), 10.5, 8.0, 16, "steel_worn")


def build_model(s):
    m = K.build()                       # arms, hands, clip, casing, flash, views
    gun, trigger, bolt = m.bones["gun"], m.bones["trigger"], m.bones["bolt"]
    for b in (gun, trigger, bolt):
        b.quads.clear()
    # muzzle flash follows the barrel length
    dz = s.muzzle - (-622.0)
    fl = m.bones["flash"]
    for q in fl.quads:
        q.verts[:, 2] += dz
    fl.pivot[2] += dz

    zmz = s.muzzle
    add_tube(m, gun, (0, 0, zmz), (0, 0, -62), s.r_muz, s.r_breech, 24, "steel")
    add_tube(m, gun, (0, 0, zmz), (0, 0, zmz + 16), s.r_muz + 1.5, s.r_muz + 1.5, 24, "steel_worn")
    _front_sight(m, gun, s)
    if s.nose == "cap":
        zc = s.stock_front
        add_box(m, gun, (-13.0, -23.0, zc), (13.0, 9.5, zc + 36), "steel_worn", hide=("south",))
        add_box(m, gun, (-5.0, -33.0, zc + 6), (5.0, -23.0, zc + 30), "steel")
        add_box(m, gun, (-3.0, -31.0, zc), (3.0, -25.0, zc + 6), "black")
    for z0, z1 in s.bands:
        add_box(m, gun, (-19.5, -33.0, z0), (19.5, 9.6, z1), "steel_worn")
    add_box(m, gun, (-2.0, -41.0, s.bands[0][0] + 2), (2.0, -33.0, s.bands[0][0] + 12), "steel_bright")
    _rear_sight(m, gun, s)
    # ----------------------------------------------------------------- wood
    t = s.wood
    zs = s.stock_front
    add_loft(m, gun, [(zs, -1.5, -24, 13.5), (zs + 66, -1.0, -26, 15.0), (-300, 0.0, -31, 17.0),
                      (-120, 0.0, -38, 18.5)], "wood", tint=t)
    add_loft(m, gun, [(s.hand_front, 16.5, 0.0, 13.8), ((s.hand_front - 124) / 2, 17.5, 0.0, 14.8),
                      (-124, 19.0, 0.0, 16.2)], "wood", tint=t * 1.03)
    bz = s.butt_z
    add_loft(m, gun, [(86, -8.0, -58, 17.5), (130, -9.0, -63, 16.5), (190, -8.0, -66, 16.0),
                      (250, -3.0, -77, 16.5), (330, 6.0, -87, 17.5), (420, 12.0, -100, 17.5),
                      (bz, 14.0, -106, 17.0)], "wood", tint=t)
    add_box(m, gun, (-17.2, -108, bz), (17.2, 15.5, bz + 6), "steel_worn")
    add_box(m, gun, (-2.5, -50, 255), (2.5, -42, 262), "steel_bright")
    # ------------------------------------------------------------- receiver
    add_tube(m, gun, (0, 0, -128), (0, 0, -64), s.ring, s.ring, 24, "steel")
    add_tube(m, gun, (0, 0, -64), (0, 0, 84), s.recv, s.recv, 24, "steel_worn")
    add_box(m, gun, (-16.5, -46, -58), (16.5, -12, 48), "steel_worn",
            decals={"east": {"text": s.mark_e, "size": 4.0, "x": 0.5, "y": 0.5},
                    "west": {"text": s.mark_w, "size": 4.0, "x": 0.5, "y": 0.5}} if s.mark_e else None)
    if s.magazine == "box":
        add_box(m, gun, (-14.5, -100, -56), (14.5, -46, 44), "steel")
        add_box(m, gun, (-15.0, -104, -58), (15.0, -100, 46), "steel_worn")
    elif s.magazine == "fixed":
        add_box(m, gun, (-14.5, -82, -50), (14.5, -46, 40), "steel")
        add_box(m, gun, (-15.0, -86, -52), (15.0, -82, 42), "steel_worn")
    else:
        add_box(m, gun, (-14, -64, -54), (14, -46, 46), "steel")
        add_box(m, gun, (-14.5, -66, -50), (14.5, -63, 42), "steel_bright")
    gy = -108.0 if s.magazine == "box" else (-88.0 if s.magazine == "fixed" else -66.0)
    add_box(m, gun, (-1.6, gy, 52), (1.6, gy + 4, 110), "steel")                            # guard
    add_box(m, gun, (-1.6, gy + 2, 106), (1.6, -28, 110), "steel")
    add_box(m, gun, (-18, 16, 30), (18, 22, 62), "steel_worn")                              # clip guide
    add_box(m, gun, (-18, 16, -4), (-12, 28, 10), "steel")
    add_box(m, gun, (12, 16, -4), (18, 28, 10), "steel")
    if s.dust_cover:
        add_box(m, bolt, (-15.5, 15.0, -10), (15.5, 21.0, 118), "steel_worn")
    add_box(m, trigger, (-2.0, -45, 24), (2.0, -27, 29), "steel_bright", rot=(-18, 0, 0),
            rot_center=(0, -28, 26))
    for sx in (-1, 1):
        add_screw(m, gun, (sx * 16.5, -29, -44), (sx, 0, 0))
        add_screw(m, gun, (sx * 16.5, -29, 36), (sx, 0, 0))
        add_screw(m, gun, (sx * 8, -4, bz), (0, 0, 1), r=2.4)
        add_screw(m, gun, (sx * 8, -96, bz), (0, 0, 1), r=2.4)
    # ----------------------------------------------------------------- bolt
    add_tube(m, bolt, (0, 0, -34), (0, 0, 64), 9.5, 9.5, 24, "steel_bright", grain=(0, 0, 1))
    add_tube(m, bolt, (0, 0, 64), (0, 0, 136), 11.5, 11.5, 24, "steel_worn")
    add_tube(m, bolt, (0, 0, 136), (0, 0, 150), 6.5, 6.5, 16, "black")
    add_box(m, bolt, (-15, 6.0, 122), (15, 10.0, 134), "black")
    for z0 in (8.0, 20.0, 32.0):
        add_tube(m, bolt, (0, 0, z0), (0, 0, z0 + 1.6), 10.3, 10.3, 24, "steel_worn")
    _bolt_handle(m, bolt, s)
    # prune texture rects that belonged to the removed Kar98k geometry
    used = {id(q.rect) for b in m.bones.values() for q in b.quads}
    m.rects = [r for r in m.rects if id(r) in used]
    return m


def make(s):
    base = K.build_animations()

    def build_animations():
        anim = copy.deepcopy(base)
        retime(anim, "fire", s.cycle / 20.0)
        retime(anim, "reload", s.reload / 20.0)
        return anim

    return SimpleNamespace(TEXTURE=f"textures/gun/{s.id}.png", FIRE_CYCLE_TICKS=s.cycle,
                           RELOAD_TICKS=s.reload, DRAW_TICKS=K.DRAW_TICKS, MAGAZINE=s.mag,
                           build=lambda: build_model(s), build_animations=build_animations)


SPECS = [
    spec(id="mosin_nagant", cycle=26, reload=64, mag=5, muzzle=-690.0, r_muz=6.8, r_breech=11.0,
         front="hood", bands=((-380.0, -366.0), (-500.0, -486.0)), stock_front=-560.0,
         hand_front=-390.0, rear="ladder", rear_z=-150.0, wood=0.92,
         mark_e="MOSIN M1891/30", mark_w="WW2 ARMS"),
    spec(id="lee_enfield", cycle=16, reload=70, mag=10, muzzle=-600.0, r_muz=7.4, r_breech=11.6,
         front="ears", nose="cap", bands=((-330.0, -316.0), (-450.0, -436.0)), stock_front=-560.0,
         hand_front=-360.0, rear="peep", rear_z=-26.0, magazine="box", handle="diag", wood=1.05,
         mark_e="LEE-ENFIELD No.1 Mk III", mark_w="WW2 ARMS"),
    spec(id="type99_arisaka", cycle=25, reload=60, mag=5, muzzle=-640.0, r_muz=6.4, r_breech=10.8,
         front="hood", bands=((-360.0, -346.0), (-470.0, -456.0)), stock_front=-520.0,
         hand_front=-380.0, rear="leaf", rear_z=-146.0, dust_cover=True, wood=0.88,
         mark_e="TYPE 99", mark_w="WW2 ARMS"),
    spec(id="carcano_m91", cycle=27, reload=62, mag=6, muzzle=-540.0, r_muz=6.6, r_breech=10.8,
         front="post", nose="bare", bands=((-300.0, -288.0), (-410.0, -398.0)), stock_front=-440.0,
         hand_front=-300.0, rear="ladder", rear_z=-132.0, magazine="fixed", wood=0.95, butt_z=450.0,
         mark_e="CARCANO M91/38", mark_w="WW2 ARMS"),
    spec(id="mas36", cycle=23, reload=60, mag=5, muzzle=-585.0, r_muz=6.2, r_breech=10.2,
         front="ears", nose="bare", bands=((-300.0, -288.0), (-400.0, -388.0)), stock_front=-440.0,
         hand_front=-330.0, rear="peep", rear_z=40.0, handle="diag", wood=0.98,
         ring=18.5, recv=16.5, mark_e="MAS 36", mark_w="WW2 ARMS"),
]

MODULES = {s.id: make(s) for s in SPECS}
