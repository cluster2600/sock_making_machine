"""Independently open the deliverable and verify links, all positions and endpoints."""
import json
import math
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

from pxr import Usd, UsdGeom
from build import HERE, ROOT, SHOTS, compose, data
import render


def read(p, name, t=None):
    a = p.GetAttribute("v5:"+name)
    assert a, (p.GetPath(),name)
    return a.Get() if t is None else a.Get(t)


def linked(p,name):
    path, = p.GetRelationship("v5:"+name).GetTargets()
    dest = p.GetStage().GetPrimAtPath(path)
    assert dest, (p.GetPath(),name,path)
    return dest


def inventory(stage):
    catalog = data(HERE/"catalog.csv")
    parts = {r["key"]:r for r in catalog}
    rows = data(HERE/"coverage.csv")
    baseline = data(HERE.parent/"v4/economy/Nissen-V4-Economy.csv")
    assert len(rows)==len(baseline)==131
    for i,(r,old) in enumerate(zip(rows,baseline),6):
        assert int(r["row"])==i and r["economy"]==old["Part or assembly"] and all(r.values()),i
    assert {r["row"] for r in rows if r["category"]=="selected"} == {
        num for item in catalog for num in item["economy_rows"].split()}
    assert len(parts)==len(catalog) and all(r["source"].startswith("https://") for r in catalog)
    seen, axes, servos, drivers = Counter(), {}, set(), set()
    for p in Usd.PrimRange(stage.GetPrimAtPath(ROOT)):
        if not p.HasAttribute("v5:key"):
            continue
        key = read(p,"key")
        seen[key]+=1
        for name in ("model","make","source","qualification","economy_rows"):
            assert read(p,name)==parts[key][name], (key,name)
        assert any(c.IsA(UsdGeom.Mesh) for c in p.GetChildren()),p
        if key=="Servo":
            servos.add(read(p,"ttlId"))
            assert read(linked(p,"bus"),"key")=="Bus"
            fractions=[read(p,"fraction",i) for i in range(1662)]
            assert abs(min(fractions))<1e-8 and abs(max(fractions)-1)<1e-8
        if p.HasAttribute("v5:axis"):
            n = read(p,"axis")
            assert n not in axes
            axes[n]=p
            linked(p,"load")
            assert read(linked(p,"controller"),"key")=="Motion"
            d = linked(p,"driver")
            assert read(d,"key")==("DM" if 1<=n<=4 else "CL42" if n in (12,13) else "CL57")
            drivers.add(d.GetPath())
    assert seen==Counter({k:int(row["quantity"]) for k,row in parts.items()})
    assert len(drivers)==16 and set(axes)==set(range(16)) and servos==set(range(1,14))
    print(len(seen),"catalogue entries,",sum(seen.values()),"instances,",len(rows),"rows traced")
    return axes


def verify(stage):
    assert stage and not stage.GetCompositionErrors()
    assert UsdGeom.GetStageMetersPerUnit(stage)==1 and UsdGeom.GetStageUpAxis(stage)=="Z"
    axes=inventory(stage)
    frames=compose(data(HERE.parent/"build/v5/events.csv"))
    model=stage.GetPrimAtPath("/World/Cycle")
    assert render.views(model,frames,False)==list(SHOTS)
    assert stage.GetStartTimeCode()==0 and stage.GetEndTimeCode()==len(frames)-1
    travel={1:13,2:13,3:64,4:48,8:76,9:85,10:41}
    for n,p in axes.items():
        v=[read(p,"target",i) for i in range(len(frames))]
        assert all(math.isfinite(x) for x in v) and max(v)>min(v)
        if n in travel:
            assert math.isclose(max(v)-min(v),travel[n])
            assert max(map(abs,v))<=read(p,"travelMm")/2
            path = p.GetPath().AppendChild("Slide") if n<=4 else p.GetParent().GetPath().AppendChild("Table")
            pos=stage.GetPrimAtPath(path).GetAttribute("xformOp:translate")
            for i,x in enumerate(v):
                assert abs(pos.Get(i)[2]*1000-x)<1e-7,(n,i)
                assert abs(read(p,"motorRevolutions",i)*(2 if n<=4 else 4)-x)<1e-7
    err=0
    for i,f in enumerate(frames):
        assert read(model,"accepted",i)==f["pending"]
        assert model.GetAttribute("v3:held").Get(i) is not None
        assert list(model.GetAttribute("v3:held").Get(i))==f["held"]
        for n,angle in ((12,180*f["fold"]),(13,max(f["linked"]-1,0)*360/84)):
            pulses=read(axes[n],"absolutePulses",i)
            assert pulses==round(angle*6400/360),(n,i,pulses)
            err=max(err,abs(pulses*360/6400-angle))
    assert err<=360/12800 and read(axes[13],"absolutePulses",1661)==3124
    print(len(frames),"frames, 16 axes, 13 auxiliaries, 7 slide ranges, max rounding error %.6f deg"%err)


def captures(folder):
    from PIL import Image, ImageStat

    assert (folder/"phase.txt").read_text().strip()=="V5_CAPTURE_OK"
    info=json.loads((folder/"info.json").read_text())
    assert info["frames"]==1662 and info["captures"]==len(SHOTS) and not info["preview"]
    trace=data(folder/"captures.csv")
    assert [int(r["index"]) for r in trace]==list(SHOTS)
    reference=data(HERE.parent/"v4/Nissen-V4.csv")
    for r in trace:
        i=int(r["index"])
        assert abs(float(r["kit_timecode"])-i)<.01 and r["chapter"]==reference[i]["chapter"]
        picture=folder/f"f{i:04d}.png"
        assert picture.stat().st_size==int(r["png_bytes"])
        with Image.open(picture) as img:
            assert img.size==(1120,900) and ImageStat.Stat(img.convert("L")).stddev[0]>5, picture
    print(len(trace),"nonblank RTX captures with matching timing and chapters")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(HERE/"Nissen-V5-USD.zip") as z:
        assert z.namelist()==["V5.usdc"]
        path=Path(tmp)/"V5.usdc"
        path.write_bytes(z.read("V5.usdc"))
        verify(Usd.Stage.Open(str(path)))
    if len(sys.argv)>1:
        captures(Path(sys.argv[1]))
