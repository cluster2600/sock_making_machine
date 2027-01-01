# Gustav Nissen sock machine retrofit

A reversible robotic conversion concept for an antique circular sock knitter with an 84-slot cylinder and a 42-slot ribber. A single picker travels between the two edges of a knitted pocket. A separate servo would drive the original crank.

[Interactive simulator](Nissen.html) · [38-second demonstration](Nissen.mp4) · [Five-page engineering brief](Nissen.pdf)

## V5 · Instrumented Nissen and C++20 cycle

[Explore V5](v5/README.md) · [Download the twin](v5/Nissen-V5-USD.zip) · [22 Isaac Sim views](v5/Nissen-V5-RTX.zip) · [Component catalogue](v5/catalog.csv) · [Selection and open fit checks](v5/coverage.csv)

**One V5 prototype in Switzerland** costs an estimated **CHF 88,266** with 480 hours of owner labour or **CHF 183,448** fully hired, including VAT and a 25% reserve. [One-machine budget](v5/cost.md) · [Excel workbook](v5/Nissen-V5-BOM.xlsx) · [PDF](v5/Nissen-V5-BOM.pdf) · [CSV with sources](v5/Nissen-V5-BOM.csv)

The V5 model links 16 motion axes and 13 auxiliary servos to the knitting cycle. Follow a loop from cast-on through ribber transfer, heel and toe shaping, folding and seam closure. The [C++ simulation](v5/core/cycle.cpp) checks each confirmation before advancing. All sensor observations are simulated. Physical fit and loaded performance remain open.

[![Isaac Sim review of the V5 Nissen conversion and its knitting sequence](v5/preview.jpg)](v5/README.md)

## V4 · Automatic cast-on, transfers and toe linking

[V4 Economy drive redesign](v4/economy/README.md) · [Compare the two budgets in Excel](v4/economy/Nissen-V4-Economy.xlsx) · [Isaac Sim capture archive](https://github.com/cluster2600/sock_making_machine/tree/isaac-captures-20261231/captures)

[Watch V4](v4/Nissen-V4.mp4) · [OpenUSD scene](v4/Nissen-V4-USD.zip) · [How the cycle works](v4/README.md) · [Motor and servo shortlist](v4/actuators.md) · [Bill of materials and build cost](v4/cost.md)

V4 follows 84 loops from pre-threaded yarn to a finished sock in simulation. The transfer tool moves 56 loops between beds. A folding ring presents 42 pairs to the toe linker. The model uses simulated confirmations. The hardware remains unbuilt.

[![The travelling linker stitches the paired toe loops in the V4 simulation](v4/preview.jpg)](v4/README.md)

## V3 · One supervised sock in Isaac Sim

[Watch the complete cycle](v3/Nissen-V3.mp4) · [Download the OpenUSD stage](v3/Nissen-V3-USD.zip) · [Chapters, checks and replay instructions](v3/README.md)

The V3 model follows the blue-grey sock from cast-on to hand finishing. Watch the heel turn at 0:28, the feed respond to extra drag at 1:00 and the two-needle toe return at 1:25. The film identifies each operator step.

[![Isaac Sim view of the Nissen retrofit and live needle diagram](v3/preview.jpg)](v3/README.md)

## Original picker design

![A bench-mounted curved rail carries a needle picker around the front of the machine. A servo connects to the crank hub on the right.](Nissen-layout.png)

## Try the simulator

Download [Nissen.html](Nissen.html) and open it locally in a browser. The file includes all its diagrams and code and works offline. Choose **Heel** or **Toe**, press **Play**, or use the arrow buttons to step through each selection. Choose **First return** to see how the two pockets differ.

The reference socks have wide blue-grey ribs over the instep, a smoother sole and contrasting red heels and toes. The photos do not establish the fibre, gauge or stitch repeat.

| Side view | Instep and heel |
| --- | --- |
| <img src="reference/sock-1.jpg" alt="Blue-grey ribbed sock with contrasting red heel and toe" width="240"> | <img src="reference/sock-2.jpg" alt="Second view showing the ribbing over the foot and red heel" width="240"> |

## How the pockets form

Holding alternate edge needles out of work lets the centre knit more rows than the edges. With the crank stopped, the picker moves a needle, checks its position and retracts before the next pass. The model numbers the front half from 1 to 42, left to right.

| Example | Narrowest working range | First widening step | Return to operator |
| --- | --- | --- | --- |
| Heel | 15–28 (14 needles) | Lower 29, knit left, then lower 14 on the next pass | Leave 1 and 42 held for the corner join |
| Toe | 14–29 (16 needles) | Lower 13 and 30 at the same stop before knitting left | Leave 42 held for the exit and graft the seam by hand |

These examples adapt [Karen Ramel’s no-wrap method](https://static1.squarespace.com/static/5d0ae9db8fa74b00019361f0/t/6208abd8ab210a0d49fa7002/1644735458518/csm_cdrhhsocks.pdf#page=4) and [Amy Sanders’ needle-count worksheet](https://www.crazymokes.com/wp-content/uploads/2019/10/ACS.foot_.row_.sizing.worksheet.pdf#page=3). The [Verdun Semi-Automatic manual](https://www.angoravalley.com/sockmachines/manuals/WorkingFINAL%20Operating%20Verdun_Semi_Automatic%20Rev%202.pdf#page=5) illustrates a different mechanical approach to needle lifting.

## Three-needle test bench

The first physical test from the brief — three spare needles, centre needle gripped and lifted by a prototype picker while neighbours stay put — is designed parametrically in [bench/](bench/README.md): FreeCAD source, print-ready STLs (base, needle block, interchangeable pitch combs, gripper, slides, instrumentation mounts), a clearance/grip analysis, and an animated digital twin. All machine dimensions there are assumed placeholders pending measurement of a spare needle.

## Optical twin for a camera and Jetson

Open [the twin viewer](twin/index.html) locally for the synthetic demo. The [setup guide](twin/README.md) covers a tabletop camera test, calibration from a recorded revolution, live tracking and OpenUSD playback. The [Nissen dimension sheet](twin/measurements.md) separates published counts, reported measurements and dimensions still needed from the seller.

[![Illustration of the optical twin with a rotating shell marker](twin/preview.png)](twin/README.md)

## Prototype status

The original HTML simulator visualises needle selections and assumes manual yarn changes. V3 adds a modelled two-colour feeder and dancer roller. Both require operator setup, ribber transfers, rejoining and toe closure. Neither drives hardware. The first proposed test uses three spare needles to check whether the picker can grip and release the centre shank without disturbing either neighbour or the yarn.

The physical Nissen has yet to be measured or tested. The [engineering brief](Nissen.pdf) identifies the required clearance, force, timing and safeguarding checks. The drawings are conceptual and have no fabrication dimensions.

## Check and regenerate the files

From the repository root, use Node.js with Playwright and Chromium. Video rendering also needs FFmpeg with libx264. The scripts write to `build/` and leave the checked-in files intact.

```sh
npm install --no-save --package-lock=false playwright
npx playwright install chromium
node tools/check.cjs
node tools/video.cjs
```

The check covers 530 schematic states, playback controls, mobile width and print layout. It also exports the PDF and layout PNG. The video script renders selected steps of both sequences.
