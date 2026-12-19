"""Geometry, texture painting, animation evaluation and software preview for the
custom (dependency free) gun renderer of WW2 Arms.

Coordinate system of a gun model (units: millimetres):
    +X = right, +Y = up, -Z = forward (muzzle direction), +Z = towards the shooter.
This is the same orientation as Minecraft's first person view space, so the model
can be drawn with only a translation/rotation applied at its root.

Bone transform (mirrored 1:1 by the Java renderer):
    M = M_parent * T(pivot + pos) * Rz * Ry * Rx * S(scale) * T(-pivot)
"""
import json
import math

import numpy as np
from PIL import Image


# --------------------------------------------------------------------------- math
def rotmat(rx, ry, rz):
    cx, sx = math.cos(math.radians(rx)), math.sin(math.radians(rx))
    cy, sy = math.cos(math.radians(ry)), math.sin(math.radians(ry))
    cz, sz = math.cos(math.radians(rz)), math.sin(math.radians(rz))
    rx_ = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry_ = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz_ = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return rz_ @ ry_ @ rx_


def norm(v):
    v = np.asarray(v, dtype=float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def mat4(rot=None, trans=(0, 0, 0), scale=(1, 1, 1)):
    m = np.eye(4)
    r = np.eye(3) if rot is None else rot
    m[:3, :3] = r @ np.diag(scale)
    m[:3, 3] = trans
    return m


# --------------------------------------------------------------------- mesh model
class Rect:
    """A rectangle of texture that one or more quads are mapped onto."""

    def __init__(self, w_mm, h_mm, material, grain=None, tint=1.0, seed=0, decal=None, bevel="all"):
        self.w_mm = max(float(w_mm), 0.5)
        self.h_mm = max(float(h_mm), 0.5)
        self.material = material
        self.grain = grain  # 'u', 'v' or None (None = end grain / isotropic)
        self.tint = tint
        self.seed = seed
        self.decal = decal
        self.bevel = bevel  # 'all' | 'ends' (top/bottom rows only) | 'none'
        self.px = (0, 0)
        self.pw = 1
        self.ph = 1


class Quad:
    def __init__(self, verts, uvn, normal, rect, vn=None):
        self.vn = None if vn is None else np.array([norm(n) for n in vn], dtype=float)  # smooth normals
        self.verts = np.array(verts, dtype=float)  # 4x3
        self.uvn = np.array(uvn, dtype=float)  # 4x2 in 0..1 of the rect
        self.normal = norm(normal)
        self.rect = rect


class Bone:
    def __init__(self, name, parent, pivot, emissive=False, hidden=False):
        self.name = name
        self.parent = parent
        self.pivot = np.array(pivot, dtype=float)
        self.emissive = emissive
        self.hidden = hidden  # scale 0 unless a clip sets the scale channel
        self.quads = []


class Model:
    def __init__(self, texture_path):
        self.texture_path = texture_path
        self.bones = {}
        self.rects = []
        self.view = {}
        self._seed = 1

    def bone(self, name, parent=None, pivot=(0, 0, 0), emissive=False, hidden=False):
        b = Bone(name, parent, pivot, emissive, hidden)
        self.bones[name] = b
        return b

    def new_rect(self, w, h, material, grain=None, tint=1.0, decal=None, bevel="all"):
        self._seed += 1
        r = Rect(w, h, material, grain, tint, self._seed, decal, bevel)
        self.rects.append(r)
        return r


def _grain_for(verts, grain_vec):
    """Pick the texture axis ('u'/'v') that runs along grain_vec on this face."""
    if grain_vec is None:
        return None
    g = norm(grain_vec)
    du = norm(verts[1] - verts[0])
    dv = norm(verts[3] - verts[0])
    if abs(du @ g) > 0.7:
        return "u"
    if abs(dv @ g) > 0.7:
        return "v"
    return None


UNIT_UV = [(0, 0), (1, 0), (1, 1), (0, 1)]


def add_box(model, bone, lo, hi, material, rot=None, rot_center=None, grain=None,
            hide=(), tint=1.0, decals=None):
    """decals: {face: {"text", "size"(mm), "x", "y"(0..1), "rot"(bool), "strength"}}"""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    faces = {
        "north": ([x1, y1, z0], [x0, y1, z0], [x0, y0, z0], [x1, y0, z0], (0, 0, -1)),
        "south": ([x0, y1, z1], [x1, y1, z1], [x1, y0, z1], [x0, y0, z1], (0, 0, 1)),
        "east": ([x1, y1, z1], [x1, y1, z0], [x1, y0, z0], [x1, y0, z1], (1, 0, 0)),
        "west": ([x0, y1, z0], [x0, y1, z1], [x0, y0, z1], [x0, y0, z0], (-1, 0, 0)),
        "up": ([x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1], (0, 1, 0)),
        "down": ([x0, y0, z1], [x1, y0, z1], [x1, y0, z0], [x0, y0, z0], (0, -1, 0)),
    }
    center = np.array(rot_center if rot_center is not None
                      else ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), dtype=float)
    r = rotmat(*rot) if rot else None
    for name, (a, b, c, d, n) in faces.items():
        if name in hide:
            continue
        v = np.array([a, b, c, d], dtype=float)
        nn = np.array(n, dtype=float)
        if r is not None:
            v = (v - center) @ r.T + center
            nn = r @ nn
        w = np.linalg.norm(v[1] - v[0])
        h = np.linalg.norm(v[3] - v[0])
        rect = model.new_rect(w, h, material, _grain_for(v, grain), tint,
                              (decals or {}).get(name))
        bone.quads.append(Quad(v, UNIT_UV, nn, rect))


def add_screw(model, bone, pos, axis=(1, 0, 0), r=2.3, head=0.9, material="steel_bright"):
    """Round screw head with a slot, sitting on a surface at pos, pointing along axis."""
    a = norm(np.array(axis, dtype=float))
    p = np.array(pos, dtype=float)
    add_tube(model, bone, p, p + a * head, r, r * 0.92, 10, material, caps=(False, True))
    e = np.cross(a, [0, 1, 0]) if abs(a[1]) < 0.9 else np.cross(a, [1, 0, 0])
    e = norm(e)
    q = p + a * (head + 0.05)
    n = 4
    v = np.array([q + e * r * 0.8 + np.cross(a, e) * 0.28, q - e * r * 0.8 + np.cross(a, e) * 0.28,
                  q - e * r * 0.8 - np.cross(a, e) * 0.28, q + e * r * 0.8 - np.cross(a, e) * 0.28])
    rect = model.new_rect(r * 1.6, 0.6, "black", None, 1.0)
    bone.quads.append(Quad(v, UNIT_UV, a, rect))


def _frame(axis):
    a = norm(axis)
    helper = np.array([0, 1, 0]) if abs(a[1]) < 0.9 else np.array([1, 0, 0])
    e1 = norm(np.cross(a, helper))
    e2 = np.cross(a, e1)
    return a, e1, e2


def add_tube(model, bone, p0, p1, r0, r1, n, material, caps=(True, True), grain=None,
             tint=1.0, phase=0.0):
    """Regular n-gon prism / frustum from p0 to p1 (n must be even)."""
    p0 = np.array(p0, dtype=float)
    p1 = np.array(p1, dtype=float)
    a, e1, e2 = _frame(p1 - p0)
    length = np.linalg.norm(p1 - p0)

    def ring(p, r):
        return [p + r * (math.cos(2 * math.pi * i / n + phase) * e1 +
                         math.sin(2 * math.pi * i / n + phase) * e2) for i in range(n)]

    ring0, ring1 = ring(p0, r0), ring(p1, r1)
    ravg = (r0 + r1) / 2
    slant = math.hypot(length, r0 - r1)
    side_rect = model.new_rect(2 * math.pi * ravg, slant, material,
                               "v" if grain is not None else None, tint, bevel="ends")
    slope = (r1 - r0) / max(length, 1e-6)

    def radial(k):
        ang = 2 * math.pi * k / n + phase
        return norm(math.cos(ang) * e1 + math.sin(ang) * e2 - slope * a)
    for i in range(n):
        j = (i + 1) % n
        v = np.array([ring1[i], ring1[j], ring0[j], ring0[i]])
        mid = ((math.cos(2 * math.pi * (i + 0.5) / n + phase)) * e1 +
               (math.sin(2 * math.pi * (i + 0.5) / n + phase)) * e2)
        nrm = norm(np.cross(v[1] - v[0], v[3] - v[0]))
        if nrm @ mid < 0:
            nrm = -nrm
        uvn = [(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)]
        bone.quads.append(Quad(v, uvn, nrm, side_rect,
                               vn=[radial(i), radial(j), radial(j), radial(i)]))
    for end, (p, r, rg, sign) in enumerate([(p0, r0, ring0, -1), (p1, r1, ring1, 1)]):
        if not caps[end] or r <= 0.01:
            continue
        rect = model.new_rect(2 * r, 2 * r, material, None, tint)
        for k in range(0, n, 2):
            vs = [p, rg[k], rg[(k + 1) % n], rg[(k + 2) % n]]
            uvn = [(0.5 + ((q - p) @ e1) / (2 * r), 0.5 + ((q - p) @ e2) / (2 * r)) for q in vs]
            bone.quads.append(Quad(vs, uvn, sign * a, rect))


def add_loft(model, bone, sections, material, grain=(0, 0, 1), tint=1.0, caps=(True, True)):
    """Solid lofted between rectangular cross sections.

    sections: list of (z, y_top, y_bottom, half_width), ordered along z.
    """
    zs = [s[0] for s in sections]
    zmin, zmax = min(zs), max(zs)
    ymax = max(s[1] for s in sections)
    ymin = min(s[2] for s in sections)
    hw = max(s[3] for s in sections)
    zlen = max(zmax - zmin, 0.5)
    g_vert = "v" if grain is not None else None  # top/bottom: z runs along texture v
    g_horiz = "u" if grain is not None else None  # sides: z runs along texture u
    top = model.new_rect(2 * hw, zlen, material, g_vert, tint)
    bot = model.new_rect(2 * hw, zlen, material, g_vert, tint)
    side_l = model.new_rect(zlen, ymax - ymin, material, g_horiz, tint)
    side_r = model.new_rect(zlen, ymax - ymin, material, g_horiz, tint)

    def uv_top(x, z):
        return ((x + hw) / (2 * hw), (z - zmin) / zlen)

    def uv_side(z, y):
        return ((z - zmin) / zlen, (ymax - y) / (ymax - ymin))

    for (za, yta, yba, wa), (zb, ytb, ybb, wb) in zip(sections[:-1], sections[1:]):
        solid_c = np.array([0, (yta + yba + ytb + ybb) / 4, (za + zb) / 2])
        faces = []
        # top
        v = [(-wa, yta, za), (wa, yta, za), (wb, ytb, zb), (-wb, ytb, zb)]
        faces.append((v, [uv_top(p[0], p[2]) for p in v], top))
        # bottom
        v = [(-wa, yba, za), (wa, yba, za), (wb, ybb, zb), (-wb, ybb, zb)]
        faces.append((v, [uv_top(p[0], p[2]) for p in v], bot))
        # left (-x)
        v = [(-wa, yta, za), (-wb, ytb, zb), (-wb, ybb, zb), (-wa, yba, za)]
        faces.append((v, [uv_side(p[2], p[1]) for p in v], side_l))
        # right (+x)
        v = [(wa, yta, za), (wb, ytb, zb), (wb, ybb, zb), (wa, yba, za)]
        faces.append((v, [uv_side(p[2], p[1]) for p in v], side_r))
        for v, uvn, rect in faces:
            v = np.array(v, dtype=float)
            nrm = norm(np.cross(v[1] - v[0], v[3] - v[0]))
            if nrm @ (v.mean(axis=0) - solid_c) < 0:
                nrm = -nrm
            bone.quads.append(Quad(v, uvn, nrm, rect))
    for idx, enabled in enumerate(caps):
        if not enabled:
            continue
        z, yt, yb, w = sections[0] if idx == 0 else sections[-1]
        rect = model.new_rect(2 * w, yt - yb, material, None, tint)
        v = np.array([(-w, yt, z), (w, yt, z), (w, yb, z), (-w, yb, z)], dtype=float)
        nrm = np.array([0, 0, -1.0 if idx == 0 else 1.0])
        bone.quads.append(Quad(v, UNIT_UV, nrm, rect))


# ---------------------------------------------------------------------- textures
def _noise(rng, h, w, fx, fy):
    """Smooth value noise of size (h, w), feature size fx/fy in pixels."""
    fx, fy = max(fx, 1.0), max(fy, 1.0)
    gw, gh = int(w / fx) + 3, int(h / fy) + 3
    g = rng.random((gh, gw)).astype(np.float32)
    img = Image.fromarray((g * 255).astype(np.uint8)).resize(
        (int(gw * fx) + 1, int(gh * fy) + 1), Image.BICUBIC)
    return np.asarray(img, dtype=np.float32)[:h, :w] / 255.0


def _grid(h, w):
    yy, xx = np.mgrid[0:h, 0:w]
    return xx.astype(np.float32), yy.astype(np.float32)


_FONT_CACHE = {}


def _font(px):
    px = max(6, int(round(px)))
    if px not in _FONT_CACHE:
        from PIL import ImageFont
        font = None
        for name in ("DejaVuSansMono-Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationMono-Bold.ttf"):
            try:
                font = ImageFont.truetype(name, px)
                break
            except OSError:
                continue
        _FONT_CACHE[px] = font or ImageFont.load_default()
    return _FONT_CACHE[px]


def _decal_mask(rect, T):
    """Float mask (0..1) of a stamped marking, or None."""
    d = rect.decal
    if not d:
        return None
    from PIL import ImageDraw
    img = Image.new("L", (rect.pw, rect.ph), 0)
    dr = ImageDraw.Draw(img)
    font = _font(d.get("size", 5.0) * T)
    text = d["text"]
    l, t, r, b = dr.textbbox((0, 0), text, font=font)
    tw, th = r - l, b - t
    pad = 0
    if d.get("rot"):
        tmp = Image.new("L", (tw + 4, th + 4), 0)
        ImageDraw.Draw(tmp).text((2 - l, 2 - t), text, fill=255, font=font)
        tmp = tmp.rotate(90, expand=True)
        ox = int(d.get("x", 0.5) * (rect.pw - tmp.width))
        oy = int(d.get("y", 0.5) * (rect.ph - tmp.height))
        img.paste(tmp, (ox, oy))
    else:
        ox = int(d.get("x", 0.5) * (rect.pw - tw)) - l
        oy = int(d.get("y", 0.5) * (rect.ph - th)) - t
        dr.text((ox + pad, oy + pad), text, fill=255, font=font)
    m = np.asarray(img, dtype=np.float32) / 255.0
    return m * d.get("strength", 1.0)


def _edge_dist(h, w):
    xx, yy = _grid(h, w)
    return np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))


def _paint(rect, T, rng):
    """Return (rgb float HxWx3 in 0..255, alpha HxW in 0..1, height mm, metal 0..1, rough 0..1)."""
    w, h = rect.pw, rect.ph
    xx, yy = _grid(h, w)
    alpha = np.ones((h, w), dtype=np.float32)
    mat = rect.material
    mm = T  # pixels per mm
    ed = _edge_dist(h, w) / max(mm, 0.01)  # distance to the rect border in mm

    def aniso(long_mm, short_mm):
        if rect.grain == "v":
            return _noise(rng, h, w, short_mm * mm, long_mm * mm)
        return _noise(rng, h, w, long_mm * mm, short_mm * mm)

    def fine():
        return rng.random((h, w)).astype(np.float32)

    mask = _decal_mask(rect, T)
    edge_wear = None
    hgt = np.zeros((h, w), dtype=np.float32)
    metal = np.zeros((h, w), dtype=np.float32)
    rough = np.full((h, w), 0.7, dtype=np.float32)

    if mat == "wood":
        base = np.array([100, 64, 38], dtype=np.float32)
        if rect.grain in ("u", "v"):
            cross = (yy if rect.grain == "u" else xx) / max(mm, 0.01)       # mm across the grain
            along = (xx if rect.grain == "u" else yy) / max(mm, 0.01)
            warp = (aniso(120, 14) - 0.5) * 9.0 + (aniso(40, 4) - 0.5) * 1.6
            ring_w = 2.3 + 1.2 * rng.random()
            rings = 0.5 + 0.5 * np.sin((cross + warp + 0.02 * along) * (2 * math.pi / ring_w))
            late = rings ** 3.0                                           # dark late-wood bands
            streak = aniso(70, 0.9)
            pores = (aniso(7, 0.28) > 0.80).astype(np.float32)
            figure = aniso(160, 30)                                       # broad tonal drift
            shade = 0.98 - 0.24 * late + 0.22 * (streak - 0.5) + 0.18 * (figure - 0.5)
            shade -= 0.20 * pores
            shade += 0.05 * (fine() - 0.5)
            tone = np.array([1.0, 0.97, 0.93], dtype=np.float32) * (0.9 + 0.2 * figure[..., None])
            rgb = base[None, None, :] * shade[..., None] * tone
            # light handling wear and the odd ding
            for _ in range(int(w * h / (mm * mm) / 2200)):
                cx, cy = rng.random() * w, rng.random() * h
                r = (0.4 + rng.random() * 1.1) * mm
                d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
                rgb *= (1 - 0.35 * np.clip(1 - d, 0, 1))[..., None]
            edge_wear = (0.10, 1.2, np.array([150, 104, 66], dtype=np.float32))
            hgt = 0.10 * late - 0.10 * pores + 0.04 * (streak - 0.5)
            rough = 0.48 + 0.18 * pores + 0.10 * (1 - late) * 0.5
        else:  # end grain: growth rings
            cx, cy = w / 2 + rng.random() * w * 0.4, h / 2 + rng.random() * h * 0.4
            d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(mm, 0.01)
            wob = _noise(rng, h, w, 6 * mm, 6 * mm)
            shade = 0.78 + 0.26 * np.sin(d * 1.15 + 3 * wob) + 0.06 * (fine() - 0.5)
            rgb = base[None, None, :] * shade[..., None] * 0.92
            hgt = 0.12 * np.sin(d * 1.15 + 3 * wob) + 0.06 * (fine() - 0.5)
            rough = np.full((h, w), 0.62, dtype=np.float32)
    elif mat in ("steel", "steel_worn"):
        worn = mat == "steel_worn"
        base = np.array([40, 44, 52], dtype=np.float32)
        low = _noise(rng, h, w, 22 * mm, 22 * mm)
        mid = _noise(rng, h, w, 4 * mm, 4 * mm)
        grain = fine()
        lines = aniso(60, 0.35) if rect.grain else _noise(rng, h, w, 40 * mm, 0.5 * mm)
        shade = 0.90 + 0.20 * (low - 0.5) + 0.08 * (mid - 0.5) + 0.07 * (grain - 0.5) + 0.07 * (lines - 0.5)
        rgb = base[None, None, :] * shade[..., None]
        rgb[..., 2] *= 1.0 + 0.10 * (low - 0.5)                          # blue/brown bluing drift
        rgb[..., 0] *= 1.0 + 0.12 * (mid - 0.5)
        hgt = 0.07 * (grain - 0.5) + 0.07 * (lines - 0.5) + 0.04 * (mid - 0.5)
        metal = np.full((h, w), 0.92, dtype=np.float32)
        rough = 0.36 + 0.16 * (low - 0.5) + 0.10 * (mid - 0.5) + 0.06 * (grain - 0.5)
        if worn:
            patch = _noise(rng, h, w, 3.0 * mm, 3.0 * mm)
            m = np.clip((patch - 0.78) * 5.0, 0, 1) * (grain > 0.35) * 0.55
            metal = metal + (1.0 - metal) * m
            rough = rough * (1 - m) + 0.26 * m + 0.12
            rgb = rgb * (1 - m[..., None] * 0.6) + np.array([88, 90, 95], dtype=np.float32) * (
                0.8 + 0.4 * grain[..., None]) * (m[..., None] * 0.6)
            for _ in range(int(w * h / (mm * mm) / 900)):              # fine scratches
                x0, y0 = rng.random() * w, rng.random() * h
                ang = rng.random() * math.pi
                ln = (2 + rng.random() * 9) * mm
                for s in np.linspace(0, 1, int(ln) + 1):
                    px, py = int(x0 + math.cos(ang) * ln * s), int(y0 + math.sin(ang) * ln * s)
                    if 0 <= px < w and 0 <= py < h:
                        rgb[py, px] = rgb[py, px] * 0.5 + np.array([96, 98, 102], dtype=np.float32) * 0.5
                        hgt[py, px] -= 0.12
                        rough[py, px] = 0.3
        edge_wear = (0.55 if worn else 0.32, 0.8, np.array([118, 120, 124], dtype=np.float32))
        if mask is not None:
            rgb = rgb + 46.0 * mask[..., None]
    elif mat == "steel_bright":
        base = np.array([140, 144, 150], dtype=np.float32)
        brushed = aniso(40, 0.4) if rect.grain else _noise(rng, h, w, 30 * mm, 0.5 * mm)
        shade = 0.84 + 0.30 * brushed + 0.14 * (_noise(rng, h, w, 7 * mm, 7 * mm) - 0.5) + 0.04 * (fine() - 0.5)
        rgb = base[None, None, :] * shade[..., None]
        edge_wear = (0.25, 0.6, np.array([196, 198, 202], dtype=np.float32))
        hgt = 0.05 * (brushed - 0.5)
        metal = np.full((h, w), 1.0, dtype=np.float32)
        rough = 0.20 + 0.12 * brushed
        if mask is not None:
            rgb = rgb * (1 - 0.45 * mask[..., None])
    elif mat == "brass":
        base = np.array([196, 150, 56], dtype=np.float32)
        shade = 0.82 + 0.30 * _noise(rng, h, w, 3 * mm, 3 * mm) + 0.08 * (fine() - 0.5)
        tarn = np.clip((_noise(rng, h, w, 2 * mm, 2 * mm) - 0.72) * 5, 0, 1)
        rgb = base[None, None, :] * shade[..., None]
        rgb = rgb * (1 - 0.35 * tarn[..., None])
        hgt = 0.04 * (fine() - 0.5)
        metal = np.full((h, w), 1.0, dtype=np.float32) - 0.35 * tarn
        rough = 0.30 + 0.30 * tarn
        edge_wear = (0.2, 0.5, np.array([230, 196, 110], dtype=np.float32))
    elif mat == "copper":
        base = np.array([168, 96, 58], dtype=np.float32)
        shade = 0.82 + 0.30 * _noise(rng, h, w, 3 * mm, 3 * mm) + 0.06 * (fine() - 0.5)
        rgb = base[None, None, :] * shade[..., None]
        hgt = 0.04 * (fine() - 0.5)
        metal = np.full((h, w), 1.0, dtype=np.float32)
        rough = np.full((h, w), 0.34, dtype=np.float32)
    elif mat == "black":
        base = np.array([22, 23, 26], dtype=np.float32)
        shade = 0.9 + 0.25 * _noise(rng, h, w, 2, 2) + 0.08 * (fine() - 0.5)
        rgb = base[None, None, :] * shade[..., None]
        hgt = 0.05 * (fine() - 0.5)
        metal = np.full((h, w), 0.25, dtype=np.float32)
        rough = np.full((h, w), 0.62, dtype=np.float32)
    elif mat == "sleeve":  # field-grey wool twill
        base = np.array([88, 94, 86], dtype=np.float32)
        twill = (((xx + yy) % 3) < 1.5).astype(np.float32)
        fibre = fine()
        shade = 0.84 + 0.12 * twill + 0.16 * (_noise(rng, h, w, 6 * mm, 6 * mm) - 0.5) + 0.10 * (fibre - 0.5)
        rgb = base[None, None, :] * shade[..., None]
        hgt = 0.22 * twill + 0.10 * (fibre - 0.5)
        rough = np.full((h, w), 0.95, dtype=np.float32)
    elif mat == "cuff":
        base = np.array([66, 70, 64], dtype=np.float32)
        shade = 0.9 + 0.2 * _noise(rng, h, w, 2, 2) + 0.10 * (fine() - 0.5)
        rgb = base[None, None, :] * shade[..., None]
        hgt = 0.12 * (fine() - 0.5)
        rough = np.full((h, w), 0.9, dtype=np.float32)
    elif mat == "glove":
        base = np.array([62, 44, 32], dtype=np.float32)
        crease = aniso(10, 1.2) if rect.grain else _noise(rng, h, w, 2, 2)
        shade = 0.78 + 0.40 * crease + 0.18 * (_noise(rng, h, w, 4 * mm, 4 * mm) - 0.5) + 0.08 * (fine() - 0.5)
        rgb = base[None, None, :] * shade[..., None]
        edge_wear = (0.12, 0.9, np.array([96, 70, 50], dtype=np.float32))
        hgt = -0.30 * (1 - crease) + 0.05 * (fine() - 0.5)
        rough = 0.55 + 0.15 * crease
    elif mat == "flash":
        cx, cy = (w - 1) / 2, (h - 1) / 2
        dx, dy = (xx - cx) / max(w / 2, 1), (yy - cy) / max(h / 2, 1)
        r = np.sqrt(dx * dx + dy * dy)
        th = np.arctan2(dy, dx)
        star = 0.30 + 0.70 * np.abs(np.cos(4 * th)) ** 2.5
        alpha = (r < star * 0.98).astype(np.float32)
        t = np.clip(r / np.maximum(star, 0.05), 0, 1)[..., None]
        core = np.array([255, 250, 215], dtype=np.float32)
        edge = np.array([255, 140, 30], dtype=np.float32)
        rgb = core * (1 - t) + edge * t
    else:
        raise ValueError(f"unknown material {mat}")

    if mask is not None and mat in ("wood", "glove", "brass"):
        rgb = rgb * (1 - 0.55 * mask[..., None])               # branded / stamped into the surface
    if mask is not None:
        hgt = hgt - 0.30 * mask                               # engraved / stamped depth
    if edge_wear is not None:
        strength, width_mm, colour = edge_wear
        k = np.exp(-ed / width_mm) * strength * (0.45 + 0.55 * _noise(rng, h, w, 1.5 * mm, 1.5 * mm))
        rgb = rgb * (1 - k[..., None]) + colour[None, None, :] * k[..., None]
    rgb = rgb * rect.tint
    # rounded edges: height falls off towards the rect border
    if rect.bevel != "none" and mat != "flash":
        if rect.bevel == "ends":
            yy_, _ = _grid(h, w)[1], None
            dist = np.minimum(yy_, h - 1 - yy_) / max(mm, 0.01)
        else:
            dist = ed
        bw = 0.9
        ramp = np.clip(1.0 - dist / bw, 0.0, 1.0)
        hgt = hgt - 0.5 * bw * ramp ** 2
    return np.clip(rgb, 0, 255), alpha, hgt, np.clip(metal, 0, 1), np.clip(rough, 0.05, 1)


def build_atlas(model, size=2048, texel_options=(1.8, 1.6, 1.4, 1.2, 1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4)):
    """Pack all rects (1 px replicated border each, so linear filtering never bleeds),
    paint them, return (RGBA uint8 array, texels_per_mm)."""
    for T in texel_options:
        for r in model.rects:
            r.pw = max(1, int(round(r.w_mm * T)))
            r.ph = max(1, int(round(r.h_mm * T)))
        order = sorted(model.rects, key=lambda r: (-r.ph, -r.pw))
        x = y = shelf = 0
        ok = True
        for r in order:
            if x + r.pw + 2 > size:
                x, y, shelf = 0, y + shelf + 2, 0
            if y + r.ph + 2 > size or r.pw + 2 > size:
                ok = False
                break
            r.px = (x + 1, y + 1)
            x += r.pw + 2
            shelf = max(shelf, r.ph)
        if ok:
            break
    else:
        raise RuntimeError("texture atlas overflow; lower texel density or add hide=")
    atlas = np.zeros((size, size, 4), dtype=np.uint8)
    atlas[..., :3] = 90
    atlas[..., 3] = 255
    nrm_atlas = np.zeros((size, size, 4), dtype=np.uint8)
    nrm_atlas[...] = (128, 128, 255, 255)
    spec_atlas = np.zeros((size, size, 4), dtype=np.uint8)
    spec_atlas[...] = (0, 200, 0, 255)
    for r in model.rects:
        rng = np.random.default_rng(r.seed * 7919)
        rgb, alpha, hgt, metal, rough = _paint(r, T, rng)
        x, y = r.px

        def put(dst, tile):
            dst[y - 1:y + r.ph + 1, x - 1:x + r.pw + 1] = np.pad(
                tile, ((1, 1), (1, 1), (0, 0)), mode="edge")

        put(atlas, np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8))
        # tangent-space normal (x along +u, y along +v) from the height field, plus cavity AO
        gy, gx = np.gradient(np.pad(hgt, 1, mode="edge"))
        gy, gx = gy[1:-1, 1:-1], gx[1:-1, 1:-1]
        gx, gy = gx * T, gy * T                      # height is in mm, pixels are 1/T mm
        inv = 1.0 / np.sqrt(gx * gx + gy * gy + 1.0)
        nx, ny, nz = -gx * inv, -gy * inv, inv
        blur = hgt.copy()
        for _ in range(3):
            p = np.pad(blur, 1, mode="edge")
            blur = (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] + p[1:-1, 1:-1]) / 5.0
        cavity = np.clip((blur - hgt) * 6.0, 0.0, 1.0)
        ao = 1.0 - 0.30 * cavity
        def q(a, step):  # quantise: keeps the PNGs small (noise-like data does not compress)
            return np.round(np.clip(a, 0, 255) / step) * step

        put(nrm_atlas, np.dstack([q(nx * 127.5 + 127.5, 6), q(ny * 127.5 + 127.5, 6),
                                  q(nz * 127.5 + 127.5, 6), q(ao * 255, 16)]).clip(0, 255).astype(np.uint8))
        put(spec_atlas, np.dstack([q(metal * 255, 16), q(rough * 255, 8), np.zeros_like(metal),
                                   np.full_like(metal, 255)]).clip(0, 255).astype(np.uint8))
    model.pbr = (nrm_atlas, spec_atlas)
    return atlas, T


# ----------------------------------------------------------------------- export
def _tangent(q):
    """(tx, ty, tz, w): direction of increasing u, and handedness so that B = w * cross(N, T)
    points along increasing v."""
    r = q.rect
    uv = q.uvn * np.array([r.pw, r.ph], dtype=float)
    e1, e2 = q.verts[1] - q.verts[0], q.verts[3] - q.verts[0]
    du1, dv1 = uv[1] - uv[0]
    du2, dv2 = uv[3] - uv[0]
    det = du1 * dv2 - du2 * dv1
    if abs(det) < 1e-9:
        t = norm(e1)
        return (*t, 1.0)
    t = (e1 * dv2 - e2 * dv1) / det
    b = (e2 * du1 - e1 * du2) / det
    t = norm(t)
    w = 1.0 if np.cross(q.normal, t) @ b >= 0 else -1.0
    return (*t, w)


def export_model(model, tex_size):
    """JSON-serialisable dict read by the Java renderer."""
    bones = []
    for b in model.bones.values():
        quads = []
        for q in b.quads:
            r = q.rect
            flat = []
            for v, uv in zip(q.verts, q.uvn):
                u = r.px[0] + 0.02 + uv[0] * (r.pw - 0.04)
                vv = r.px[1] + 0.02 + uv[1] * (r.ph - 0.04)
                flat += [round(float(v[0]), 2), round(float(v[1]), 2), round(float(v[2]), 2),
                         round(float(u), 3), round(float(vv), 3)]
            flat += [round(float(q.normal[0]), 3), round(float(q.normal[1]), 3),
                     round(float(q.normal[2]), 3)]
            vn = q.vn if q.vn is not None else np.tile(q.normal, (4, 1))
            for nv in vn:
                flat += [round(float(c), 3) for c in nv]
            flat += [round(float(c), 3) for c in _tangent(q)]
            quads.append(flat)
        bones.append({"name": b.name, "parent": b.parent,
                      "pivot": [round(float(c), 2) for c in b.pivot],
                      "emissive": b.emissive, "hidden": b.hidden, "quads": quads})
    return {"format": 1, "texture": model.texture_path, "texSize": [tex_size, tex_size],
            "view": model.view, "bones": bones}


# --------------------------------------------------------------------- animation
class Clip:
    def __init__(self, length, loop=False):
        self.length = length
        self.loop = loop
        self.bones = {}

    def key(self, bone, channel, t, value, ease="smooth"):
        self.bones.setdefault(bone, {}).setdefault(channel, []).append(
            [round(t, 4), [round(float(c), 3) for c in value], ease])

    def finish(self):
        for ch in self.bones.values():
            for keys in ch.values():
                keys.sort(key=lambda k: k[0])
        return {"length": self.length, "loop": self.loop, "bones": self.bones}


def _ease(kind, f):
    if kind == "linear":
        return f
    if kind == "in":
        return f * f
    if kind == "out":
        return 1 - (1 - f) ** 2
    return f * f * (3 - 2 * f)  # smooth


def eval_channel(keys, t, default):
    if not keys:
        return np.array(default, dtype=float)
    if t <= keys[0][0]:
        return np.array(keys[0][1], dtype=float)
    for (ta, va, _), (tb, vb, eb) in zip(keys[:-1], keys[1:]):
        if t < tb:
            if eb == "step":
                return np.array(va, dtype=float)
            f = (t - ta) / (tb - ta) if tb > ta else 1.0
            f = _ease(eb, f)
            return np.array(va, dtype=float) * (1 - f) + np.array(vb, dtype=float) * f
    return np.array(keys[-1][1], dtype=float)


def eval_clip(anim, clip_name, t):
    """{bone: (pos, rot, scale)} for the clip at time t seconds."""
    clip = anim["clips"][clip_name]
    if clip.get("loop"):
        t = t % clip["length"]
    out = {}
    for bone, ch in clip["bones"].items():
        out[bone] = (eval_channel(ch.get("pos", []), t, (0, 0, 0)),
                     eval_channel(ch.get("rot", []), t, (0, 0, 0)),
                     eval_channel(ch["scale"], t, (1, 1, 1)) if "scale" in ch else None)
    return out


# ----------------------------------------------------------------------- preview
def bone_matrices(model_json, pose):
    mats = {}
    for b in model_json["bones"]:
        default_scale = np.zeros(3) if b.get("hidden") else np.ones(3)
        pos, rot, scale = pose.get(b["name"], (np.zeros(3), np.zeros(3), None))
        if scale is None:
            scale = default_scale
        piv = np.array(b["pivot"], dtype=float)
        m = mat4(None, piv + pos) @ mat4(rotmat(*rot)) @ mat4(None, (0, 0, 0), scale) \
            @ mat4(None, -piv)
        if b["parent"]:
            m = mats[b["parent"]] @ m
        mats[b["name"]] = m
    return mats


def view_matrix(pos, rot, scale=1.0):
    return mat4(None, pos) @ mat4(rotmat(*rot)) @ mat4(None, (0, 0, 0), (scale,) * 3)


def _clip_near(poly, near):
    """Clip a polygon of (x, y, z, u, v) camera-space vertices against z <= -near."""
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        pin, qin = p[2] <= -near, q[2] <= -near
        if pin:
            out.append(p)
        if pin != qin:
            f = (-near - p[2]) / (q[2] - p[2])
            out.append(p + (q - p) * f)
    return out


def render_preview(model_json, texture, pose, root_view, width=480, height=270, fov=70.0,
                   bg=(120, 150, 190), hide_bones=()):
    """Tiny software renderer matching the in-game projection (vertical FOV)."""
    mats = bone_matrices(model_json, pose)
    root = view_matrix(*root_view)
    tex_h, tex_w = texture.shape[:2]
    img = np.zeros((height, width, 3), dtype=np.float32)
    img[:] = np.array(bg, dtype=np.float32)
    img *= (np.linspace(1.15, 0.75, height)[:, None, None])
    zbuf = np.full((height, width), np.inf, dtype=np.float32)
    tany = math.tan(math.radians(fov) / 2)
    tanx = tany * width / height
    near = 50.0  # Minecraft's hand projection near plane is 0.05 blocks
    light = norm((0.35, 0.85, 0.45))
    for b in model_json["bones"]:
        if b["name"] in hide_bones:
            continue
        m = root @ mats[b["name"]]
        if abs(np.linalg.det(m[:3, :3])) < 1e-6:
            continue
        nmat = np.linalg.inv(m[:3, :3]).T
        for q in b["quads"]:
            pts = np.array(q[:20]).reshape(4, 5)
            nrm = norm(nmat @ np.array(q[20:23]))
            cam = np.hstack([(np.hstack([pts[:, :3], np.ones((4, 1))]) @ m.T)[:, :3],
                             pts[:, 3:5]])
            poly = _clip_near(list(cam), near)
            if len(poly) < 3:
                continue
            poly = np.array(poly)
            sx = poly[:, 0] / (-poly[:, 2]) / tanx * (width / 2) + width / 2
            sy = height / 2 - poly[:, 1] / (-poly[:, 2]) / tany * (height / 2)
            shade = 1.0 if b.get("emissive") else (0.55 + 0.45 * max(0.0, float(nrm @ light)))
            for k in range(1, len(poly) - 1):
                tri = [0, k, k + 1]
                _raster_tri(img, zbuf, texture, sx[tri], sy[tri], -poly[tri, 2],
                            poly[tri, 3], poly[tri, 4], shade, tex_w, tex_h)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def _raster_tri(img, zbuf, texture, sx, sy, depth, us, vs, shade, tex_w, tex_h):
    h, w = zbuf.shape
    x0, x1 = int(max(math.floor(sx.min()), 0)), int(min(math.ceil(sx.max()), w - 1))
    y0, y1 = int(max(math.floor(sy.min()), 0)), int(min(math.ceil(sy.max()), h - 1))
    if x1 < x0 or y1 < y0:
        return
    den = (sy[1] - sy[2]) * (sx[0] - sx[2]) + (sx[2] - sx[1]) * (sy[0] - sy[2])
    if abs(den) < 1e-9:
        return
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    l0 = ((sy[1] - sy[2]) * (xs - sx[2]) + (sx[2] - sx[1]) * (ys - sy[2])) / den
    l1 = ((sy[2] - sy[0]) * (xs - sx[2]) + (sx[0] - sx[2]) * (ys - sy[2])) / den
    l2 = 1 - l0 - l1
    inside = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
    if not inside.any():
        return
    invz = l0 / depth[0] + l1 / depth[1] + l2 / depth[2]
    z = 1.0 / np.where(invz == 0, 1e-9, invz)
    u = (l0 * us[0] / depth[0] + l1 * us[1] / depth[1] + l2 * us[2] / depth[2]) * z
    v = (l0 * vs[0] / depth[0] + l1 * vs[1] / depth[1] + l2 * vs[2] / depth[2]) * z
    sub = zbuf[y0:y1 + 1, x0:x1 + 1]
    ui = np.clip(u.astype(np.int32), 0, tex_w - 1)
    vi = np.clip(v.astype(np.int32), 0, tex_h - 1)
    texel = texture[vi, ui]
    visible = inside & (z < sub) & (texel[..., 3] > 25)
    if not visible.any():
        return
    sub[visible] = z[visible]
    region = img[y0:y1 + 1, x0:x1 + 1]
    region[visible] = texel[..., :3][visible].astype(np.float32) * shade
