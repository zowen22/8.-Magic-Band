# LED ring board (Mk1, not yet built)

One board between the shell's outer circle and the mouse outline: 38 side-emitting LEDs facing out, 34 facing into the cutout, one XH 4-pin plug at 12 o'clock. Replaces the LED Host part and both strips. 0.8 mm, 2 layers, all parts on top, no copper pours.

## To order (JLCPCB)

- Files: `MagicBand_LEDRing_Gerbers.zip`, `MagicBand_LEDRing_BOM.csv`, `MagicBand_LEDRing_CPL.csv`.
- Options: 2 layers, **0.8 mm**, **black** solder mask, vias tented, assembly top side only. These are chosen on the order page, not set by the files.
- **Check every rotation in the placement preview.** 2026-12-27: all 72 LEDs were 180 degrees off (JLCPCB draws C52941387 with pin 1 at the left and the lens down at 0); fixed in the CPL, as J1 already was. The preview draws no lens for this LED, so confirm on JLCPCB's placement drawing. For an LED, the lens must face away from the board centre on the outer ring and into the cutout on the mouse ring; pin 1 (DIN) is at the right-hand end seen from above with the lens pointing up. A wrong LED rotation ruins the board.
- LEDs are MSL 5a: bake / dry-pack per JLCPCB's prompt; rework needs a 70-75 C, 24 h bake first.

## Plug and cable

| Pin | This board | Main board J6 |
|---|---|---|
| 1 | GND | 5V |
| 2 | Mouse data | Outer data |
| 3 | Outer data | Mouse data |
| 4 | 5V | GND |

The order is mirrored because a flat double-ended XH cable lands pin 1 on pin 4. **Meter the real cable before powering.** Pin 1 follows the JST XH convention; the clone connector's drawing (C3029469) does not mark it.

Backup holes (1.0 mm, 2.54 pitch) left of the plug, in parallel with it, top to bottom: **5V, GND, MSE, OUT**. Trim solder tails flush; the board's back lies on the shell.

## LED order (for firmware)

Both chains run **clockwise seen from the LED side**, which is **counter-clockwise seen from the front of the ornament** (matches the current strip's spin).

| Chain | LEDs | Index 0 (file XY from shell axis) |
|---|---|---|
| Outer | 38 (D1-D38) | D1, just right of 12 o'clock (3.2, 38.5) |
| Mouse | 34 (D39-D72) | D39, top centre of the mouse outline (-0.4, 13.8) |

Colour order GRB, 12 mA per channel: about 2.6 A full white, 1.0 A at the firmware's 40% cap. Calculated board drop (5V + GND): 91 mV full white, 37 mV at 40% (copper only; cable and connector not included).

**To test fit, print `PRINT_ME_LED_board_fit.stl`** (exported from the final board, flat side down). `LED_board_dummy.stl` is the older concept.

## Mechanical

- Five 3.3 mm unplated holes (footprint names still say 3.1mm). Four take new stake pins at (0, 35.3), (0, -35.3), (-34.8, 0), (34.8, 0), with no parts or exposed copper under a 4.6 mm head.
- The fifth, at (25.5, -6.2), passes one of the **reader's** existing stake pins. Nothing is staked on this board there. **Do not trim that pin.**
- Changes from the printed dummy: plug moved to y = 27.0 (the real connector body is 15 mm wide, the dummy assumed 12.5), backup holes moved to x = -9.3, three mouse LEDs near the reader pin slid up to 1.4 mm.

## Looser fit (2026-12-27, after the printed dummy fit well but tight)

- Outer edge in 0.18 mm (gap to the clear ring 0.48), mouse cutout out 0.1 mm (gap 0.40), holes 3.1 -> 3.3 mm.
- Edited in place, not regenerated: a full re-route would not converge with the trimmed edge. A few copper points moved (max 0.08 mm), D49/D50 moved under 0.05 mm, DO10 and DO29 re-routed. **`design.py` + `route_board.py` do not reproduce this board**; edit the .kicad_pcb.
- Board edge-clearance rule lowered from 0.3 to 0.2 mm (JLCPCB's routed-edge minimum).
- Unchanged: trace widths, no pours, plug position, heights (LED tops 4.8 mm from the face, reader board at 5.5 mm).
- DRC with parity (all severities): 0. verify.py and check_shell.py pass.

## Checks (2026-12-26)

- ERC, DRC (with schematic parity): 0 errors, 0 warnings, 0 unconnected.
- `scripts/verify.py`: pin order, LED orientation and pin nets, both chains, stake keepouts, nothing on the bottom, no zones, no 5V or GND loop larger than 3 mm2 (small ones exist where tracks double up), voltage drop.
- `scripts/check_shell.py`: exported STEP (parts as plain boxes) against the shell model, part "7" ignored: no collisions (tallest part 8.7 mm above the board bottom, the connector). An envelope for the mated XHP-4 plug up to 12 mm also clears the shell; the reader itself and the cable bend are not in that model.
- Not checked: anything on hardware, RFID read range with this board in place, the LED land pattern against a maker-recommended one (the datasheet gives none).

## Files

- `geometry.json`: outline, LED positions, holes (from `make_dummy.py`, which still needs the scratch shell model).
- `scripts/design.py` (schematic, footprints, placement, power copper) → `build_pcb.py` (KiCad python) → `route_board.py` (KiCad python) → `verify.py` → `export_fab.py`. `design.py` needs numpy and shapely.

## Review loop

- [x] 1. Independent check (2026-12-26): DRC with parity and ERC rerun, 0 findings; verify.py passes; separate pcbnew script confirms both data chains, 5V/GND pins on all 72 LEDs, plug and backup nets, nothing on the bottom, no zones; top render matches the dummy. Note: verify.py's copper-loop test ignores loops under 3 mm2.
- [x] 2. Footprint and facing (2026-12-26): read the datasheet page myself. Pin 1..4 drawing is the lead (mounting) face with the lens up, so seen from above pin 1 is at the right with the lens up, as built; pad positions match the lead dimensions within 0.1 mm. All outer lenses face out (scripted); mouse lenses face the cutout (render). Plug pins mirror the main board for the reversed cable. No changes. Still open for @user: CPL rotations in the JLCPCB preview (lens away from the pads), and metering the cable.
- [x] 3. Antenna (2026-12-26): drew 5V and GND copper plus all capacitors (near-shorts at 13.56 MHz) on a 0.1 mm grid: none of four test points over the antenna is enclosed, so there is no shorted turn around it. No pours. Data traces are not power loops. Copper this close to the antenna can still cost range: only a test on a built board will tell.
- [x] 4. Power, capacitors, data, heat (2026-12-26): copper drop 37 mV at the 40% cap, plus about 55 mV for 20 cm of 26AWG cable at 1 A. Capacitors 16 V and 25 V on a 5 V rail; 100 nF per LED within 3.3 mm, 44 uF at the plug. 5 V data clears VIH 2.75 V; 330 ohm per line. Firmware runs at setBrightness 14 outer (5.5%) and 27 inner (10.6%): about 0.2 A and about 1 W, so heat is not a concern. Sustained 40% white would be about 5 W in a closed printed shell: keep it to short effects. Main board PTC is 1.5 A: the redesign feeds this plug through it. No changes.
- [x] 5. Manufacturability (2026-12-26): all five parts in stock (LED 29k, plug 2.9k, others millions); LED and plug are extended parts (loading fee each on Economic). Published fees: Economic setup 8.18, stencil 1.53, extended 3.07 per part; Standard setup 25.56, stencil 8.21. Estimate for 5 boards: about 50 USD on Economic, about 75 on Standard, before shipping, tax and any baking fee; about 6 USD a board at 50. Not confirmed: whether Economic accepts 0.8 mm and these moisture-sensitive LEDs, and whether edge rails are needed for the round outline. The quote page shows all three. No changes.
- [x] 6. Mechanical fit (2026-12-26): reran check_shell.py, no collisions with any shell part (LED Host skipped). Separate check against the reader model: its PCB rests 5.5 mm from the face, LED tops reach 4.8 mm (0.7 mm clear); plug socket and mated plug sit beside the reader, 3.6 and 2.1 mm clear (socket solder pads 0.7 mm). Not modeled: cable bend, reader solder tails on its face side, and the redesigned main board above. No changes.
- [x] 7. Firmware (2026-12-26): MagicBand_BarrelJack.ino already uses D5 = 38 outer and D2 = 34 inner, GRB, under the 40% limit (stated in a comment, not enforced by code); compiles for arduino:avr:uno (37% flash, 22% RAM). Both new chains run counter-clockwise from the front, matching the current outer strip. No code change. Open: confirm the current inner strip direction (only the rainbow depends on it) and check the start point on the first board.
