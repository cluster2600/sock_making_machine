# What one V5 Nissen would cost in Switzerland

**1 January 2027 · One prototype · CHF**

[Editable Excel workbook](Nissen-V5-BOM.xlsx) · [Print version](Nissen-V5-BOM.pdf) · [136 cost lines with sources](Nissen-V5-BOM.csv) · [V5 design](README.md)

**Budget CHF 88,266 if you contribute 480 hours, or CHF 183,448 if you hire out all the work.** The two builds use the same hardware. Both include a donor, custom tools, a dedicated Jetson, initial yarn and test equipment, delivery, paid work, Swiss VAT and a 25% reserve. The cost of a subsequent machine will depend on which tools, designs and tests can be reused.

| One machine, CHF | Owner contributes 480 h | All work hired |
|---|---:|---:|
| Components, stock, donor and trials before shop time | 35,671.62 | 35,671.62 |
| 127 hours of machining at CHF 130 | 16,510.00 | 16,510.00 |
| **Parts and fabrication** | **52,181.62** | **52,181.62** |
| Packing, transport and clearance | 1,380.00 | 1,380.00 |
| Paid design, assembly, integration and review | 11,760.00 | 82,200.00 |
| Subtotal before VAT | 65,321.62 | 135,761.62 |
| Swiss VAT at 8.1% | 5,291.05 | 10,996.69 |
| **Cash before reserve** | **70,612.67** | **146,758.31** |
| 25% reserve | 17,653.17 | 36,689.58 |
| **First-build budget** | **88,265.84** | **183,447.89** |

The owner case pays for 16 hours of electrical design, 36 hours of panel work and 24 hours of safety review and testing. The owner handles mechanical design, assembly, software, calibration and knitting tests. The hired case pays for all 556 hours. Both add the 127 shop hours separately. The task hours and reserve come from [V4 Economy](../v4/economy/Nissen-V4-Economy.xlsx). The new owner budget is CHF 8,979 higher, about 11.3%. No time saving from the simulation is assumed.

## How much has a published price?

| Pricing evidence in the BOM | Lines | Net CHF | Interpretation |
|---|---:|---:|---|
| List | 36 | 7,919.72 | Catalogue and distributor prices |
| Limited | 9 | 4,436.85 | Price visible, availability restricted or preorder |
| Market | 3 | 3,938.67 | Marketplace or surplus offer, quantity and condition to check |
| Resale | 1 | 1,795.76 | Used donor asking price |
| Proxy | 10 | 3,931.62 | Comparable product, variant or indicative pricing |
| Allowance | 48 | 10,467.00 | Provisional budget pending specifications or quotation |
| Fabrication | 27 | 19,692.00 | Material allowances and 127 shop hours, including trial fixtures |
| Bundle | 2 | 0.00 | Supplied with other purchases |

Published or advertised prices cover **CHF 18,091, or 34.7%** of the parts and fabrication subtotal. The remaining **CHF 34,091** needs quotes or engineering estimates. A source link on an allowance identifies the specification or prior estimate. It does not establish a sale price. Availability and freight have not been confirmed with sellers. This is a planning estimate for a simulated machine. A successful build, commercial certification and production throughput remain unproven.

## Prices that affect the decision

- **Donor.** [Kleinanzeigen](https://www.kleinanzeigen.de/s-sockenstrickmaschine/k0) showed a restored 84-slot Nissen with a 42-slot ribber in Hardegsen, advertised on 14 November 2026 at EUR 1,950 negotiable. Confirm the actual machine, included needles and both beds before ordering tooling.
- **Motion.** Seven [1-CLTES20 kits](https://www.omc-stepperonline.com/tes-series-1-axis-2-0nm-283-22oz-in-nema-23-closed-loop-stepper-kit-driver-cl57te-w-power-supply-1-cltes20) at USD 78.01 each include drivers, extension leads and 36 V supplies. Only three additional CL57TE drivers and extension sets are needed for the braked lifts. Four [50 mm](https://www.omc-stepperonline.com/nema-11-stepper-ball-screw-linear-actuator-1-0a-stroke-50mm-0-10nm-14-16oz-in-lead-2mm-0-07874-with-sensor-lmd11s18bam10-050) and [100 mm](https://www.omc-stepperonline.com/nema-11-stepper-ball-screw-linear-actuator-1-0a-stroke-100mm-0-10nm-14-16oz-in-lead-2mm-0-07874-with-sensor-lmd11s18bam10-100) stages in total were listed for preorder at USD 221.90 each. The 13 [ROBOTIS servos](https://shop-global.robotis.com/shop/item.php?it_id=902-0171-000) are USD 89.90 each.
- **Sensing.** The 14 [Omron end switches](https://de.rs-online.com/web/p/endschalter/2155026) at EUR 137.87 add CHF 1,777.50 before VAT. The three force-sensing channels total CHF 4,468.34. That uses a [USD 814 LSB201](https://www.logicbus.com/QSH02032_p_31057.html) as a placeholder for each LSB200 and a [USD 898 surplus IAA100](https://www.radwell.com/Buy/FUTEK/FUTEK/FSH03863) per channel. [FUTEK](https://www.futek.com/store/instruments/analog-amplifier/strain-gauge-analog-amplifier-voltage-output-iaa100/fsh03863) labels FSH03863 legacy. The current [FSH04939 at USD 715](https://www.logicbus.com/FSH04939_p_36254.html) would save about CHF 478 net across three units if the wiring, calibration and output checks pass. That saving is excluded.
- **Custom parts.** Get a shop quote for the 84-finger comb, transfer tools, folding crown, linking mechanism and fixtures first. Each CHF 10/hour change in the shop rate moves the net cost by CHF 1,270 and the budget with VAT and reserve by CHF 1,716. The [R+W limiter](https://shop.bj-gear.com/en_eur/sk2-10-74-d-torque-limiter-adjustment-range-4-12-nm) is only a price reference. Its 12/16 mm bores do not match the 14 mm output. Confirm the shaft, release torque and adapter before buying.
- **Open quotes.** Also request exact prices for the RLS scales and tapes, Schmidt yarn tension sensors, ZMotion controller and remote I/O. Confirm the stock of the [Jetson kit](https://ch.rs-online.com/web/b/nvidia/) and four linear stages before scheduling assembly.

## How to update a quote

1. In **BOM**, change the order quantity, price, currency, included tax fraction or shop hours per unit. Use the price per pack where the unit is a pack. A fabrication price covers stock and bought-in items. If a shop quotes a finished part including labour, enter the full unit price and set its shop hours to zero.
2. In **Work**, update the hours and specify which tasks the owner pays someone else to do. In **Rates**, revise exchange rates, freight, tax, workshop and labour rates or the reserve. **Summary** recalculates both options. The CSV is a snapshot of the BOM only.
3. Use **Trace** to find all 131 [design decisions](coverage.csv) and the corresponding purchasing lines. The 56 [catalogue entries](catalog.csv) account for 184 displayed instances. An installed count can differ from an order quantity because a kit contains multiple parts, suppliers sell in packs and schematic frames and guards are purchased by length or area. Shared lines are charged once.

Amounts use the [31 December 2026 ECB reference rates](https://www.ecb.europa.eu/stats/exchange/eurofxref/shared/pdf/2026/12/20261231.pdf) of CHF 0.9209 and USD 1.0585 per EUR, plus [EGP 56.36 per EUR](https://geneh.app/en/currencies/eur/2026-12-31) for two pulleys. The workbook removes identified Swiss retail VAT before applying [Swiss VAT](https://www.estv.admin.ch/en/vat-rates-switzerland) once to the cash subtotal including [delivery and handling](https://www.bazg.admin.ch/en/assessment-basis-import-tax-vat-act). It assumes no input tax recovery. Totals use unrounded values. [ETH Zürich workshop rates](https://ethz.ch/content/dam/ethz/special-interest/dual/workshopplatform-dam/files/Stundenstze/Stundensaetze_ETH_Werkstattumgebung.pdf) and [AGT service rates](https://www.agt-ag.ch/images/pdf/Regietarife%202026.01.01_d.pdf) serve as benchmarks. The estimate excludes premises, site upgrades, formal certification, an Isaac Sim workstation and ongoing production costs.
