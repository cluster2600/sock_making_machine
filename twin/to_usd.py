"""Export camera or video measurements or a labelled demo as a sample-and-hold USD stage.

Example: python twin/to_usd.py tracking.csv recording.usda --config calibration.json --source video
Optional --static base.usd --moving carrier.usd must be pre-aligned in mm, Z-up, axis at
the origin and marker at +Y at zero. Both need a defaultPrim and inherited transforms.
Only rotation about Z is observed. Blank angles or stale readings hide the moving assembly.
"""

import argparse
import csv
import json
import math
import os
from pathlib import Path
import tempfile


if __package__:
    from .live import STALE_S, replay
else:
    from live import STALE_S, replay

RATE = 60


def samples(path):
    expiry = None
    last = -1
    for seconds, angle, _ in replay(path):
        time = seconds * RATE
        if not math.isfinite(time) or time <= last:
            raise ValueError("timestamps cannot be represented as distinct USD time codes")
        if expiry is not None and expiry < time:
            yield expiry, None
        yield time, angle
        last = time
        expiry = time + RATE * STALE_S if angle is not None else None


def export(args):
    from pxr import Sdf, Usd, UsdGeom

    config = json.loads(args.config.read_text(encoding="utf-8"))
    if config.get("synthetic") and args.source != "demo":
        raise ValueError("synthetic calibration requires --source demo")
    radius, slots = config["radius_mm"], config["slots"]
    if type(radius) not in (int, float) or not math.isfinite(radius) or radius <= 0:
        raise ValueError("radius_mm must be a positive number")
    if type(slots) is not int or slots <= 0:
        raise ValueError("slots must be a positive integer")

    with tempfile.NamedTemporaryFile(suffix=".usda", dir=args.output.parent, delete=False) as temp:
        pass
    try:
        stage = Usd.Stage.CreateNew(temp.name)
        UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
        UsdGeom.SetStageMetersPerUnit(stage, 0.001)
        stage.SetTimeCodesPerSecond(RATE)
        stage.SetFramesPerSecond(RATE)
        stage.SetStartTimeCode(0)
        root = UsdGeom.Xform.Define(stage, "/Nissen").GetPrim()
        stage.SetDefaultPrim(root)
        root.SetCustomDataByKey("source", args.source)
        root.SetCustomDataByKey("radius_mm", float(radius))
        root.SetCustomDataByKey("slots", slots)
        root.SetDisplayName(f"Nissen · {args.source} · {'assets' if args.static else 'schematic'}")
        fixed = UsdGeom.Xform.Define(stage, "/Nissen/Fixed")
        moving = UsdGeom.Xform.Define(stage, "/Nissen/Moving")

        if args.static:
            for parent, path in ((fixed, args.static), (moving, args.moving)):
                asset = Usd.Stage.Open(str(path))
                if not asset.GetDefaultPrim():
                    raise ValueError(f"{path} has no defaultPrim")
                if UsdGeom.GetStageUpAxis(asset) != "Z" or UsdGeom.GetStageMetersPerUnit(asset) != 0.001:
                    raise ValueError(f"{path} must be Z-up and in millimetres")
                child = stage.DefinePrim(parent.GetPath().AppendChild("Asset"))
                child.GetReferences().AddReference(os.path.relpath(path, args.output.parent))
                for prim in Usd.PrimRange(child):
                    if prim.IsA(UsdGeom.Xformable) and UsdGeom.Xformable(prim).GetResetXformStack():
                        raise ValueError(f"{path} resets inherited transforms at {prim.GetPath()}")
        else:
            orbit = UsdGeom.BasisCurves.Define(stage, "/Nissen/Fixed/Orbit")
            orbit.CreateTypeAttr("linear")
            angles = (math.tau * i / 96 for i in range(97))
            points = [(radius * math.sin(a), radius * math.cos(a), 0) for a in angles]
            orbit.CreatePointsAttr(points + [(0, 0, 0), (0, radius, 0)])
            orbit.CreateCurveVertexCountsAttr([len(points), 2])
            orbit.CreateWidthsAttr([radius * 0.01])
            orbit.SetWidthsInterpolation("constant")
            marker = UsdGeom.Sphere.Define(stage, "/Nissen/Moving/Marker")
            marker.CreateRadiusAttr(radius * 0.04)
            marker.CreateDisplayColorAttr([(1, 0.15, 0.03)])
            marker.AddTranslateOp().Set((0, radius, 0))

        rotation = moving.AddRotateZOp(UsdGeom.XformOp.PrecisionDouble).GetAttr()
        visibility = moving.CreateVisibilityAttr("invisible")
        visibility.Set("invisible", 0)
        rotation.Set(Sdf.ValueBlock(), 0)
        previous = None
        for time, angle in samples(args.csv):
            # USD defaults to linear on reopen. Hold until the last float before the next reading.
            if previous is not None and angle is not None and previous != angle:
                rotation.Set(-previous, math.nextafter(time, -math.inf))
            rotation.Set(-angle if angle is not None else Sdf.ValueBlock(), time)
            visibility.Set("inherited" if angle is not None else "invisible", time)
            previous = angle
        stage.SetEndTimeCode(time)
        if stage.GetCompositionErrors():
            raise ValueError(f"invalid USD reference: {stage.GetCompositionErrors()[0]}")
        if not stage.GetRootLayer().Save():
            raise OSError("failed to save recording")
        os.replace(temp.name, args.output)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--source", choices=("camera", "video", "demo"), required=True)
    parser.add_argument("--static", type=Path)
    parser.add_argument("--moving", type=Path)
    args = parser.parse_args(argv)
    if bool(args.static) != bool(args.moving):
        parser.error("provide both --static and --moving, or neither")
    if args.output.suffix != ".usda" or any(
        path and path.resolve() == args.output.resolve()
        for path in (args.config, args.csv, args.static, args.moving)
    ):
        parser.error("output must be a separate .usda file")
    try:
        export(args)
    except ImportError:
        parser.error("USD export requires the optional usd-core package")
    except (OSError, ValueError, TypeError, KeyError, OverflowError, csv.Error, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
