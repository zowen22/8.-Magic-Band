# Build Instructions: Barrel-Jack Rev2

*Board: `PCB/MagicBand_BarrelJack_Rev2/` (37x25mm). Rev2 has not been built or powered yet. Build one and test it fully before the rest.*

## 1. Order (JLCPCB)
- Files: `MagicBand_BarrelJack_Rev2_Gerbers.zip`, `..._BOM.csv`, `..._CPL.csv`. 2 layers, 1.6mm, 1oz. Assembly: top side only (SMD plus through-hole J8, J9).
- Not fitted by JLCPCB: J2 (reader), J3 (RF module), J12 (bare pads).

**Check every item in the placement preview.** Rotations for Q1, J9 match what was verified on rev1; the others are from a public correction table or assumed, and none has been seen in the Rev2 preview. Directions are as in `board_top.png`.

| Part | Must look like |
|---|---|
| **D1 (TVS)** | Cathode band to the **right**. Backwards is a dead short |
| U1 | Pin 1 dot top-left |
| Q1 | Two pins left, one right |
| U2 | Two pins bottom, one top |
| J6 | Solder pins toward the top edge |
| J10 | Solder pins to the right |
| J11 | Solder pins to the left |
| J8 | Body reaches toward the top board edge, pins on the holes |
| J9 | Key slot toward the bottom edge, pins on the holes |
| Y1 | Sits on its four pads, not turned 90 degrees |

## 2. Flash first, before soldering the reader
J2 shares the SPI lines with the programmer. Keep the 5V input unplugged; the programmer powers the board through J9.

J9: 1 MISO, 2 5V, 3 SCK, 4 MOSI, 5 RESET, 6 GND. Nano as ISP wiring and the 10uF reset-cap gotcha: `4. Technical Reference.md`, "ISP Programming".

1. Write the fuse, once per chip (a new chip runs at 1MHz):
   ```
   avrdude -C<avrdude.conf> -patmega328p -cstk500v1 -P<port> -b19200 -U lfuse:w:0xff:m
   ```
   Read back with `-U lfuse:r:-:h -U hfuse:r:-:h`: expect `0xff` and `0xd9`.
2. Flash:
   ```
   arduino-cli compile --fqbn arduino:avr:pro:cpu=16MHzatmega328 Arduino/MagicBand_BarrelJack
   arduino-cli upload -p <port> --fqbn arduino:avr:pro:cpu=16MHzatmega328 -P arduinoasisp Arduino/MagicBand_BarrelJack
   ```

Do not raise `setBrightness` above 102: the JST GH contacts are rated 1A.

## 3. Solder J3 and J2
- J3: module pins straight through, matched to the DATA / 3V3 / GND labels on the back.
- J2: the reader (about 40x60mm) must **not** lie flat over the board; it would hit J8, J9 and the GH plugs. Mount it off the J2 edge, or on long pins (about 12mm or more). The module's pin names must match the labels on the back (SDA on the square pad).

## 4. Off-board parts and wiring
| For | Part |
|---|---|
| J8 power | Pigtail https://www.amazon.com/dp/B0DFGZTGSC soldered to panel jack https://www.amazon.com/dp/B07FK6MMGH (center = +5V) |
| J6 outer ring | 3-pin GH pigtail https://www.amazon.com/dp/B0DNTHS89M |
| J10 inner ring, J11 switch | 4-pin and 2-pin from a GH 1.25mm pre-crimped kit https://www.amazon.com/dp/B0D796WG12 (28AWG) |

Amazon pages have not been opened or checked. Wire colors vary: **meter every pigtail against the board labels before plugging it in.**

- J8: 1 +5V, 2 GND
- J6: 1 5V, 2 GND, 3 data (D5)
- J10: 1 5V, 2 GND, 3 data (D2), 4 unused
- J11: 1 switch, 2 GND (momentary, normally open)

## 5. First power-up
1. Before plugging in: meter the power pigtail for center to pin 1, and check 5V to GND on the board is not shorted.
2. Use a regulated **5V** supply only. The TVS trims spikes; a 9V or 12V adapter will destroy parts.
3. Scan a card and press the switch. Both should run the same sequence.
4. Pair the outlet with `Arduino/RF_Pair_Lot2614`, then confirm it switches.
5. Check RF range and that neither LED connector gets warm.
