# Three-needle test bench — first physical test for the Nissen retrofit

Implements the first prototype proposed in `../Nissen.pdf` §05 (and the
selector row of §04): *three spare cylinder needles in a fixture reproducing
slot spacing and retaining spring; centre needle gripped and lifted under
yarn tension while neighbours are alternately raised and lowered; prove the
picker can grip/release the straight shank without disturbing a neighbour,
the loop, latch or hook.*

**Status: parametric CAD concept, zero machine measurements.** Every needle
dimension below is an assumed placeholder. The bench's first job is to let
you measure a spare needle and pick the right pitch kit — then re-run the
generator with measured values before cutting anything for the machine.

## Layout (matches the brief, §05 drawing)

Flat surrogate of three cylinder slots (X = tangential/pitch, Y = radial,
front/gripper at −Y, Z = up):

- **Needle block** (56×34×44) with front-open slots, a grip window
  (z 22–38) where only the fingers enter, back foot rails bolted to the base.
- **Pitch kits**: interchangeable top comb + bottom comb plates at
  P = 4.0 / 4.5 / 5.0 / 5.5 mm. Print all four (each ≈15 min), measure the
  real pitch, keep the matching pair.
- **Retaining spring bar** across the front above the grip zone (bought
  steel strip presses the shanks, as on the machine).
- **Gripper**: jaw body (stays at y ≤ −4, outside the needle line) →
  jaw arm → vertical carriage on 2× Ø8 rods (LM8UU), T8 hand lift with knob,
  radial reach plate. Fingers are slim plates (default 1.6 mm) with tapered
  tips and silicone-pad pockets, closing the last 0.2 mm/side from an
  approach position.
- **Height stops**: M6 stop pins under each butt set Work/Hold per needle
  independently (centre pin removable for gripper-lift tests).
- **Instrumentation mounts**: force-gauge adapters in the lift path (read Fz),
  dial-indicator bracket reading centre-needle lateral movement (the
  neighbour-disturbance acceptance metric), yarn tension arm with eyelet and
  counterweight over the centre hook, camera/phone arm looking at the grip zone.

## Regenerate

```sh
freecadcmd bench/freecad/build_bench.py   # or via runpy under freecadcmd -c
```

Writes `out/nissen-bench.FCStd`, `out/step/nissen-bench_assembly.step`,
three twin-pose STEPs, print STLs in `out/stl/`, and `out/twin_poses.json`.
Measured values go in the `P` dict at the top of the script
(`pitch`, `needle_w`, `needle_t`, `stroke`, `finger_t`); re-running rebuilds
everything, including the clearance table printed at the end.

Verified 2026-12-31 (FreeCAD 1.1.4): all 29 solids valid; boolean common-volume
checks = 0.000 mm³ for finger↔neighbour, finger↔centre (pad space honoured),
finger↔block, finger↔jaw-body in open, closed and lifted poses; all 29 print
STL files watertight. Proof renders: `out/preview_iso.png`,
`out/preview_gripzone.png`, `out/preview_front.png` (flat-shaded mesh
projections — the HTML twin is the readable view).

## The clearance finding (why you measure pitch first)

Assumed shank 2.2 mm wide, 0.4 mm pads. Finger-to-neighbour gap:

| pitch P | finger 1.2 mm | finger 1.6 mm | finger 2.0 mm |
| --- | --- | --- | --- |
| 4.0 mm | −0.00 approach | overlap | overlap |
| **4.5 mm (assumed)** | **+0.50 approach** | **+0.10 approach** | overlap |
| 5.0 mm | +1.00 | +0.60 | +0.20 |
| 5.5 mm | +1.50 | +1.10 | +0.70 |

(Approach gap = reach-in clearance; closed gap is 0.2 mm/side larger.
Full table regenerates with the script and is live in the twin.)

At the assumed 4.5 mm pitch the default 1.6 mm printed finger has only
+0.10 mm approach margin — inside any realistic positioning error. So:
**measure P first.** If P ≥ 5.0 mm, printed 1.6 mm fingers are comfortable.
If P ≈ 4.5 mm, use 1.2 mm PETG-CF fingers or (better) 1.5 mm laser-cut
aluminium fingers — the STL pocket geometry is the profile to cut.
If P ≤ 4.0 mm, this parallel-jaw tip fails the brief's own clearance rule:
stop and reconsider the tip, per §05's first-decision gate.

Grip sizing (brief §05): capacity 2μN must exceed measured Fz with margin
and stay below shank damage. Both μ (lubricated) and Fz are outputs of this
bench, not inputs — the twin sliders only show the arithmetic.

## Digital twin

- `twin/bench-twin.html` — offline animated front/side sections, live
  clearance + grip verdicts, all six sequence phases, neighbours Work/Hold.
  Logic sweep-tested (72 parameter combos × 12 poses, no NaN); formulas
  cross-checked against the FreeCAD clearance table.
- `out/step/twin_01…03_*.step` + `out/twin_poses.json` — CAD poses
  (neighbours down / up / gripped-lifted) with the §05 sequence table for
  any simulator.
- **gemateg workstation** (`DESKTOP-7H2JAM9`, Isaac 6.3 at `D:/isaac63`):
  **run and verified 2026-12-31** via the hash-pinned bundle at
  `~/projects/Computenordic/Twin45-Bridge/NissenBench-20261231/`
  (launched remotely through the NOCA standalone agent’s terminal route).
  `status.json` = `DONE`, exit 0; 12 RTX stills in that folder’s `Results/`
  (all hashes match, all distinct, none black — `kit_run.py` asserts
  non-black captures). Key frames archived as `out/preview_gemateg_*.png`.
  Fixes required (in `make_isaac_stage.py`/`kit_run.py`): Material→Shader
  `outputs:surface` connection target, mesh `extent`+`doubleSided`, camera
  `clippingRange` (default near ~1 m clips this 0.4 m subject), physical-scale
  light intensities (key 1600 / fill 650), background after attach, and the
  Bigboy render-settings/DomeLight handling. The render adds presentation
  value only; the verdicts above remain analytic + CAD-checked. (The
  OpenShell-sandbox Lite path still cannot reach the VM — no route from the
  Docker netns to the VPN subnet; the standalone `noca-agent` path works.)
- **NOCA**: NVIDIA's computer-use agent harness is installed locally
  (CLI v0.0.1, evaluated 2026-12-21 — gateway registered/running, lifecycle
  stopped, no desktop ever linked). It is not a CAD converter: installing
  its controller on the shared `DESKTOP-7H2JAM9` would give a sandboxed
  agent computer/terminal control of a production engineering box, which
  the Dec-21 evaluation recommends only as a supervised trial on a
  disposable desktop. Not needed for this twin (the job bundle above runs
  under the owner's own RDP session); revisit as a separate supervised trial.

## What to 3D print

FDM, 0.4 mm nozzle. PETG for block/base/carriage (stiffness, creep);
PETG-CF preferred for fingers. STLs are exported in print orientation.

| File | Qty | Size mm | Material / notes |
| --- | --- | --- | --- |
| `01_base_plate.stl` | 1 | 190×125×8 | PETG, flat, 4 walls, ~20% gyroid. Needs ≥190×125 bed (not for 180 mm beds) |
| `02_needle_block.stl` | 1 | 56×34×44 | PETG, upright, 5 walls. No supports; grip-window roof is a 12 mm bridge |
| `03_comb_top_P*.stl` | 1 of 4 | 56×34×4 | flat, no support — print all 4 pitches |
| `04_comb_bottom_P*.stl` | 1 of 4 | 56×7×6 | flat, no support |
| `05_spring_bar.stl` | 1 | 48×8×4 | PETG; holds bought steel strip |
| `06/07_finger_L/R.stl` | 1+1 | 17.6×10×1.6 | **Weak axis critical**: print flat, 0.12 layers, 100% — or laser-cut 1.5 mm alu from this profile |
| `08_jaw_body.stl` | 1 | 20×13×12 | PETG upright; slider grooves bridge |
| `09_carriage.stl` | 1 | 52×6×26 | PETG upright; T8 nut pocket bridges |
| `10_radial_plate.stl` | 1 | 64×20×6 | flat |
| `11_rod_block.stl` | 2 | 14×12×10 | PETG upright, no support |
| `12_lift_knob.stl` | 1 | Ø26×14 | Reorient in slicer: axis vertical, face down (no support) |
| `13_yarn_arm_post.stl`, `14_yarn_arm.stl` | 1+1 | — | PETG |
| `15_camera_post.stl`, `16_camera_arm.stl`, `17_phone_clamp.stl` | 1 ea | — | PETG (camera sees the grip zone) |
| `18_indicator_bracket.stl` | 1 | — | PETG; dial indicator stem clamp |
| `19_gauge_adapter.stl` | 2 | 24×18×5 | PETG; force-gauge end adapters |
| `20_stop_collar.stl` | 3 | Ø12×6 | PETG lock collars for M6 stop pins |
| `21_jaw_arm.stl` | 1 | 16×14×10 | PETG flat |

**Do not print**: the needles (use real spares — printed surrogates are in
the STEP/twin only), springs, rods, screws, bearings, gauge, yarn.

### Bought parts

3× spare cylinder needles from the machine (essential) · 2× Ø8 rods +
2× LM8UU · T8 screw/nut (hand lift; NEMA17 mount is a later option) ·
M3/M4/M5/M6 screws + nuts (printed holes are clearance; heat-set inserts
optional) · steel retaining strip ~0.3×12 mm · silicone pad sheet 0.4 mm ·
jaw compliance spring · digital force gauge 0–50 N · dial indicator
0.01 mm · yarn + 20/50/100 g weights + eyelets · rubber feet ×4.

## Measure before trusting any dimension (checklist)

From `../Nissen.pdf` §04, on the actual machine / a spare needle:

1. Shank width × thickness (micrometer, straight section), length, butt
   profile; hook + latch geometry (photo).
2. Rim pitch: cylinder Ø at slot radius (P = 2R·sin(π/84)) and direct
   divider check over 10 slots.
3. Work/Hold shank protrusion at the rim → real stroke (sets `stroke` and
   stop-pin heights; bench grip window z 22–38 assumes stroke 8).
4. Exposed straight shank length available to jaws in **both** states.
5. Slot width/depth, retaining-spring position and force.
6. Yarn loop position vs shank at grip height — does yarn cross the jaw path?
7. Needle lateral play in its slot (dial indicator) → positioning-error budget.
8. Lift force Fz on a spare needle in-slot, lubricated, under yarn tension:
   10 pulls, record peak + median. Then pad μ on the same shank stock.

Then: set `P` in `build_bench.py`, re-run, print the matching pitch kit,
and run the §05 sequence in both neighbour states. Acceptance: centre
needle transfers Work↔Hold under tensioned loop; neighbours move <0.05 mm
(indicator); no yarn/loop/latch/hook contact; no slip, marking or bending.
Any failure → reject the tip, per the brief — the bench exists to make that
decision cheap and safe, off the machine.
