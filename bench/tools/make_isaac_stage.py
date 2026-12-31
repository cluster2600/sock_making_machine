#!/usr/bin/env python3
"""Generate bench.usda (meters, Z-up) from FreeCAD assembly STLs for Isaac.

Local, deterministic: reads meshes/<part>.stl (assembly coords, mm) from the
gemateg job folder (or --meshes dir), writes bench.usda with one Mesh prim
per part under /World/Parts, materials, ground, lights and 3 cameras.
Every part gets an authored xformOp:translate (identity at build pose);
kit_run.py animates the moving prims per twin_poses.json.
Validated locally with pxr (stage opens, prim count, bbox, camera aim).
"""
import argparse, math, os, re, sys
from collections import defaultdict

COLORS = [  # (regex prefix, diffuse RGB 0..1, material name)
    ("base_plate", (0.55, 0.60, 0.58), "Grey"),
    ("needle_block", (0.30, 0.42, 0.52), "BlockBlue"),
    ("comb_", (0.45, 0.62, 0.72), "CombBlue"),
    ("spring_bar", (0.75, 0.60, 0.25), "Brass"),
    ("jaw_", (0.16, 0.45, 0.42), "Teal"),
    ("finger_", (0.85, 0.45, 0.18), "Orange"),
    ("carriage", (0.16, 0.45, 0.42), "Teal"),
    ("radial_plate", (0.50, 0.50, 0.50), "SteelGrey"),
    ("rod_block", (0.50, 0.50, 0.50), "SteelGrey"),
    ("rod_", (0.65, 0.67, 0.70), "RodSteel"),
    ("lift_knob", (0.18, 0.18, 0.18), "Black"),
    ("yarn_arm", (0.62, 0.22, 0.16), "Red"),
    ("camera_", (0.38, 0.42, 0.55), "Slate"),
    ("phone_clamp", (0.38, 0.42, 0.55), "Slate"),
    ("indicator", (0.75, 0.60, 0.25), "Brass"),
    ("gauge_adapter", (0.16, 0.45, 0.42), "Teal"),
    ("needle_", (0.72, 0.20, 0.15), "NeedleRed"),
    ("pin", (0.75, 0.60, 0.25), "Brass"),
]
def material_for(name):
    for pat, rgb, mat in COLORS:
        if name.startswith(pat):
            return mat, rgb
    return "SteelGrey", (0.5, 0.5, 0.5)

def read_stl_ascii(path):
    verts, faces, cur = [], [], []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line.startswith("vertex "):
                _, x, y, z = line.split()
                cur.append((float(x), float(y), float(z)))
                if len(cur) == 3:
                    faces.append(tuple(cur)); cur = []
    return faces

def dedupe(faces):
    index, points, fidx = {}, [], []
    for tri in faces:
        idx = []
        for v in tri:
            key = tuple(round(c, 4) for c in v)
            if key not in index:
                index[key] = len(points); points.append(v)
            idx.append(index[key])
        fidx.extend(idx)
    return points, fidx

def vertex_normals(points, fidx):
    n = [[0.0, 0.0, 0.0] for _ in points]
    for i in range(0, len(fidx), 3):
        a, b, c = (points[fidx[i]], points[fidx[i+1]], points[fidx[i+2]])
        u = [b[k]-a[k] for k in range(3)]; v = [c[k]-a[k] for k in range(3)]
        w = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]]
        for j in (fidx[i], fidx[i+1], fidx[i+2]):
            for k in range(3): n[j][k] += w[k]
    out = []
    for x, y, z in n:
        l = math.sqrt(x*x+y*y+z*z) or 1.0
        out.append((x/l, y/l, z/l))
    return out

def look_matrix(eye, target, up=(0.0, 0.0, 1.0)):
    def sub(a, b): return [a[k]-b[k] for k in range(3)]
    def norm(v):
        l = math.sqrt(sum(c*c for c in v)) or 1.0
        return [c/l for c in v]
    def cross(a, b): return [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]]
    zaxis = norm(sub(eye, target))          # camera looks down -Z
    xaxis = norm(cross(up, zaxis))
    yaxis = cross(zaxis, xaxis)
    return xaxis + [0.0] + yaxis + [0.0] + zaxis + [0.0] + list(eye) + [1.0]

def fmt(v):
    return ", ".join("%.6g" % c for c in v)

def fmt_matrix(flat16):
    rows = [flat16[i:i+4] for i in range(0, 16, 4)]
    return "(" + ", ".join("(%s)" % fmt(r) for r in rows) + ")"

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meshes", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    files = sorted(f for f in os.listdir(a.meshes) if f.endswith(".stl"))
    assert files, "no STLs in " + a.meshes
    parts = {}
    for fn in files:
        name = fn[:-4]
        faces = read_stl_ascii(os.path.join(a.meshes, fn))
        pts, fidx = dedupe(faces)
        parts[name] = (pts, fidx, vertex_normals(pts, fidx))
    mats = {}
    for name in parts:
        m, rgb = material_for(name); mats[m] = rgb
    mats.setdefault("GroundGrey", (0.45, 0.47, 0.45))
    L = []
    L += ['#usda 1.0', '(', '    defaultPrim = "World"', '    metersPerUnit = 1',
          '    upAxis = "Z"', ')', '',
          'def Xform "World" (', '    kind = "assembly"', ')', '{',
          '    def Scope "Looks" {']
    for mname, rgb in sorted(mats.items()):
        L += ['        def Material "%s" {' % mname,
              '            token outputs:surface.connect = </World/Looks/%s/%sShader.outputs:surface>' % (mname, mname),
              '            def Shader "%sShader" {' % mname,
              '                uniform token info:id = "UsdPreviewSurface"',
              '                color3f inputs:diffuseColor = (%s)' % fmt(rgb),
              '                float inputs:roughness = 0.55',
              '                token outputs:surface',
              '            }', '        }']
    L += ['    }', '    def Xform "Parts" {']
    for name in sorted(parts):
        pts, fidx, nrm = parts[name]
        mname, _ = material_for(name)
        lo = [min(p[k] for p in pts) / 1000.0 for k in range(3)]
        hi = [max(p[k] for p in pts) / 1000.0 for k in range(3)]
        L += ['        def Mesh "%s" {' % name,
              '            rel material:binding = </World/Looks/%s>' % mname,
              '            float3[] extent = [(%s), (%s)]' % (fmt(lo), fmt(hi)),
              '            bool doubleSided = true',
              '            float3[] points = [%s]' % ", ".join("(%s)" % fmt([c/1000.0 for c in p]) for p in pts),
              '            int[] faceVertexCounts = [%s]' % ", ".join(["3"]* (len(fidx)//3)),
              '            int[] faceVertexIndices = [%s]' % ", ".join(map(str, fidx)),
              '            normal3f[] normals = [%s]' % ", ".join("(%s)" % fmt(n) for n in nrm),
              '            uniform token subdivisionScheme = "none"',
              '            double3 xformOp:translate = (0, 0, 0)',
              '            uniform token[] xformOpOrder = ["xformOp:translate"]',
              '        }']
    L += ['    }']
    # ground
    g = 0.6
    L += ['    def Mesh "Ground" {',
          '        rel material:binding = </World/Looks/GroundGrey>',
          '        float3[] points = [(-%s, -%s, 0), (%s, -%s, 0), (%s, %s, 0), (-%s, %s, 0)]' % (g, g, g, g, g, g, g, g),
          '        float3[] extent = [(-%s, -%s, 0), (%s, %s, 0)]' % (g, g, g, g),
          '        bool doubleSided = true',
          '        normal3f[] normals = [(0, 0, 1), (0, 0, 1), (0, 0, 1), (0, 0, 1)]',
          '        int[] faceVertexCounts = [4]',
          '        int[] faceVertexIndices = [0, 1, 2, 3]',
          '        uniform token subdivisionScheme = "none"',
          '    }']
    # lights
    L += ['    def DistantLight "KeyLight" {',
          '        float inputs:intensity = 1600',
          '        matrix4d xformOp:transform = %s' % fmt_matrix(look_matrix((0.2,-0.15,0.35),(0,0,0.03))),
          '        uniform token[] xformOpOrder = ["xformOp:transform"]',
          '    }',
          '    def DomeLight "Fill" {', '        float inputs:intensity = 650', '    }']
    # cameras (aperture/focal in mm)
    cams = {
        "Iso": ((0.235, -0.265, 0.195), (0.0, -0.005, 0.030), 35),
        "Front": ((0.0, -0.35, 0.05), (0.0, 0.0, 0.038), 35),
        "GripClose": ((0.078, -0.118, 0.088), (0.0, -0.008, 0.032), 40),
    }
    L += ['    def Xform "Cameras" {']
    for cname, (eye, tgt, focal) in cams.items():
        L += ['        def Camera "%s" {' % cname,
              '            float2 clippingRange = (0.01, 100)',
              '            float focalLength = %s' % focal,
              '            float horizontalAperture = 36',
              '            float verticalAperture = 24',
              '            matrix4d xformOp:transform = %s' % fmt_matrix(look_matrix(eye, tgt)),
              '            uniform token[] xformOpOrder = ["xformOp:transform"]',
              '        }']
    L += ['    }', '}']
    with open(a.out, "w") as f:
        f.write("\n".join(L) + "\n")
    tot = sum(len(p[1])//3 for p in parts.values())
    print("usda parts=%d faces=%d bytes=%d -> %s" % (len(parts), tot, os.path.getsize(a.out), a.out))

if __name__ == "__main__":
    main()
