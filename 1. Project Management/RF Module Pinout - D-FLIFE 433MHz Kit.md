# RF Module Pinout — D-FLIFE 433MHz TX/RX Kit

*Captured: 2026-07-12*
*Source: [Amazon listing B0BZRRBBNK](https://www.amazon.com/dp/B0BZRRBBNK) — "D-FLIFE 5pcs 433mhz Wireless RF Transmitter and Receiver with Antenna Ask Remote Control Module DIY Kit for Arduino"*
*Captured from listing images + a customer review, not a datasheet — no official datasheet found for this specific board silkscreen.*

-----

## Pack Contents

- 5× TX modules, 5× RX modules (manufactured as one panel — boards must be snapped apart)
- 5× short spring antennas (TX)
- 5× longer spring antennas (RX)

-----

## TX Pinout (5 pins)

| Pin | Function |
|---|---|
| 1 | Antenna — **short** spring antenna |
| 2 | Enable — per listing's (broken-English) description: "connected to power supply, no function" — appears tied internally, not a usable control pin |
| 3 | Data |
| 4 | Power in — **3.3V** |
| 5 | GND |

## RX Pinout (6 pins)

| Pin | Function |
|---|---|
| 1 | Antenna — **long** spring antenna |
| 2 | GND |
| 3 | VIN |
| 4 | Data out |
| 5 | Data out (duplicate — two data pins) |
| 6 | GND |

-----

## Notes from Customer Review (10+ yr tinkerer, verified via RadioHead library on 2× Uno)

- Confirmed working as described, but essentially no documentation from the manufacturer
- Boards ship as one panel — snap apart carefully before use
- RX antenna pin reads as a dead short to GND on a multimeter (5/5 units tested) — **this is normal, not a defect**
- Don't bridge the antenna pin to the adjacent GND pin despite the short reading
- **TX runs on 3.3V.** Reviewer didn't test TX at 5V — treat as 3.3V-only until proven otherwise
- **RX only confirmed working at 5V** — reviewer didn't get it working at 3.3V
- Range covers a full basement (unquantified, informal)

-----

## Implication for the Wireless Ornament Build

The wireless-variant power architecture doesn't currently account for a device that needs 3.3V, other than the MFRC522 (which already runs off the Pro Mini's onboard 3.3V pin). If this specific module is the one that gets sourced for the wireless variant's TX:

- **TX shares the 3.3V rail with the MFRC522** — not the raw 5V bus assumed elsewhere in the BOM/firmware comments (`MagicBand_Wireless.ino` currently only documents the TX data pin, not its power pin, which needs correcting once this is confirmed as the sourced part)
- Add TX's active-transmit current draw to the 3.3V rail budget alongside the MFRC522's, not the 5V rail
- RX is bench-only tooling (Sniffer step) — 5V requirement is a non-issue there since the Sniffer setup runs on a full Uno/Nano at 5V anyway

Not yet folded into `BOM - Wireless Ornament Variant.md` or the firmware's pin-map comment — flagging here first since this is a capture, not a confirmed BOM change.

-----

## Pulse Length — Actual Working Value (2026-08-15)

`RF_Sniffer` captures of the real remote consistently measured pulse length as
~695-704us, so `700` was used everywhere as "the correct value" — and it did
decode cleanly on our own bench RX module the whole time. It still didn't
trigger the actual paired outlet, even at point-blank range, across an entire
bench-debugging session that ruled out code content, repeat structure, and
modulation type.

Root cause: `rc-switch`'s default receive tolerance (60%) is far more
forgiving than the outlet's actual receiver chip. A dedicated bench sweep
(`RF_PulseSweep.ino`, testing -20% to +20% of 700us against the real outlet
directly, not our own RX) found the outlet only responds in the **560-665us**
range — 700us is entirely outside it. **613us** (roughly the midpoint)
confirmed working reliably and is now the value used in every sketch that
transmits: `RF_TXRX_Loopback.ino`, `RF_TX_Test.ino`, `MagicBand_Wireless.ino`,
`MagicBand_BarrelJack.ino`.

Takeaway for future RF work on this or similar receivers: **a value that
decodes cleanly on our own bench RX does not confirm it'll work against the
actual target device** — the two are different hardware with different
tolerances, and only a direct sweep against the real target settles it.

-----

## Physical Pin Spacing — Naturally Keyed Against 180° Reversal (2026-10-02)

Observed while hand-soldering a real TX module to `MagicBand_BarrelJack`'s J3: the module's
own pre-soldered pins aren't evenly spaced — there's a slight offset — so it fits J3's 4
through-holes correctly in the real orientation, but would *not* physically fit if rotated
180°. This is a genuine mechanical keying feature of the module itself (not something this
board's footprint does), worth knowing for future builds: if a TX module from this exact kit
doesn't seem to fit, don't force it — try flipping it 180° before assuming something's wrong
with the board or the module.

-----

## TX, Even Idle/Unpowered-Off, Desensitizes RX on a Shared Breadboard (2026-12-09)

On the permanent bench breadboard that keeps one TX and one RX module wired to the same Nano
(for quick outlet-code capture without re-wiring each time — see `RF_Sniffer.ino` /
`RF_TXRX_Loopback.ino`), RX went completely deaf to every remote — including previously-good
ones, not just the new lot (2639) being captured — while TX sat powered nearby. Swapping RX
modules changed nothing (ruling out a bad RX unit). Unplugging **TX's 3.3V supply** fixed it
immediately; RX started decoding again on the first try.

**Cause not isolated — two candidate mechanisms, either plausible:**
1. **RF/noise desensitization** — these cheap superregenerative RX modules are known to be
   easily swamped by a nearby powered RF source, even one not actively transmitting; TX's
   oscillator/bias circuitry a few breadboard rows away could raise RX's noise floor past the
   point where a real remote's weaker, several-feet-away signal is distinguishable.
2. **Shared power rail** — TX and RX both draw off the same breadboard rails (TX on 3.3V, RX
   on 5V, but sharing GND and possibly a common supply upstream); TX's current draw could be
   sagging/noising the rail enough to degrade RX's own supply, independent of any RF effect.

Not distinguished between the two — would need e.g. swapping TX to an isolated supply (same
GND) rather than simply unpowering it, to tell "RF proximity" apart from "shared rail." Both
point to the same practical fix regardless, so not blocking on resolving which one it is.

**Implication for the shared TX+RX breadboard**: TX needs to be powered OFF while sniffing a
new remote, then back on for loopback/send testing. Leave a switch or a removable jumper on
TX's 3.3V line rather than a permanent connection, so this can be toggled without re-wiring the
breadboard each time.
