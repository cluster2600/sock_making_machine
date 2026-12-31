"""Illustrative Nissen assembly. Dimensions in this module are nominal millimetres."""
from collections import defaultdict
from math import cos, degrees, pi, radians, sin

import numpy as np
from pxr import Gf, UsdGeom, UsdShade, Sdf, Vt

ROOT = "/World/Machine"
TAU = 2 * pi
# Linear albedo, metallic, roughness.
FINISH = {
    "Enamel": ((.016, .118, .117), .43, .25),
    "Iron": ((.016, .037, .046), .56, .37),
    "Brass": ((.76, .42, .125), .78, .24),
    "Steel": ((.53, .62, .66), .82, .23),
    "Nickel": ((.215, .29, .32), .68, .32),
    "Porcelain": ((.83, .81, .70), .08, .33),
    "Red": ((.78, .058, .019), .05, .74),
    "Blue": ((.095, .19, .295), .02, .8),
    "Black": ((.012, .017, .021), .07, .63),
    "Amber": ((.97, .247, .027), .25, .31),
}


def _materials(stage):
    UsdGeom.Scope.Define(stage, ROOT + "/Looks")
    result = {}
    for name, (color, metal, rough) in FINISH.items():
        path = ROOT + "/Looks/" + name
        mat = UsdShade.Material.Define(stage, path)
        shader = UsdShade.Shader.Define(stage, path + "/Surface")
        shader.CreateIdAttr("UsdPreviewSurface")
        shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(rough)
        shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(metal)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
        result[name] = mat
    return result


def _basis(vector):
    z = np.array(vector, dtype=float)
    z /= np.linalg.norm(z)
    x = np.cross([0, 1, 0] if abs(z[1]) < .9 else [1, 0, 0], z)
    x /= np.linalg.norm(x)
    return np.array([x, np.cross(z, x), z])


def _polar(r, a, z):
    return r * cos(a), r * sin(a), z


def _slot(i):
    return pi + (i - .5) * TAU / 84


class _Parts:
    """Batch faces by rigid body and finish, preserving edges at material seams."""

    def __init__(self, stage, mats, path):
        self.stage, self.mats, self.path = stage, mats, path
        self.xf = UsdGeom.Xform.Define(stage, path)
        self.batches = defaultdict(list)

    def ring(self, mat, inner, outer, bottom, top, center=(0, 0, 0), bevel=1,
             n=96, basis=None, arc=None):
        # Revolve a chamfered cross-section. Solid caps use a single pole.
        b = min(bevel, (outer - inner) * .32, (top - bottom) * .32)
        section = [(outer-b, bottom), (outer, bottom+b), (outer, top-b), (outer-b, top)]
        if inner:
            section += [(inner+b, top), (inner, top-b), (inner, bottom+b), (inner+b, bottom)]
        angles = np.linspace(*arc, n + 1) if arc else np.arange(n) * TAU / n
        radius, height = np.array(section).T
        x, y = np.cos(angles)[:, None], np.sin(angles)[:, None]
        pts = np.stack((radius*x, radius*y, np.broadcast_to(height, (len(angles), len(radius)))), -1)
        m = len(radius)
        ids = np.arange(len(angles) * m).reshape(-1, m)
        left = ids[:n]
        right = np.roll(ids, -1, axis=0)[:n]
        faces = np.stack((left, right, np.roll(right, -1, 1), np.roll(left, -1, 1)), -1)
        if not inner:
            faces = faces[:, :-1]
        # Smooth only around the lathe axis, retaining crisp profile boundaries.
        dr, dz = (np.roll(section, -1, axis=0) - section).T[:, :faces.shape[1]]
        norm = np.hypot(dr, dz)
        nx, nz = dz / norm, -dr / norm
        normals = np.stack((nx*x, nx*y, np.broadcast_to(nz, (len(angles), len(nx)))), -1)
        normals = np.stack((normals[:n], np.roll(normals, -1, 0)[:n]), 2)[:, :, [0,1,1,0]]
        triangles = []
        if not inner:
            # Fans close the flat ends without any duplicated axis vertices.
            a = len(angles) * m
            triangles = [(a, r[0], l[0]) for l,r in zip(left,right)]
            triangles += [(a+1, l[-1], r[-1]) for l,r in zip(left,right)]
            pts = np.vstack((pts.reshape(-1,3), [0,0,bottom], [0,0,top]))
        if arc:
            for row in (ids[0], ids[-1, ::-1]):
                triangles.extend((row[0], row[j], row[j+1]) for j in range(1,m-1))
        pts = pts.reshape(-1,3)
        normals = normals.reshape(-1,3)
        if basis is not None:
            pts, normals = pts @ basis, normals @ basis
        self.batches[mat].append((pts + center, faces.reshape(-1,4), normals, triangles))

    def rod(self, mat, a, b, r, n=16):
        axis = np.subtract(b, a)
        self.ring(mat, 0, r, 0, np.linalg.norm(axis), a, min(.6,r*.22), n, _basis(axis))

    def block(self, mat, center, size, angle=0, bevel=1):
        x,y,z = np.array(size)/2
        k = min(bevel,x*.4,y*.4,z*.4)
        corners = np.array([(x-k,y), (-x+k,y), (-x,y-k), (-x,-y+k),
                            (-x+k,-y), (x-k,-y), (x,-y+k), (x,y-k)])
        ring = corners - np.sign(corners)*(.55*k)
        pts = np.vstack([np.column_stack((p,np.full(8,h))) for p,h in
                         [(ring,-z),(corners,-z+k),(corners,z-k),(ring,z)]])
        pts[:,:2] = pts[:,:2] @ [[cos(angle),sin(angle)],[-sin(angle),cos(angle)]]
        faces = [(i, j, j+8, i+8) for i in range(24) for j in [i+1 if i%8!=7 else i-7]]
        triangles = [(0,j+1,j) for j in range(1,7)] + [(24,24+j,25+j) for j in range(1,7)]
        self.batches[mat].append((pts + center, np.array(faces), None, triangles))

    def flush(self):
        def flat(points, faces):
            p = points[faces]
            n = np.cross(p[:,1]-p[:,0], p[:,2]-p[:,0])
            return np.repeat(n / np.linalg.norm(n,axis=1)[:,None], faces.shape[1], 0)
        for name, batches in self.batches.items():
            points, counts, indices, normals = [], [], [], []
            offset = 0
            for pts, quads, normal, tris in batches:
                points.append(pts)
                counts.extend([4]*len(quads))
                indices.append(quads.ravel() + offset)
                normals.append(normal if normal is not None else flat(pts,quads))
                if tris:
                    tri = np.array(tris)
                    counts.extend([3]*len(tri))
                    indices.append(tri.ravel()+offset)
                    normals.append(flat(pts,tri))
                offset += len(pts)
            vertices = np.array(np.vstack(points) * .001,dtype=np.float32)
            mesh = UsdGeom.Mesh.Define(self.stage, self.path + "/" + name)
            mesh.CreateSubdivisionSchemeAttr().Set(UsdGeom.Tokens.none)
            mesh.CreatePointsAttr().Set(Vt.Vec3fArray.FromNumpy(vertices))
            mesh.CreateFaceVertexCountsAttr().Set(counts)
            mesh.CreateFaceVertexIndicesAttr().Set(Vt.IntArray.FromNumpy(np.concatenate(indices).astype(np.int32)))
            mesh.CreateNormalsAttr().Set(Vt.Vec3fArray.FromNumpy(np.vstack(normals).astype(np.float32)))
            mesh.SetNormalsInterpolation(UsdGeom.Tokens.faceVarying)
            mesh.CreateExtentAttr().Set([Gf.Vec3f(*v.tolist()) for v in (vertices.min(0), vertices.max(0))])
            UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(self.mats[name])
        self.batches.clear()


def _fixed(p):
    # Open throat, stationary needle comb, stepped cast base.
    for mat,ri,ro,z,h in [
        ("Iron",55,96,-87,7), ("Enamel",55,100,-82,10), ("Brass",97,100,-77,2),
        ("Nickel",58,89,-72,5), ("Iron",55,71,-69,46), ("Steel",55,63,-24,12),
        ("Brass",55,63,-15,3), ("Nickel",69,73,-24,4)]:
        p.ring(mat,ri,ro,z,z+h)
    for i in range(1,85):
        a = _slot(i)+pi/84
        p.block("Nickel",_polar(66,a,-19),(7,2.85,14),a,.28)
    for i in range(18):
        a = TAU*i/18
        p.ring("Steel",0,2.3,0,2,_polar(94,a,-72),n=6)
    for side in (-1,1):
        x = 162 * side
        # Separate freestanding side posts leave the hanging sock visible.
        p.block("Iron",(x,12,-348),(58,162,15),bevel=5)
        p.block("Enamel",(x,12,-339),(47,116,8),bevel=3)
        for y in (-39,63):
            p.ring("Steel",0,5,-335,-332,(x,y,0),n=6)
        p.ring("Enamel",0,15,-337,-84,(x,10,0))
        p.ring("Iron",0,20,-142,-112,(x,10,0))
        for z in (-337,-315,-145,-114):
            p.ring("Brass",0,18,z,z+4,(x,10,0),n=48)
        p.block("Enamel",(side*127,10,-87),(107,46,18),bevel=4)
        p.rod("Nickel",(x,10,-142),(side*89,10,-92),6)
        p.block("Iron",(side*94,0,-57),(15,16,43))
        p.ring("Brass",0,4,-39,-35,(side*94,0,0),n=6)
        # Yarn cones on the rear outriggers.
        x = side*130
        p.rod("Iron",(side*158,10,-95),(x,111,-95),8)
        p.ring("Enamel",0,34,-91,-82,(x,111,0))
        p.ring("Brass",0,32,-82,-80,(x,111,0))
        p.ring("Porcelain",6,9,-80,33,(x,111,0),n=32)
        color = "Blue" if side<0 else "Red"
        for j in range(34):
            p.ring(color,8,30-.49*j,-80+3.1*j,-76.85+3.1*j,(x,111,0),.35,40)
        p.rod("Steel",(side*164,48,-92),(side*164,48,172),3)
        p.rod("Nickel",(side*164,48,172),(x,108,172),2.7)
        p.ring("Brass",2.5,6,169,175,(x,111,0),n=24)
        p.rod(color,(x,111,29),(x,111,172),.72)
        p.rod(color,(x,111,172),(side*66,28,171),.72)
        p.rod("Iron",(side*164,48,150),(side*68,28,171),3)
        for z in (23,144,166):
            p.ring("Brass",0,5,z,z+6,(side*164,48,0),n=24)
    # Tensioner bar and colour selector.
    p.block("Enamel",(0,34,171),(153,12,13),bevel=3)
    for x in (-66,-12,12,66):
        p.rod("Brass",(x,22,171),(x,29,171),6,32)
        p.rod("Steel",(x,20,171),(x,22,171),2)
    p.block("Iron",(0,17,166),(35,21,22),bevel=3)
    p.rod("Nickel",(0,16,168),(0,0,146),5)
    p.ring("Brass",1,5,141,149)
    # Motor, gearbox and cooling fins on the crank side.
    p.rod("Brass",(79,0,-57),(119,0,-57),7,32)
    p.block("Nickel",(117,0,-57),(25,49,49),bevel=5)
    p.block("Iron",(159,0,-57),(62,44,44),bevel=4)
    for x in range(134,188,6):
        p.block("Nickel",(x,0,-57),(2.6,47,47))
    p.block("Enamel",(196,0,-57),(15,45,46),bevel=4)
    for x in (111,123,195):
        for z in (-72,-42):
            p.rod("Steel",(x,-21,z),(x,-26,z),2.5,6)
    # Picker guidance rail, open at the back.
    for ri,ro,mat,z in [(94,106,"Enamel",-33),(99,103,"Brass",-27),(95,98,"Steel",-36)]:
        p.ring(mat,ri,ro,z,z+6,arc=(pi-.1,TAU+.1))


def _shell(p):
    p.ring("Iron",72,81,-65,-23,bevel=2)
    p.ring("Enamel",80,84,-60,-26,bevel=2)
    p.ring("Brass",78,85,-63,-59)
    p.ring("Brass",78,85,-28,-25)
    for i in range(72):
        a = TAU*i/72
        p.block("Nickel",_polar(84,a,-65),(6,4,5),a)
    for i in range(12):
        a = TAU*i/12
        p.rod("Brass",_polar(83,a,-42),_polar(85.5,a,-42),2.6,6)
    p.block("Amber",(0,85,-42),(14,4,21),bevel=2)
    p.block("Iron",(0,84,-11),(12,8,35))
    p.rod("Steel",(0,84,5),(0,72,5),2.6)
    p.ring("Brass",1.4,5,3,8,(0,70,0),n=24)


def _ribber(p):
    p.ring("Iron",9,54,0,5)
    p.ring("Brass",47,55,5,7)
    p.ring("Nickel",7,37,5,11)
    p.ring("Brass",5,11,11,16)
    p.ring("Steel",0,5,0,24)
    p.ring("Brass",0,7,30,35,n=6)


def _picker(p, jaw):
    p.block("Iron",(100,0,-24),(22,25,32),bevel=3)
    p.block("Enamel",(107,0,-1),(16,24,44),bevel=3)
    p.block("Amber",(116,0,0),(3,15,25))
    for y in (-8,8):
        p.rod("Steel",(102,y,-13),(102,y,26),2)
        p.rod("Brass",(114,y,-15),(118,y,-15),2.4,6)
    jaw.block("Nickel",(98,0,3),(30,12,10))
    jaw.block("Brass",(86,0,3),(6,11,12))
    for y in (-1.45,1.45):
        jaw.block("Steel",(82,y,0),(11,1.5,8),bevel=.3)


def _keys(op, values):
    """Keep both endpoints of each dwell, avoiding repeated keys on the 84 needles."""
    for i, value in enumerate(values):
        if not i or i == len(values)-1 or values[i-1] != value or values[i+1] != value:
            op.Set(value, i)


def build(stage, frames):
    UsdGeom.Xform.Define(stage, ROOT)
    mats = _materials(stage)

    def part(name):
        return _Parts(stage, mats, ROOT + "/" + name)

    frame = part("Stand")
    _fixed(frame)
    frame.rod("Nickel",(0,113,-92),(0,113,74),5)
    frame.rod("Enamel",(-129,111,-95),(129,111,-95),6)
    frame.flush()
    shell = part("CamShell")
    _shell(shell)
    shell.flush()
    _keys(shell.xf.AddRotateZOp(), [-float(f["cam"]) for f in frames])
    # An index stripe makes the schematic gear rotation visible.
    hub = part("Drive")
    hub.rod("Brass",(90,0,0),(103,0,0),10,40)
    hub.block("Amber",(97,-9,0),(9,3,4))
    hub.flush()
    hub.xf.AddTranslateOp().Set(Gf.Vec3d(0,0,-.057))
    _keys(hub.xf.AddRotateXOp(), [float(f["cam"]) for f in frames])

    # The radial guide and strand turn with the shell, not with the needle bed.
    for color in ("Blue","Red"):
        thread = part("CamShell/" + color + "Feed")
        thread.rod(color,(0,0,146),(0,70,5),1.06,10)
        thread.rod(color,(0,70,5),(0,65,-1),.91,10)
        thread.flush()
        _keys(thread.xf.CreateVisibilityAttr(), [
            "inherited" if f["yarn"] == color.lower() else "invisible" for f in frames])
    slider = part("Selector")
    slider.block("Brass",(0,4,165),(20,7,13))
    for x, mat in ((-5,"Blue"), (5,"Red")):
        slider.rod(mat,(x,-1,165),(x,2,165),3)
    slider.flush()
    _keys(slider.xf.AddTranslateOp(), [
        Gf.Vec3d(.005 if f["yarn"] == "blue" else -.005,0,0) for f in frames])

    roller = part("Dancer")
    roller.block("Iron",(0,31,0),(90,6,6))
    travel = [119 + 34 * f["tension"] for f in frames]
    for side,color in ((-1,"Blue"),(1,"Red")):
        x = side * 39
        roller.rod("Nickel",(x,20,0),(x,31,0),6.3,28)
        roller.rod("Brass",(x,18,0),(x,21,0),4.5,24)
        for end in (-1, 1):
            yarn = part("Dancer" + color + ("In" if end<0 else "Out"))
            yarn.rod(color,(0,0,0),(0,0,1),.73,10)
            yarn.flush()
            op = yarn.xf.AddTransformOp()
            for i, h in enumerate(travel):
                a = np.array((x + end*27,23,171))
                b = np.array((x + end*4,23,h-4))
                axis = b - a
                m = np.eye(4)
                m[:3,:3] = _basis(axis)
                m[2,:3] = axis
                m[3,:3] = a*.001
                op.Set(Gf.Matrix4d(m.tolist()),i)
    roller.flush()
    _keys(roller.xf.AddTranslateOp(), [Gf.Vec3d(0,0,h*.001) for h in travel])

    rib = part("Ribber")
    _ribber(rib)
    face = part("Ribber/FrontNeedles")
    for i in range(42):
        a = _slot(2*i+1)
        (face if i < 21 else rib).block("Steel",_polar(48,a,7),(24,1.6,2),a)
    face.flush()
    rib.flush()
    park = [max(0,1-f["ribber"]/.6) for f in frames]
    _keys(rib.xf.AddTranslateOp(), [
        Gf.Vec3d(0,.107*max(0,(u-.45)/.55),.009+.041*min(1,u/.45)) for u in park])
    arm = part("RibberSupport")
    arm.block("Enamel",(0,-56,25),(14,126,10),bevel=3)
    arm.flush()
    arm_mount = part("RibberSocket")
    arm_mount.ring("Nickel",0,10,16,33)
    arm_mount.flush()
    for body in (arm,arm_mount):
        _keys(body.xf.AddTranslateOp(), [
            Gf.Vec3d(0,.113,.009+.041*min(1,u/.45)) for u in park])
    _keys(arm.xf.AddScaleOp(), [
        Gf.Vec3f(1,1-107/113*max(0,(u-.45)/.55),1) for u in park])
    _keys(face.xf.AddScaleOp(), [
        Gf.Vec3f(1,1,1) if f["ribber"]>.8 else Gf.Vec3f(.81,.81,1) for f in frames])
    carriage, jaw = part("Picker"), part("Picker/Jaw")
    _picker(carriage,jaw)
    carriage.flush()
    jaw.flush()
    _keys(carriage.xf.AddRotateZOp(), [
        degrees(_slot(f["pick"])) if f["pick"] else 357.0 for f in frames])
    _keys(jaw.xf.AddTranslateOp(), [
        Gf.Vec3d(-.013*f["reach"],0,-.004+.013*f["lift"]) for f in frames])

    # One shared needle shape. The phased dip visualises stitch formation only.
    needles = ROOT + "/Needles"
    UsdGeom.Xform.Define(stage, needles)
    for i in range(1,85):
        path = needles + "/N%02d" % i
        xf = UsdGeom.Xform.Define(stage,path)
        if i == 1:
            needle = _Parts(stage,mats,path+"/Hook")
            needle.rod("Steel",(65,0,-29),(65,0,-1.5),.78,10)
            needle.rod("Steel",(65,0,-1.5),(64,0,-.5),.57,10)
            needle.rod("Steel",(64,0,-.5),(63,0,-1.8),.53,10)
            needle.rod("Nickel",(63,0,-1.8),(64.7,0,-5.5),.33,8)
            needle.flush()
        else:
            hook = UsdGeom.Xform.Define(stage,path+"/Hook").GetPrim()
            hook.GetReferences().AddInternalReference(needles+"/N01/Hook")
            hook.SetInstanceable(True)
        a = _slot(i)
        move = xf.AddTranslateOp()
        xf.AddRotateZOp().Set(degrees(a))
        values = []
        for f in frames:
            lift = f["lift"] if f["pick"] == i else int(i in f["held"])
            phase = max(0,(cos(a + radians(f["cam"]) - pi/2) - .94) / .06)
            z = .013 * lift - .005 * phase * phase * (1-lift)
            values.append(Gf.Vec3d(0,0,z))
        _keys(move,values)
