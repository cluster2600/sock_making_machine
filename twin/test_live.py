"""Exercise the read-only pipeline through actual JPEG video, CSV and the HTTP viewer."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import urllib.error
import urllib.request

import cv2

if __package__:
    from .live import HERE, Motion, replay, serve
    from .test_vision import CONFIG, fixture
else:
    from live import HERE, Motion, replay, serve
    from test_vision import CONFIG, fixture


class TrackingTest(unittest.TestCase):
    def test_wrap_reverse_and_loss(self):
        s = Motion("camera", CONFIG)
        self.assertEqual(s.snapshot()["status"], "waiting")
        s.sample(0, 359, now=0)
        s.sample(.1, 1, now=.1)
        self.assertAlmostEqual(s.snapshot(.1)["rpm"], 2 / .6)
        s.sample(.2, 359, now=.2)
        self.assertLess(s.snapshot(.2)["rpm"], 0)
        self.assertIsNone(s.sample(.3, 180, now=.3))
        self.assertEqual(s.snapshot(.3)["status"], "lost")
        self.assertEqual(s.snapshot(.3)["angle_deg"], 359)
        s.sample(.4, 0, now=.4)
        self.assertEqual(s.snapshot(.4)["slot"], 1)
        self.assertIsNone(s.snapshot(.4)["rpm"])
        self.assertEqual(s.snapshot(1)["status"], "stale")
        s.sample(1, 180, now=1)
        self.assertIsNone(s.snapshot(1)["rpm"])
        with self.assertRaises(ValueError):
            s.sample(1.1, float('nan'))

    def test_read_only_viewer(self):
        state = Motion("demo", CONFIG)
        srv = serve(state, 0)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        url = f"http://127.0.0.1:{srv.server_port}"
        state.sample(0, 90)
        with urllib.request.urlopen(url + "/state", timeout=3) as res:
            data = json.load(res)
            self.assertEqual((data["source"], data["angle_deg"], data["slot"]), ("demo", 90, 22))
        for path, body, expected in [("/live.py", None, 404), ("/state", b"motor", 501)]:
            with self.assertRaises(urllib.error.HTTPError) as err:
                urllib.request.urlopen(url + path, body, timeout=3)
            self.assertEqual(err.exception.code, expected)

    def test_video_to_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            video = Path(tmp) / "markers.avi"
            out = Path(tmp) / "tracked.csv"
            writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 20, (960, 720))
            self.assertTrue(writer.isOpened())
            angles = [350, 356, 2, 8, None, 20, 14, 8]
            for angle in angles:
                writer.write(fixture(angle or 0, warp=True, missing=4 if angle is None else None))
            writer.release()
            cmd = [sys.executable, str(HERE / "live.py"), "--video", str(video),
                   "--config", str(HERE / "demo.json"), "--record", str(out), "--no-ui"]
            subprocess.run(cmd, check=True, capture_output=True)
            rows = list(replay(out))
            self.assertEqual(len(rows), len(angles))
            for i, (t, got, _) in enumerate(rows):
                self.assertAlmostEqual(t, i / 20)
                if angles[i] is None:
                    self.assertIsNone(got)
                else:
                    self.assertLess(abs((got - angles[i] + 180) % 360 - 180), .5)
            before = out.read_bytes()
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(out.read_bytes(), before)

    def test_demo_calibration_cannot_drive_a_live_source(self):
        cmd = [sys.executable, str(HERE / "live.py"), "--camera", "0",
               "--config", str(HERE / "demo.json")]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        self.assertIn("needs a physical calibration", result.stderr)

    def test_reject_bad_time(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.csv"
            for t in ("1", "-1", "nan", "inf"):
                path.write_text(f"t_s,angle_deg\n1,0\n{t},1\n")
                with self.assertRaises(ValueError):
                    list(replay(path))


if __name__ == "__main__":
    unittest.main()
