"""Build the automated cycle with two independent macro views for inspection."""
from pathlib import Path
import sys
from math import cos, sin

from pxr import Usd, UsdGeom, Sdf, Gf
import program
import stage
import machine
import transfer
import linker

ROOT = "/World/Machine/"
SHOTS = {
    "start": ((.025,-.18,.316),(0,-.012,.004),.195),
    "bed": ((-.015,-.22,.345),(0,-.003,.004),.206),
    "crown": ((.095,-.325,.228),(0,-.007,.026),.260),
}


def tooling(usd, frames):
    mats=machine._materials(usd)

    def part(name):
        return machine._Parts(usd,mats,ROOT+name)

    def show(body, test):
        machine._keys(body.xf.CreateVisibilityAttr(),
                      ["inherited" if test(f) else "invisible" for f in frames])

    # Replace the two banks of schematic dial needles with independent slides.
    usd.GetPrimAtPath(ROOT+"Ribber/FrontNeedles").SetActive(False)
    usd.GetPrimAtPath(ROOT+"Ribber/Steel").SetActive(False)
    shaft=part("Ribber/Spindle")
    shaft.ring("Steel",0,5,0,24)
    shaft.flush()
    for n in sorted(program.RIB):
        a=machine._slot(n)
        slide=part(f"Ribber/D{n:02}")
        slide.block("Steel",machine._polar(49,a,7),(25,1.6,2),a)
        slide.flush()
        def extend(f):
            return f["owners"][n-1]=="D" or f["chapter"] in ("comb","cast")
        machine._keys(slide.xf.AddTranslateOp(),[
            Gf.Vec3d(0) if extend(f) else Gf.Vec3d(-.012*cos(a),-.012*sin(a),0) for f in frames])
        # A wale parked on the dial cannot knit on its cylinder needle as well.
        needle=usd.GetPrimAtPath(ROOT+f"Needles/N{n:02}")
        retract=UsdGeom.Xformable(needle).AddTranslateOp(opSuffix="outOfWork")
        machine._keys(retract,[Gf.Vec3d(0,0,-.014 if extend(f) else 0) for f in frames])

    comb=part("Starter")
    comb.ring("Brass",54,61,-18,-12)
    crown=part("Crown")
    crown.ring("Enamel",64,77,17,25)
    crown.ring("Brass",64,76,25,27)
    for n in range(1,85):
        a=machine._slot(n)
        comb.rod("Nickel",machine._polar(59,a,-13),machine._polar(62,a,4),.8,10)
        crown.rod("Nickel",machine._polar(66,a,18),machine._polar(64,a,1),.9,10)
        crown.rod("Steel",machine._polar(64,a,1),machine._polar(62,a,3),.68,10)
        # Reveal each section of the starter course as the yarn guide passes.
        yarn=part(f"Starter/Loop{n:02}")
        for sign in (-1,1):
            yarn.rod("Blue",machine._polar(62,a,5),
                     machine._polar(64,a+sign*machine.TAU/168,0),1.1,10)
        yarn.flush()
        show(yarn,lambda f:f["owners"][n-1] in ("C","D"))
    comb.flush()
    crown.flush()
    show(comb,lambda f:f["comb"]>0)
    show(crown,lambda f:f["crown"]>0)
    machine._keys(comb.xf.AddTranslateOp(), [Gf.Vec3d(0,0,-.076*(1-f["comb"])) for f in frames])
    machine._keys(crown.xf.AddTranslateOp(), [Gf.Vec3d(0,0,.085*(1-f["crown"])) for f in frames])

    # The guide lifts out of the pickup path. The carrier transit is a cut between views.
    pickup=next(i for i,f in enumerate(frames) if f["chapter"]=="pickup")
    dock=next(i for i,f in enumerate(frames) if f["chapter"]=="dock")
    for color in ("Red","Blue"):
        usd.GetPrimAtPath(ROOT+"CamShell/"+color+"Feed").GetAttribute("visibility").Set("invisible",pickup)
    usd.GetPrimAtPath("/World/Machine").GetAttribute("visibility").Set("invisible",dock)


def build(path):
    frames=program.run()
    stage.SHOTS.update(SHOTS, **transfer.SHOTS, **linker.SHOTS)
    # Keep the toe mouth open until the linking station has completed the seam.
    for f in frames:
        if f["toe"] and f["linked"]<42:
            f["toe"]*=.52
    stage.build(path,frames)
    usd=Usd.Stage.Open(str(path))
    usd.GetDefaultPrim().SetCustomDataByKey("description","Nissen V4 / kinematic study / synthetic feedback")
    tooling(usd,frames)
    transfer.build(usd,frames)
    linker.build(usd,frames)
    model=usd.GetPrimAtPath("/World/Cycle")
    for k,kind in program.FIELDS.items():
        a=model.CreateAttribute("v4:"+k,getattr(Sdf.ValueTypeNames,kind))
        machine._keys(a,[f[k] for f in frames])
    assert not usd.GetCompositionErrors()
    usd.GetRootLayer().Save()
    print("V4",len(frames),"states,",sum(1 for _ in usd.Traverse()),"prims")


if __name__=="__main__":
    build(Path(sys.argv[1]).resolve())
