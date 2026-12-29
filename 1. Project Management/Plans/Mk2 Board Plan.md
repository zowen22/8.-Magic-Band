# Mk2 Board Plan

**Status:** In Progress
**Priority:** Top (2026-12-24: big order in, no boards left; the next JLCPCB order is Mk2, not a Rev1 reorder)
**Source of requirements:** `3. Work Packages.md` WP4.3. Files: `PCB/MagicBand_BarrelJack_Mk2/`. Rev1 stays frozen.

## How to resume
Do the first unchecked @claude step that isn't waiting on a @user answer. After each step: verify, tick it, add a one-line result, commit and push `main`. A usage limit or closed session loses nothing that is committed.

Tools run in WSL2 against this Windows copy: `wsl.exe -e bash -lc '...'`, repo at `/mnt/c/Users/zowen/Projects/8.-Magic-Band`. `kicad-cli` 10.0.5 and FreeRouting are set up there (see Technical Reference sections 5 to 7). Don't use F8 "Update PCB from Schematic" (dead end, Technical Reference).

## Permissions (2026-12-24, by voice)
Subagents and both Windows and WSL2 are fine. Hardware may change on and off the board; give Amazon links for every off-board part.

## Off-board parts (verify before buying; Amazon pages could not be opened)
- Power-in, first choice: JST XH 2-pin header on board (B2B-XH-A, JLCPCB C158012, 3A). Pigtail https://www.amazon.com/dp/B0DFGZTGSC soldered ahead of time to panel jack https://www.amazon.com/dp/B07FK6MMGH
- Power-in, fallback: jack already ending in JST PH plug https://www.amazon.com/dp/B0CN8JPT94 (likely 26AWG, marginal at 2A). Header B2B-PH-K-S, C131337
- Meter every pigtail against pin 1 before powering; wire colors vary

## @claude steps
- [x] 1. Baseline (2026-12-24): ERC 129 (126 off-grid), DRC 202, 58 unconnected. Headless DSN export and FreeRouting work (21 unrouted on draft placement)
- [x] 2. Schematic: U1 to TQFP-32, J6 to JST GH, add J10, J11, J12, nets D2 and SWITCH (2026-12-24: done; ERC 134 = 132 off-grid + 2 old warnings, no new real errors)
- [x] 3. Check schematic netlist against PCB pad nets, pin by pin (2026-12-24: 93 pads, 0 mismatches, 0 parity issues; footprints linked; J6 schematic repinned to PCB order 1=+5V, 2=GND, 3=D5)
- [x] 4. Power: work out strip current from the 2.7mm WS2812B datasheet, set track widths and net classes in the project file (2026-12-24: seller figures, unverified: outer 2.3A / inner 2.0A worst case, or 0.7/0.64A by the lower figure. Copper sized for 3A by pours (>=2mm; 3A needs 1.4mm at 10C rise); "Power" class 0.4mm for logic branches. **Firmware must cap brightness at 40% (102) or less** because JST GH is 1A/pin; production uses 11%)
- [x] 5. TX DATA (D8) pull-down resistor: add to schematic and PCB (2026-12-24: R3 10k added, ERC unchanged, 95 pads 0 mismatches. How the J3 TX module behaves with it is unproven: the 2026-11-29 breadboard test still saw reluctant outlets)
- [x] 6. Power-in connector: find a one-handed push-in part (JLCPCB stocked), pick footprint (2026-12-24: J8 is now JST XH B2B-XH-A(LF)(SN), C158012, 3A, fitted by JLCPCB; KiCad footprint `JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical` verified. Pin 1 = +5V, pin 2 = GND. Pigtail links above)
- [x] 7. Check every footprint against the real part's drawing (GH connectors, Y1, U2, Q1, J2, J9) (2026-12-24: GH matches JST eGH land pattern; J2, J3, J9, U2 pin orders OK. **Fixed a real bug: Q1 was wired backwards (input on Source), so reverse-polarity protection did nothing, on Rev1 boards too.** Y1 now SMD 3225 X322516MLB4SI (C13738), C1/C2 12pF 0603 (C38523), C5 0603, J12 now 1.27mm DNP spare pads so the inner-ring plug cannot fit it. For the BOM use U2 = C39051; rev1's C41381676 could not be verified)
- [x] 8. Placement in 37x25mm: J2 on a 25mm edge, LED connectors next to power-in, J9 reachable; no courtyard overlaps (2026-12-24: all parts on one side, keyed IDC ISP header kept, mounting holes removed; 0 courtyard overlaps; trial FreeRouting on a copy 0 unrouted, DRC only silk/library warnings. Fit by JLCPCB: J8, J9 and all SMD; DNP: J2, J3 (modules soldered in), J12. Board has +5V pour (top), GND pour (bottom), locked wide power tracks, GND vias, J3 antenna keepout. **For step 12: delete the two copper zones in a copy before DSN export**, or GND vias are left stranded)
- [x] 9. Silkscreen: signal names, wire colors, polarity, pin 1 (2026-12-24: full pinouts and RED/BLK/YEL on the back, short labels on the crowded front; 1.0mm/0.15mm text; DRC silk warnings 8 -> 0; copper unchanged. "Right"/"Front" marks had to move. The printed colors are the intended standard, so check the actual pigtails against them)
- [x] 10. Independent design review of schematic and layout; fix findings (2026-12-24: no certain electrical fault found. Added D1 SMF5.0A TVS (C151296) and C9 47uF 10V 1206 (C96123) on +5V after Q1; J12 became four bare SMD pads to make room; LCSC fields on every fitted part; reader note on silk and @user item below. TVS clamps about 9V at full pulse, above the MCP1700 6.5V limit: it cuts spikes, it does not survive a 9V/12V adapter)
- [x] 11. Firmware: J11 button acts like a card tap; compile for TQFP board (2026-12-24: D3 INPUT_PULLUP, debounced, one action per press, shares the card's 1s lockout; Rev1 unaffected; compiles, 12206 bytes/39%. Not tested on hardware)
- [x] 12. Route headlessly (pcbnew DSN export, FreeRouting, SES import); GUI handoff only if nets remain (2026-12-24: 0 unconnected, DRC 12 lib_footprint_mismatch warnings only. FreeRouting left gaps and thinned the GND pour, so wide locked bottom GND tracks were added and crossing signals rerouted by script. Narrowest point from Q1 to J6/J10 about 1.3mm; GND back to J8 2.4mm; antenna keepout clear)
- [x] 13. After routing: FreeRouting, DRC, Gerbers, BOM with JLCPCB part numbers, CPL (check rotations) (2026-12-24: `MagicBand_BarrelJack_Mk2_Gerbers.zip`, `_BOM.csv`, `_CPL.csv`, `board_top.png`, `board_bottom.png` in the Mk2 folder. Y as kicad-cli gives it. Rotations only partly verified, see build instructions)
- [x] 14. Mk2 build instructions, including fuse write and flash (2026-12-24: `Build Instructions - Mk2 Barrel-Jack.md`)

## @user items
- [x] MFRC522 module: piggybacks on J2 pins behind the shell face (2026-12-25 answer). Goes on the board bottom side; see build instructions section 3
- [ ] Check reader-to-board gap (J8, J9, J3 leads; module parts) before ordering
- [ ] LED strip pad order, and confirm red lands on the R end of J6/J10 (build instructions section 4)
- [ ] How many boards, and the date they are needed
- [ ] KiCad GUI only if autorouting leaves nets unfinished; look over the routing either way
- [x] Ornament mounting: the 4.2mm holes are not needed (2026-12-24, by voice); MH1-MH3 removed from Mk2
- [ ] Review 3D view and JLCPCB placement preview, place the order

## Known risk
Mk2 is unbuilt: new MCU package, new connectors, much smaller outline. A fault would show up only after boards arrive.

## @user answers 2026-12-25
- RFID module sits on the back of the ornament shell's front face; our board piggybacks on it, held by the module's own header pins. Clearance to be checked (which board side faces the module) before ordering.
- @user ordered speakers to measure plug pitch.
- DONE 2026-12-25: pigtails are 1.25mm friction-fit MX1.25 / PicoBlade, so J6/J10/J11 are now Molex PicoBlade 53398 (C293633, C17617036, C122410, genuine, in stock at JLCPCB that day). 0 unconnected, DRC 12 footprint-library warnings, ERC 135 (134 off-grid + 1 label). Unverified: CPL rotations for the three, which plug edge is circuit 1.

## Overnight loop (2026-12-25)
Speaker goes into Mk2 itself. Last no-speaker version: commit 7d2d099.
- [x] @claude 1. Check PicoBlade swap (DRC 0 unconnected, 12 library warnings, pushed)
- [x] @claude 2. Pick sound chip (2026-12-25: Waytronic WT2003H4-16S-A21, JLCPCB C55213603, 203 in stock, $1.10. Audio goes in its internal flash over USB; built-in 0.5W amp. Details in Speaker Add-on.md)
- [x] @claude 3. Add speaker circuit, route, DRC (2026-12-25: board now 37x39.5mm, grown upward; existing parts and copper unmoved. 0 unconnected, 0 parity, DRC 12 library + 2 silk-at-edge warnings at J14, ERC 135 as before. Fab files regenerated by `scripts/export_fab.py`. For steps 4 to 7: J11 and J13 are the same connector, a switch in J13 would short the amp; J14 pegs and J15 leads protrude on the reader side; J14 CPL position and rotation unseen in JLC preview; play command `7E 05 9D 00 01 A3 EF` on PD1 at 9600)
- [x] @claude 4. Independent schematic review (2026-12-25: checked against datasheets; MOSFET orientation, regulator, TVS, crystal, ISP, USB-C CC, diode-OR back-feed, I/O levels and audio pinout/caps are OK. No electrical fault found. Fixed: J11 is now two 2.54mm solder holes, not fitted, so a switch can't be plugged into J13. DRC 0 unconnected, 0 parity, 12 library + 2 silk-edge warnings; ERC 135 as before)
  - Step 7: audio baud is 9600 or 115200 (manuals disagree), send both. PD1 also carries the debug prints, so leave 200-300ms before the play command
  - RFID read range is the main unproven risk: mounted inward, the reader's antenna likely overlaps our copper planes. Test range on board #1; fallback is the other module face toward the board so it extends off the left edge
  - Audio VCC is near its limit on a high adapter (5.25V in gives about 5.0V at the chip; max 5.0 to 5.2V). Meter the adapter
  - Inherited from Rev1, not changed: 5V logic drives the 3.3V reader inputs; reflashing with the reader soldered on may fail (SPI shared); brown-out detect is off
  - Size: 37x25 is not reachable without parts on the bottom (where the reader sits). Dropping U4 and J15 and re-laying the top might gain a few mm; not done
- [x] @claude 5. Verify BOM, regenerate fab files (2026-12-25: all 21 BOM lines exist, in stock, package matches; U3 lowest at 203; table in Mk2 README. BOM/CPL/board agree. Rotations unverified except Q1, J9: list in build instructions section 1. EasyEDA footprints not compared, site refused)
- [x] @claude 6. Mechanical check, fix silk (2026-12-25: silk now "READER THIS SIDE", DRC unchanged, Gerbers and renders regenerated. Build instructions 3a/3b: reader overhangs 23mm right, 7mm bottom; set about 5mm gap; antenna overlaps our board over about 38% of the loop; options listed, no re-layout. From a generic module drawing: measure yours)
- [x] @claude 7. Firmware chime and build instructions (2026-12-25: chime on tap and switch, 9D command at 115200 then 9600, debug prints off; compiles 12040 bytes/39%, untested on hardware. Build instructions 2a covers audio loading; section 5 the sound checks and adapter limit 5.2V)

## 2026-12-25 status

- @user: initial demand for the big order is covered by ordering the old (rev1) board. Mk2 is no longer the urgent order.
- @user: next step is checking the speaker fit when the speakers arrive.
- [x] @claude - Compare new-part footprints pad by pad with maker drawings (2026-12-25: no clear error, board unchanged. PicoBlade J6/J10/J13 NOT verified. Per part below)

## Footprint check 2026-12-25
Maker datasheets, most as hosted by LCSC, against the pads in the .kicad_pcb. "Verified" = pad size, pitch, span and pin 1. Courtyards are KiCad library defaults, no overlaps in DRC; none of these drawings gives a courtyard.

| Ref | Drawing | Result |
|---|---|---|
| J6, J10, J13 (PicoBlade 53398) | Molex sales drawing | **Not obtainable**: molex.com never answered; distributor copies found are part summaries or a 3D view. Pad size, mounting tabs and circuit 1 position unchecked. KiCad library footprint, which cites the Molex drawing |
| J14 (TYPE-C-31-M-12) | HRO drawing, land pattern | **Mismatch, minor, not changed**. Signal pads 1.45mm long vs 1.14, set about 0.3-0.5mm farther from the pegs (by my reading, lead tips still land on them). VBUS/GND pad centers 0.05mm wider. Front shell slot 1.2mm vs 1.4 (leg 0.8mm, fits). Pin order, pitch, pegs, shell positions match. KiCad library footprint |
| U3 (WT2003H4-16S) | Waytronic SOP16 outline | Verified (no maker land pattern; leads sit on pads) |
| D1 (SMF5.0A) | Littelfuse land pattern | Verified, exact. Cathode = pad 1 |
| D2, D3 (B5819W) | JSCJ land pattern | Verified, ours slightly larger (0.9x1.2 at 3.30 centers vs 0.8x1.0 at 3.24). Cathode = pad 1 |
| Y1 (X322516MLB4SI) | YXC land pattern | Verified, exact, pin 1 included |
| U4 (GD25Q32E, not fitted) | GigaDevice SOP8 208mil outline | Verified (leads sit on pads) |
| U1 (ATmega328P-AU) | Atmel TQFP-32 outline | Verified (leads sit on pads) |
| J8 (B2B-XH-A) | JST catalog page (LCSC copy; jst-mfg.com refused) | Verified: 2.5mm pitch, 1.0mm holes |
| C9 (1206 47uF) | Samsung mounting guide | Only general ratios, no land dimensions; KiCad 1206 pad kept. Not verified against a numeric pattern |

## Adversarial review 2026-12-25
- [x] @claude - Firmware fixes (commit 7d3f028)
- [x] @claude - Board fixes: ground, power copper, fuse, silicon diodes, level dividers, protection; re-routed by `scripts/route_board.py`, now 40x39.5mm. Findings and disposition: `Audits/2026-12-25 Mk2 adversarial review.md`
- [x] @claude - Documentation fixes
- [ ] @user - Placement preview (new: D2, D3, D4, U5, F1), then bare-board test before soldering the reader
- [x] @claude - Round 2 review cleanup (no Critical/Major): J8 top silk, fuse test and switch test in build instructions

## Later revision idea: one USB-C port for code and chime (reviewed 2026-12-25, not for Mk2)

Needs a USB serial chip (CH340C type), a USB hub or a data-line selector, USB power to the ATmega, a bootloader (one ISP touch per new board still required) and a new review and test batch. PD1 (TX) is shared with the sound chip. Only worth it if finished units need reflashing often.

## Shell fit check 2026-12-25 (user's reader STEP + "Front Shell Assembly For Claude.3mf" in OneDrive)

- Reader holes match the four heat-stake pins within 0.35mm; reader sits centred on the shell axis, header end toward D/C pins.
- With a 5mm gap: board back at 8.5mm and top at 10.1mm from the front face; farthest board point 43.3mm from the axis, wall there about 47mm. No clashes. Tallest part (J9 header) reaches 19.2mm. Staked pin heads must finish below 8.5mm.
- Board overhangs the reader 8.2mm on one long side and 3.1mm past the header end (replaces the earlier 23mm/7mm estimate). Mating plugs not modelled.
- J14 (right angle) cannot take a plug once installed: about 14mm to the wall. Option: vertical USB-C, e.g. C3151748 (6.5mm) or C3151749 (10mm), datasheet/stock/footprint not checked; needs placement, reroute, checks.

## Next change batch (collecting; @user said hold the redesign until the list is complete)

- J14: vertical USB-C, so the chime can be loaded with the board installed.
- J2: center the reader pin row on the board along the row's axis (now 7.25mm off toward the bottom edge in board_top view). @user to confirm that is the axis meant.
- Silk: remove the "Front" / "Right" texts.
- Do not order the current Mk2 files.

## Reader-outline redesign: stopped, does not fit (2026-12-25)

Requested batch: board = reader outline (39.12x60), antenna area left empty, vertical USB-C, J12 as 22AWG holes, silk relabel, four stake-head holes. **Board, schematic and fab files are unchanged.** Still do not order them.

- Antenna: the loop copper starts about 12mm toward the header from the reader's centre (18mm in from the header-end edge) and runs to the far end, full width. Basis: photo in https://www.handsontec.com/dataspecs/RC522.pdf; its cap column and lower holes match the user's STEP. Not measured on the user's module.
- Usable strip: 39x18mm, about 550mm2 per side after the header and stake holes. Parts need about 1260mm2 (courtyards plus far-side pins): over 100% even with assembly on both sides. With J9 replaced by small pads, about 100%. Not routable.
- The current 40x39.5 board covers about 19mm of the loop's length (close to half), so it is a real read-range risk.
- Option (recommended, needs @user OK): D-shaped board. Nothing past the antenna line; the header end widens to about 80x30mm toward the shell wall. About 1850mm2, all parts on top. By area and a shell-mesh radius check only, not placed or routed. Shell wall 46mm radius, ribs from 40.7mm end 8.0mm from the front (board back is at 8.5).
- Ready to use: `MagicBand.pretty/USB_C_Receptacle_SHOUHAN_TYPE-C-16PLT-H6.5_Vertical.kicad_mod` (C3151748, 47k in JLCPCB stock that day). Maker recommends a 0.8mm board; on 1.6mm the shell pins do not come through.
- J2 at reader coordinates: row y=-28.14, pin 1 x=-9.69 (2.54mm pitch centred on the model's row; the model is drawn at 2.50mm, check the real module).

Coordinator check 2026-12-25: rev1 (40x40, proven working, B.Cu ground pour) reaches reader y about +7.9, slightly more than current Mk2 (+6.9). So that much antenna overlap is known to work. Options for @user: (A) D-shaped board extending past the header end, no overlap; (B, recommended) reader width 39.1mm by about 40mm, same overlap as rev1, header centred (parts fit not yet proven with 4 clearance holes); full reader outline is ruled out.

## 2026-12-25 shell optimization notes

- CORRECTION to the shell fit check: it put the reader back at 2 mm from the front face, but the 5.5 mm mouse-outline wall crosses the reader footprint, so the reader most likely rests on that wall at 5.5 mm (leaves 1.4 mm of stake pin above it). Board and parts then sit 3.5 mm further back (tallest about 23 mm of 55). Recheck wall clearance in the redesign. @user to confirm on a real unit.
- Idea: lengthen two or four stake pins with a 5 mm sleeve so they also hold our board (takes USB plug force off the header pins).
- Idea: LED ring PCB to replace the outer strip. Must be a split ring (a closed copper loop around the antenna would hurt reading). Mouse outline sits over the antenna, so keep a strip there.
- Waiting: photo of LEDs installed, to see where both strips sit.
- LED strip cost (@user 2026-12-25): $43.99 per 5 m (16.4 ft), 160 LED/m, about $0.055 per LED; outer 38 = $2.09, both strips $3.96. Outer ring PCB estimate $4.20-5.40 at 50+ units, $7.90-9.80 at 5. Lengthened stake pins rejected by @user (too weak).
- 2026-12-25 LED PCBs (@user): fitting strips is the biggest pain point; wants inner and outer ring PCBs with connectors if the stack stays within about 3 mm (reader sits at shell face + about 3 mm for the 2.7 mm inner strip). Flat ring 0.8 mm board + 2020 LED is about 1.7 mm. Open: which way the strip LEDs face (side-facing LEDs if radial); split rings, no ground pour; plugs must not sit in the 3 mm stack.
- 2026-12-25 @user idea: ONE LED board between outer circle and mouse outline, side-emitting WS2812B-4020 facing out (outer 38) and in (inner 34), board doubles as light shield, heat staked; no pours, traces only. Rules: 5V and GND rails both open at the same gap and run side by side (no closed loop round the antenna); two power feeds (1 A contacts). Open: LEDs on face side or back side; photo of current strips. Next: draft outline from shell model for a printed dummy fit.
- 2026-12-25 @user confirmed: LED Host part goes away, outer LEDs face out, mouse LEDs face in, connectors wanted (cheap, JST). Chosen: one JST PH 4-pin on the LED board, same on the main board (replaces J6 and J10 in the redesign). Dummy: PCB/MagicBand_LEDRing. @user: print and fit it.
- 2026-12-26 @user: LED cable is XH 2.5 mm 4-pin, double-ended flat (reversed); replaces the PH choice. Add optional backup through holes on the LED board. 5-pin reversal-proof layout declined. @user is buying cables; send a photo to set pin order.
- 2026-12-26 @user ordered the XH 4-pin 20 cm cables (AliExpress 3256811394036204, estimated Jan 5-12). @user: send a photo on arrival, then @claude sets the LED board pin order.
- 2026-12-26 LED ring feasibility: C52941387 (stock 29k) and XH SMD C3029469 (stock 2.9k) are both in the JLCPCB library as extended parts. Design rules: 100 nF per LED, series resistor per data line, bulk capacitor at plug, wide power traces, black solder mask (bare FR4 passes light with no pour), no back-side parts. @claude before layout: read the LED datasheet (pinout, footprint, height, timing, current, colour order, MSL).
- 2026-12-26 WS2812B-4020-V6 datasheet read (@user approved download): pins 1 DIN, 2 VDD, 3 DOUT, 4 VSS; 3.3-5.3 V; 12 mA per channel (72 LEDs: about 2.6 A full white, 1.0 A at 40%); VIH 0.55 VDD; reset over 280 us; GRB; 100 nF per LED; MSL 5a (bake 70-75 C 24 h, solder within 24 h). Mounted height 2.0 mm.
- 2026-12-26 @user: symmetrical LED board stakes (12, 6, 3, 9 o'clock), design the LED PCB now. Flat cable reversed, so LED board pin order is the mirror of the main board's (fix by soldering if wrong).
- 2026-12-26 @claude: LED ring PCB designed, JLCPCB files in `PCB/MagicBand_LEDRing/` (not ordered, not built). Main board plug order: 1=5V, 2=outer data, 3=mouse data, 4=GND (flat cable reverses it). @user: check rotations in the JLCPCB preview and meter the cable.
- 2026-12-26 @user foil test: only intermittent trouble with foil touching the reader. The main board may use the full reader footprint; no pour over the antenna area as insurance. Redesign released (change batch plus the 1-to-4 XH LED plug). Supersedes the earlier "full reader outline is ruled out".

## 2026-12-26 redesign done (supersedes the 40x39.5 board and the earlier D-shape/40 mm options)
- [x] @claude - Schematic: J6 + J10 to one XH 4-pin, vertical USB-C, J12 as 22 AWG holes, R16/R18 100R
- [x] @claude - 39.12x60 layout with stake clearances, edge markers and labels; routed; DRC 0 unconnected, 0 parity, 13 library warnings; ERC 0 errors
- [x] @claude - Fab files, renders, STEP/STL, stock check, shell/reader/LED-board clash check (none), build instructions rewritten
- The "Front"/"Right" texts are gone. The reader header row is 0.8 mm off the board centre because the reader model's row is; holes follow the reader.
- [ ] @user - Before ordering: measure the reader (build instructions section 0), check the JLCPCB placement preview, check the RF module fits
- [ ] @user - Meter the XH cable before powering the LED board

- 2026-12-26 @user: boards are named by Mk, not Rev (main board Mk2, LED ring Mk1; the old board is Mk1). Stake cutouts removed: the reader is heat-staked before this board is fitted, so no tool clearance is needed. Older notes that mention stake clearances are superseded.
- 2026-12-26 @claude: layout pass on the main board (parts in rows and columns, horizontal silk labels, pirate head art top right), rerouted (seed 4 + `scripts/tidy_route.py`). DRC 0 unconnected, 0 parity, 13 library warnings; ERC 0 errors; power and shell checks pass; fab files regenerated. Previously exported files are superseded. Not ordered.
- 2026-12-27: both boards saved to the JLCPCB cart, not ordered (5 each, 2 assembled). Mk2 $59.71; LED ring $76.56 plus about $7.94 LED baking. Before shipping and tax. @user checks JLCPCB placement drawings before approving.
- 2026-12-28: cart ready, not paid. LED ring Y26 (0.8mm green, lead-free, 5 assembled, baking + LED orientation note) $3.30 + $89.31 + ~$7.94 baking. Mk2 5 assembled $5.20 + $70.24. Old 0.6mm LED line Y23 deleted from the cart. @user: pay with Y26 and Mk2 ticked, then check placement drawings (LED lenses out on outer ring, in on mouse) before approving.
- 2026-12-28: @user submitted the JLCPCB order (W2026122822408700: Mk2 and LED Ring Mk1, 5 each assembled). @user: approve the placement drawings when they arrive.
- 2026-12-28 JLCPCB quote at 50 sets (not ordered): main $292.65 + LED ring $350.90 = $643.55 before shipping and duty (LED baking extra), about $19 per set landed.
