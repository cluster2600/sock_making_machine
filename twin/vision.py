"""Passive single-frame tracking. The five equal-size markers must be coplanar."""

import math

import cv2
import numpy as np

DICTIONARY = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)


def validate_config(config):
    """Reject missing or physically inconsistent calibration before tracking."""
    if not isinstance(config, dict):
        raise ValueError("expected a calibration object")
    for key in ("width_mm", "height_mm", "center_x_mm", "center_y_mm", "radius_mm",
                "radius_tolerance_mm", "zero_deg", "rpm_limit"):
        value = config.get(key)
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"{key} must be a finite number")
        if key != "zero_deg" and value <= 0:
            raise ValueError(f"{key} must be positive")
    if type(config.get("slots")) is not int or not 1 <= config["slots"] <= 1024:
        raise ValueError("slots must be an integer from 1 to 1024")
    if config["center_x_mm"] >= config["width_mm"] or config["center_y_mm"] >= config["height_mm"]:
        raise ValueError("axis centre must be inside reference rectangle")
    if config["radius_tolerance_mm"] >= config["radius_mm"]:
        raise ValueError("radius tolerance must be smaller than radius")


class Locator:
    def __init__(self, w, h):
        self.rectangle = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        params = cv2.aruco.DetectorParameters()
        params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
        self.detector = cv2.aruco.ArucoDetector(DICTIONARY, params)

    def locate(self, frame):
        """Return the centre of marker 4 in millimetres relative to marker 0."""
        if (not isinstance(frame, np.ndarray) or frame.dtype != np.uint8 or
                frame.ndim != 3 or frame.shape[2] != 3 or min(frame.shape[:2]) < 24):
            raise ValueError("expected a BGR camera frame")
        corners, ids, _ = self.detector.detectMarkers(frame)
        markers = {}
        if ids is not None:
            for marker, marker_id in zip(corners, ids.ravel()):
                if marker_id in markers:
                    raise ValueError(f"duplicate marker {marker_id}")
                markers[marker_id] = marker[0]
        for marker_id in range(5):
            if marker_id not in markers:
                raise ValueError(f"missing marker {marker_id}")
        pixels = np.array([markers[i] for i in range(5)])
        if np.min(np.linalg.norm(pixels - np.roll(pixels, 1, axis=1), axis=2)) < 24:
            raise ValueError("marker too small, need 24 pixels per edge")

        # Under perspective the diagonals intersect at the centre, unlike the pixel mean.
        a, b, c, d = np.dstack((pixels[:4], np.ones((4, 4)))).transpose(1, 0, 2)
        points = np.cross(np.cross(a, c), np.cross(b, d))
        if np.any(points[:, 2] == 0):
            raise ValueError("degenerate marker")
        refs = np.float32(points[:, :2] / points[:, 2:])
        if not cv2.isContourConvex(refs) or cv2.contourArea(refs, oriented=True) <= 0:
            raise ValueError("references must run clockwise 0, 1, 2, 3")

        transform = cv2.getPerspectiveTransform(refs, self.rectangle)
        plane = cv2.perspectiveTransform(pixels.reshape(-1, 1, 2), transform).reshape(5, 4, 2)
        # Four centres fit exactly even when misplaced. Check all edges and diagonals too.
        sides = np.linalg.norm(plane - np.roll(plane, 1, axis=1), axis=2)
        diagonals = np.linalg.norm(plane[:, :2] - plane[:, 2:], axis=2)
        lengths = np.column_stack((sides, diagonals / math.sqrt(2)))
        size = np.median(sides)
        if size <= 0 or not np.all(np.abs(lengths - size) <= 0.12 * size):
            raise ValueError("inconsistent marker geometry")
        return plane[4].mean(axis=0)


class Tracker:
    def __init__(self, config):
        validate_config(config)
        self.locator = Locator(config["width_mm"], config["height_mm"])
        self.axis = np.array([config["center_x_mm"], config["center_y_mm"]])
        self.radius = config["radius_mm"]
        self.tolerance = config["radius_tolerance_mm"]
        self.zero = config["zero_deg"] % 360

    def observe(self, frame):
        """Return degrees clockwise from calibrated zero, or fail without a stale pose."""
        x, y = self.locator.locate(frame) - self.axis
        if abs(math.hypot(x, y) - self.radius) > self.tolerance:
            raise ValueError("moving marker outside radius tolerance")
        angle = (math.degrees(math.atan2(y, x)) - self.zero) % 360
        return 0.0 if angle == 360 else angle
