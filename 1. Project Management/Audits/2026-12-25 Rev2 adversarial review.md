# Rev2 adversarial review (4 reviews, 2026-12-25)

**Status:** Open (board #1 bench items only; review findings are closed in the files)

Scope: shared firmware, Rev2 board, build documentation. Rev1 hardware files untouched.

## Firmware (shared with Rev1 boards, commit 7d3f028)
| Finding | Disposition |
|---|---|
| millis() wrap could leave card and switch dead for weeks after 49.7 days | Fixed: elapsed-time comparisons |
| D1/TX floated until first use | Fixed: driven high at the top of setup() |
| Reader never recovered if its antenna driver switched off | Fixed: re-init when TxControlReg shows it off, at most once a second; 5ms settle after soft power-up |
| ThermalTest brightness above the 102 cap | Fixed |

No other production sketch has the wrap bug. Compiles; not run on hardware.

## Board
| Finding | Disposition |
|---|---|
| A. Bottom ground pour split; MCU, crystal, C9, D1 returned through one 0.2mm track | Fixed: pours on both layers plus wide ground tracks from J8. `scripts/check_power.py` enforces it (DRC does not) |
| B. C9 and others fed by ~50mm of 0.2mm +5V track; thin power segments | Fixed: board re-routed, wide +5V/input tracks, paired vias, wider J10 and AVCC returns, no vias touching SMD pads |
| C. No fuse | Fixed: F1 1.5A-hold PTC between J8 and Q1 |
| D. Schottky D2/D3 left the sound chip near or above 5.0V | Fixed: 1A silicon 1N4001W (SOD-123FL). About 4.65V at 5.25V in; at least 4.1V at audio peaks from 5.0V (chip works 2.6 to 5.0V, datasheet V2.02). 1 ohm (R21) damps USB hot-plug; no added capacitor |
| E. Reader and RF data inputs driven at 5V from a 5V MCU | Fixed: 1k/2k dividers on SCK, MOSI, RST, TX data. **SS differs from the finding:** a divider cannot coexist with a 10k pull-up to 3V3 (the line would sit near 0.55V and select the reader during ISP), so SS uses D4 (1N4148W) plus R15 10k to 3V3: 3.3V high, about 0.6V low. MISO direct |
| F. LED data, switch and USB unprotected | Fixed, all of F: 330R + 10k pulldown on both LED lines, 1k in series with SWITCH, USBLC6-2SC6 at J14 |
| J8 polarity marks off-pin; no J3 orientation marks | Fixed: silk updated |
| No width rule for power | Fixed: `MagicBand_BarrelJack.kicad_dru`, 0.4mm minimum on +5V, GND and input nets |

Side effect: the board grew 3mm on the reader-header side, to 40x39.5mm (limit 40x40). No mounting holes, connectors and pinouts unchanged.

## Documentation
| Finding | Disposition |
|---|---|
| Brown-out detect off | Fixed in instructions: efuse 0xFC (4.3V), checked against datasheet 42735B. Not written to any board |
| 0xFF described as "full-swing" | Fixed: it is the low-power oscillator |
| Settings not checked per order; reader soldered before anything was tested | Fixed: pre-flash check and bare-board test section |
| Pair sketch needs a reflash with the reader on | Fixed: outlet learn mode with the production firmware, **untested** |
| J3 orientation, J15 switch, J10 pigtail, speaker plug, mounting support, ornament ledges and speaker pocket, underside tails | Added to build instructions. J3 module height and lie are not recorded anywhere |

## Deferred
| Item | Why |
|---|---|
| Reader range over our ground copper | Needs board #1; options in build instructions 3b |
| ISP with the reader soldered on | Whether the MFRC522 releases MISO in reset is unverified; flash and test before soldering it |
| CPL rotations (all but Q1, J9), now including D2, D3, D4, U5, F1 | Only the JLCPCB placement preview can settle it |
| PicoBlade footprints against Molex drawing | Drawing not obtainable |
| U3 stock (203) | Recheck on order day |
| Sound baud, chip volume, amplifier noise on RF range | Bench tests |

## Round 2 (2026-12-25)
No Critical or Major findings. Small items, all done:
| Item | Disposition |
|---|---|
| Top silk "- + 5V" at J8 could be read as J15 polarity | Removed (no unambiguous spot); J8 polarity is on the bottom silk |
| Bare-board switch test too vague | Build instructions: press and hold 1 second |
| Fuse never proven | Board #1 short test added (build instructions 2b) |
| D2/D3 could be bypassed while debugging | Warning added |

## Open: board #1 bench items
- [ ] @user - F1 trips on a brief J6 short, nothing overheats
- [ ] @user - Bare-board tests (build instructions 2b): 3V3, current, chime, USB drive, sound baud
- [ ] @user - Flash and ISP before the reader is soldered; reflash behaviour with it on
- [ ] @user - Outlet learn mode with production firmware
- [ ] @user - Reader range through the shell; RF range with the chime playing
