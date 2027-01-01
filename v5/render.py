"""Isaac Sim review. Copy beside V5.usdc, kit_run.py, cycle.py, nissen.kit and program.py."""
import kit_run
import program


def views(model,frames,preview):
    stage = model.GetStage()
    axes = {p.GetAttribute("v5:axis").Get():p for p in stage.Traverse() if p.HasAttribute("v5:axis")}
    assert set(axes)==set(range(16))
    assert sum(p.HasAttribute("v5:key") for p in stage.Traverse())==184
    for i,f in enumerate(frames):
        for key in program.FIELDS:
            assert model.GetAttribute("v4:"+key).Get(i)==f[key],(key,i)
        assert model.GetAttribute("v5:eventId").Get(i)==f["checks"]
        assert abs(axes[0].GetAttribute("v5:target").Get(i)-(f["cam"]))<1e-8
        assert abs(axes[12].GetAttribute("v5:target").Get(i)-(180*f["fold"]))<1e-8
        assert abs(axes[14].GetAttribute("v5:target").Get(i)-(f["linked"]))<1e-8
    shots = [0,82,113,177,213,260,428,447,565,850,888,902,1058,1070,1280,1490,1509,1524,1550,1620,1637,1661]
    for i in shots:
        frames[i]["shot"] = str(i)  # allow RTX to settle on every camera cut
    return shots


if __name__ == "__main__":
    kit_run.main("V5.usdc",program,views)
