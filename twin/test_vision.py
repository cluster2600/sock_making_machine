"""Synthetic BGR camera fixtures exercise the real detector, including perspective."""

import math
import unittest

import cv2
import numpy as np

if __package__:
    from .calibrate import calibrate
    from .vision import DICTIONARY, Tracker, validate_config
else:
    from calibrate import calibrate
    from vision import DICTIONARY, Tracker, validate_config


CONFIG = dict(width_mm=240, height_mm=180, center_x_mm=120, center_y_mm=90,
              radius_mm=60, radius_tolerance_mm=2, zero_deg=0, slots=84, rpm_limit=30)


def fixture(angle_deg, *, warp=False, missing=None, radius=None, duplicate=None):
    """Synthetic 960 x 720 frame at 3 px/mm with rotating marker 4."""
    frame = np.full((720, 960), 255, np.uint8)
    locations = [(120, 90), (840, 90), (840, 630), (120, 630)]
    angle = math.radians(angle_deg)
    r = 3 * (CONFIG["radius_mm"] if radius is None else radius)
    locations.append((480 + r * math.cos(angle), 360 + r * math.sin(angle)))
    for i, (x, y) in enumerate(locations):
        if i == missing:
            continue
        tag = cv2.aruco.generateImageMarker(DICTIONARY, i, 72)
        if i == 4:
            rotation = cv2.getRotationMatrix2D((35.5, 35.5), -angle_deg, 1)
            rotation[:, 2] += (x - 36, y - 36)
            frame = cv2.min(frame, cv2.warpAffine(tag, rotation, (960, 720), borderValue=255))
        else:
            frame[y-36:y+36, x-36:x+36] = tag
    if duplicate is not None:
        frame[324:396, 444:516] = cv2.aruco.generateImageMarker(DICTIONARY, duplicate, 72)
    if warp:
        src = np.float32([[0, 0], [959, 0], [959, 719], [0, 719]])
        dst = np.float32([[95, 70], [935, 18], [840, 699], [26, 576]])
        frame = cv2.warpPerspective(frame, cv2.getPerspectiveTransform(src, dst), (960, 720),
                                    borderValue=255)
    return cv2.cvtColor(frame, cv2.COLOR_GRAY2BGR)


class TestCalibration(unittest.TestCase):
    inputs = {key: CONFIG[key] for key in ("width_mm", "height_mm", "radius_tolerance_mm",
                                          "slots", "rpm_limit")}

    def test_marker_circle(self):
        frames = (fixture(i, warp=True) for i in range(51, 411, 15))
        config = calibrate(frames, **self.inputs)
        for key in ("center_x_mm", "center_y_mm", "radius_mm"):
            self.assertAlmostEqual(config[key], CONFIG[key], delta=0.1)
        self.assertAlmostEqual(config["zero_deg"], 51, delta=0.2)
        self.assertAlmostEqual(Tracker(config).observe(fixture(141, warp=True)), 90, delta=0.2)

    def test_reject_bad_turn(self):
        with self.assertRaisesRegex(ValueError, "frame 1"):
            calibrate([fixture(0, missing=4)], **self.inputs)
        with self.assertRaisesRegex(ValueError, "coverage"):
            calibrate((fixture(i, warp=True) for i in range(0, 180, 10)), **self.inputs)
        with self.assertRaisesRegex(ValueError, "radius error"):
            calibrate((fixture(i, radius=66 if i == 90 else 60) for i in range(0, 360, 15)),
                      **self.inputs)
        with self.assertRaises(ValueError):
            calibrate([], **self.inputs)
        with self.assertRaises(ValueError):
            calibrate([], **dict(self.inputs, width_mm=math.nan))


class TestTracker(unittest.TestCase):
    def test_clockwise(self):
        tracker = Tracker(dict(CONFIG, zero_deg=30))
        for warp in (False, True):
            for angle in (0, 14.3, 30, 45, 90, 130, 180, 226, 270, 315, 359.9):
                with self.subTest(angle=angle, warp=warp):
                    result = tracker.observe(fixture(angle, warp=warp))
                    self.assertTrue(0 <= result < 360)
                    self.assertAlmostEqual(math.remainder(result - (angle - 30), 360), 0, delta=0.3)

    def test_faults_do_not_reuse_pose(self):
        tracker = Tracker(CONFIG)
        frame = fixture(0)
        tracker.observe(frame)
        for i in range(5):
            with self.assertRaisesRegex(ValueError, "missing"):
                tracker.observe(fixture(0, missing=i))
            with self.assertRaisesRegex(ValueError, "duplicate"):
                tracker.observe(fixture(0, duplicate=i))
        with self.assertRaisesRegex(ValueError, "radius"):
            tracker.observe(fixture(0, radius=64))
        with self.assertRaisesRegex(ValueError, "geometry"):
            Tracker(dict(CONFIG, width_mm=160)).observe(frame)
        frame[54:126, 84:156], frame[54:126, 804:876] = (
            frame[54:126, 804:876].copy(), frame[54:126, 84:156].copy())
        with self.assertRaisesRegex(ValueError, "clockwise"):
            tracker.observe(frame)
        for bad in (None, frame[:, :, 0], frame[:0], frame.astype(float)):
            with self.assertRaises(ValueError):
                tracker.observe(bad)

    def test_calibration(self):
        for key in CONFIG:
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    validate_config({k: v for k, v in CONFIG.items() if k != key})
                for value in (None, True, "1", math.nan, math.inf):
                    with self.assertRaises(ValueError):
                        validate_config(dict(CONFIG, **{key: value}))
        for wrong in (dict(width_mm=0), dict(center_x_mm=240), dict(center_y_mm=190),
                      dict(slots=1.5), dict(slots=0), dict(radius_tolerance_mm=60),
                      dict(radius_mm=-1), dict(rpm_limit=0)):
            with self.assertRaises(ValueError):
                Tracker(dict(CONFIG, **wrong))


if __name__ == "__main__":
    unittest.main()
