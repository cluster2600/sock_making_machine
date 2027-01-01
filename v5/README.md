# V5 · A motorised Gustav Nissen in Isaac Sim

[OpenUSD scene](Nissen-V5-USD.zip) · [RTX captures](Nissen-V5-RTX.zip) · [Component catalogue](catalog.csv) · [All 131 design decisions](coverage.csv) · [Run record](run.json)

[One-machine budget](cost.md) · [Excel workbook](Nissen-V5-BOM.xlsx) · [PDF](Nissen-V5-BOM.pdf) · [CSV with sources](Nissen-V5-BOM.csv)

[![Isaac Sim views of the machine, transfer, heel and toe stations](preview.jpg)](Nissen-V5-RTX.zip)

**The model completes one sock with simulated feedback.** It starts indexed, with both yarns threaded and clamped and the linker loaded. The 84-slot cylinder and 42-slot ribber remain an example configuration. No physical Nissen, encoder data or Jetson was available. The model cannot establish that a hook caught yarn or that a motor has enough torque.

## Inspect the assembly

Unzip the scene, open `V5.usdc`, select `/World/Camera` and scrub frames 0–1661. The timeline runs at 12 samples per second for inspection. It gives no production rate. The transfer detail at left and linking station at right are separated to expose their motions. The cabinet disappears for close-ups and the index motor is cut away after frame 1523. The final view isolates the intended sock shape.

| Frames | What to inspect |
| --- | --- |
| 0, 82, 113 | Full inventory, comb and alternating catches, then the cuff |
| 177, 213, 260 | The shuttle moves loops to the cylinder for wider ribs |
| 428, 447, 565 | The dial rises before parking. The picker holds and returns needles as the crank reverses |
| 850, 888, 902 | Crank train, reverse transfer of seven instep loops and the blue-grey foot |
| 1058, 1070, 1280 | Second park and red toe. Slots 13 and 30 return at one stop |
| 1490, 1509, 1524 | The crown collects 84 loops, then the two halves dock and fold |
| 1550, 1620, 1637, 1661 | The linker joins 42 pairs before release and simulated bin confirmation |

Select a part under `/World/Equipment` to see its `v5:model`, `v5:source`, related budget rows and fit checks. For example, select `/World/Equipment/Index/Motor` and follow its driver, controller and load relationships. Its target and absolute pulse count change as the head advances. The cable, electronics, tools and guards use schematic shapes. Their display positions do not prescribe mounting or clearance. The crown hand-off is a change of station, with no solved transport trajectory.

## What changed from V4 Economy

The [catalogue](catalog.csv) lists 56 product or material entries, represented by 184 instances. Counts include elements of kits. Order each kit only once. The [decision table](coverage.csv) maps each line of the [previous estimate](../v4/economy/Nissen-V4-Economy.csv) to a machine interface and a remaining check.

| Classification | Rows | Meaning |
| --- | ---: | --- |
| selected | 69 | At least one sourced product or material in the scene. Some lines also need brackets, leads, settings or option confirmation |
| provision | 31 | Selection depends on measured geometry, loads, wiring routes or site requirements |
| custom | 22 | Purpose-made tooling, including picker tips, transfer fork, comb and split crown |
| donor | 1 | Confirm model, condition, slot geometry, ribber registration and drive ratio |
| excluded | 8 | Test equipment, consumables and bench supplies outside the installed model |

These are **engineering candidates**. Some entries are product families or proposed order codes. The four LMD11 stages were offered for preorder. The [earlier comparison](../v4/economy/README.md#2-keep-the-two-tools-separate) puts that substitution alone at about CHF 643 extra net before fitting. The additional dial lift, feedback and integration also change cost. The [V5 cost breakdown](cost.md) includes these changes and separates advertised prices from estimates.

| Axis | Drive choice | Modelled motion |
| --- | --- | --- |
| 0 crank | 1-CLTES20, EG23-G5-D8, adjustable SK2 limiter | 5:1 reduction. A 1:1 donor crank-to-cam ratio is only a placeholder |
| 1–2 picker | Two LMD11S18BAM10-050 and DM320T | X and Z each span 13 mm in 50 mm |
| 3–4 transfer | Two LMD11S18BAM10-100 and DM320T | X spans 64 mm and Z spans 48 mm in 100 mm |
| 5–7 | Three 1-CLTES20 kits | Picker and shuttle indexing, plus 107 mm dial park |
| 8–10 | Three VXB 1123-4652 stages with 23HS30-5004D-E1000-B280 motors and CL57TE drivers | Comb 76 mm, pickup 85 mm, dial 41 mm. Each has 100 mm nominal stroke |
| 11 | 1-CLTES20 | Carrier endpoints shown 550 mm apart in the display |
| 12–13 | Two 1-CL42T-S04-V41 kits, each with 20T and 80T pulleys | 180° fold and 41 index moves across 42 toe pairs |
| 14–15 | Two 1-CLTES20 kits | 42 stitch events and 159 courses. Roller diameter, feed per course and looper timing are open |

The [C++20 simulation core](core/cycle.cpp) tracks all 84 loop owners. A confirmation must match the expected operation, sequence and applicable slots or count. A failed response latches a stop for that job. The [event log](events.csv) has one row per accepted confirmation. The scene samples this state using `/World/Cycle.v5:eventId`. V4 supplies intermediate poses and a separate reference for comparison. No output is sent to a physical drive.

For the 4:1 toe index, calculate each absolute target as `round(k × 6400 / 84)` for k = 0…41 at an assumed 1,600 pulses per motor revolution. Repeatedly adding 76 pulses would end eight pulses short. Absolute targeting ends at 3,124. The model's maximum rounding error is 0.026786° across the fold and index. Actual accuracy depends on the drive, transmission, alignment and load.

## Controls and first physical trials

- The ZMC416BE allocation uses 15 differential pulse channels and one single-ended channel for take-down. Verify levels, driver settings, timing and isolation. Four LM10 readheads would report slide positions through two ZIO16082M modules. Three differential Omron encoders would check the cam and both belt outputs. Measure update latency and direction on a bench before relying on this allocation.
- The 13 XC330-T288-T auxiliaries share a proposed TTL bus. Horn motion shows a state fraction only. Validate linkage force and stop behaviour individually. The seven slides have 14 end switches. The three large vertical axes need independent retention. The two small vertical axes also need a physical restraint.
- The Siemens PLC and analogue module would acquire three amplified force channels and two tension signals. The Jetson Orin Nano Super is for inspection and logging. Test focus, real USB bandwidth and frame age with the four OV9281 cameras. Begin with staggered stills while stopped. Neither the cameras nor the software stop tests establish machine safety.
- **Before purchasing the full set**, measure start, running and reversal torque by hand on the actual Nissen. Check the needle path, bed pitch, backlash and tool envelope. Bench-test one transfer in each direction with yarn, then one opposed pair on a linker jig. A dropped, doubled or damaged loop fails the trial. Verify independent guarding, retention, restart prevention and power isolation with a qualified machine builder. Incoming power, inrush, protection, heat, safety functions and mounting remain unsized.

## Reproduce the checks

Use a C++20 compiler and Python with NumPy and OpenUSD Python bindings. The published build used Python 3.12. Run from the repository root. Building replaces the V5 scene archive.

```sh
mkdir -p build/v5
c++ -std=c++20 -O2 -Wall -Wextra -Werror -pedantic v5/core/*.cpp -o build/v5/cycle
build/v5/cycle --test v4/Nissen-V4.csv
build/v5/cycle --csv > build/v5/events.csv
cmp build/v5/events.csv v5/events.csv
python v5/build.py
python v5/validate.py
python v4/check.py build/v5/V5.usdc
usdchecker build/v5/V5.usdc
```

For Isaac Sim 6.3, put `V5.usdc`, [render.py](render.py), [program.py](../v4/program.py), [cycle.py](../v3/cycle.py), [kit_run.py](../v3/kit_run.py) and [nissen.kit](../v3/nissen.kit) together in a fresh job folder. From that folder run the installation's `python.bat render.py`. The shared runner advances the full timeline and writes 22 selected captures plus timing and chapter data to `Results`. To check a capture folder, install Pillow and run `python v5/validate.py path/to/Results`. This rejects missing, blank and mistimed views. The [run record](run.json) identifies the exact scene and captures. The machine rendering is kinematic. No yarn-contact physics, physical actuation, validated safety circuit or closed-loop Jetson test is included.
