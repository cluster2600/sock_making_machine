"""One autonomous cycle from threaded, clamped yarn. Simulation only."""
import sys
from itertools import groupby
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "v3"))
import cycle

SLOTS = set(range(1, 85))
RIB = set(range(1, 85, 2))
WIDE = set(range(1, 85, 6))
INSTEP = WIDE & cycle.BACK
CAST_ORDER = list(range(42,0,-1)) + list(range(84,42,-1))
PAIRS = [(i, 85-i) for i in range(1, 43)]


FIELDS = {
    "owners":"String","check":"String","checks":"Int","slot":"Int","comb":"Double",
    "cast":"Int","stroke":"Double","direction":"String","moved":"Int","crown":"Double",
    "fold":"Double","linked":"Int","lock":"Double","discharged":"Bool"
}


class Stopped(RuntimeError):
    """A failed confirmation terminates this job before the next release."""
    def __init__(self, check, state):
        super().__init__(check)
        self.state = state


def run(feedback=None):
    """feedback(check, expected) returns the observed tuple. Default is an ideal sensor."""
    v3 = {key:list(group) for key, group in groupby(cycle.run(), lambda f:f["chapter"])}
    frames = []
    owners = ["-"] * 84  # one entry per wale, including held loops
    state = dict(v3["cast"][0], mode="auto", cam=-270., comb=0., cast=0, crown=0.,
                 slot=0, stroke=0., direction="", moved=0, fold=0., linked=0,
                 lock=0., discharged=False, check="", checks=0)
    checks = 0

    def confirm(name, *expected):
        nonlocal checks
        seen = feedback(name, expected) if feedback else expected
        if seen != expected:
            raise Stopped(name, dict(state, owners="".join(owners)))
        state["check"] = name
        checks += 1
        state["checks"] = checks

    def emit(**changes):
        state.update(changes)
        frames.append(dict(state, owners="".join(owners)))
        state["check"] = ""

    def step(chapter, shot):
        state.update(chapter=chapter, shot=shot, pick=0, reach=0., lift=0., side="",
                     action="idle", event=0, slot=0, stroke=0., direction="")

    def ramp(chapter, shot, count, **targets):
        step(chapter, shot)
        start = {k:state[k] for k in targets}
        for j in range(1,count+1):
            emit(**{k:start[k]+(v-start[k])*j/count for k,v in targets.items()})

    def knit(chapter):
        # Only the original automatic knitting trajectories are reused.
        step(chapter,v3[chapter][0]["shot"])
        for f in v3[chapter]:
            assert f["mode"] == "auto"
            assert f["held"] == state["held"] or f["action"] in ("hold","return")
            if f["picks"] != state["picks"]:
                confirm("picker",f["pick"],f["action"])
            if f["cam"] != state["cam"]:
                assert f["reach"] == state["reach"] == 0
                confirm("cam_clear",chapter,f["cam"])
            emit(**f)

    def select(chapter, yarn):
        step(chapter,"feed")
        confirm("clamp_cut_park",state["yarn"])
        confirm("feed_and_trap",yarn)
        emit(yarn=yarn)

    def transfer(chapter, slots, direction):
        donor, receiver = direction[0],direction[-1]
        for j,n in enumerate(sorted(slots)):
            step(chapter,"transfer" if j==0 else "bed")
            assert owners[n-1] == donor and not state["held"] and state["ribber"] > 0
            state.update(direction=direction,slot=n)
            confirm("align",n,donor,receiver)
            for t in ([0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1.] if j==0 else [0,.5,1.]):
                if t == .5:
                    confirm("shuttle_holds",n)
                    owners[n-1] = "T"
                if t == 1:
                    confirm("receiver_holds",n,receiver)
                    owners[n-1] = receiver
                    state["moved"] += 1
                emit(stroke=t)
            confirm("tool_clear",n)

    def park(hold=True):
        assert set(owners) == {"C"}
        ramp("park","above",12,ribber=0.)
        confirm("dial_clear",0)
        if hold:
            confirm("hold_instep",*sorted(cycle.BACK))
            emit(held=sorted(cycle.BACK))

    def rejoin(chapter):
        step(chapter,"above")
        assert set(owners)=={"C"} and state["ribber"] == 0
        corners = set(state["held"])-cycle.BACK
        for n in sorted(corners):
            confirm("corner_return",n)
            emit(held=sorted(set(state["held"])-{n}))
        confirm("return_instep",*sorted(cycle.BACK))
        emit(held=[])

    confirm("ready", "threaded","clamped","empty","indexed")
    ramp("comb","start",14,comb=1.)
    confirm("comb_at_rim",84)
    step("cast","start")
    for k,n in enumerate(CAST_ORDER,1):
        bed = "D" if n in RIB else "C"
        confirm("cast_catch",n,bed)
        owners[n-1] = bed
        emit(cast=k,slot=n,cam=-270.+360.*(k-.5)/84)
    confirm("drawdown",84)
    ramp("draw","start",12,comb=.60,cam=90.)
    knit("cuff")
    confirm("edge_held",84)
    ramp("withdraw","oblique",8,comb=0.)
    transfer("widen",RIB-WIDE,"D>C")
    knit("leg")
    transfer("clear",WIDE,"D>C")
    park()
    select("red_heel","red")
    knit("heel")
    rejoin("join")
    confirm("feed_lifted", "red")
    ramp("index","above",8,cam=state["cam"]+180)
    ramp("restore","above",12,ribber=1.)
    transfer("instep",INSTEP,"C>D")
    select("blue_foot","blue")
    knit("foot")
    transfer("plain",INSTEP,"D>C")
    park(hold=False)
    knit("plain_round")
    confirm("hold_instep",*sorted(cycle.BACK))
    emit(held=sorted(cycle.BACK))
    select("red_toe","red")
    knit("toe")
    rejoin("exit")
    assert set(owners)=={"C"} and not state["held"]
    confirm("clear_feeder","red")
    ramp("pickup","crown",18,crown=1.)
    confirm("crown_holds",*sorted(SLOTS))
    owners[:] = ["P"]*84
    emit()
    confirm("secure_tail_and_cut","red")
    ramp("lift","crown",12,crown=.35)
    confirm("dock_index",1,84)
    ramp("dock","dock",1,crown=0.)
    ramp("fold","fold",28,fold=1.)
    confirm("halves_aligned",42)
    step("link","link")
    for i,(a,b) in enumerate(PAIRS,1):
        assert owners[a-1] == owners[b-1] == "P"
        confirm("pair_present",a,b)
        confirm("stitch_caught",a,b)
        owners[a-1] = owners[b-1] = "S"
        emit(linked=i)
        emit()  # withdrawal between stitches
    assert set(owners)=={"S"}
    ramp("lock","lock",14,lock=1.)
    confirm("lock_trim_and_seam",42)
    ramp("eject","eject",1)
    confirm("release_clear",84)
    owners[:] = ["-"]*84
    ramp("delivery","under",24,release=1.)
    confirm("bin_sensor",1)
    step("done","final")
    emit(discharged=True)
    return frames
