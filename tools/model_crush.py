"""Hand-modelled outfit for 'my crush': pink ribbed sweater, white pleated skirt, leg warmers
with bows, long wavy brown hair with a white bow, star clips and a heart necklace.

Meshes are written in the engine's own avatar format (R6 parts + accessory records carrying
verts/normals/uvs/faces/texture), so Blender renders them exactly like the cast's Roblox meshes.
Absolute Roblox space, studs: x right, y up, face toward -z.

    python tools/model_crush.py

Re-running replaces only the modelled pieces (ids >= 900000), so it is safe to repeat.
Note: rebuilding her with new_character.py drops these meshes - run this again afterwards.
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AV = os.path.join(ROOT, "assets", "avatars_classic", "my_crush")

PINK, PINK_RIB = (0xF4, 0xAA, 0xC1), (0xE7, 0x8D, 0xA9)
CREAM, CREAM_RIB = (0xFC, 0xF8, 0xF3), (0xEC, 0xE5, 0xDC)
HAIR, HAIR_HI = (0x4A, 0x2C, 0x1E), (0x7E, 0x52, 0x36)
WHITE, WHITE_SH = (0xFE, 0xFD, 0xFB), (0xE2, 0xDC, 0xD6)
GOLD, GOLD_SH = (0xE0, 0xAC, 0x4A), (0xA8, 0x76, 0x22)
SOLE = (0xCF, 0xCB, 0xC6)


# ---------------------------------------------------------------- textures
def rib_knit(size, base, rib, period=16, rows=200):
    """Vertical ribs with a soft knit-row shadow, like the reference sweater."""
    im = Image.new("RGB", (size, size), base)
    px = im.load()
    for x in range(size):
        k = 0.80 + 0.20 * (0.5 + 0.5 * math.cos(2 * math.pi * x / period))
        for y in range(size):
            row = 0.985 + 0.015 * math.cos(2 * math.pi * y / rows)
            n = ((x * 7 + y * 13) % 5 - 2) * 0.8
            px[x, y] = tuple(max(0, min(255, int(c * k * row + n))) for c in base)
    d = ImageDraw.Draw(im)
    for x in range(0, size, period):
        d.line([(x, 0), (x, size)], fill=rib, width=max(1, period // 10))
    return im


def hair_tex(size=512):
    im = Image.new("RGB", (size, size), HAIR)
    px = im.load()
    for x in range(size):
        w = 0.5 + 0.5 * math.sin(2 * math.pi * x / 9.0 + math.sin(x / 5.0))
        k = 0.52 + 0.62 * w
        for y in range(size):
            streak = 0.90 + 0.10 * math.sin(2 * math.pi * (y / 40.0 + x / 26.0))
            c = [HAIR[i] + (HAIR_HI[i] - HAIR[i]) * min(1.0, k) for i in range(3)]
            px[x, y] = tuple(max(0, min(255, int(v * streak))) for v in c)
    return im


def satin(size, base, shade):
    """Soft satin for bows: light gradient + a diagonal sheen."""
    im = Image.new("RGB", (size, size))
    px = im.load()
    for y in range(size):
        g = 0.88 + 0.14 * (1 - y / size)
        for x in range(size):
            s = 0.10 * math.exp(-((x / size - 0.35) ** 2) / 0.02)
            px[x, y] = tuple(int(base[i] * (g + s) + shade[i] * (1 - g - s) * 0.5) for i in range(3))
    return im


def gold_tex(size=128):
    im = Image.new("RGB", (size, size))
    d = ImageDraw.Draw(im)
    for y in range(size):
        k = 0.80 + 0.25 * math.sin(2 * math.pi * y / size)
        d.line([(0, y), (size, y)], fill=tuple(int(c * k) for c in GOLD))
    return im


def save(im, name):
    im.save(os.path.join(AV, name))
    return name


# ---------------------------------------------------------------- geometry
def superellipse(a, b, n, ang):
    c, s = math.cos(ang), math.sin(ang)
    return (a * math.copysign(abs(c) ** (2.0 / n), c), b * math.copysign(abs(s) ** (2.0 / n), s))


def surface(section, nu, nv, umul=1.0, vmul=1.0):
    """Quad grid from section(u, v) -> (x, y, z); seam duplicated so UVs stay clean."""
    verts, uvs, faces = [], [], []
    for i in range(nv + 1):
        v = i / nv
        for j in range(nu + 1):
            u = j / nu
            verts.append(section(u, v))
            uvs.append((u * umul, v * vmul))
    W = nu + 1
    for i in range(nv):
        for j in range(nu):
            a = i * W + j
            faces.append([a, a + 1, a + W + 1, a + W])
    return verts, uvs, faces


def path_tube(points, radii, nu=12, umul=1.0, vmul=1.0):
    """Round tube along a polyline (hair locks, necklace cord)."""
    P = [np.array(p, dtype=float) for p in points]
    frames, prev = [], np.array([0.0, 1.0, 0.0])
    for i in range(len(P)):
        t = P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]
        t /= np.linalg.norm(t) + 1e-9
        ref = prev if abs(np.dot(prev, t)) < 0.95 else np.array([1.0, 0.0, 0.0])
        a = np.cross(t, ref)
        a /= np.linalg.norm(a) + 1e-9
        b = np.cross(t, a)
        frames.append((a, b))
        prev = b

    def section(u, v):
        i = min(int(v * (len(P) - 1)), len(P) - 2)
        f = v * (len(P) - 1) - i
        p = P[i] * (1 - f) + P[i + 1] * f
        r = radii[i] * (1 - f) + radii[i + 1] * f
        a, b = frames[i]
        ang = 2 * math.pi * u
        return tuple(p + a * (math.cos(ang) * r) + b * (math.sin(ang) * r))

    return surface(section, nu, len(P) * 3, umul, vmul)


def normals_of(verts, faces):
    V = np.array(verts, dtype=float)
    N = np.zeros_like(V)
    for f in faces:
        p = V[f]
        n = np.zeros(3)
        for i in range(len(f)):
            n += np.cross(p[i], p[(i + 1) % len(f)])
        N[f] += n
    ln = np.linalg.norm(N, axis=1, keepdims=True)
    N = N / np.where(ln < 1e-12, 1, ln)
    return np.round(N, 4).tolist()


def extruded(points2d, depth):
    """Solid from a 2D silhouette (star, heart, bow): centroid fan + side walls."""
    m = len(points2d)
    cx = sum(p[0] for p in points2d) / m
    cy = sum(p[1] for p in points2d) / m
    verts = []
    for z in (-depth / 2, depth / 2):
        verts.append((cx, cy, z))
        verts += [(x, y, z) for x, y in points2d]
    faces = []
    for i in range(m):
        j = (i + 1) % m
        faces.append([0, 1 + i, 1 + j])                       # front
        faces.append([m + 1, m + 1 + j, m + 1 + i])           # back
        faces.append([1 + i, m + 1 + i, m + 1 + j, 1 + j])    # wall
    xs = [p[0] for p in points2d]
    ys = [p[1] for p in points2d]
    w = (max(xs) - min(xs)) or 1
    h = (max(ys) - min(ys)) or 1
    uvs = [(0.5, 0.5)]
    uvs += [((x - min(xs)) / w, (y - min(ys)) / h) for x, y in points2d]
    uvs += [(0.5, 0.5)]
    uvs += [((x - min(xs)) / w, (y - min(ys)) / h) for x, y in points2d]
    return verts, uvs, faces


def bow(w, h, depth):
    """Satin bow silhouette: two looped lobes around a knot, plus two tails."""
    lobe = [(0, h * 0.34)]
    for s in (1, -1):
        lobe += [(s * w * 0.20, h * 0.40), (s * w * 0.50, h * 0.46), (s * w * 0.52, h * 0.02),
                 (s * w * 0.34, -h * 0.16), (s * w * 0.10, -h * 0.20)]
        lobe.append((s * w * 0.02, -h * 0.26))
    ring = [(0, h * 0.34)] + lobe[1:]
    ring = [(0, h * 0.36)] + [p for p in ring[1:]]
    v, u, f = extruded(ring, depth)
    out = [list(v), list(u), [list(x) for x in f]]
    for s in (1, -1):
        tail = [(s * w * 0.06, -h * 0.10), (s * w * 0.24, -h * 0.12),
                (s * w * 0.32, -h * 0.80), (s * w * 0.16, -h * 0.92), (s * w * 0.10, -h * 0.62)]
        tv, tu, tf = extruded(tail, depth * 0.7)
        off = len(out[0])
        out[0] += tv
        out[1] += tu
        out[2] += [[k + off for k in face] for face in tf]
    return out


def star_poly(r, inner=0.44, points=5):
    return [(r * math.cos(math.pi / 2 + i * math.pi / points) * (1 if i % 2 == 0 else inner),
             r * math.sin(math.pi / 2 + i * math.pi / points) * (1 if i % 2 == 0 else inner))
            for i in range(points * 2)]


def heart_poly(r, n=28):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 17 * r, -y / 17 * r))
    return pts


def place(geo, fn):
    v, u, f = geo
    return ([fn(*p) for p in v], u, f)


# ---------------------------------------------------------------- pieces
def sweater():
    def section(u, v):
        y = -0.74 + 1.74 * v
        a = 1.075 + 0.02 * math.sin(math.pi * v)
        b = 0.615 + 0.02 * math.sin(math.pi * v)
        x, z = superellipse(a, b, 4.6, 2 * math.pi * u)
        return (x, y, z)
    return surface(section, 64, 14, umul=1.4, vmul=1.1)


def sleeve(sign):
    def section(u, v):
        y = -0.34 + 1.38 * v
        r = 0.60 + 0.05 * math.exp(-((y - 0.86) / 0.20) ** 2)
        x, z = superellipse(r, r, 4.0, 2 * math.pi * u)
        return (sign * 1.5 + x, y, z)
    return surface(section, 40, 12, umul=0.85, vmul=1.0)


def skirt():
    def section(u, v):
        y = -0.70 - 0.78 * v
        a = 1.00 + 0.26 * v
        b = 0.64 + 0.32 * v
        pleat = 1 + 0.055 * math.cos(16 * 2 * math.pi * u) * (0.25 + 0.75 * v)
        x, z = superellipse(a * pleat, b * pleat, 2.3, 2 * math.pi * u)
        return (x, y, z)
    return surface(section, 128, 10, umul=3.0, vmul=1.0)


def legwarmer(sign):
    def section(u, v):
        y = -2.08 - 0.80 * v
        r = 0.615 + 0.05 * math.exp(-((y + 2.10) / 0.09) ** 2) + 0.02 * (1 - v)
        x, z = superellipse(r, r, 4.0, 2 * math.pi * u)
        return (sign * 0.5 + x, y, z)
    return surface(section, 40, 14, umul=1.0, vmul=1.6)


def shoe(sign):
    def section(u, v):
        y = -2.86 - 0.22 * v
        x, z = superellipse(0.55 + 0.02 * v, 0.62 + 0.05 * v, 3.0, 2 * math.pi * u)
        return (sign * 0.5 + x, y, z - 0.07)
    return surface(section, 32, 5, umul=1.0, vmul=0.5)


def hair_mass():
    """Long wavy hair: dome over the head, fall past the shoulders, wavy hem."""
    def section(u, v):
        ang = math.radians(-142 + 284 * u)          # 0 = straight back (+z); face stays open
        hem = -0.22 + 0.11 * math.sin(5 * ang) + 0.05 * math.sin(9 * ang)
        y = 2.21 + (hem - 2.21) * v
        if y > 1.50:                                # dome over the skull
            r = 0.72 * math.sqrt(max(0.0, 1 - ((y - 1.50) / 0.72) ** 2))
        else:                                       # straight fall, wider at the ends
            r = 0.90 + 0.05 * math.sin(math.pi * (1.50 - y) / 1.1)
        wave = 1 + 0.045 * math.sin(9 * ang + 2.6 * v) * min(1.0, 2 * v)
        return (math.sin(ang) * 0.72 * r * wave, y, math.cos(ang) * 0.76 * r * wave)
    return surface(section, 96, 32, umul=3.6, vmul=2.4)


def fringe():
    def section(u, v):
        ang = math.radians(180 + (-42 + 84 * u))    # across the forehead, above the eyes
        part = 0.09 * math.exp(-((u - 0.5) / 0.10) ** 2)          # centre parting
        y = 2.14 - 0.20 * v - 0.03 * math.sin(7 * math.pi * u) + part * (1 - v)
        r = 0.645 + 0.03 * v
        return (math.sin(ang) * r * 1.03, y, math.cos(ang) * r)
    return surface(section, 48, 8, umul=1.5, vmul=0.9)


def front_hair(sign):
    """Long hair falling beside the face, over the shoulder and chest."""
    def section(u, v):
        x = sign * (0.66 + 0.36 * u) + 0.04 * math.sin(5 * math.pi * u + 2.4 * v)
        y = 1.92 - (0.95 + 1.05 * u) * v - 0.05 * math.sin(5 * math.pi * u + 3.0 * v)
        z = -0.48 - 0.14 * math.sin(math.pi * u) - 0.03 * math.cos(3 * math.pi * u)
        return (x, y, z)
    return surface(section, 36, 24, umul=1.6, vmul=2.0)


def fringe():
    def section(u, v):
        ang = math.radians(180 + (-42 + 84 * u))    # across the forehead, above the eyes
        part = 0.09 * math.exp(-((u - 0.5) / 0.10) ** 2)          # centre parting
        y = 2.14 - 0.20 * v - 0.03 * math.sin(7 * math.pi * u) + part * (1 - v)
        r = 0.645 + 0.03 * v
        return (math.sin(ang) * r * 1.03, y, math.cos(ang) * r)
    return surface(section, 48, 8, umul=1.5, vmul=0.9)


def front_hair(sign):
    """Long hair falling beside the face, over the shoulder and chest."""
    def section(u, v):
        x = sign * (0.66 + 0.36 * u) + 0.04 * math.sin(5 * math.pi * u + 2.4 * v)
        y = 1.92 - (0.95 + 1.05 * u) * v - 0.05 * math.sin(5 * math.pi * u + 3.0 * v)
        z = -0.48 - 0.14 * math.sin(math.pi * u) - 0.03 * math.cos(3 * math.pi * u)
        return (x, y, z)
    return surface(section, 36, 24, umul=1.6, vmul=2.0)


def lock(sign):
    pts = [(sign * 0.50, 1.98, -0.34), (sign * 0.72, 1.55, -0.44), (sign * 0.70, 1.10, -0.44),
           (sign * 0.76, 0.62, -0.34), (sign * 0.66, 0.22, -0.28)]
    return path_tube(pts, [0.19, 0.18, 0.16, 0.14, 0.08], nu=12, umul=1.0, vmul=2.0)


def main():
    avatar = json.load(open(os.path.join(AV, "avatar.json")))
    avatar["accessories"] = [a for a in avatar["accessories"] if a.get("id", 0) < 900000]

    tex = {
        "knit_pink.png": save(rib_knit(512, PINK, PINK_RIB, period=17), "knit_pink.png"),
        "knit_cream.png": save(rib_knit(512, CREAM, CREAM_RIB, period=13, rows=72), "knit_cream.png"),
        "pleat_white.png": save(rib_knit(512, WHITE, WHITE_SH, period=40, rows=220), "pleat_white.png"),
        "hair_brown.png": save(hair_tex(), "hair_brown.png"),
        "satin_white.png": save(satin(256, WHITE, WHITE_SH), "satin_white.png"),
        "gold.png": save(gold_tex(), "gold.png"),
        "sole.png": save(satin(128, SOLE, (0x9E, 0x9A, 0x96)), "sole.png"),
    }

    pieces = []
    add = lambda name, part, texture, geo: pieces.append((name, part, texture, geo))

    add("Sweater", "Torso", tex["knit_pink.png"], sweater())
    add("Skirt", "Torso", tex["pleat_white.png"], skirt())
    for s, side in ((-1, "Left"), (1, "Right")):
        add("Sleeve" + side, side + " Arm", tex["knit_pink.png"], sleeve(s))
        add("LegWarmer" + side, side + " Leg", tex["knit_cream.png"], legwarmer(s))
        add("Shoe" + side, side + " Leg", tex["sole.png"], shoe(s))
        add("LegBow" + side, side + " Leg", tex["satin_white.png"],
            place(bow(0.26, 0.20, 0.05), lambda x, y, z, s=s: (s * (1.12 + z), -2.22 + y, -x)))

    add("ChestBow", "Torso", tex["satin_white.png"],
        place(bow(0.52, 0.34, 0.08), lambda x, y, z: (x, 0.28 + y, -0.64 - z)))
    add("HairBow", "Head", tex["satin_white.png"],
        place(bow(0.80, 0.62, 0.10), lambda x, y, z: (x, 1.74 + y, 0.86 - z)))

    add("StarClipA", "Head", tex["satin_white.png"],
        place(extruded(star_poly(0.15), 0.05), lambda x, y, z: (x - 0.44, y + 1.86, z - 0.66)))
    add("StarClipB", "Head", tex["satin_white.png"],
        place(extruded(star_poly(0.11), 0.04), lambda x, y, z: (x - 0.24, y + 1.98, z - 0.68)))

    add("Necklace", "Torso", tex["gold.png"],
        path_tube([(-0.30, 0.96, -0.58), (-0.16, 0.82, -0.66), (0.0, 0.74, -0.68),
                   (0.16, 0.82, -0.66), (0.30, 0.96, -0.58)], [0.008] * 5, nu=6, umul=1, vmul=3))
    add("Heart", "Torso", tex["gold.png"],
        place(extruded(heart_poly(0.062), 0.028), lambda x, y, z: (x, y + 0.67, z - 0.695)))

    add("HairMass", "Head", tex["hair_brown.png"], hair_mass())
    add("HairFringe", "Head", tex["hair_brown.png"], fringe())
    for s, side in ((-1, "Left"), (1, "Right")):
        add("HairFront" + side, "Head", tex["hair_brown.png"], front_hair(s))

    for i, (name, part, texture, (verts, uvs, faces)) in enumerate(pieces):
        # accessory meshes live in the part's own frame (routed through the part object in Blender)
        cx, cy, cz = avatar["parts"][part]["center"]
        local = [(x - cx, y - cy, z - cz) for x, y, z in verts]
        avatar["accessories"].append(dict(
            id=900000 + i, name=name, part=part, texture=texture, tint=[1, 1, 1],
            verts=[[round(c, 4) for c in p] for p in local],
            normals=normals_of(verts, faces),
            uvs=[[round(a, 4), round(b, 4)] for a, b in uvs],
            faces=[list(f) for f in faces]))

    json.dump(avatar, open(os.path.join(AV, "avatar.json"), "w"))
    print("modelled %d pieces into %s" % (len(pieces), AV))
    for p in pieces:
        print("  %-14s -> %-10s %5d verts" % (p[0], p[1], len(p[3][0])))


if __name__ == "__main__":
    main()
