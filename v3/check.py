"""Check the actual USD transforms and the two turning points without launching Kit."""
import math
import sys

from pxr import Usd

import cycle

stage = Usd.Stage.Open(sys.argv[1])
assert stage and not stage.GetCompositionErrors()
frames = cycle.run()
assert stage.GetEndTimeCode() == len(frames)-1 and stage.GetTimeCodesPerSecond() == cycle.FPS


def attr(part, name):
    return stage.GetPrimAtPath("/World/Machine/"+part).GetAttribute("xformOp:"+name)


cam = attr("CamShell","rotateZ")
picker = attr("Picker","rotateZ")
jaw = attr("Picker/Jaw","translate")
needles = [attr(f"Needles/N{n:02d}","translate") for n in range(1,85)]
changes = {"heel":[], "toe":[]}
for i,s in enumerate(frames):
    assert math.isclose(cam.Get(i), -s["cam"], abs_tol=.001)
    if i and cam.Get(i) != cam.Get(i-1):
        assert jaw.Get(i)[0] == jaw.Get(i-1)[0] == 0
    if not i or s["picks"] == frames[i-1]["picks"]:
        continue
    n = s["pick"]
    assert set(frames[i-1]["held"]) ^ set(s["held"]) == {n}
    assert math.isclose(picker.Get(i),180+360*(n-.5)/84,abs_tol=.001)
    assert jaw.Get(i)[0] < 0 and s["ribber"] == 0 and s["yarn"] == "red"
    assert {k for k,a in enumerate(needles,1) if a.Get(i)[2] > .01} == set(s["held"])
    changes[s["chapter"]].append(s)

heel, toe = changes.values()
assert [len(heel), len(toe)] == [54,51]
for picks, turn, first, last in [(heel,28,15,28),(toe,26,14,29)]:
    assert set(range(1,85))-set(picks[turn-1]["held"]) == set(range(first,last+1))
assert [s["pick"] for s in heel[28:30]] == [29,14] and heel[28]["cam"] != heel[29]["cam"]
assert [s["pick"] for s in toe[26:28]] == [13,30] and toe[26]["cam"] == toe[27]["cam"]
assert frames[-1]["rounds"] == 57 and frames[-1]["passes"] == 102
drag = [s for s in frames if s["drag"]]
assert max(s["feed"] for s in drag) > drag[0]["feed"]
assert abs([s for s in frames if s["chapter"]=="foot"][-1]["tension"]-.5) < .001
print(f'{len(frames)} states, {len(heel)+len(toe)} picks, both turns and feed recovery checked')
