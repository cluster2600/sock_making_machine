"""Round-trip tests for the optional OpenUSD recorder."""

from contextlib import redirect_stderr
import io
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .to_usd import main
else:
    from to_usd import main

try:
    from pxr import Gf, Usd, UsdGeom
except ImportError:
    Usd = None


@unittest.skipIf(Usd is None, "optional usd-core unavailable")
class RecordingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.record = self.base / "tracking.csv"
        self.record.write_text("t_s,angle_deg\n0.25,359\n0.5,1\n1,\n1.5,90\n")
        config = self.base / "calibration.json"
        config.write_text('{"radius_mm": 50, "slots": 84}')
        self.output = self.base / "recording.usda"
        self.args = [str(self.record), str(self.output), "--config", str(config), "--source", "demo"]

    def test_wrap_and_tracking_loss(self):
        main(self.args)
        stage = Usd.Stage.Open(str(self.output))
        self.assertEqual(UsdGeom.GetStageMetersPerUnit(stage), 0.001)
        self.assertEqual(UsdGeom.GetStageUpAxis(stage), "Z")
        self.assertEqual(stage.GetEndTimeCode() / stage.GetTimeCodesPerSecond(), 1.5)
        root = stage.GetDefaultPrim()
        self.assertEqual(root.GetCustomDataByKey("source"), "demo")
        self.assertEqual(root.GetCustomDataByKey("slots"), 84)
        moving = UsdGeom.Xform.Get(stage, "/Nissen/Moving")
        rotation = moving.GetPrim().GetAttribute("xformOp:rotateZ")
        for time in (0, 14, 60, 89):
            self.assertIsNone(rotation.Get(time))
            self.assertEqual(moving.ComputeVisibility(time), "invisible")
        for time, value in ((15, -359), (22.5, -359), (30, -1), (59, -1), (90, -90)):
            self.assertEqual(rotation.Get(time), value)
            self.assertEqual(moving.ComputeVisibility(time), "inherited")
        marker = UsdGeom.Sphere.Get(stage, "/Nissen/Moving/Marker")
        pos = marker.ComputeLocalToWorldTransform(90).ExtractTranslation()
        self.assertTrue(Gf.IsClose(pos, Gf.Vec3d(50, 0, 0), 1e-8))

    def test_timeout_without_an_explicit_gap(self):
        self.record.write_text("t_s,angle_deg\n0,5\n2,45\n")
        main(self.args)
        stage = Usd.Stage.Open(str(self.output))
        moving = UsdGeom.Xform.Get(stage, "/Nissen/Moving")
        self.assertEqual(moving.ComputeVisibility(0), "inherited")
        self.assertEqual(moving.ComputeVisibility(45), "invisible")
        self.assertEqual(moving.ComputeVisibility(120), "inherited")

    def test_referenced_geometry(self):
        for part in ("static", "moving"):
            path = self.base / f"{part}.usda"
            asset = Usd.Stage.CreateNew(str(path))
            UsdGeom.SetStageUpAxis(asset, "Z")
            UsdGeom.SetStageMetersPerUnit(asset, 0.001)
            cube = UsdGeom.Cube.Define(asset, "/Part")
            cube.AddTranslateOp().Set((0, 8, 2))
            asset.SetDefaultPrim(cube.GetPrim())
            asset.GetRootLayer().Save()
            self.args.extend([f"--{part}", str(path)])
        main(self.args)
        stage = Usd.Stage.Open(str(self.output))
        self.assertFalse(stage.GetPrimAtPath("/Nissen/Moving/Marker"))
        for part, expected in (("Fixed", (0, 8, 2)), ("Moving", (8, 0, 2))):
            cube = UsdGeom.Cube.Get(stage, f"/Nissen/{part}/Asset")
            pos = cube.ComputeLocalToWorldTransform(90).ExtractTranslation()
            self.assertTrue(Gf.IsClose(pos, Gf.Vec3d(*expected), 1e-8))
            self.assertEqual(cube.ComputeVisibility(65), "invisible" if part == "Moving" else "inherited")

    def test_unpaired_or_invalid_geometry(self):
        path = self.base / "bad.usda"
        path.write_text('#usda 1.0\ndef Xform "NoDefault" {}\n')
        for flags in (["--static", str(path)], ["--static", str(path), "--moving", str(path)]):
            with self.subTest(flags=flags), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(self.args + flags)
            self.assertFalse(self.output.exists())

    def test_invalid_recording_preserves_output(self):
        self.output.write_text("prior result")
        for rows in ("0,360", "0,40\n0,12", "nan,10", "0,nan"):
            self.record.write_text("t_s,angle_deg\n" + rows)
            with self.subTest(rows=rows), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(self.args)
            self.assertEqual(self.output.read_text(), "prior result")


if __name__ == "__main__":
    unittest.main()
