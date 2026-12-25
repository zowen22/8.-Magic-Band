# Build Instructions: Barrel-Jack Rev2

*Board: `PCB/MagicBand_BarrelJack_Rev2/` (37x39.5mm). Rev2 has not been built or powered yet. Build one and test it fully before the rest.*

## 1. Order (JLCPCB)
- Files: `MagicBand_BarrelJack_Rev2_Gerbers.zip`, `..._BOM.csv`, `..._CPL.csv`. 2 layers, 1.6mm, 1oz. Assembly: top side only (SMD plus through-hole J8, J9).
- Not fitted by JLCPCB: J2 (reader), J3 (RF module), J11 (switch holes), J12 (bare pads), J15 (speaker holes), U4 (optional flash).

**Check every item in the placement preview.** Only Q1 and J9 use rotations seen to be right on a real JLCPCB order (rev1). Every other rotation is unverified: it comes from a public correction table (U1, U3, J14) or has no correction at all. Directions are as in `board_top.png`. Polarised parts first, worst consequence first:

| Part | Unverified | Must look like |
|---|---|---|
| **D1 (TVS)** | rotation | Cathode band to the **right**. Backwards is a dead short |
| **D2** | rotation | Cathode band to the **left**. Backwards: no sound on adapter power |
| **D3** | rotation | Cathode band to the **right**. Backwards: board power feeds the USB port |
| U1 | rotation | Pin 1 dot top-left |
| U3 (sound) | rotation | Pin 1 dot bottom-left |
| U2 | rotation (SOT-23 offset proven on Q1 only) | Two pins bottom, one top |
| Q1 | (seen on rev1) | Two pins left, one right |
| J8 | rotation, position | Body reaches toward the top board edge, pins on the holes. Turned 180 it reverses the plug |
| J6 | rotation, position | Solder pins toward the bottom edge, side tabs on their pads |
| J10 | rotation, position | Solder pins to the left, side tabs on their pads |
| J13 | rotation, position | Side tabs on their pads, pins on the small pads |
| J14 (USB-C) | rotation, position (may sit about 0.5 to 1.5mm off) | Mouth toward the board edge, all pins and shell tabs on pads |
| J9 | (seen on rev1) | Key slot toward the bottom edge, pins on the holes |
| Y1 | rotation | Sits on its four pads, not turned 90 degrees |

The PicoBlade footprints (J6, J10, J13) have not been compared with Molex's drawing (not obtainable), so look closely at their pads and side tabs. Other new footprints were checked: table in the Rev2 Board Plan.

Part numbers, footprints and stock: table in `PCB/MagicBand_BarrelJack_Rev2/README.md` (checked 2026-12-25).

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

Do not raise `setBrightness` above 102: the PicoBlade header contacts are rated 1A.

## 2a. Load the chime over USB-C (J14)
1. Make the file: **MP3, mono, 64kbps**, 3 to 7 seconds (about 56KB at 7s), named `0001.mp3`. WAV also plays. The flash holds about 180KB.
2. Unplug the 5V adapter. Connect J14 to a computer with a USB-C **data** cable (charge-only cables do nothing). A small drive appears. USB powers only the sound chip.
3. If the computer asks to format it, accept (FAT, default size). Delete any audio already there, then copy **only this one file**. The firmware plays the first file in copy order, not by name.
4. Eject the drive, then **unplug USB**. The chip ignores the board's play commands while USB is connected, so never leave it plugged in during use.

Untested on hardware. The drive behaviour is from the maker's manual (V2.02); it assumes the chips in stock carry the version with the built-in drive (A21).

## 3. Solder J11, J3 and J2
- J11: solder the switch wires straight into the two holes (1 switch, 2 GND) before the reader goes on. It has no plug on purpose: a switch plugged into the speaker socket (J13) would short the amplifier.
- Speaker on solder holes (J15) instead of J13: solder it before the reader too, and trim the leads.
- J3: module pins straight through, matched to the DATA / 3V3 / GND labels on the back.
- J2: the reader piggybacks on the board, held by its own header pins. The reader sits on the back of the shell face; our board sits behind it.
  - **Put the reader against the bottom (label) side of our board** ("READER THIS SIDE"). Its header goes on the J2 holes and the module extends inward over the board.
  - Which module face: hold the module with its header on the left and SDA at the top. The face you are looking at goes toward our board. SDA goes in the square pad. Every name must match the labels on the back.
  - Not on the top side: J8, J9 and the plugged pigtails are in the way.
  - **Set the gap to about 5mm** before soldering (slide the header's plastic spacer; do not leave the reader sitting on a 2.5mm spacer). The reader's crystal is about 4mm tall (typical, measure yours).

## 3a. Clearances and size
Reader figures are from a 59.5 x 39mm MFRC522 drawing and photo (https://www.handsontec.com/dataspecs/RC522.pdf), not from your module. Part heights are typical, not measured. **Measure your module before ordering.**

- With the reader on: about 60 x 47mm seen from the front. It overhangs the board by about 23mm on the right (front view) and 7mm at the bottom.
- Under the reader, on our board's bottom side: no parts, only solder tails.

| Tail or part | Sticks out | Lands under |
|---|---|---|
| J9 (ISP) | about 1.5mm | reader's small parts: trim flush, check nothing touches |
| J8 (power) | about 2mm | bare middle of the antenna |
| J3 (RF module) | depends on trim | antenna area: trim |
| J11 switch wires, J15 if used | depends on trim | trim |
| J14 (USB-C) shell tabs | about 1mm | just clear of the reader's edge |

- Top side: plugs go in from above on J6, J8, J10 and J13. Allow about 12mm above the board for plugs and wire bends.
- USB-C (J14) opens at the top edge, mouth about flush. The reader does not block it. Cut a shell opening, or load audio before closing the shell.
- J9 is reachable from the top with the reader soldered on (see the reflashing risk in the plan).

## 3b. Reader antenna over our copper (main range risk)
As mounted above, the antenna loop (about 41 x 37mm) overlaps our board by about 18 x 31mm, roughly **38% of the loop**, and our bottom side there is a solid ground pour. Expect shorter read range; how much is unknown until board #1 is tested through the shell. In order of preference:

1. **Test as is** at about 5mm gap. If cards read reliably through the shell, stop.
2. **More gap** (6 to 8mm, the pins allow some; longer header pins beyond that).
3. **Ferrite sheet** on our board's bottom side under the antenna, cut about 20 x 32mm, taped so it does not touch solder tails with any conductive face. Candidate (page not opened or checked, pick a 13.56MHz NFC sheet): https://www.amazon.com/dp/B0HPGVQ8S9
4. **Flip the reader** to extend off the left edge (turn it over about its header line; pin names still match). The antenna then clears our copper by about 15mm. Cost: about 93mm total width, and the reader's parts then face the shell, adding about 4mm between antenna and card.

## 4. Off-board parts and wiring
| For | Part |
|---|---|
| J8 power | Pigtail https://www.amazon.com/dp/B0DFGZTGSC soldered to panel jack https://www.amazon.com/dp/B07FK6MMGH (center = +5V) |
| J6 outer ring | Your 3-wire 1.25mm friction-fit pigtail (MX1.25 / PicoBlade, Molex 51021 style) |
| J10 inner ring | Same family: 4-position (position 4 empty) |
| J11 switch | Two wires soldered into the holes |
| J13 speaker | Treedix 1W 8 ohm with 1.25mm 2-pin plug: https://a.co/d/01ND5jIR (plug pitch and fit to confirm on your samples). Other plugs: solder into J15 |

Amazon pages have not been opened or checked. Wire colors vary: **meter every pigtail against the board labels before plugging it in.**

**Red wire check (do this before the LED strip is ever connected).** Board pin 1 (5V) is marked **R** on the top side next to J6 and J10. With the plug seated, the red wire must be at the R end, black second, yellow third. Which edge of your plug is circuit 1 could not be determined from the drawings or the photo. If red comes out at the far end, do not power it: move the red and yellow crimps to each other's positions in the plug housing. A mirrored plug puts 5V on the strip's data wire and the data pin on its power wire.

- J8: 1 +5V, 2 GND
- J6: 1 5V, 2 GND, 3 data (D5)
- J10: 1 5V, 2 GND, 3 data (D2), 4 unused
- J11: 1 switch, 2 GND (momentary, normally open)
- J13 / J15: speaker, either way round. Neither speaker wire may touch GND or 5V.

Swap protection: the 4-position J10 plug cannot enter the 3-position J6. The reverse is **not** guaranteed: a 3- or 2-position plug may seat loosely, offset, in a wider header. Label the cables. The speaker goes only in J13: plugged into J6 or J10 it can land across 5V and be damaged.

## 5. First power-up
1. Before plugging in: meter the power pigtail for center to pin 1, and check 5V to GND on the board is not shorted.
2. Use a regulated **5V** supply only. The TVS trims spikes; a 9V or 12V adapter will destroy parts. **Meter the adapter and reject anything above 5.2V**: at 5.25V the sound chip sees about 5.0V, its absolute maximum.
3. USB unplugged.
4. Scan a card and press the switch. Both should play the chime and run the same sequence.
5. Sound check. The firmware sends the play command at both 115200 and 9600 baud because the maker's manuals disagree. To settle it, set `SOUND_BAUD` to `115200` in the sketch and reflash (before the reader goes on, see section 2): if it still plays keep that, otherwise use `9600`. Volume is left at the chip's stored setting (factory level unverified).
6. Pair the outlet with `Arduino/RF_Pair_Lot2614`, then confirm it switches.
7. Check RF range **with the chime playing** (the amplifier runs while the outlet code is sent), card read range through the shell (3b), and that neither LED connector gets warm.
