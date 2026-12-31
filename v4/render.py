"""Run the shared Isaac Sim capture loop on V4. See README for job contents."""
import program
import kit_run


def views(model,frames,preview):
    for i,f in enumerate(frames):
        for k in program.FIELDS:
            assert model.GetAttribute("v4:"+k).Get(i)==f[k], (i,k)
    keep=[]
    for i,f in enumerate(frames):
        first = not i or f["chapter"]!=frames[i-1]["chapter"]
        last = i==len(frames)-1 or f["chapter"]!=frames[i+1]["chapter"]
        if first or last or f["shot"] != frames[i-1]["shot"]:
            keep.append(i)
        elif preview:
            if (f["stroke"]==.5 and f["shot"]=="transfer") or f["linked"]==21:
                keep.append(i)
        elif f["event"]:
            if f["picks"]!=frames[i-1]["picks"] or f["passes"]!=frames[i-1]["passes"] or f["shot"]=="pick":
                keep.append(i)
        elif f["shot"]=="bed":
            if f["stroke"]==1:
                keep.append(i)
        elif f["action"]=="round":
            if i%2==0:
                keep.append(i)
        else:
            keep.append(i)
    return keep


if __name__=="__main__":
    kit_run.main("V4.usdc",program,views)
