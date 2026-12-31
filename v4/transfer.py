"""Enlarged single-stitch transfer cutaway, separate from the full machine."""
from math import cos, pi, sin

import numpy as np
from pxr import Gf, UsdGeom, UsdShade, Vt

import machine

SHOTS = {"transfer": ((-.680, -.226, .119), (-.55, 0, 0), .160)}
ROOT = "/World/Transfer"


def _hook(part, x, y, z, horizontal):
    """The local positive axis points from the shank to the hook crown."""
    def point(u, v):
        return (x+u,y,z+v) if horizontal else (x+v,y,z+u)

    part.rod("Steel",point(-88,0),point(5,0),1.62,24)
    curve = [point(5+3.2*sin(a),3.2*(cos(a)-1)) for a in np.linspace(0,pi,13)]
    for a,b in zip(curve,curve[1:]):
        part.rod("Steel",a,b,1.23)
    part.rod("Steel",point(5,-6.4),point(3,-6.15),1.14)
    part.rod("Nickel",point(-7,0),point(-1.7,-5.1),.81)
    a,b,c = point(-7,0)
    part.rod("Brass",(a,b-1.83,c),(a,b+1.83,c),1.17)


def _station(p):
    # Ground, dial and cylinder needle slots are cut away on the camera side.
    p.block("Enamel",(-70,17,14),(45,88,26),bevel=3)
    p.block("Brass",(-48,17,14),(4,88,24))
    p.block("Enamel",(15,17,-53),(31,88,47),bevel=3)
    p.block("Brass",(15,17,-30),(29,88,4))
    for y in (-22,0,22,44):
        p.block("Nickel",(-53,y,16),(21,16,15),bevel=1.8)
        p.block("Iron",(-42,y,16),(2,9,9))
        p.block("Nickel",(14,y,-32),(16,16,22),bevel=1.8)
        p.block("Iron",(14,y,-21),(10,10,2))
        if y:
            _hook(p,-40 if y<0 else -34,y,16,True)
            _hook(p,14,y,-14,False)
    for z in (-43,-61):
        p.rod("Brass",(15,-27,z),(15,-30,z),5,6)
        p.rod("Nickel",(15,-30,z),(15,-31,z),2.7,6)
    for x in (-57,-79):
        p.rod("Brass",(x,-27,14),(x,-30,14),4,6)
        p.rod("Nickel",(x,-30,14),(x,-31,14),2.3,6)


def _tool(p):
    # A J-shaped brass crook cups the crown of the live stitch.
    path = [(3,9),(3,-1),(2.6,-2.3),(1.5,-3.2),(0,-3.5),(-1.7,-3),(-3,-1.1)]
    for a,b in zip(path,path[1:]):
        p.rod("Brass",(a[0],0,a[1]),(b[0],0,b[1]),1.1)
    p.rod("Brass",(3,0,8),(9,0,14),1.65)
    p.rod("Nickel",(9,0,14),(20,0,25),3.4)
    p.rod("Brass",(14,0,19),(18,0,23),5.2,32)
    p.rod("Red",(17,0,22),(51,0,56),6.4,32)
    for i in (19,23,45,48):
        p.rod("Brass",(i,0,i+5),(i+1,0,i+6),6.8,32)
    p.rod("Steel",(51,0,56),(102,0,107),4.7)


def _loop(stage, blue):
    """Sweep a round yarn section continuously from one leg to the other."""
    mesh = UsdGeom.Mesh.Define(stage, ROOT+"/LiveStitch")
    mesh.CreateSubdivisionSchemeAttr().Set(UsdGeom.Tokens.none)
    mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(blue)
    angles = np.linspace(-2.42, 2.42, 49)[:,None]
    leg = np.linspace(0,1,23)[1:,None]
    theta = np.arange(12)*pi/6
    ids = np.arange((len(angles)+2*len(leg))*len(theta)).reshape(-1,len(theta))
    a, b = ids[:-1], ids[1:]
    indices = np.stack((a,np.roll(a,-1,1),np.roll(b,-1,1),b),-1)
    mesh.CreateFaceVertexCountsAttr().Set([4]*a.size)
    mesh.CreateFaceVertexIndicesAttr().Set(indices.ravel().tolist())
    points, normals, extent = mesh.CreatePointsAttr(), mesh.CreateNormalsAttr(), mesh.CreateExtentAttr()

    def unit(v):
        return v / np.linalg.norm(v,axis=1,keepdims=True)

    def pose(t, center, radial):
        arc = center + 11*np.cos(angles)*radial + np.sin(angles)*[0,12,0]
        ends = []
        for sign, start in ((-1,arc[0]),(1,arc[-1])):
            anchor = np.array([-13,sign*11,-87])
            control = start - 7*radial - np.array([0,sign*6,0])
            ends.append((1-leg)**2*start + 2*leg*(1-leg)*control + leg**2*anchor)
        line = np.vstack((ends[0][::-1],arc,ends[1]))
        tangent = unit(np.gradient(line,axis=0))
        ref = np.array([radial[2],0,-radial[0]])
        # Parallel transport keeps the section continuous through the bend.
        u = []
        for axis in tangent:
            ref = ref - np.dot(axis,ref)*axis
            if np.linalg.norm(ref) < 1e-6:
                ref = np.cross(axis,[0,1,0])
            ref /= np.linalg.norm(ref)
            u.append(ref)
        v = np.cross(tangent,u)
        n = np.cos(theta)[:,None]*np.array(u)[:,None,:] + np.sin(theta)[:,None]*v[:,None,:]
        vertices = ((line[:,None,:]+1.68*n)*.001).reshape(-1,3).astype(np.float32)
        points.Set(Vt.Vec3fArray.FromNumpy(vertices),t)
        normals.Set(Vt.Vec3fArray.FromNumpy(n.reshape(-1,3).astype(np.float32)),t)
        extent.Set([Gf.Vec3f(*x.tolist()) for x in (vertices.min(0),vertices.max(0))],t)
    return pose


def _ease(x):
    x = min(1,max(0,x))
    return x*x*(3-2*x)


def build(stage, frames):
    station = UsdGeom.Xform.Define(stage, ROOT)
    station.AddTranslateOp().Set(Gf.Vec3d(-.55,0,0))
    visible = station.CreateVisibilityAttr()
    visible.Set("invisible")
    mats = {name: UsdShade.Material.Get(stage,machine.ROOT+"/Looks/"+name)
            for name in machine.FINISH}
    if not all(mats.values()):
        mats = machine._materials(stage)
    base, dial, cylinder, tool = [machine._Parts(stage,mats,ROOT+"/"+name)
                                  for name in ("Guides","Dial","Cylinder","Shuttle")]
    _station(base)
    _hook(dial,-20,0,16,True)
    _hook(cylinder,14,0,1,False)
    _tool(tool)
    for part in (base,dial,cylinder,tool):
        part.flush()
    dial_op, cylinder_op, tool_op = [p.xf.AddTranslateOp() for p in (dial,cylinder,tool)]
    loop = _loop(stage,mats["Blue"])
    active = False
    for t,f in enumerate(frames):
        direction = f["direction"]
        show = direction in ("C>D","D>C") and 1 <= f["slot"] <= 84
        if t == 0 or show != active:
            visible.Set("inherited" if show else "invisible",t)
            active = show
        if not show:
            continue
        # The inverse operation follows exactly the same path in reverse.
        s = f["stroke"] if direction == "D>C" else 1-f["stroke"]
        dial_op.Set(Gf.Vec3d(-.024*_ease((s-.15)/.18),0,0),t)
        cylinder_op.Set(Gf.Vec3d(0,0,-.023*_ease((.85-s)/.18)),t)
        travel = _ease((s-.33)/.34)
        center = np.array([-20+34*travel,0,16-15*travel+7*sin(pi*travel)])
        radial = np.array([sin(pi*travel/2),0,cos(pi*travel/2)])
        loop(t,center,radial)
        withdraw = 1-_ease(min(s,1-s)/.15)
        tip = center + 11*radial + withdraw*np.array([19,0,22])
        tool_op.Set(Gf.Vec3d(*(tip*.001).tolist()),t)
