# V4 · What would one Nissen prototype cost?

[Editable Excel budget](Nissen-V4-BOM.xlsx) · [118 priced lines as CSV](Nissen-V4-BOM.csv) · [Actuator candidates](actuators.md) · [Simulated cycle](README.md)

**Switzerland, 31 December 2026.** Allow roughly **CHF 97,000 and 448 hours of your own time**, or **CHF 186,000 with all work contracted**. Both budgets cover one first build from a used 84-slot Gustav Nissen with a matching 42-slot ribber. The target is one sock from pre-threaded yarn through cast-on, knitting, 56 loop transfers, toe linking and discharge. Only the simulated sequence has run.

## Cash needed for one build

| CHF, rounded to the nearest franc | Owner builds | All work hired |
| --- | ---: | ---: |
| Parts, fabrication and test equipment | 59,195 | 59,195 |
| Freight, donor transport and clearance | 1,380 | 1,380 |
| Electrical design, wiring and safety review | 11,320 | 11,320 |
| Design, software, assembly and trials | 0 | 65,840 |
| **Net cost** | **71,895** | **137,735** |
| Swiss VAT | 5,823 | 11,157 |
| **Cash before reserve** | **77,718** | **148,892** |
| First-build reserve, 25% | 19,430 | 37,223 |
| **Budget with reserve** | **97,148** | **186,114** |

Totals use unrounded amounts. Both columns include 72 paid hours for electrical and safety work. The owner contributes the other 448 hours without charge in the first column. The second pays for all 520 hours. The 121.5 machining hours are separate and counted once in the parts cost. The reserve is a planning choice. Several redesigns could exceed it.

## Where the CHF 59,195 goes

| Subsystem | Lines | Net CHF | Includes |
| --- | ---: | ---: | --- |
| Donor and spares | 4 | 2,001 | Complete machine, spare needles, service kit |
| Frame and enclosure | 7 | 2,563 | Reversible mount, guards and doors |
| Crank and phase sensing | 6 | 2,861 | PH42 servo, mechanical limiter and output encoder |
| Heel and toe picker | 11 | 9,713 | Two LINAX axes and controllers, arc carriage, jaws and force sensor |
| Cast-on | 6 | 3,576 | 84-finger comb, braked slide, driver, cables and release |
| Ribber transfer | 13 | 9,107 | Two Zaber stages, transfer tools, indexing, dial lift and parking |
| Yarn and take-down | 11 | 3,213 | Two colours, tension sensing, clamps, cutters and rollers |
| Pickup and transport | 9 | 6,071 | 84-hook split crown, lift, carriage and docking |
| Linking and discharge | 10 | 6,070 | Fold and index servos, needle, looper, trimming and ejection |
| Control and vision | 16 | 7,031 | Jetson, cameras, motion controller, PLC, I/O and software |
| Power and protection | 17 | 4,719 | Supplies, cabinets, harnesses, interlocks and stop hardware |
| Tests and first articles | 8 | 2,270 | Fixtures, gauges, torque logger hire, yarn and consumables |
| **Total** | **118** | **59,195** | |

## What the prices mean

Only **28% of the net parts cost** comes from published product prices and the used-machine listing. The remaining CHF 42,622 consists of CHF 7,980 in comparable or historical prices, CHF 18,767 in custom fabrication and CHF 15,875 in other estimates. A 25% increase across these three categories alone adds about CHF 10,656 before VAT and reserve.

- The [Hardegsen listing](https://www.kleinanzeigen.de/s-sockenstrickmaschine/k0) dated 14 November 2026 asked €1,950 for a restored 84/42 machine. Availability and the condition of both beds need confirmation.
- Published prices include the [ROBOTIS crank servo](https://shop-global.robotis.com/shop/item.php?it_id=902-0081-001), [Zaber stages](https://www.zaber.com/products/linear-stages/X-LSM-E/specs?part=X-LSM100B-E03) with controllers and two [Oriental Motor slides](https://catalog.orientalmotor.com/item/ezs-straight-type-linear-slides-az-dc/ezs4-straight-type-linear-slides-az-dc/ezsm4d010azmk) with drivers and cables priced separately. US prices are benchmarks. Obtain Swiss offers with freight, compatible cabling and lead times.
- The Swiss picker uses May 2025 export values for the [LINAX stages](https://www.volza.com/p/linear-motor/hsn-code-8501/import-data/imports-in-vietnam/origin-switzerland/) and [XENAX controllers](https://www.volza.com/p/motor-controller/hsn-code-8537/import-data/imports-in-vietnam/origin-switzerland/). Request a current two-axis quote with the matching harnesses. The [closed-loop stepper kits](https://www.omc-stepperonline.com/tes-series-1-axis-2-0nm-283-22oz-in-nema-23-closed-loop-stepper-kit-driver-cl57te-w-power-supply-1-cltes20) stand in for seven unsized drives. Their estimates already include drivers and supplies.
- Custom pieces use a stock or bought-in component allowance plus estimated shop time at CHF 130/hour, based on [ETH workshop rates](https://ethz.ch/content/dam/ethz/special-interest/dual/workshopplatform-dam/files/Stundenstze/Stundensaetze_ETH_Werkstattumgebung.pdf#page=1). The [AGT rate card](https://www.agt-ag.ch/images/pdf/Regietarife%202026.01.01_d.pdf#page=1) provides Swiss benchmarks of CHF 110, 155 and 195/hour for fitting, technical and specialist work. Hours, materials and the mix of trades are estimates.
- [ECB reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html) give CHF 0.9209 and USD 1.0585 per euro. The model converts USD by division. It assumes [8.1% Swiss VAT](https://www.estv.admin.ch/en/vat-rates-switzerland) on purchases, paid labour and [delivery and handling](https://www.bazg.admin.ch/en/assessment-basis-import-tax-vat-act), with no VAT recovery. Supplier prices are treated as net of foreign tax. Freight is an allowance.
- An equipped workshop, basic hand tools and the existing simulation workstation are assumed. Building work, formal product certification, automatic rethreading, continuous production trials and operating costs are outside this budget. The design still needs risk assessment and physical validation before powered use.

## What to spend first

Start with the donor, spares and test equipment in groups 01 and 12. Together they cost **about CHF 4,271 before freight, labour and VAT**, already included above. Confirm the [dimensions](../twin/measurements.md), measure crank torque and [test one needle](../bench/README.md). Demonstrate a transfer in each direction and a short seam on opposed live loops before committing to the drives. The picker and transfer systems alone account for CHF 18,819.

## Updating the estimate

Edit yellow cells in **Parts**, **Work** and **Rates**. **Summary** recalculates both budgets. Enter net prices in the currency shown. For a fixed all-in fabrication quote, set the corresponding shop hours to zero and enter the complete unit price. Set quantity to zero for equipment already owned. Filter Parts by evidence to prioritise quotations. The CSV is a static parts snapshot with extra decimal places so the converted amounts reconcile.

The custom assemblies are priced as lots. Final drawings, interface measurements, torque limits, an electrical schedule and fitted hardware tests are still needed before issuing a purchase list.
