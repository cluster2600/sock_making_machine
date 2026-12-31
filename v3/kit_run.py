"""Run with Isaac Sim 6.3 python.bat, in a fresh job directory with V3.usdc."""
import csv
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
OUT = HERE / "Results"
OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(HERE))
import cycle


def status(text):
    print("Nissen", text, flush=True)
    (OUT / "phase.txt").write_text(text)


def main(scene="V3.usdc", program=cycle, select_views=None):
    from isaacsim import SimulationApp
    app = SimulationApp(dict(headless=True, multi_gpu=False, create_new_stage=False,
                             renderer="RayTracedLighting", width=1120, height=900,
                             extra_args=["--ext-folder", str(Path(os.environ["ISAAC_PATH"]) / "extscache"),
                                         "--/app/vulkan=false", "--/crashreporter/skipOldDumpUpload=1",
                                         "--/rtx-transient/dlssg/enabled=0", "--/rtx/hydra/materialSyncLoads=1",
                                         "--/rtx/materialDb/syncLoads=1", "--/omni.kit.plugin/syncUsdLoads=1"]),
                        experience=str(HERE / "nissen.kit"))
    try:
        import carb, omni.usd, omni.kit.app, omni.timeline
        from omni.kit.viewport.utility import get_active_viewport
        from omni.kit.widget.viewport.capture import FileCapture
        from pxr import Usd, UsdUtils
        status("Loading "+scene)
        preview = (HERE / "preview").exists()
        context = omni.usd.get_context()
        stage = Usd.Stage.Open(str(HERE / scene))
        assert stage and not stage.GetCompositionErrors()
        stage.SetEditTarget(stage.GetSessionLayer())
        stage.OverridePrim("/Render/OmniverseGlobalRenderSettings").SetActive(False)
        ident = UsdUtils.StageCache.Get().Insert(stage)
        attached = []
        context.attach_stage_with_callback(ident.ToLongInt(),lambda ok,msg: attached.append((ok,msg)))
        assert attached and attached[0][0] and context.get_stage() == stage
        info = dict(kit=omni.kit.app.get_app().get_build_version(),
                    prims=sum(1 for p in stage.Traverse()), preview=preview)
        settings = carb.settings.get_settings()
        settings.set("/rtx/post/tonemap/op", 6)
        settings.set("/rtx/background/source/type", 2)
        settings.set("/rtx/background/source/color", [.09,.135,.165])
        for _ in range(140):
            app.update()
        vp = get_active_viewport()
        vp.resolution=(1120,900)
        for name in ("grid","axis","selection","boundingBox"):
            settings.set("/persistent/app/viewport/%s/guide/%s/visible" % (vp.id,name),False)
        vp.camera_path="/World/Camera"
        timeline = omni.timeline.get_timeline_interface()
        timeline.pause()
        frames = program.run()
        model=stage.GetPrimAtPath("/World/Cycle")
        assert len(frames)==int(stage.GetEndTimeCode())+1
        assert stage.GetTimeCodesPerSecond()==cycle.FPS
        trace=[]
        for i,s in enumerate(frames):
            for key in ("chapter","picks","event","passes","cam","rounds","yarn","held","pick","action","tension"):
                actual = model.GetAttribute("v3:"+key).Get(i)
                assert (list(actual) if key=="held" else actual)==s[key], (i,key)
        if select_views:
            keep=select_views(model,frames,preview)
        elif preview:
            keep=[0,60,79,108,166,221,236,262,287,335,483,567,711,731,820,862,928,1132,1322,1390,1444]
        else:
            keep=[]
            for i,s in enumerate(frames):
                if s["chapter"] in ("cast","done","exit","red_heel","red_toe","blue_foot"):
                    if i and s["chapter"]==frames[i-1]["chapter"] and i!=len(frames)-1:
                        continue
                if s["action"] in ("approach","clear") and s["shot"]!="pick":
                    continue
                keep.append(i)
        info.update(frames=len(frames),picks=s["picks"],passes=s["passes"],captures=len(keep))
        (OUT/"plan.json").write_text(json.dumps(info))
        previous = None
        start = time.monotonic()
        for j,i in enumerate(keep):
            s=frames[i]
            if j%20==0 or preview:
                status(f"RTX {j+1}/{len(keep)}  {s['chapter']}  frame {i}")
            if not preview and j:
                for inter in range(keep[j-1]+1,i):
                    timeline.set_current_time(inter/cycle.FPS)
                    timeline.commit()
                    app.update()
                    assert abs(timeline.get_current_time()*cycle.FPS-inter)<.01
            sec=i/cycle.FPS
            timeline.set_current_time(sec)
            timeline.commit()
            for _ in range(35 if j==0 else 9 if previous!=s["shot"] else 3):
                app.update()
            previous=s["shot"]
            t=timeline.get_current_time()*cycle.FPS
            assert abs(t-i)<.01, (i,t)
            pic=OUT/f"f{i:04d}.png"
            pending = vp.schedule_capture(FileCapture(str(pic),aov_name="LdrColor"))
            deadline=time.monotonic()+25
            while time.monotonic()<deadline:
                app.update()
                try:
                    if not pic.exists() or pic.stat().st_size <= 10000:
                        continue
                    with pic.open("rb") as fp:
                        fp.seek(-8,2)
                        if fp.read(4)==b"IEND":
                            break
                except PermissionError:
                    # Windows can deny reads while the capture writer owns the file.
                    time.sleep(.01)
            else:
                raise RuntimeError(f"Missing capture at {i}")
            trace.append((i,round(t,4),s['chapter'],s['cam'],s['picks'],s['passes'],s['yarn'],pic.stat().st_size))
        with (OUT/'captures.csv').open('w',newline='') as stream:
            writer=csv.writer(stream)
            writer.writerow(['index','kit_timecode','chapter','cam_degrees','picks','passes','yarn','png_bytes'])
            writer.writerows(trace)
        info["render_seconds"]=round(time.monotonic()-start,2)
        (OUT/"info.json").write_text(json.dumps(info,indent=2))
        status(Path(scene).stem+"_CAPTURE_OK")
    except Exception:
        import traceback
        traceback.print_exc()
        sys.stderr.flush()
        status(Path(scene).stem+"_CAPTURE_FAILED")
        raise
    finally:
        app.close()


if __name__=="__main__":
    main()
