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

    def __init__(self, w_mm, h_mm, material, grain=None, tint=1.0, seed=0):
        self.w_mm = max(float(w_mm), 0.5)
        self.h_mm = max(float(h_mm), 0.5)
        self.material = material
        self.grain = grain  # 'u', 'v' or None (None = end grain / isotropic)
        self.tint = tint
        self.seed = seed
        self.px = (0, 0)
        self.pw = 1
        self.ph = 1


class Quad:
    def __init__(self, verts, uvn, normal, rect):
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

    def new_rect(self, w, h, material, grain=None, tint=1.0):
        self._seed += 1
        r = Rect(w, h, material, grain, tint, self._seed)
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
            hide=(), tint=1.0):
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
        rect = model.new_rect(w, h, material, _grain_for(v, grain), tint)
        bone.quads.append(Quad(v, UNIT_UV, nn, rect))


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
                               "v" if grain is not None else None, tint)
    for i in range(n):
        j = (i + 1) % n
        v = np.array([ring1[i], ring1[j], ring0[j], ring0[i]])
        mid = ((math.cos(2 * math.pi * (i + 0.5) / n + phase)) * e1 +
               (math.sin(2 * math.pi * (i + 0.5) / n + phase)) * e2)
        nrm = norm(np.cross(v[1] - v[0], v[3] - v[0]))
        if nrm @ mid < 0:
            nrm = -nrm
        uvn = [(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1), (i / n, 1)]
        bone.quads.append(Quad(v, uvn, nrm, side_rect))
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


def _paint(rect, T, rng):
    """Return (rgb float HxWx3 in 0..255, alpha HxW in 0..1)."""
    w, h = rect.pw, rect.ph
    xx, yy = _grid(h, w)
    alpha = np.ones((h, w), dtype=np.float32)
    mat = rect.material
    mm = T  # pixels per mm

    def aniso(long_mm, short_mm):
        if rect.grain == "v":
            return _noise(rng, h, w, short_mm * mm, long_mm * mm)
        return _noise(rng, h, w, long_mm * mm, short_mm * mm)

    if mat == "wood":
        base = np.array([116, 72, 40], dtype=np.float32)
        if rect.grain in ("u", "v"):
            a = aniso(90, 1.8)
            b = aniso(45, 5.0)
            fine = aniso(25, 0.7)
            shade = 0.70 + 0.55 * a + 0.20 * (b - 0.5) - 0.18 * (fine > 0.78)
        else:  # end grain: growth rings
            cx, cy = w / 2 + rng.random() * w * 0.4, h / 2 + rng.random() * h * 0.4
            d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(mm, 0.01)
            shade = 0.80 + 0.28 * np.sin(d * 0.9 + 3 * _noise(rng, h, w, 6 * mm, 6 * mm))
        rgb = base[None, None, :] * shade[..., None]
        rgb += (_noise(rng, h, w, 1, 1)[..., None] - 0.5) * 7
    elif mat in ("steel", "steel_worn"):
        base = np.array([42, 46, 53], dtype=np.float32)
        n1 = _noise(rng, h, w, 14 * mm, 14 * mm)
        n2 = _noise(rng, h, w, 1.0, 1.0)
        shade = 0.88 + 0.26 * n1 + (n2 - 0.5) * 0.14
        rgb = base[None, None, :] * shade[..., None]
        if mat == "steel_worn":
            specks = _noise(rng, h, w, 2.2 * mm, 2.2 * mm)
            wear = (specks > 0.80) & (n2 > 0.45)
            rgb[wear] = np.array([84, 86, 90], dtype=np.float32) * (0.8 + 0.4 * n2[wear, None])
    elif mat == "steel_bright":
        base = np.array([134, 138, 144], dtype=np.float32)
        brushed = aniso(30, 0.6) if rect.grain else _noise(rng, h, w, 1, 1)
        shade = 0.82 + 0.36 * brushed + 0.12 * (_noise(rng, h, w, 6 * mm, 6 * mm) - 0.5)
        rgb = base[None, None, :] * shade[..., None]
    elif mat == "brass":
        base = np.array([200, 158, 60], dtype=np.float32)
        shade = 0.85 + 0.3 * _noise(rng, h, w, 3 * mm, 3 * mm)
        rgb = base[None, None, :] * shade[..., None]
    elif mat == "copper":
        base = np.array([172, 100, 62], dtype=np.float32)
        shade = 0.85 + 0.3 * _noise(rng, h, w, 3 * mm, 3 * mm)
        rgb = base[None, None, :] * shade[..., None]
    elif mat == "black":
        base = np.array([24, 25, 28], dtype=np.float32)
        shade = 0.9 + 0.3 * _noise(rng, h, w, 2, 2)
        rgb = base[None, None, :] * shade[..., None]
    elif mat == "sleeve":  # field-grey wool twill
        base = np.array([92, 98, 90], dtype=np.float32)
        twill = (((xx + yy) % 4) < 2).astype(np.float32)
        shade = 0.86 + 0.12 * twill + 0.18 * (_noise(rng, h, w, 5 * mm, 5 * mm) - 0.5)
        rgb = base[None, None, :] * shade[..., None]
    elif mat == "cuff":
        base = np.array([70, 74, 68], dtype=np.float32)
        shade = 0.9 + 0.2 * _noise(rng, h, w, 2, 2)
        rgb = base[None, None, :] * shade[..., None]
    elif mat == "glove":
        base = np.array([62, 44, 32], dtype=np.float32)
        crease = aniso(10, 1.5) if rect.grain else _noise(rng, h, w, 2, 2)
        shade = 0.8 + 0.4 * crease + 0.15 * (_noise(rng, h, w, 4 * mm, 4 * mm) - 0.5)
        rgb = base[None, None, :] * shade[..., None]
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

    rgb = rgb * rect.tint
    if mat not in ("flash",) and w >= 4 and h >= 4:
        edge = np.ones((h, w), dtype=np.float32)
        edge[0, :] *= 0.86
        edge[-1, :] *= 0.86
        edge[:, 0] *= 0.86
        edge[:, -1] *= 0.86
        rgb = rgb * edge[..., None]
    return np.clip(rgb, 0, 255), alpha


def build_atlas(model, size=1024, texel_options=(0.8, 0.7, 0.6, 0.5, 0.45, 0.4, 0.35, 0.3)):
    """Pack all rects, paint them, return (RGBA uint8 array, texels_per_mm)."""
    for T in texel_options:
        for r in model.rects:
            r.pw = max(1, int(round(r.w_mm * T)))
            r.ph = max(1, int(round(r.h_mm * T)))
        order = sorted(model.rects, key=lambda r: (-r.ph, -r.pw))
        x = y = shelf = 0
        ok = True
        for r in order:
            if x + r.pw + 1 > size:
                x, y, shelf = 0, y + shelf + 1, 0
            if y + r.ph + 1 > size or r.pw + 1 > size:
                ok = False
                break
            r.px = (x, y)
            x += r.pw + 1
            shelf = max(shelf, r.ph)
        if ok:
            break
    else:
        raise RuntimeError("texture atlas overflow; lower texel density or add hide=")
    atlas = np.zeros((size, size, 4), dtype=np.uint8)
    atlas[..., :3] = 90
    atlas[..., 3] = 255
    for r in model.rects:
        rng = np.random.default_rng(r.seed * 7919)
        rgb, alpha = _paint(r, T, rng)
        x, y = r.px
        atlas[y:y + r.ph, x:x + r.pw, :3] = rgb.astype(np.uint8)
        atlas[y:y + r.ph, x:x + r.pw, 3] = (alpha * 255).astype(np.uint8)
    return atlas, T


# ----------------------------------------------------------------------- export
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
