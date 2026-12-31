"""One supervised V3 sock. Time is presentation time, never a machine command."""
import math

FPS = 12
BACK = set(range(43, 85))


def recipe(toe):
    """Return the narrowing and widening groups in Nissen.html order."""
    end = 13 if toe else 14
    for i in range(end):
        yield "hold", [42 - i]
        yield "hold", [i + 1]
    if toe:
        yield "return", [13, 30]
        for i in range(12, 0, -1):
            yield "return", [i]
            if i > 1:
                yield "return", [43 - i]
    else:
        for i in range(14, 1, -1):
            yield "return", [43 - i]
            yield "return", [i]


def run():
    frames = []
    held = set()
    s = dict(cam=90., pick=0, reach=0., lift=0., ribber=1., yarn="blue",
             tension=.5, cuff=0., leg=0., heel=0., foot=0., toe=0., release=0.,
             picks=0, rounds=0, passes=0, event=0, action="idle", side="",
             mode="operator", shot="wide")
    # A dimensionless dancer disturbance and corrective feed. No measured loads.
    feed = 0.
    def frame(**changes):
        nonlocal feed
        prev = s["cam"]
        s.update(changes)
        demand = abs(s["cam"] - prev) / 100 if s["mode"] == "auto" else 0.
        # Introduce extra drag during the foot. The roller deflection adjusts payout.
        drag = .21 if s["chapter"] == "foot" and .38 < s["foot"] < .53 else 0.
        deflection = s["tension"] - .5
        payout = max(0., demand + 3.5 * deflection)
        feed += .38 * (payout - feed)
        s["tension"] = .5 + .83 * deflection + .19 * (demand + drag - feed)
        if not .08 < s["tension"] < .92:
            raise RuntimeError("Dancer outside demonstration range")
        frames.append(dict(s, held=sorted(held), feed=feed, demand=demand, drag=drag))

    def pause(chapter, length, shot, mode="operator", **targets):
        s.update(chapter=chapter, shot=shot, mode=mode, event=0, action="idle",
                 pick=0, side="", reach=0., lift=0.)
        start = {key:s[key] for key in targets}
        for i in range(length):
            frac = .5 - .5*math.cos(math.pi*(i+1)/length)
            frame(**{k:start[k]+frac*(v-start[k]) for k,v in targets.items()})

    def yarn(colour, chapter):
        s["yarn"] = colour
        pause(chapter, 23, "feed", "auto")

    def knit(zone, rounds, views):
        s.update(chapter=zone, mode="auto", action="round", event=0)
        start, angle = s["rounds"], s["cam"]
        # Selected rounds are time-compressed but the full revolution count is retained.
        n = rounds * 5
        for i in range(1, n+1):
            frame(**{zone:i/n}, cam=angle+72*i, rounds=start+i//5,
                  shot=views[min(len(views)-1,(i-1)*len(views)//n)])

    def pocket(zone):
        toe = zone == "toe"
        steps = list(recipe(toe))
        start = s["cam"]
        held.update(BACK)
        s.update(mode="auto", chapter=zone)
        for event, (action, group) in enumerate(steps, 1):
            narrow = action == "hold"
            detail = event in ((1, 27) if toe else (1, 29))
            s.update(event=event, shot="pick" if detail else
                     ("above" if event <= (26 if toe else 28) else "oblique"))
            for needle in group:
                assert (needle in held) != narrow
                before, after = (0.,1.) if narrow else (1.,0.)
                s.update(pick=needle, action="approach", side="")
                frame(reach=0., lift=before)
                if detail:
                    for i in range(1, 6):
                        frame(reach=i/6)
                frame(action="grip", reach=1.)
                if detail:
                    for i in range(1, 7):
                        frame(action=action, lift=before+(after-before)*i/7)
                (held.add if narrow else held.remove)(needle)
                frame(action=action, lift=after, picks=s["picks"]+1)
                if detail:
                    for i in range(1, 5):
                        frame(action="retract", reach=1-i/5)
                frame(action="clear", reach=0.)
            if event == len(steps):
                break  # no exit pass until the operator rejoins the loops
            origin = s["cam"]
            target = start+(180 if event % 2 else 0)
            count = 8 if detail else 3
            for i in range(1,count+1):
                u = i/count
                frac = .5 - .5*math.cos(math.pi*u)
                frame(action="pass", side="left" if event%2 else "right",
                      cam=origin+(target-origin)*frac,
                      **{zone:(event-1+frac)/(len(steps)-1)})
            s["passes"] += 1
            frames[-1]["passes"] = s["passes"]
        assert held == BACK | ({42} if toe else {1,42})
        assert s[zone] == 1

    pause("cast", 36, "wide")
    knit("cuff", 10, ["oblique","wide"])
    pause("transfer", 28, "oblique", ribber=.6)
    knit("leg", 22, ["wide","fabric"])
    pause("park", 30, "above", ribber=0.)
    yarn("red", "red_heel")
    pocket("heel")
    # The operator returns the carriage to the right before resuming full rounds.
    pause("join", 30, "above", ribber=.6, cam=s["cam"]+180)
    held.clear()
    yarn("blue", "blue_foot")
    knit("foot", 24, ["wide","fabric","under"])
    pause("plain", 30, "oblique", ribber=0.)
    knit("plain_round", 1, ["oblique"])
    yarn("red", "red_toe")
    pocket("toe")
    pause("exit", 30, "above")
    held.clear()
    pause("finish", 44, "under", release=1.)
    pause("done", 42, "final")
    assert s["picks"] == 105 and s["passes"] == 102
    assert all(a["cam"] == b["cam"] or a["reach"] == b["reach"] == 0
               for a,b in zip(frames,frames[1:]))
    return frames
