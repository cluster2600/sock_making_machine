# Nissen V3 · One supervised sock

[Watch the film (1 min 52 s)](Nissen-V3.mp4) · [Download the scene](Nissen-V3-USD.zip) · [Frame log](Nissen-V3.csv) · [Run record](run.json)

[Original render runner and 1,075 captures](https://github.com/cluster2600/sock_macking_machine/tree/isaac-captures-20261231/captures/v3)

[![A short row in the V3 model alongside the current needle selection](preview.jpg)](Nissen-V3.mp4)

The left side shows RTX viewport captures from Isaac Sim 6.3. The right side follows the same cycle on the Mac. Solid green dots are working cylinder needles, hollow dots hold their loops and gold marks the selected needle. The drive pauses before the picker reaches in. A **pass** crosses the working needles once. A **round** goes all the way round the cylinder.

## What to watch

| Film | USD frame | Step |
| --- | ---: | --- |
| 0:00 | 0 | The operator threads blue-grey yarn, casts on and prepares the ribber and take-down. |
| 0:04 | 36 | Knit 10 cuff rounds. Pause for manual transfers, then knit 22 leg rounds. |
| 0:21 | 224 | The operator clears the ribber and prepares the back half to hold. Select red. |
| 0:28 | 277 | Begin the heel. With 43–84 held, lift 42, knit across, lift 1 and reverse. Stop narrowing at 15–28. |
| 0:39 | 493 | Lower 29. Knit across before lowering 14. Widen to 2–41. |
| 0:50 | 692 | The operator rejoins corners 1 and 42 and the back loops, restores the instep setup and repositions the cam. |
| 0:56 | 745 | Switch back to blue-grey and knit 24 foot rounds. |
| 1:00 | 790 | A brief increase in drag moves the roller. The model increases payout and settles after the disturbance. |
| 1:06 | 865 | Transfer ribs by hand, knit one plain round and select red. |
| 1:14 | 923 | Narrow the toe to 14–29. This leaves two more working needles than the heel. |
| 1:25 | 1125 | **Lower 13 and 30 at the same stop** before reversing. Widen to 1–41. |
| 1:37 | 1329 | The operator restores 42 and the held loops, secures the live stitches with waste yarn, removes the sock and grafts the toe. |
| 1:47 | 1403 | Inspect the intended finished shape. |

The [original no-wrap sequence](../Nissen.html) sets the order. The heel uses 54 stops, 54 picks and 53 passes. The toe uses 50 stops, 51 picks and 49 passes. Both end with a handoff before another pass. The 57 full rounds are illustrative. The [reference socks](../README.md#try-the-simulator) inspired the colours and ribbing.

## What the run establishes

The [cycle program](cycle.py) drives 84 cylinder needles, a schematic 42-slot ribber, a rotating cam, a picker, a two-colour selector and a moving roller. The gold band on the graph marks a simulated increase in drag. When the roller rises above its neutral position of 0.5, the controller feeds more yarn. When it falls below centre, the controller reduces payout. Both signals use relative units.

Isaac Sim stepped through **1,445 time samples** on an RTX 4080. It compared 11 attributes on `/World/Cycle` against the program at every sample. The 1,075 captured views include all 105 individual picks. The film holds the previous image during pauses and some rapid approaches and withdrawals. The CSV maps each USD sample to the displayed view and the first corresponding movie frame at 24 fps. The film slows selected movements for explanation. Its duration says nothing about production speed.

**Scope.** This is a kinematic study. The growing fabric follows a prescribed shape, with the heel facing sideways for visibility. The coloured panels do not track individual needles. Use the numbered diagram for needle selection. Operator tasks are described at the handoffs. The movie illustrates removal and the finished shape without modelling individual stitches, hand movements, yarn cutting, knotting or the graft. It cannot predict missed loops, contact loads, yarn tension, timing, collisions or wear. Dimensions are illustrative pending [measurements on a particular machine](../twin/measurements.md). No Jetson, sensors or motor outputs are connected.

## Replay and check

Extract `V3.usdc`, open it in Isaac Sim, select `/World/Camera` and scrub frames 0–1444 at 12 time codes per second. The stage includes the cameras, materials, geometry and motion. The captions and graph are added to the film separately.

To build the stage from the repository root, use Python 3.12 with NumPy 2.2.6 and usd-core 26.11. Use a new output directory to keep previous captures separate.

```sh
mkdir -p build/v3-replay
python v3/stage.py build/v3-replay/V3.usdc
python v3/check.py build/v3-replay/V3.usdc
cp v3/{kit_run.py,cycle.py,nissen.kit} build/v3-replay/
```

On Windows, copy that directory to the RTX workstation. Run the following in it with the Isaac Sim 6.3 launcher. Adjust the installation path as needed.

```powershell
D:\isaac63\python.bat .\kit_run.py
Get-Content .\Results\info.json
```

The runner uses a headless Kit experience and the RTX viewport. Require `V3_CAPTURE_OK` in `Results/phase.txt`, a fresh `info.json` and the matching `captures.csv`. A process exit code alone cannot confirm completion. For a 21-view test, create an empty file named `preview` next to `kit_run.py` in a separate job directory.

Copy the full `Results` folder back under `build/v3-replay/` on macOS. With Pillow 13, Arial, Menlo and FFmpeg with libx264 available, run

```sh
python v3/movie.py build/v3-replay/Results build/v3-replay/Nissen-V3.mp4
```

The film builder reads either the original PNG captures or same-name JPEGs. The archived run used quality 91 JPEGs for transfer. Renders and encodes can vary across installations.
