"""Build the self-contained V3 demonstration stage for Isaac Sim."""
import argparse
import math
from pathlib import Path

from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux
import cycle
import machine
import fabric

# Eye, look-at, horizontal field width at the target, in metres.
SHOTS = {
    'wide': ((.25,-1.12,.25),(0,0,-.088),.78),
    'oblique': ((.23,-.52,.33),(0,0,-.003),.39),
    'above': ((.028,-.23,.685),(0,0,.0),.298),
    'pick': ((.04,-.36,.272),(0,-.036,.002),.254),
    'feed': ((.085,-.59,.294),(0,.055,.100),.434),
    'fabric': ((.18,-.67,-.028),(0,0,-.11),.408),
    'under': ((.14,-.86,-.138),(0,-.038,-.229),.529),
    'final': ((.06,-.78,-.195),(0,-.09,-.245),.431)
}


def look(eye, target=(0,0,0)):
    return Gf.Matrix4d(1).SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*target), Gf.Vec3d(0,0,1)).GetInverse()


def build(path, frames):
    stage = Usd.Stage.CreateNew(str(path))
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(len(frames)-1)
    stage.SetTimeCodesPerSecond(cycle.FPS)
    stage.SetFramesPerSecond(cycle.FPS)
    root=UsdGeom.Xform.Define(stage, '/World').GetPrim()
    stage.SetDefaultPrim(root)
    root.SetCustomDataByKey("description", "Nissen V3 / illustrative supervised cycle / no hardware output")
    machine.build(stage, frames)
    fabric.build(stage, frames)
    # Isolate the hand-finished sock in the final product view.
    stand=UsdGeom.Imageable(stage.GetPrimAtPath('/World/Machine'))
    stand.CreateVisibilityAttr().Set('inherited',0)
    stand.GetVisibilityAttr().Set('invisible', next(i for i,f in enumerate(frames) if f['chapter']=='done'))
    for key,pos,rgb,power,size in [
        ('Key',(-.46,-.56,.88),(1,.92,.8),1750,23),
        ('Fill',(.65,-.51,.18),(.78,.89,1),740,45),
        ('Rim',(.25,.36,.42),(.88,.95,1),1350,20),
        ('Bounce',(-.15,-.4,-.4),(.85,.91,1),360,60)]:
        sun = UsdLux.DistantLight.Define(stage, '/World/Lights/'+key)
        sun.CreateIntensityAttr(power)
        sun.CreateAngleAttr(size)
        sun.CreateColorAttr(Gf.Vec3f(*rgb))
        sun.AddTransformOp().Set(look(pos))
    camera=UsdGeom.Camera.Define(stage, '/World/Camera')
    camera.CreateClippingRangeAttr(Gf.Vec2f(.002,10))
    camera.CreateHorizontalApertureAttr(36.)
    camera.CreateVerticalApertureAttr(36.*900/1120)
    cam=camera.AddTransformOp()
    lens=camera.CreateFocalLengthAttr()
    model=stage.DefinePrim('/World/Cycle','Scope')
    attributes={}
    for k,kind in [('chapter','String'),('picks','Int'),('event','Int'),('passes','Int'),
                   ('pick','Int'),('yarn','String'),('cam','Double'),('action','String'),
                   ('tension','Double'),('rounds','Int'),('held','IntArray')]:
        attributes[k]=model.CreateAttribute('v3:'+k,getattr(Sdf.ValueTypeNames,kind))
    for i,f in enumerate(frames):
        eye,target,width=SHOTS[f['shot']]
        pose=look(eye,target)
        focal=36.*math.dist(eye,target)/width
        cam.Set(pose, i)
        lens.Set(focal, i)
        if i==0:
            cam.Set(pose)
            lens.Set(focal)
        for k,a in attributes.items():
            a.Set(f[k], i)
    assert not stage.GetCompositionErrors()
    stage.GetRootLayer().Save()
    print(path, len(frames), 'states,', sum(1 for _ in stage.Traverse()), 'prims')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    build(args.output.resolve(), cycle.run())
