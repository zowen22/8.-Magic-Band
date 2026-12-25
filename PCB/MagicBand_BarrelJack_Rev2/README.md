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

## Status (2026-12-24)

Routed, fab files exported, unbuilt. See `1. Project Management/Plans/Rev2 Board Plan.md` and `Build Instructions - Rev2 Barrel-Jack.md`.

## Changes after the adversarial review (2026-12-25)
Findings and disposition: `1. Project Management/Audits/2026-12-25 Rev2 adversarial review.md`. Board is now 40x39.5mm (3mm added on the reader-header side), ground poured on both layers, power wired as explicit wide tracks, fuse F1, silicon D2/D3, 3.3V level dividers on the reader and RF data lines.

## Scripts (run with KiCad's python)
- `scripts/review_parts.py`, `review_sch.py`, `review_pcb.py`: the one-off edits that applied the review to the schematic and placement (history; do not rerun on the finished files).
- `scripts/route_board.py`: routes the whole board from scratch (several minutes; seed 5 is the default and produced the committed board). Delete nothing by hand first: it removes all tracks and pours itself.
- `scripts/check_power.py`: run after any layout change. DRC does not see thin or single-via power and ground paths; this does.
- `scripts/export_fab.py`: Gerbers, CPL, renders. The BOM is edited by hand.

## Part check 2026-12-25

JLCPCB parts search, each C number. Package compared by maker part number or package name; U3 body width checked against the V2.02 manual drawing (SOP16, E1 3.9mm). EasyEDA land patterns could not be fetched (site refused), so JLCPCB's own footprints were not compared pad by pad.

| Refs | C number | JLCPCB part | Type | Stock |
|---|---|---|---|---|
| C1,C2 | C38523 | CL10C120JB8NNNC | basic | 559,905 |
| C3,C4,C8,C11,C13 | C14663 | CC0603KRX7R9BB104 | basic | 31,461,468 |
| C5,C7 | C15849 | CL10A105KB8NNNC | basic | 12,018,182 |
| C6,C10,C12 | C19702 | CL10A106KP8NNNC | basic | 8,315,624 |
| C9 | C96123 | CL31A476MPHNNNE | basic | 430,452 |
| D1 | C151296 | SMF5.0A | extended | 72,718 |
| J10 | C17617036 | 533980471 | extended | 80,153 |
| J13 | C122410 | 533980271 | extended | 14,277 |
| J6 | C293633 | 533980371 | extended | 14,267 |
| J8 | C158012 | B2B-XH-A(LF)(SN) | extended | 240,594 |
| J9 | C492441 | BH254V-6P | extended | 19,342 |
| Q1 | C15127 | AO3401A | basic | 1,532,918 |
| R1,R2,R4,R15,R17,R19 | C25804 | 0603WAF1002T5E | basic | 54,342,014 |
| U1 | C14877 | ATMEGA328P-AU | extended | 36,648 |
| U2 | C39051 | MCP1700T-3302E/TT | extended | 29,440 |
| Y1 | C13738 | X322516MLB4SI | basic | 197,900 |
| D2,D3 | C18199085 | 1N4001W (SOD-123FL silicon) | extended | 222,531 |
| R5 | C22809 | 0603WAF1502T5E | basic | 2,878,620 |
| R6,R7 | C23186 | 0603WAF5101T5E | basic | 11,784,704 |
| U3 | C55213603 | WT2003H4-16S-A21 | extended | 203 |
| J14 | C165948 | TYPE-C-31-M-12 | extended | 187,275 |
| F1 | C883133 | BSMD1206-150-16V PTC, 1.5A hold, 3A trip | extended | 75,902 |
| U5 | C7519 | USBLC6-2SC6 | extended | 31,421 |
| D4 | C81598 | 1N4148W | basic | 2,678,117 |
| R21 | C22936 | 0603WAF100KT5E (1 ohm) | basic | 284,219 |
| R16,R18 | C23138 | 330 ohm | basic | 3,652,665 |
| R8,R10,R12,R14,R20 | C21190 | 1k | basic | 31,302,982 |
| R3,R9,R11,R13 | C22975 | 2k | basic | 7,973,515 |

U3 is the only tight one (203). Recheck stock on the day of ordering.
