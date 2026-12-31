"""Read-only Nissen optical telemetry. Loopback only, no actuation or camera upload."""
import argparse
import csv
import json
import math
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
STALE_S = 0.5


class Motion:
    def __init__(self, source, config):
        self.limit = config["rpm_limit"]
        self.last = None
        self.state = dict(source=source, slots=config["slots"], radius_mm=config["radius_mm"],
                          status="waiting", reason="Waiting for first observation", seq=0,
                          angle_deg=None, slot=None, rpm=None, seen=None)

    def sample(self, t, angle, problem="", now=None):
        """Publish one immutable snapshot. Never integrate over an unobserved interval."""
        now = time.monotonic() if now is None else now
        s = self.state
        rpm = None
        if angle is not None and not 0 <= angle < 360:
            raise ValueError("Expected a clockwise angle in [0, 360)")
        if angle is not None and self.last:
            t0, a0 = self.last
            dt = t - t0
            if dt <= 0:
                raise ValueError("Sample time must increase")
            # Only infer velocity when the speed bound excludes a half turn.
            if dt < min(STALE_S, 30 / self.limit):
                delta = (angle - a0 + 180) % 360 - 180
                if abs(delta) > self.limit * 6 * dt + 1.0:
                    angle, problem = None, "Angular jump exceeds configured limit"
                else:
                    rpm = delta / (6 * dt)
        self.last = None if angle is None else (t, angle)
        fields = {}
        if angle is not None:
            fields = dict(angle_deg=angle, slot=1 + angle * s["slots"] / 360, seen=now)
        self.state = dict(s, **fields, rpm=rpm, seq=s["seq"] + 1,
                          status="tracking" if angle is not None else "lost",
                          reason="" if angle is not None else problem or "No observation")
        return angle

    def snapshot(self, now=None):
        now = time.monotonic() if now is None else now
        out = self.state.copy()
        seen = out.pop("seen")
        out["age_ms"] = None if seen is None else max(0, round((now - seen) * 1000))
        if out["status"] == "tracking" and now - seen > STALE_S:
            out.update(status="stale", reason="No fresh frame", rpm=None)
        return out


def demo():
    # A synthetic hand-crank reversal, including crossings of the datum.
    for k in range(sys.maxsize):
        t = k / 20
        yield t, (360 + 120 * math.sin(t * math.pi / 4)) % 360, ""


def replay(path):
    with path.open(newline="", encoding="utf8") as f:
        rows = csv.reader(f)
        if next(rows, None) != ["t_s", "angle_deg"]:
            raise ValueError("Recording must start with t_s,angle_deg")
        last = -1
        for row in rows:
            t, a = row
            t = float(t)
            if not math.isfinite(t) or t < 0 or t <= last:
                raise ValueError("Recording times must be finite, nonnegative and increasing")
            last = t
            angle = float(a) if a else None
            if angle is not None and not 0 <= angle < 360:
                raise ValueError("Recorded angles must be in [0, 360)")
            yield t, angle, "Recorded gap"
        if last < 0:
            raise ValueError("Empty recording")


def images(source, config, camera):
    import cv2
    from vision import Tracker
    tracker = Tracker(config)
    api = cv2.CAP_V4L2 if camera and sys.platform.startswith("linux") else cv2.CAP_ANY
    if not camera:
        if not Path(source).is_file():
            raise ValueError("Video must be a local file")
        source = str(Path(source).resolve())
    cap = cv2.VideoCapture(source, api)
    try:
        if not cap.isOpened():
            raise ValueError("Cannot open camera or video")
        if camera:
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        fps = cap.get(cv2.CAP_PROP_FPS)
        if not camera and (not math.isfinite(fps) or fps <= 0):
            raise ValueError("A constant frame rate video is required")
        start = time.monotonic()
        for i in range(sys.maxsize):
            ok, frame = cap.read()
            if not ok:
                if camera or i == 0:
                    raise ValueError("Camera lost or video has no decodable frames")
                break
            t = time.monotonic() - start if camera else i / fps
            try:
                angle = tracker.observe(frame)
            except ValueError as exc:
                yield t, None, str(exc)
            else:
                yield t, angle, ""
    finally:
        cap.release()


def serve(motion, port):
    page = (HERE / "index.html").read_bytes()

    class Viewer(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path == "/state":
                data = json.dumps(motion.snapshot(), allow_nan=False).encode()
                mime = "application/json"
            elif self.path == "/":
                data, mime = page, "text/html; charset=utf-8"
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", port), Viewer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"Viewer on http://127.0.0.1:{server.server_port}/", flush=True)
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--camera", type=int, metavar="INDEX")
    mode.add_argument("--video", metavar="FILE")
    mode.add_argument("--replay", type=Path, metavar="CSV")
    parser.add_argument("--config", type=Path, help="Measured calibration JSON")
    parser.add_argument("--record", type=Path, help="Create a new CSV")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-ui", action="store_true", help="Process video to CSV as fast as possible")
    args = parser.parse_args()
    if args.no_ui and not (args.video and args.record):
        parser.error("--no-ui requires --video and --record")
    if args.camera is not None and args.camera < 0:
        parser.error("Camera index must be nonnegative")
    if args.demo:
        if args.config:
            parser.error("The demo uses only its own illustrative dimensions")
        config = json.loads((HERE / "demo.json").read_text())
        kind, frames = "demo", demo()
    else:
        if not args.config:
            parser.error("Supply --config with your measured calibration")
        config = json.loads(args.config.read_text())
        from vision import validate_config
        validate_config(config)
        if args.replay:
            kind, frames = "replay", replay(args.replay)
        elif args.video:
            kind, frames = "video", images(args.video, config, False)
        else:
            if config.get("synthetic"):
                parser.error("Camera mode needs a physical calibration")
            kind, frames = "camera", images(args.camera, config, True)

    motion = Motion(kind, config)
    server = None if args.no_ui else serve(motion, args.port)
    accepted = total = 0
    record = None
    try:
        if args.record:
            record = args.record.open("x", encoding="utf8", newline="", buffering=1)
            writer = csv.writer(record)
            writer.writerow(["t_s", "angle_deg"])
        origin = None
        for t, angle, problem in frames:
            if origin is None:
                origin = time.monotonic() - t
            if server and kind != "camera":
                time.sleep(max(0, origin + t - time.monotonic()))
            angle = motion.sample(t, angle, problem, origin + t if kind == "camera" else None)
            if record:
                writer.writerow([t, angle])
            total += 1
            accepted += angle is not None
        if not accepted:
            raise ValueError("No valid observations. Check calibration, marker size and visibility")
        if server:
            motion.state = dict(motion.state, status="stale", rpm=None, reason="End of recording")
            print("End of recording. Ctrl+C to close the viewer.", flush=True)
            threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        frames.close()
        if record:
            record.close()
        if server:
            server.shutdown()
            server.server_close()
        print(f"{kind} / {accepted} of {total} frames tracked")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))
