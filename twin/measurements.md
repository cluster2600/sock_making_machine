# Gustav Nissen Schnell-Stricker dimensions

Research checked 31 December 2026. No individual machine has been purchased or measured. The numbers below describe different pieces of evidence. Only the slot count informs the illustration. Leave the [physical calibration](calibration.template.json) blank until the actual installation is measured.

## What the sources establish

| Feature | Value | Evidence and use |
| --- | --- | --- |
| Standard cylinder | 84 slots, **4.285714°** per slot | [Old Tyme Stockings museum](https://www.oldtymestockings.com/sock_machines_german.html) identifies the Hamburg machine. The angle is 360° divided by 84, assuming equal spacing. |
| Standard ribber | 42 slots, **8.571429°** per slot | [Museum specification](https://www.oldtymestockings.com/sock_machines_german.html). Count the actual grooves, including empty ones. |
| Alternative set | 132 cylinder / 66 ribber | [Owner's report after delivery](https://www.strickforum.de/forum/viewtopic.php?t=32892). The same purchase included a second set. Confirm the installed pair. |
| Yarn guide width | **53 mm** | [One owner's comparison](https://www.strickforum.de/forum/viewtopic.php?p=233663#p233663). The post gives no datums, uncertainty or serial number. Use for identification only. |
| Candidate cylinder needle | Levana 66.117 G01, nominally **66 mm long × 1.17 mm thick** | [Nissen spare-parts discussion](https://www.strickforum.de/forum/viewtopic.php?t=38329) names the part. [Groz-Beckert, p. 9](https://www.groz-beckert.com/mm/media/en/web/pdf/Socks.pdf#page=9) explains the length and thickness codes for sock needles. This is a nominal inference. Verify the installed shank at the grip point. |
| Candidate ribber needle | Vora 40.112 G01 | [Owner comparison](https://www.strickforum.de/forum/viewtopic.php?p=229387#p229387) with the earlier Bera. See below. |

### Ribber needles measured side by side

All dimensions in mm. The [reported measurements](https://www.strickforum.de/forum/viewtopic.php?t=35327) apply to loose parts. The [Nissen discussion](https://www.strickforum.de/forum/viewtopic.php?t=38329) advises against mixing the types.

| Needle | Overall length | Kulierlänge as reported | Hook height | Thickness |
| --- | ---: | ---: | ---: | ---: |
| Vora 40.112 G01 | 40.00 | 26.2 | 3.0 | 1.12 |
| Bera 39.116 G01 | 39.5 | 25.7 | 2.7 | 1.16 |

The Vora and Bera work in the ribber. The proposed picker grips a cylinder needle. The yarn guide width, the optical marker's radius and the diameter through needle centres are three independent measurements.

## Dimensions still needed

1. **Pitch circle.** Request a square-on photograph with a ruler at the rim plane. Ask for the distance between the centre lines of two opposite slots, such as slots 1 and 43 on the 84. Also measure the straight chord from slot 1 to slot 11. The shell outside diameter is a different measurement.
2. **Spare cylinder needle.** Measure the straight gripping section in both axes, usable shank length, butt projection, hook, latch and protrusion above the rim in both working and held positions. Their height difference gives the movement the picker must accommodate.
3. **Drive.** Identify which ring rotates. Record crank revolutions per cam revolution and direction on reversal. Measure shaft diameter, exposed length, retention feature, offset from the axis and mounting face. Establish loads only on the actual mechanism.
4. **Camera.** The [optical calibration](README.md) measures the marker orbit from video. It cannot determine the needle pitch circle by itself.

For equally spaced slots let N be their count and D the diameter through slot centres. Straight adjacent centre spacing is D × sin(π/N). Arc spacing is πD/N. For a measured chord spanning ten intervals, D = chord / sin(10π/N). Dividing that long chord by ten underestimates adjacent spacing. Check both measurements before choosing the [bench comb](../bench/README.md).

## Seller request in German

> Guten Tag, könnten Sie bitte ein Foto vom Typenschild und ein Foto senkrecht von oben mit einem Lineal auf Höhe des Zylinderrands schicken? Wie viele Nuten haben Zylinder und Rippenscheibe? Bitte messen Sie von der Mitte einer Nadel-Nut bis zur Mitte der genau gegenüberliegenden Nut und zusätzlich von Nut 1 bis Nut 11. Ein Foto einer losen Zylindernadel neben einem Messschieber und ein kurzes Video beim Vorwärts- und Rückwärtskurbeln, möglichst beim Stricken einer Ferse, wären sehr hilfreich. Vielen Dank!
