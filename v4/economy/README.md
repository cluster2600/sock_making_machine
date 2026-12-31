# V4 Economy · Lower-cost drives for the Nissen

[Editable budget](Nissen-V4-Economy.xlsx) · [131-line parts list](Nissen-V4-Economy.csv) · [Original V4 budget](../cost.md) · [Cycle and film](../README.md)

**CHF 79,287 and 480 hours of owner work** is the planning budget for one Swiss prototype. Cheaper motion hardware removes CHF 13,659 from parts and machining. Over four fifths of that saving comes from the needle picker and ribber shuttle. The concept still targets a complete pre-threaded sock, including automatic cast-on, transfers, toe closure and discharge.

## One-machine comparison

| CHF, rounded | V4 | V4 Economy | Saving |
| --- | ---: | ---: | ---: |
| Parts and machining, net | 59,195 | 45,536 | 23.1% |
| Owner build including VAT, before reserve | 77,718 | 63,429 | 18.4% |
| Owner build including reserve | 97,148 | 79,287 | 18.4% |
| Fully hired including reserve | 186,114 | 174,469 | 6.3% |

The two owner budgets include the donor and outsourced precision machining. Economy adds 32 owner hours and four paid wiring hours. Its cash cost is CHF 45,536 for components and fabrication, CHF 1,380 for freight and clearance and CHF 11,760 for 76 hours of qualified electrical and safety work. The hired case pays CHF 82,200 for all 556 hours outside the machine shop. The 125.5 shop hours are already in the parts list. At CHF 155/hour, another 56 engineering hours could consume the entire hired saving.

Both versions use the same [31 December 2026 exchange rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html), [Swiss VAT of 8.1%](https://www.estv.admin.ch/en/vat-rates-switzerland) without recovery and a 25% reserve on gross cash cost. Only 15.7% of Economy parts spending has a direct list or resale price. CHF 38,392 consists of custom parts, allowances and comparable products. No supplier has quoted a working cell.

**If a fully equipped precision shop is available**, doing all machining in-house at an assumed CHF 20/hour cash cost brings the budget to CHF 60,633 and 605.5 owner hours. The estimate assumes equal productivity and already-owned equipment. This further reduction is a change in who does the work. It excludes machine acquisition and pay for the owner's labour. Set the in-house share and incremental cost in **Comparison** cells C26 and C27. Set C26 to zero to reproduce the main owner budget. The original V4 column remains fixed while the other columns recalculate from the yellow inputs.

## Where the design changes

| Subsystem | V4 net CHF | Economy net CHF | Mechanical change |
| --- | ---: | ---: | --- |
| Crank and timing | 2,861 | 1,686 | Geared closed-loop stepper and revised hub |
| Heel and toe picker | 9,713 | 2,960 | Two 50 mm screw slides and independent readouts |
| Ribber transfer | 9,107 | 4,548 | Two 100 mm screw slides and a compliant fork |
| Cast-on | 3,576 | 2,672 | Braked 100 mm screw lift |
| Toe pickup and transport | 6,071 | 5,168 | Second braked lift, separate from the comb |
| Linking and delivery | 6,070 | 5,865 | Belt-reduced fold and index drives |
| Control and vision | 7,031 | 7,956 | More pulse channels, position sensing, switches and I/O |
| Power and protection | 4,719 | 4,634 | Retain protection and simplify the jaw supply |

The donor, frame, guards, yarn path, take-down and test equipment stay at V4 cost. The original [film](../Nissen-V4.mp4) shows the sequence. The Economy drives have yet to be fitted or simulated under load.

### 1. Drive the crank through a limiter

A [1-CLTES20 kit](https://www.omc-stepperonline.com/tes-series-1-axis-2-0nm-283-22oz-in-nema-23-closed-loop-stepper-kit-driver-cl57te-w-power-supply-1-cltes20) at US$80.77 includes motor, encoder, CL57TE driver, cables and 36 V supply. Add the [EG23-G5-D8 reducer](https://www.omc-stepperonline.com/eg-series-planetary-gearbox-gear-ratio-5-1-backlash-15-arc-min-for-8mm-shaft-nema-23-stepper-motor-eg23-g5-d8) at US$34.09. Connect its 14 mm output to a supported hub, adjustable mechanical torque limiter and reversible crank adapter. Keep the Omron encoder on the machine side of the limiter to detect slip and reversal error.

For comparison with V4's 5.1 N·m at 29.2 rpm candidate rating, a 5:1 reduction at the catalogued 94% efficiency would require 1.09 N·m at 146 motor rpm before acceleration. The catalogue's 2 N·m holding torque cannot establish that operating point. Measure actual torque through loaded reversals, allowable donor torque, crank-to-cam ratio and backlash. Use the measured duty and drive curve to decide whether the kit passes. The comparison does not set a torque limit.

### 2. Keep the two tools separate

Use four [Stepper Direct OSP001602 kits](https://stepperdirect.com/products/mini-motorized-linear-translation-stage-cnc-sliding-table-with-nema-11-stepper-motor-tb6600-driver-kit/), two 50 mm at US$45.99 for picking and two 100 mm at US$55.99 for transfers. The **US$203.96** includes NEMA 11 motors and TB6600 drivers. For each head, mount the vertical slide on the radial carriage. Keep separate indexing arcs, a return or retention device for gravity loads, two travel switches per slide and independent position scales. Retain the compliant XC330 jaw and its TTL link. The transfer fork needs its own overload sensor.

The [saved trace](../Nissen-V4.csv) alternates between groups of 42 transfers, 54 heel picks, 14 transfers and 51 toe picks. A shared head is possible in sequence. Two extra small slides cost about US$92, so the first prototype avoids a changeover mechanism and the need to realign the two tips after each change.

Before purchase, confirm screw lead, drive current setting for the 0.6 A motor, loaded travel, off-axis moments, missed steps and backlash at the tip. The supplier lists a 1 kg maximum vertical load. Do not infer allowable grip force from it. Test actual loads, vertical retention and alignment after reversing. A single missed or double loop fails the trial. Slow the cycle to wait for feedback.

If these kits fail, four [50 mm](https://www.omc-stepperonline.com/nema-11-stepper-ball-screw-linear-actuator-1-0a-stroke-50mm-0-10nm-14-16oz-in-lead-2mm-0-07874-with-sensor-lmd11s18bam10-050) and [100 mm](https://www.omc-stepperonline.com/nema-11-stepper-ball-screw-linear-actuator-1-0a-stroke-100mm-0-10nm-14-16oz-in-lead-2mm-0-07874-with-sensor-lmd11s18bam10-100) LMD11 stages in the same two-plus-two mix with [DM320T drivers](https://www.omc-stepperonline.com/digital-stepper-driver-0-3-2-2a-10-30vdc-for-nema-8-11-14-16-17-stepper-motor-dm320t) price at US$942.60. This adds about CHF 643 net before adaptation and retesting. They were listed for pre-order.

### 3. Keep both vertical lifts braked

For each lift, use a [VXB 1123-4652 stage](https://vxb.com/products/linear-motion-stage-actuator-with-1204-ball-screw) at US$149.99. Replace the included motor with a [23HS30-5004D-E1000-B280](https://www.omc-stepperonline.com/s-series-nema-23-closed-loop-stepper-motor-2-0nm-283-28oz-in-with-2-8nm-396-51oz-in-electromagnetic-brake-23hs30-5004d-e1000-b280) at US$68.10, [CL57TE](https://www.omc-stepperonline.com/te-series-closed-loop-stepper-driver-0-5-7-0a-24-50vdc-for-nema-17-23-24-stepper-motor-cl57te) at US$32.07 and [extension set](https://www.omc-stepperonline.com/1-7m-67-awg20-motor-and-encoder-extension-cable-kit-for-nema-23-and-24-closed-loop-stepper-motors-ce2-m2-20) at US$10.86. Budget US$261.02 per drive assembly before mounting, brake interface and retention. Use the allocated 24 V supplies. No credit for the two stock motors.

The new body is 80.5 mm longer. Check the 8 mm shaft coupling, rated load, stops and actual stroke with the carrier fitted. The 76 mm comb and 85 mm pickup motions in the model leave just 24 mm and 15 mm of total travel margin. Include a separate load catch and a [brake interface relay](https://ch.rs-online.com/web/p/elektromechanisches-interfacerelais/3588301) subject to electrical review. The [driver manual](https://www.omc-stepperonline.com/download/CL57TE_user_manual.pdf) limits the brake control output to 100 mA. Validate power loss, controlled stopping and restart prevention before any powered knitting trial.

### 4. Index the toe linker by whole motor steps

Use two [1-CL42T-S04-V41 kits](https://www.omc-stepperonline.com/1-axis-closed-loop-stepper-cnc-kit-42ncm-59-48oz-in-nema-17-motor-driver-1-cl42t-s04-v41) at US$48.04 each with separate 20-tooth motor and 84-tooth driven pulleys. Retain the two output encoders, physical fold stops and positive retention. Validate pulley clearance, belt tension, tooth engagement and loaded fold torque.

A 1.8° stepper turns 200 full steps per revolution. The 84/20 reduction gives 840 full steps per output revolution. That makes one of 84 pitches exactly **10 full motor steps**. For the 42 stitch positions, absolute targets run from 0 to 410 in steps of 10. The separate fold turns 180° in 420 steps. These are geometric equivalents. Convert to driver pulses only after confirming gearing and configured resolution. Require actual output position, settled motion and a clear needle before advancing.

### 5. Keep the controller and safeguards

Allow for 16 pulse/direction axes. Seven come from the original auxiliary drives, one drives the crank, four serve the two tools, two lift the comb and crown, and two fold and index the toe. Keep the Jetson for vision, PLC for sequencing, motion controller for timed moves and independent protective functions. The parts budget includes extra channels. Final channel mapping, supply capacity, emergency stopping and guard locking require engineering review. See [Suva's unexpected-start checklist](https://www.suva.ch/67075.d).

## Lowest-cost experiment

Start with a spare needle in the [manual fixture](../../bench/README.md). Characterise the force and clearance first. Then bench-test one US$45.99 slide with a representative load on an isolated guarded rig. This price covers the slide kit alone. Prove grip, release, repeatability and a live transfer in each direction before committing to the full set. A short opposed-loop seam test is still required before building the entire 84-hook crown.
