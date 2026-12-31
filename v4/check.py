"""Check the cycle, every missing confirmation and optional USD motion."""
import sys

import program


def verify():
    calls = []

    def witness(check, expected):
        calls.append((check, expected))
        return expected

    f = program.run(witness)
    assert all(s["mode"]=="auto" and len(s["owners"])==84 for s in f)
    assert sum(s["discharged"] for s in f)==1 and f[-1]["discharged"]
    assert f[-1]["checks"]==len(calls)
    assert f[-1]["owners"]=="-"*84 and f[-1]["linked"]==42
    assert f[-1]["moved"]==56 and f[-1]["rounds"]==57
    assert [s["slot"] for s in f if s["chapter"]=="cast"]==program.CAST_ORDER
    expected = {"cuff":set(range(1,85,2)), "leg":set(range(1,85,6)),
                "heel":set(), "foot":set(range(43,85,6)), "toe":set()}
    for i,s in enumerate(f):
        ch=s["chapter"]
        if ch in expected:
            assert set(s["owners"]) <= {"D","C"}
            assert {n for n,b in enumerate(s["owners"],1) if b=="D"}==expected[ch]
        if s["direction"]:
            assert s["cam"]==f[i-1]["cam"] and s["reach"]==0
            if s["stroke"] in (0,.5,1):
                src, dst = s["direction"].split(">")
                assert s["owners"][s["slot"]-1]=={0:src,.5:"T",1:dst}[s["stroke"]]
        if ch=="link":
            n=s["linked"]
            assert s["fold"]==1 and s["owners"]=="S"*n+"P"*(84-2*n)+"S"*n
        if ch=="delivery":
            assert s["lock"]==1 and s["linked"]==42
    assert [args for name,args in calls if name=="stitch_caught"]==[(i,85-i) for i in range(1,43)]
    assert [name for name,_ in calls[-3:]]==["lock_trim_and_seam","release_clear","bin_sensor"]
    print(len(f),"states, 56 bed transfers, 84 pickups, 42 seam pairs, 1 discharge")

    # Remove each response independently. A blind advance must fail this test.
    for fault in range(len(calls)):
        pos = 0
        def drop(check, expected):
            nonlocal pos
            assert (check,expected)==calls[pos]
            pos+=1
            return None if pos==fault+1 else expected
        try:
            program.run(drop)
        except program.Stopped as stop:
            assert str(stop)==calls[fault][0] and pos==fault+1
            assert not stop.state["discharged"]
            if str(stop)=="receiver_holds":
                assert stop.state["owners"].count("T")==1
            if str(stop)=="crown_holds":
                assert stop.state["owners"]=="C"*84
        else:
            raise AssertionError(("missed fault",fault))
    print(len(calls),"missing responses stopped the job before completion")
    def wrong_pair(name, args):
        return (13,71) if name=="pair_present" and args[0]==13 else args
    try:
        program.run(wrong_pair)
    except program.Stopped as stop:
        assert str(stop)=="pair_present" and stop.state["linked"]==12
    else:
        raise AssertionError("misregistered toe accepted")
    return f


def verify_scene(path,frames):
    from pxr import Usd
    import render
    usd=Usd.Stage.Open(path)
    assert usd and not usd.GetCompositionErrors()
    assert usd.GetEndTimeCode()==len(frames)-1
    keep=render.views(usd.GetPrimAtPath("/World/Cycle"),frames,False)
    fold=usd.GetPrimAtPath("/World/Linker/Back").GetAttribute("xformOp:rotateX")
    for i,s in enumerate(frames):
        assert abs(fold.Get(i)-180*s["fold"]) < .001
        if i and any(s[k]!=frames[i-1][k] for k in ("cast","moved","linked","picks")):
            assert i in keep
        if s["chapter"]=="link":
            for n in range(1,43):
                pair=usd.GetPrimAtPath(f"/World/Linker/Pair{n:02}_{85-n:02}")
                assert (pair.GetAttribute("visibility").Get(i)=="inherited") == (n<=s["linked"])
    print(len(keep),"selected views, all 14 V4 attributes and seam visibility verified")
    for part, mm in (("Transfer/Shuttle",(64,0,48)), ("Machine/Picker/Jaw",(13,0,13)),
                     ("Machine/Starter",(0,0,76)), ("Machine/Crown",(0,0,85))):
        pos=usd.GetPrimAtPath("/World/"+part).GetAttribute("xformOp:translate")
        axes=zip(*(pos.Get(t) for t in pos.GetTimeSamples()))
        assert tuple(round(1000*(max(a)-min(a)),2) for a in axes)==mm
    angle=usd.GetPrimAtPath("/World/Linker/LinkHead").GetAttribute("xformOp:rotateZ")
    times=angle.GetTimeSamples()
    speeds=[2*(angle.Get(b)-angle.Get(a))*usd.GetTimeCodesPerSecond()/(6*(b-a))
            for a,b in zip(times,times[1:]) if angle.Get(a)!=angle.Get(b)]
    assert len(speeds)==41 and all(abs(rpm-13.187)<.001 for rpm in speeds)
    print("Illustrative axis spans and 41 triangular index speed estimates checked")


if __name__=="__main__":
    frames=verify()
    if len(sys.argv)>1:
        verify_scene(sys.argv[1],frames)
