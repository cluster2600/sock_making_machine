"""Fit the orbit of marker 4 from a recorded hand turn, with frame 1 at zero."""

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np

if __package__:
    from .vision import Locator, validate_config
else:
    from vision import Locator, validate_config


def calibrate(frames, *, width_mm, height_mm, slots, radius_tolerance_mm, rpm_limit):
    for value in (width_mm, height_mm, radius_tolerance_mm, rpm_limit):
        if not math.isfinite(value) or value <= 0:
            raise ValueError("reference spans, tolerance and RPM limit must be finite and positive")
    locator = Locator(width_mm, height_mm)
    points = []
    for i, frame in enumerate(frames, 1):
        try:
            points.append(locator.locate(frame))
        except ValueError as error:
            raise ValueError(f"frame {i}: {error}") from error
    if len(points) < 12:
        raise ValueError("record at least 12 frames with frame 1 at zero")

    # Fit the circle in centred coordinates to reduce sensitivity to the reference origin.
    xy = np.asarray(points, dtype=float)
    origin = xy.mean(axis=0)
    p = xy - origin
    matrix = np.column_stack((2 * p, np.ones(len(p))))
    solution, _, rank, _ = np.linalg.lstsq(matrix, (p*p).sum(axis=1), rcond=None)
    if rank < 3:
        raise ValueError("cannot fit a circle, record a full turn")
    centre = origin + solution[:2]
    x, y = (xy - centre).T
    angles = np.degrees(np.arctan2(y, x)) % 360
    ordered = np.sort(angles)
    gap = np.diff(ordered, append=ordered[0] + 360).max()
    if gap > 45:
        raise ValueError(f"angle coverage gap {gap:.1f} deg exceeds 45 deg, record a full turn")
    distances = np.hypot(x, y)
    radius = distances.mean()
    residual = np.abs(distances - radius).max()
    if residual > radius_tolerance_mm:
        raise ValueError(f"maximum radius error {residual:.3f} mm exceeds tolerance")
    config = dict(width_mm=width_mm, height_mm=height_mm, slots=slots, rpm_limit=rpm_limit,
                  radius_tolerance_mm=radius_tolerance_mm, radius_mm=float(radius),
                  center_x_mm=float(centre[0]), center_y_mm=float(centre[1]),
                  zero_deg=float(angles[0]))
    validate_config(config)
    return config


def video_frames(path):
    if not path.is_file():
        raise ValueError("input must be a local video file")
    video = cv2.VideoCapture(str(path.resolve()))
    try:
        while True:
            ok, frame = video.read()
            if not ok:
                return
            yield frame
    finally:
        video.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--width-mm", type=float, required=True, help="0 to 1 centre distance")
    parser.add_argument("--height-mm", type=float, required=True, help="0 to 3 centre distance")
    parser.add_argument("--slots", type=int, required=True)
    parser.add_argument("--radius-tolerance-mm", type=float, required=True)
    parser.add_argument("--rpm-limit", type=float, required=True)
    args = vars(parser.parse_args())
    output = args.pop("output")
    try:
        if output.exists():
            raise ValueError(f"refusing to overwrite {output}")
        config = calibrate(video_frames(args.pop("video")), **args)
        with output.open("x", encoding="utf-8") as target:
            json.dump(config, target, indent=2, allow_nan=False)
            target.write("\n")
    except (ValueError, OSError, cv2.error, np.linalg.LinAlgError) as error:
        parser.error(str(error))
    print(f"Saved {output}. Marker orbit radius {config['radius_mm']:.3f} mm.")


if __name__ == "__main__":
    main()
