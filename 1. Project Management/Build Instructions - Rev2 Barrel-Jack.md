# Build Instructions: Barrel-Jack Rev2

*Board: `PCB/MagicBand_BarrelJack_Rev2/`, 39.12 x 60 mm (the RC522 reader's outline), redesigned 2026-12-26. Never built or powered. Build one and test it fully before the rest.*

Directions below are as in `board_top.png`: **LEFT** is the reader header edge, **TOP** points to the ornament's 12 o'clock. The same words are printed on the board.

## 0. Before ordering
1. **Measure your reader module** against these (from the STEP model, not from your part): PCB 39.1 x 60 mm; header row 28.14 mm from the reader's centre, pin 1 (SDA) 9.69 mm to the SDA side of centre (the row sits 0.8 mm off centre; our board copies that); stake holes at (±12.67, 23.04) and (±17.2, -14.55) from centre, the header being at -28.14.
2. Print or lay the board outline over the reader and shell (`MagicBand_BarrelJack_Rev2.step`).
3. Do the section 1 preview check.

## 1. Order (JLCPCB)
- Files: `MagicBand_BarrelJack_Rev2_Gerbers.zip`, `..._BOM.csv`, `..._CPL.csv`. 2 layers, **1.6 mm**, 1 oz. Assembly: top side only (SMD plus through-hole J8, J9).
- F1, D2, D3, U5, J6 and J14 are "extended" parts (a loading fee each). Recheck stock on the day, U3 above all (203 on 2026-12-26).
- Not fitted by JLCPCB: J2 (reader), J3 (RF module), J11 (switch holes), J12 (spare holes), J15 (speaker holes), U4 (optional flash).
- **J14 on 1.6 mm:** the maker recommends a 0.8 mm board. On 1.6 mm its four shell legs end inside the holes. The holes have paste openings so solder can fill them, but if a joint looks empty, add solder from the top or the reader side **before the reader goes on**. 1.6 mm was kept for stiffness (the board hangs from the reader pins and takes plug force).

**Check every item in the placement preview.** Only Q1 and J9 use rotation corrections seen to be right on a real JLCPCB order (rev1). The rest are unverified (public correction table for U1, U3, U5; none for the others, including both new connectors). Polarised parts first:

| Part | Must look like |
|---|---|
| **D1 (TVS, below J6)** | Cathode band to the **left**. Backwards is a dead short |
| **D2 (right of J6, lower)** | Cathode band to the **left**. Backwards: no sound on adapter power |
| **D3 (left of U5)** | Cathode band to the **left**. Backwards: board power feeds the USB port |
| **D4 (top left)** | Cathode band toward the **bottom**. Backwards: the reader is never selected |
| **J6 (LED board plug)** | Four long pads toward the board centre, two solder tabs toward the top edge, all on their pads |
| **J14 (USB-C, bottom)** | All pads, legs and both locating pegs seated; long axis left to right |
| U5 | Pin 1 dot bottom left |
| U1 | Pin 1 dot **top right** |
| U3 | Pin 1 dot bottom left |
| U2 | Two pins on the left, one on the right |
| Q1 | Two pins on the right, one on the left |
| F1 | No polarity; on both pads |
| J8 | Body on its outline, pins in the holes; pin 1 is the lower (+) one. Turned 180 it reverses the plug |
| J13 | Side tabs on their pads, two small pads under the pins |
| J9 | Key slot toward the bottom, pins in the holes |
| Y1 | On its four pads, not turned 90 degrees |

J13's PicoBlade footprint has not been compared with Molex's drawing (not obtainable). J6 uses the footprint drawn for the LED ring board from the clone maker's drawing; J14's from its maker's drawing.

## 2. Flash first, before soldering the reader

**Check this order's settings in the sketch before every flash** (`Arduino/MagicBand_BarrelJack/MagicBand_BarrelJack.ino`):
- `HOLD_STYLE`: 0 green, 1 pink, 2 rainbow
- `RF_CODE_ON` / `RF_CODE_OFF` / `RF_PULSE_LEN`: the universal lot-2614 code unless this order's outlet keeps its own
- `THERMAL_TEST_MODE` 0, `setBrightness` 102 or less

J2 shares the SPI lines with the programmer. Keep the 5V input unplugged; the programmer powers the board through J9.

J9: 1 MISO, 2 5V, 3 SCK, 4 MOSI, 5 RESET, 6 GND. Nano as ISP wiring and the 10uF reset-cap gotcha: `4. Technical Reference.md`, "ISP Programming".

1. Write the fuses, once per chip (a new chip runs at 1MHz with brown-out off):
   ```
   avrdude -C<avrdude.conf> -patmega328p -cstk500v1 -P<port> -b19200 -U lfuse:w:0xff:m -U efuse:w:0xfc:m
   ```
   Read back with `-U lfuse:r:-:h -U hfuse:r:-:h -U efuse:r:-:h`: expect `0xff`, `0xd9`, and `0xfc` (or `0x04`; unused bits). `efuse 0xFC` is brown-out reset at 4.3V (4.1 to 4.5V). It has not been written to any board yet.
2. Flash:
   ```
   arduino-cli compile --fqbn arduino:avr:pro:cpu=16MHzatmega328 Arduino/MagicBand_BarrelJack
   arduino-cli upload -p <port> --fqbn arduino:avr:pro:cpu=16MHzatmega328 -P arduinoasisp Arduino/MagicBand_BarrelJack
   ```

Do not raise `setBrightness` above 102 (input fuse, LED board heat).

## 2a. Load the chime over USB-C (J14)
J14 faces out the back of the ornament, so this also works with the board installed, if the back shell is off or has an opening.
1. Make the file: **MP3, mono, 64kbps**, 3 to 7 seconds (about 56KB at 7s), named `0001.mp3`. WAV also plays. The flash holds about 180KB.
2. Unplug the 5V adapter. Connect J14 to a computer with a USB-C **data** cable (charge-only cables do nothing). A small drive appears. USB powers only the sound chip.
3. If the computer asks to format it, accept (FAT, default size). Delete any audio already there, then copy **only this one file**. The firmware plays the first file in copy order, not by name.
4. Eject the drive, then **unplug USB**. The chip ignores the board's play commands while USB is connected.

Hold the board while pushing the plug in or pulling it out. Untested on hardware. The drive behaviour is from the maker's manual (V2.02); it assumes the chips in stock carry the version with the built-in drive (A21).

## 2b. Test the bare board BEFORE soldering the reader and RF module
1. No power: meter the power pigtail (center = the J8 pin marked **+**), and check 5V to GND is not shorted.
2. Regulated **5V** supply only, **meter it and reject anything above 5.2V**. The TVS trims spikes; a 9V or 12V adapter destroys parts. USB unplugged.
3. Measure 3.3V between J2 pin "3V3" and pin "GND".
4. Measure supply current with nothing plugged into J6. Note it for board #1; anything near or above 200mA is a fault (estimate, not measured).
5. Speaker plugged in: press and hold the switch for 1 second (or short J11's two holes that long). The chime plays.
6. USB: unplug 5V, connect J14, the small drive appears (section 2a).
7. Sound baud: the firmware sends the play command at both 115200 and 9600 because the maker's manuals disagree. To settle it, set `SOUND_BAUD` to `115200` and reflash: if it still plays keep that, otherwise use `9600`.
8. LED board (section 4), after metering the cable.
9. **Board #1 only, fuse test:** LED board unplugged, short J6 pins "5V" and "GND" briefly and confirm F1 trips with nothing overheating. F1 holds 1.5A and trips at 3A, so a 3A adapter may trip it slowly or not at all: unplug within a few seconds, or at once if anything gets hot, and record what happened. Then let F1 cool and repeat step 3.
- **Never bypass or jumper D2 or D3**: they keep the sound chip within its voltage rating and keep board power out of the USB port.

## 3. Solder J11, J12, J3 and J2
All of these go in from the top (back) side; their joints end up on the reader side. **Trim every tail to 2 mm or less**, or less where noted, before the reader goes on.
- **J11 switch:** two wires, "SW" and "GND" (momentary, normally open). No plug on purpose.
- **J12 spare pins** (D7, D10, RX, TX): holes take 22 AWG wire (1.0 mm). Leave empty unless used. RX/TX are the serial pins; TX also drives the sound chip.
- **Speaker:** J13 (plug) is the normal choice. If the speaker's plug is doubtful, solder the leads into J15 instead. **Never wire a switch into J15 or J13**: both are the amplifier output.
- **J3 (RF module):** pins go into the holes marked DATA, 3V3, GND (top to bottom: EN, DATA, 3V3, GND). The module's antenna pin reaches toward the **top** ("ANT"). Match the module's printed pin names to the board. The module's size and whether it stands or lies flat are not recorded in the project: check it clears the plugs (J13, J15) and the shell before soldering.
- **J2 (reader):** the reader piggybacks on the board, held by its own header pins, outlines flush.
  - **The reader goes against the side marked "READER THIS SIDE"**, its header through the J2 holes, "SDA" to pin 1.
  - **Set the gap to about 5 mm** between the two PCBs before soldering (slide the header's plastic spacer). The reader's tallest part is about 3.4 mm in the model (top-left corner of our board); measure yours.
  - Check no tail touches anything on the reader; lay Kapton tape over them.

## 3a. Mechanical
- The four stake-head clearances (two 5.5 mm holes near the right end, two 5.5 mm notches in the top and bottom edges) line up with the shell pins within 0.35 mm in the model. In the model the pins stop 3.5 mm short of our board, so nothing on our board is staked.
- **Mounting:** the reader is heat-staked inside the front shell and the board hangs from the reader's pins only (8-pin header at one end; the far end is unsupported, about 55 mm away). **Hold the board while pushing any plug.** A spacer or a dab of hot glue at the right end is worth considering.
- Depth from the shell's front face, in the model with a 5 mm gap: board back 12.1 mm, tallest fitted part (J9) 22.8 mm.
- All plugs go in from behind. Plug bodies were modelled as assumed boxes and clear the front shell; the back shell, cable bends and the speaker are not in the model.
- USB-C: cut a back-shell opening over J14, or load audio before closing.

## 3b. Reader antenna
The antenna covers the right-hand 42 mm of the board (from about 12 mm on the header side of the reader's centre to the far end). Your foil test found only intermittent trouble with foil touching the reader, at 5 mm we expect it to work, **untested**. The board has no ground copper area there, only tracks. If range is poor on board #1: widen the gap (6 to 8 mm), or put a 13.56 MHz ferrite sheet on the reader side of our board.

## 4. Off-board parts and wiring
| For | Part |
|---|---|
| J8 power | Pigtail https://www.amazon.com/dp/B0DFGZTGSC soldered to panel jack https://www.amazon.com/dp/B07FK6MMGH (center = +5V) |
| J6 LED ring board | One XH 2.5 mm 4-pin cable, double-ended **flat (reversed)**, 20 cm (AliExpress 3256811394036204) |
| J11 switch | Two wires soldered into the holes |
| J13 speaker | Treedix 1W 8 ohm with 1.25mm 2-pin plug: https://a.co/d/01ND5jIR (plug pitch and fit to confirm on your samples). Doubtful plug: solder into J15 |

Amazon pages have not been opened or checked.

**LED cable check (before the LED board is ever connected).**

| Main board J6 | LED board plug |
|---|---|
| 1 "5V" | 4 (5V) |
| 2 "OUT" (D5) | 3 (outer data) |
| 3 "MSE" (D2) | 2 (mouse data) |
| 4 "GND" | 1 (GND) |

With both ends plugged in and no power, meter it: J6 "5V" must reach the LED board's "5V" backup hole, "GND" to "GND", "OUT" to "OUT", "MSE" to "MSE". A straight (non-reversed) cable puts 5V on the LED board's ground: **do not power it.** The clone plug's drawing does not mark pin 1, so the meter is the only proof.

J8: pin 1 +5V, 2 GND. J13 / J15: speaker, either way round; neither wire may touch GND or 5V.

## 5. Assembled test
Bare-board checks (2b) come first. Then, with reader, RF module and LED board:
1. Scan a card and press the switch. Both should play the chime and run the same sequence.
2. **Pair the outlet with the production firmware (untested on any board):** put the outlet in learn mode, then power-cycle the ornament and tap a card once. The first tap after power-up sends the ON code, about 2s after the tap (after the spin). Tap again to confirm OFF. If learn mode does not take, this is the step to revisit: the production sketch sends 5 repeats where the old pair sketch sent 8.
3. Check RF range **with the chime playing**, card read range through the shell (3b), ring direction and start point, and that no connector or the fuse gets warm.

## 6. Reflashing later
ISP shares SPI with the reader. The reader inputs are divided down to 3.3V and its select line has a diode, so the programmer's 5V does not reach it, but whether the reader leaves MISO alone while held in reset is unverified. If ISP fails with the reader on, that is the first suspect.
