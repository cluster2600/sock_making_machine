# V4 · Can the Nissen make one sock by itself?

[Watch the 2 min 25 s film](Nissen-V4.mp4) · [Download the scene](Nissen-V4-USD.zip) · [Motor candidates](actuators.md) · [Loop trace](Nissen-V4.csv) · [Run record](run.json)

[One-machine cost](cost.md) · [Editable bill of materials](Nissen-V4-BOM.xlsx) · [Priced parts CSV](Nissen-V4-BOM.csv)

[Lower-cost drive design](economy/README.md) · [Compare costs in Excel](economy/Nissen-V4-Economy.xlsx) · [Original render inputs and 935 captures](https://github.com/cluster2600/sock_macking_machine/tree/isaac-captures-20261231/captures/v4)

[![A folding ring holds corresponding red toe loops under the linking head](preview.jpg)](Nissen-V4.mp4)

**One complete cycle works in the model.** Start with both yarns threaded, tails clamped, empty beds, the machine indexed and the linker prepared. The programme finishes when the simulated bin sensor confirms discharge. It never asks a person to move a loop. A failed confirmation stops that job. Loading cones, threading, maintenance, fault recovery and starting the next sock are outside this demonstration.

## Follow the yarn

| Film | USD frame | Mechanism |
| --- | ---: | --- |
| 0:00 | 0 | A reusable comb rises under the needle circle. The feeder lays one setup turn. The controller checks 84 catches, alternating between the ribber and cylinder. |
| 0:11 | 98 | The comb pulls the edge down. Ten cuff rounds secure the edge before take-down replaces the comb. |
| 0:19 | 168 | In the close-up, a brass shuttle takes a blue loop from the horizontal ribber needle. The vertical cylinder needle receives it. The tool clears before indexing. Repeat for 28 transfers. |
| 0:27 | 260 | Knit 22 leg rounds with 14 ribber positions. Transfer the last 14 to the cylinder, then park the ribber. |
| 0:41 | 434 | Select red for the heel. The V3 picker works short rows on the front half. The rear 42 loops stay held. |
| 0:58 | 849 | Restore corners 1 and 42 and the back loops. Lift the feeder, re-index the cam and bring the ribber back. |
| 1:03 | 872 | Reverse the shuttle to move seven instep loops to the ribber. Knit 24 blue-grey foot rounds with a plain sole. |
| 1:15 | 1022 | Return the seven to the cylinder, park the dial and knit one plain round. |
| 1:24 | 1070 | Form the red toe. Return needles 13 and 30 at one stop, then widen one at a time. |
| 1:43 | 1476 | Restore 42 and the rear loops. An 84-hook pickup crown must capture every loop before release from the cylinder. Secure the tail and cut the yarn. |
| 1:52 | 1509 | The view cuts to a separate linking station. Fold the rear semicircle 180° onto the front. Match 1 with 84 through 42 with 43. |
| 2:00 | 1538 | The linking head traverses 42 pairs. Confirm each catch before advancing. Lock and trim the seam before releasing the carrier. |
| 2:17 | 1637 | The delivery view shows the intended finished shape. A simulated bin sensor confirms the end of the job. |

**Bed transfers** total 28 + 14 + 7 + 7 = 56. The 105 heel and toe picks are separate. The picker changes a needle's working height while its loop stays on that needle. A transfer changes which tool carries a loop. The toe linker joins two loops at once.

## What was tested

The [programme](program.py) keeps one owner for each of the 84 positions. In the [CSV](Nissen-V4.csv), each character of `owners` represents a slot in numerical order. The codes are `-` empty, `D` dial, `C` cylinder, `T` shuttle, `P` pickup hook and `S` stitched. The separate held set is recorded in the USD. Each row maps a USD sample to the displayed capture and first 24 fps movie frame. The picture holds between selected captures. The edit slows the first transfer in each group.

The [test](check.py) withholds one response per run across 1,136 confirmation points, including repeated movement checks. A mismatched toe pair also stops the sequence. The default sensor model reports the expected response. These are software checks. They cannot detect a real missed loop or establish a safe stop. No physical controller, Jetson, camera or drive was connected.

Isaac Sim 6.3 stepped through 1,662 time samples, checked the 11 original and 14 new attributes on `/World/Cycle`, and captured 935 RTX views. The USD animates tool poses and an illustrative fabric surface. The transfer and linker close-ups use separate geometry. The loop diagram is the reference for slot numbers. The mesh does not solve individual stitches, friction, tension, contacts, collisions or seam strength. Clamping, cutting, carrier transit, the looper under the needle, seam inspection and bin sensing are represented by logical checks or simplified views. Animation timing is unsuitable for motor sizing.

## Why these mechanisms

* A [sock welt start-up method](https://patents.google.com/patent/US4070873A/en) describes retaining an end and trapping it in later courses. The rising comb and alternating bed arrangement are V4 design assumptions.
* [Bidirectional loop transfer](https://patents.google.com/patent/US2895317) describes separate instruments that guide needles during exchange. The V4 shuttle needs access to the loop and the receiving latch. The existing shank picker cannot perform that exchange by itself.
* [A closed-toe method](https://patents.google.com/patent/EP3953513B1/en) describes preserving loop order and folding opposed halves. [Lonati's GE725S](https://lonati.com/en/products/ge725s/) illustrates commercial automatic linking. These precedents establish feasibility on purpose-built machinery. Compatibility with a specific Nissen remains unknown.

Start with the [three-needle fixture](../bench/README.md), followed by a dial-to-cylinder exchange with one live loop and a small opposed-loop seam test. Measure the [actual machine](../twin/measurements.md) before specifying motors or a mount.

## Reproduce

Open the extracted `V4.usdc` in Isaac Sim. Select `/World/Camera` and scrub 0–1661 at 12 time codes per second. To rebuild from the repository root, use Python 3.12 with NumPy and usd-core as in [V3](../v3/README.md). The first check only needs the standard library.

```sh
python v4/check.py
mkdir -p build/v4-replay
python v4/scene.py build/v4-replay/V4.usdc
python v4/check.py build/v4-replay/V4.usdc
cp v3/kit_run.py v3/cycle.py v3/nissen.kit v4/program.py v4/render.py build/v4-replay/
```

Copy the fresh replay directory to the RTX workstation. Run the **V4 entry point** from that directory, adjusting the installation path if needed.

```powershell
D:\isaac63\python.bat .\render.py
Get-Content .\Results\phase.txt
```

Expect `V4_CAPTURE_OK` and a fresh capture log. Copy the complete Results directory back under `build/v4-replay`. On the Mac, use Pillow, Arial, Menlo and FFmpeg with libx264. The shared encoder accepts PNG or JPEG captures. This run used quality 91 JPEGs for transfer.

```sh
python v4/film.py build/v4-replay/Results build/v4-replay/Nissen-V4.mp4
```
