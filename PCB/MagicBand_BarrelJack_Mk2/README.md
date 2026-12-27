# MagicBand_BarrelJack — Revision 2

*Created: 2026-10-13. Copied from `PCB/MagicBand_BarrelJack/` (rev 1, fab-ready, two boards fabricated/assembled and in bring-up) — that folder stays untouched/frozen as the as-fabricated reference. This folder is where rev 2 design changes happen.*

Only the KiCad source files were copied (`.kicad_pro/.kicad_sch/.kicad_pcb/.kicad_prl`) — not rev 1's BOM/CPL/gerbers/SVGs/DRC-ERC reports, since those are rev 1-specific fab outputs that would be misleading here until rev 2 actually has changes and gets its own export pass.

## Scope (decided 2026-10-13)

Cleanup pass on the existing wall-powered architecture **plus** a real second-LED-strip connector. **Not** a revisit of the paused battery-powered/IRQ-wake variant — that stays paused pending its own separate decision (see `2. Project Overview.md` Decisions Log, 2026-08-04 entry).

## Backlog — see `3. Work Packages.md` WP4.3 for the authoritative, maintained list

Summary as of creation (check WP4.3 directly for current status, don't trust this snapshot):
1. Silkscreen: per-pin signal labels near J2/J3/J8/J9
2. J6 wire-color documentation/sourcing fix (pigtail kit colors inverted from NeoPixel convention)
3. J6 pin order vs. actual LED strip pad order
4. J8 through-hole size vs. actual barrel-jack wire gauge
5. **New, real connector for second LED strip** (rev 1 only has a hand-bodged wire to U1's D2 leg + a J8 power tap — see `Build Instructions - Barrel-Jack Variant.md` Step 5a — rev 2 should give this its own header + proper trace sizing, not a bodge)
6. +5V trace width to the LED strip(s) — rev 1's 0.2mm trunk sizing was a judgment call, not computed from hard math; revisit with real numbers once rev 2's actual LED part (a new, smaller/lower-draw 2.7mm-width LED, BOM link pending from @user) is confirmed, especially now that it's feeding two strips instead of one
7. RF antenna/J3 keepout — only fix if board 1/2 testing actually shows reduced 433MHz range, don't fix pre-emptively
8. Cosmetic-only: R1/Y1 silkscreen overlap, 3 starved-thermal pour-island flags — bundle in only if doing a placement pass anyway

## Status (2026-12-26): redesigned, routed, never built

Order, assembly and test: `1. Project Management/Build Instructions - Mk2 Barrel-Jack.md`. History: `Plans/Mk2 Board Plan.md`.

- **39.12 x 60 mm**, the RC522 reader's outline; 2 layers, **1.6 mm**, SMD on the side away from the reader.
- Reader header J2 on the left edge at the reader's own pin positions (the model's row is 0.8 mm off the reader centre). No stake cutouts (removed 2026-12-26: the reader is staked before this board goes on).
- Layout: parts in rows and columns by function, all silk text horizontal and clear of pads. Top right corner: `art/pirate_head.json` (from the user's artwork file) on the top silk, about 11.6 x 9.5 mm with lettering above and below, no parts under it. Moved toward the header end: J8 0.6 mm, J9 0.8 mm, J13 1.2 mm, J15 1.6 mm. Later J13, J3 and J15 moved 3.5 mm down to give the art room; only the connections they disturbed were rerouted (DRC and check_power clean), so route_board.py does not reproduce this routing.
- Antenna area (right of x = 18 mm from the left edge): no copper pour; ground there is a track tree.
- J6: one XH 4-pin (C3029469) to the LED ring board: 1 +5V (after F1 and Q1), 2 outer data (D5), 3 mouse data (D2), 4 GND. R16/R18 are 100R (source termination; the LED board already has 330R per line).
- J14: vertical USB-C (C3151748). Its maker recommends a 0.8 mm board; on 1.6 mm the shell legs end inside the holes (paste openings added, check the joints). No clearly better part was found by name in a quick JLCPCB search; datasheets of alternatives were not compared.
- F1 (1.5 A hold) is unchanged: the LED board takes about 1.0 A at the 40% brightness cap, 0.2 A at the firmware's settings.

## Checks (2026-12-26)
- DRC with schematic parity: 0 unconnected, 0 parity issues. 13 warnings, all "footprint differs from library" (J2, J3, J9, J12, Q1, U2, R1, R2, C3, C4, C6, C7, C8): silk edits on J3 and J12 and attribute/text differences on the others; pads were not edited by the redesign.
- ERC: 0 errors, 128 warnings (127 off-grid ends, 1 label with one pin: D6, unused).
- `check_power.py`: all paths pass; ground copper encloses at most 17 mm2 of antenna area (both layers projected).
- `check_shell.py` (STEP against shell, reader and LED board models, 5 mm gap, plugs as assumed boxes): no collisions; tails 1.8 mm, nearest reader point 3.1 mm from them; highest part 22.8 mm from the front face. Back shell, cable bends, speaker and RF module are not modelled. J14, J6 and most bodies in the STEP are library or plain-box models.

## Scripts (KiCad's python unless noted)
- `redesign_pcb.py` (+`silk.py`): outline, placement, keepouts, silk. Re-runnable; removes all copper.
- `route_board.py`: routes from scratch (10 min or more; the committed board is seed 4 after the 2026-12-26 layout pass; several seeds fail the ground checks). Then `tidy_route.py` (straightens the tracks), then `kicad-cli pcb drc --refill-zones --save-board`.
- `check_power.py`: run after any layout change; DRC does not see thin or single-via power paths.
- `export_fab.py` (python3): Gerbers, CPL, renders. The BOM is edited by hand. STEP/STL: `kicad-cli pcb export step|stl --subst-models`.
- `check_shell.py` (Windows python `-I`, needs numpy, trimesh, cascadio, rtree, scipy and model pickles).
- `usb_model.py`, `redesign_sch.py`, `review_*.py`, `add_speaker_*.py`, `route_speaker.py`: one-off history; do not rerun.

## Part check 2026-12-26

JLCPCB parts search, each C number: all found, package names match. EasyEDA footprints were not compared pad by pad.

| Refs | C number | JLCPCB part | Stock |
|---|---|---|---|
| C1,C2 | C38523 | CL10C120JB8NNNC | 548,479 |
| C3,C4,C8,C11,C13 | C14663 | CC0603KRX7R9BB104 | 30,263,706 |
| C5,C7 | C15849 | CL10A105KB8NNNC | 11,836,327 |
| C6,C10,C12 | C19702 | CL10A106KP8NNNC | 8,215,856 |
| C9 | C96123 | CL31A476MPHNNNE | 422,965 |
| D1 | C151296 | SMF5.0A | 70,774 |
| D2,D3 | C18199085 | 1N4001W | 222,431 |
| D4 | C81598 | 1N4148W | 2,671,214 |
| F1 | C883133 | BSMD1206-150-16V | 75,819 |
| J6 | C3029469 | WAFER-XH2.54-4PLB | 2,890 |
| J8 | C158012 | B2B-XH-A(LF)(SN) | 235,456 |
| J9 | C492441 | BH254V-6P | 19,325 |
| J13 | C122410 | 533980271 | 4,157 |
| J14 | C3151748 | TYPE-C 16PLT-H6.5 | 47,001 |
| Q1 | C15127 | AO3401A | 1,507,269 |
| R1,R2,R4,R15,R17,R19 | C25804 | 10k | 53,765,390 |
| R3,R9,R11,R13 | C22975 | 2k | 7,861,525 |
| R5 | C22809 | 15k | 2,843,790 |
| R6,R7 | C23186 | 5.1k | 11,702,092 |
| R8,R10,R12,R14,R20 | C21190 | 1k | 30,855,145 |
| R16,R18 | C22775 | 100R | 11,218,062 |
| R21 | C22936 | 1R | 285,819 |
| U1 | C14877 | ATMEGA328P-AU | 35,743 |
| U2 | C39051 | MCP1700T-3302E/TT | 29,284 |
| U3 | C55213603 | WT2003H4-16S-A21 | **203** |
| U5 | C7519 | USBLC6-2SC6 | 27,795 |
| Y1 | C13738 | X322516MLB4SI | 421,383 |
