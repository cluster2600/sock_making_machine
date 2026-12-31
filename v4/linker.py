"""Illustrative toe linker cutaway. Internal dimensions in mm, scene in metres."""
from math import cos, degrees, pi, sin

import numpy as np
from pxr import Gf, UsdGeom, UsdShade, Sdf

import machine
from machine import _keys, _polar, _slot


ROOT = "/World/Linker"
SHOTS = {
    "dock": ((.568, -.215, .344), (.55, 0, -.005), .232),
    "fold": ((.651, -.288, .208), (.55, 0, .014), .236),
    "link": ((.565, -.247, .307), (.55, -.029, .009), .201),
    "lock": ((.743, -.150, .174), (.613, -.016, .007), .103),
    "eject": ((.553, -.196, .342), (.55, -.033, .002), .200),
}


def _thread(body, name, path, radius, axis):
    """Sweep a soft round yarn along a polyline with a stable transverse reference."""
    points = np.array(path)
    tangent = np.gradient(points, axis=0)
    side = np.cross(tangent, axis)
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(tangent, side)
    up /= np.linalg.norm(up, axis=1, keepdims=True)
    angle = np.arange(10) * (pi / 5)
    normals = side[:, None] * np.cos(angle)[:, None] + up[:, None] * np.sin(angle)[:, None]
    vertices = points[:, None] + radius * normals
    i = np.arange(10 * (len(points) - 1)).reshape(-1, 10)
    j = np.roll(i, -1, axis=1)
    faces = np.stack((i, j, j + 10, i + 10), -1).reshape(-1, 4)
    face_normals = normals.reshape(-1, 3)[faces].reshape(-1, 3)
    body.batches[name].append((vertices.reshape(-1, 3), faces, face_normals, []))


def _carrier(body, front):
    lo = pi if front else 0
    arc = (lo + .014, lo + pi - .014)
    for metal, ri, ro, bottom, top in [
        ("Enamel", 41, 57, -10, -4), ("Brass", 39, 42, -9, -5),
        ("Nickel", 54, 59, -7, -3), ("Brass" if front else "Steel", 43, 45, -10.5, -3.5)
    ]:
        body.ring(metal, ri, ro, bottom, top, bevel=.5, arc=arc)
    for n in range(1, 43):
        angle = _slot(n if front else 85 - n)
        if n % 6 == 3:
            body.ring("Brass", 0, 2.5, -11, -3.3, _polar(49, angle, 0), n=24)
            body.ring("Iron", 0, 1.2, -11.1, -3.2, _polar(49, angle, 0), n=6)
        body.block("Steel", _polar(60, angle, -4.1), (11, 1.4, 1.4), angle, .22)
        hook = [_polar(r, angle, h) for r, h in
                [(64, -4.1), (65, -3.7), (65.4, -2.5), (65, -1.3), (64.2, -1), (63.8, -1.6)]]
        _thread(body, "Steel", hook, .49, (-sin(angle), cos(angle), 0))
        loop = [_polar(66.7 + 4.5 * cos(t), angle + .023 * sin(t), -2.2 - .4 * cos(t))
                for t in np.linspace(0, 2 * pi, 25)]
        _thread(body, "Red", loop, .62, (0, 0, 1))
    body.flush()


def _base(body):
    for mat, ri, ro, low, high in [
        ("Iron", 0, 85, -28, -22), ("Enamel", 0, 80, -22, -19),
        ("Brass", 80, 82, -22, -19), ("Nickel", 75, 76, -19, -18),
        ("Iron", 0, 21, -19, -17), ("Brass", 15, 17, -17, -16)
    ]:
        body.ring(mat, ri, ro, low, high, n=160)
    body.ring("Iron", 42, 54, -19, -10, arc=(pi + .15, 2 * pi - .15))
    for sign in (-1, 1):
        body.block("Enamel", (sign * 34, 0, -11), (8, 17, 19), bevel=2)
        body.rod("Steel", (sign * 30, 0, 0), (sign * 58, 0, 0), 2.1)
        body.rod("Brass", (sign * 32, 0, 0), (sign * 39, 0, 0), 4.7, 32)
        body.rod("Nickel", (sign * 45, 0, 0), (sign * 55, 0, 0), 4.5, 32)
    for i in range(84):
        a = _slot(i)
        body.block("Brass" if i % 7 == 0 else "Steel", _polar(78, a, -19),
                   (3 if i % 7 == 0 else 1.6, .65, .55), a, .1)
    body.flush()


def _head(arm, shuttle):
    arm.ring("Iron", 0, 10, 15, 66, (36, 0, 0), n=48)
    arm.ring("Brass", 0, 11, 35, 38, (36, 0, 0), n=48)
    arm.block("Enamel", (49, 0, 26), (43, 16, 14), bevel=3)
    arm.block("Brass", (51, 0, 33), (36, 3, 1.2))
    arm.ring("Nickel", 0, 5.6, 15, 35, (68.4, 0, 0), n=32)
    arm.ring("Brass", 0, 4.6, 13, 16, (68.4, 0, 0), n=32)
    arm.ring("Porcelain", 1, 3, 35, 38, (68.4, 0, 0), n=24)
    arm.rod("Red", (68.4, 0, 37), (38, 0, 67), .52)
    arm.flush()
    shuttle.rod("Steel", (68.4, 0, -5), (68.4, 0, 16), .57)
    shuttle.rod("Brass", (68.4, 0, 4), (68.4, 0, 10), 2.35)
    shuttle.rod("Red", (69, 0, -4), (69, 0, 6), .39)
    shuttle.flush()


def build(stage, frames):
    root = UsdGeom.Xform.Define(stage, ROOT)
    root.AddTranslateOp().Set(Gf.Vec3d(.55, 0, 0))
    _keys(root.CreateVisibilityAttr(), [
        "inherited" if f["chapter"] in SHOTS else "invisible" for f in frames])
    mats = machine._materials(stage)
    yarn = UsdShade.Material.Define(stage, ROOT + "/SeamYarn")
    shader = UsdShade.Shader.Define(stage, ROOT + "/SeamYarn/Surface")
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set((.99, .017, .007))
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(.76)
    yarn.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    mats["Scarlet"] = yarn

    def part(name):
        return machine._Parts(stage, mats, ROOT + "/" + name)

    _base(part("Bed"))
    _carrier(part("Front"), True)
    back = part("Back")
    _carrier(back, False)
    _keys(back.xf.AddRotateXOp(), [180.0 * f["fold"] for f in frames])

    # Each stitch dives through both loop eyes, returning around their outside edges.
    for n in range(1, 43):
        piece = part("Pair%02d_%02d" % (n, 85 - n))
        a = _slot(n)
        path = [_polar(r, a + d * pi / 84, z) for d, r, z in [
            (-1, 72.3, 0), (-.83, 72.1, 2.4), (-.6, 70.7, 3.9), (-.23, 69, 3.7),
            (0, 68.4, 2), (0, 68.4, -2), (.23, 69, -3.7), (.6, 70.7, -3.9),
            (.83, 72.1, -2.4), (1, 72.3, 0)]]
        _thread(piece, "Scarlet", path, .85, (-sin(a), cos(a), 0))
        piece.flush()
        _keys(piece.xf.CreateVisibilityAttr(), [
            "inherited" if f["linked"] >= n else "invisible" for f in frames])

    tail = part("TailLock")
    knot = [(72.2 + 1.45 * cos(t), -.35 + .22 * t, 1.45 * sin(t))
            for t in np.linspace(0, 6 * pi, 55)]
    _thread(tail, "Scarlet", knot + [(74, 5, 0), (76, 8, 1)], .74, (0, 1, 0))
    tail.flush()
    _keys(tail.xf.CreateVisibilityAttr(), [
        "inherited" if f["lock"] > 0 else "invisible" for f in frames])
    _keys(tail.xf.AddScaleOp(), [Gf.Vec3f(1, max(.01, f["lock"]), 1) for f in frames])

    arm, shuttle = part("LinkHead"), part("LinkHead/Shuttle")
    _head(arm, shuttle)
    _keys(arm.xf.CreateVisibilityAttr(), [
        "inherited" if f["chapter"] in ("link", "lock") else "invisible" for f in frames])
    _keys(arm.xf.AddTranslateOp(), [
        Gf.Vec3d(0, 0, .1 * max(0, 2 * f["lock"] - 1)) for f in frames])
    travel = arm.xf.AddRotateZOp()
    punch = shuttle.xf.AddTranslateOp()
    travel.Set(degrees(_slot(1)), 0)
    punch.Set(Gf.Vec3d(0, 0, .010), 0)
    for i, f in enumerate(frames):
        if i and f["linked"] > frames[i - 1]["linked"]:
            # Subframes retain the stroke even when the edit advances one pair per frame.
            travel.Set(degrees(_slot(f["linked"])), i - .35)
            travel.Set(degrees(_slot(f["linked"])), i + .35)
            for t, z in [(-.35, .010), (0, 0), (.35, .010)]:
                punch.Set(Gf.Vec3d(0, 0, z), i + t)
