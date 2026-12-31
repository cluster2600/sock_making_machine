# Nissen optical twin

[Open the viewer](index.html) locally for a **synthetic demo**. Switch between the angled and overhead views to follow a marker around the stationary bed. [Online dimensions and evidence](measurements.md) cover the 84/42 mechanism and alternative needle sets.

![Offline example of a Nissen cam-shell marker reversing direction](preview.png)

The live input is one measured rotation. Four stationary tags define a plane. A fifth follows the cam shell. The computer estimates the moving tag’s position in millimetres, then its angle about the calibrated centre. The dashboard shows the measured angle, speed, direction and fractional slot coordinate. Needle heights, crank rotation, stitch formation and fabric in the illustration remain unmeasured. There is no motor interface.

## Before buying

* **Machine first.** Ask the seller to show the nameplate, cylinder grooves, ribber and crank in one continuous video. Look for a fixed cylinder and rotating cam shell, a clear view around a full turn and a successful reversal under yarn. Check that the ribber and heel mechanism work. A German request is in the [measurement notes](measurements.md).
* **Camera trial.** Start on a table with a paper disc, the [A4 tags](markers.pdf) and a fixed overhead camera. Use a low-distortion USB UVC camera with manual exposure if possible. Prefer a global shutter for moving tests. Keep all tags sharp throughout a slow turn. Any machine fixture must keep clear of the needles, yarn, crank and moving parts. If it cannot, stay with the tabletop trial.
* **Edge computer.** A [Jetson Orin Nano Super Developer Kit, 8 GB](https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-orin/nano-super-developer-kit/) is a candidate if a dedicated station is useful. Test a video on the Mac first. The tracker runs on the CPU and needs neither CUDA nor a model subscription. On a Jetson it uses the [Linux V4L2 USB camera path](https://docs.nvidia.com/jetson/archives/r36.4.4/DeveloperGuide/SD/CameraDevelopment/CameraSoftwareDevelopmentSolution.html). Hardware compatibility is untested.

## Install and replay

Run from the repository root. Use Python 3.10–3.12. A fresh virtual environment keeps the packaged OpenCV build separate from JetPack. The Mac-only offline HTML demo needs no installation.

```sh
python3 -m venv build/twin-env
. build/twin-env/bin/activate
python -m pip install --only-binary=:all: -r twin/requirements.txt
python twin/live.py --replay twin/example/demo.csv --config twin/example/demo-fit.json
```

Open [the local viewer](http://127.0.0.1:8765/) while it runs. The included six-second synthetic recording reverses at 3 seconds, then hides tag 4 for half a second. At the end the last pose is marked stale. Press Ctrl+C to quit. Use `python twin/live.py --demo` for continuous simulated motion.

## Measure the optical setup

Print [markers.pdf](markers.pdf) on matte A4 at 100% and check the 50 mm bar. Keep each 24 mm black square and its white border intact. Position the centres of tags 0–3 at the corners of a rectangle. Place tag 4 on the turning disc at a constant radius. All five tag faces must be equal size and **in the same plane**. Each black edge must cover at least 24 pixels, preferably much more. Avoid wide-angle distortion. The detector uses [OpenCV ArUco](https://docs.opencv.org/4.13.0/d5/dae/tutorial_aruco_detection.html) with `DICT_4X4_50`.

```text
0 ───────── width ───────── 1
│            4 ↻            │
│            + axis         │ height
3 ───────────────────────── 2
```

Measure the centre distances 0→1 and 0→3 in mm and confirm the two diagonals agree. Mark a stationary zero and align the moving marker with it in the **first frame**. Record one slow turn from directly above. Count every cylinder groove. Use a constant-frame-rate local video. Recalibrate if the tags move relative to the machine.

The values below describe the **test fixture only**. Substitute the measured spans and actual slot count. Choose a radial residual limit from a repeatability test and an expected maximum speed for rejecting tracking jumps. These settings provide no overspeed protection.

```sh
python twin/calibrate.py turn.avi build/calibration.json \
  --width-mm 240 --height-mm 180 --slots 84 --radius-tolerance-mm 2 --rpm-limit 30
python twin/live.py --video second-turn.avi --config build/calibration.json \
  --record build/video.csv --no-ui
python twin/live.py --camera 0 --config build/calibration.json --record build/run.csv
```

Calibration requires all five tags in every decoded frame, at least 12 frames, and no unobserved sector larger than 45°. It fits a circle to the rectified marker path and rejects excessive radius error. The result is the **marker orbit radius**. Measuring the cylinder requires separate physical references. [The blank template](calibration.template.json) lists all fields. Coordinates start at tag 0, with x toward 1 and y toward 3. The stored zero angle is clockwise from +x. The display rotates that zero to 12 o’clock.

Check an independent turn at zero and several known slot offsets in both directions. With 84 grooves, 21 intervals should read 90°. If the zero reference does not line up with slot 1, the fractional slot readout is only a relative phase. A missed tag, inconsistent geometry or implausible jump leaves an empty angle in the CSV. After 0.5 seconds without fresh data the viewer flags the pose. Speed uses successive frame times and the shortest signed angle. Rapid or undersampled motion can alias. Check against an independent reference before relying on it.

Only the HTML and numeric state are served, on loopback. To view from the Mac, use an existing SSH connection with `ssh -N -L 8765:127.0.0.1:8765 user@jetson-host`, replacing the login and hostname. The camera feed stays on the device. Recordings use new filenames.

## OpenUSD and the real machine

The [example USD recording](example/demo.usda) contains an orbit, a datum and a marker. For a machine-specific view, capture or model two separate rigid assemblies. Register both in millimetres with Z up, the axis at the origin and the marker on +Y at zero. Match the measured static and moving members. Each USD needs a default prim and inherited transforms. Keep referenced files with the stage.

```sh
python -m pip install usd-core==26.11
python twin/to_usd.py build/run.csv build/run.usda --config build/calibration.json \
  --source camera --static bed.usd --moving shell.usd
python -m unittest discover -s twin -v
```

Run the export on the Mac. Omit both asset arguments to view only the orbit. The stage uses time samples, preserves direction changes and hides the moving member during gaps. The existing [three-needle bench](../bench/README.md) is a separate test fixture.

## Verification on the Mac

A synthetic 960 × 720 MJPEG sequence with perspective distortion calibrated a 60 mm orbit as 60.003 mm. An independent 120-frame sequence produced 110 measured angles and exactly ten missing samples during intentional occlusion. The largest wrapped angle error on the visible frames was 0.049°. The [CSV](example/demo.csv), [calibration](example/demo-fit.json) and [USD](example/demo.usda) preserve this synthetic trial. The numbers describe test data only. Camera optics, actual machine geometry and Jetson performance remain unverified.
