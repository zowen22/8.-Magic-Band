# Speaker Add-on

Status: Decision: on-board sound chip on Rev2 (2026-12-25)
Opened: 2026-12-24

Customer option, assumed about half of units get sound. Prices are rough and mostly unverified.

## Approach A: connector on Rev2, sound module off board (recommended)
- Board: 4-pin JST GH (5V, GND, TX=D1, spare=D0) plus 1k series resistor on TX. About $0.25 per board, every board.
- Sound units only: DY-SV17F (4MB flash, USB load, onboard amp) or similar, plus 4-8 ohm speaker. About $4-7 per unit.
- Tradeoffs: one board SKU, sound plays independently of LED updates; hand wiring per sound unit.
- Effort: partial reroute and recheck (space not yet confirmed), firmware trigger, one bench test.

## Approach B: sound chip and amp on the board
- About $1.50-3 per board plus speaker; either paid on every board or two assembly variants at JLCPCB.
- Tradeoffs: less wiring, no room found on 37x25mm, new untested circuit, voice chip stock at JLCPCB not confirmed.

## Rejected
- Buzzer only: cheap (about $0.10) but beeps, not a MagicBand chime.
- Audio from ATmega flash: about 2.5 s at low quality, and LED updates would glitch it.
- DFPlayer plus SD card: works, but adds a card to buy and write per unit.

## Decision criteria
- Kind of sound wanted, whether this order needs the option, speaker space in the ornament, price premium.

## @user open questions
- [x] Sound: one chime, 3 to 7 seconds; no SD card or sister board if possible (2026-12-24)
- [ ] Offer sound from this order, or a later one?
- [ ] Where can a speaker sit, and how big?
- [ ] What can you charge extra for sound?
- [ ] (Rev2) Where does the RFID module sit: off the left edge or on long pins?
- [ ] (Rev2) How many boards, by when?
- [ ] (Rev2) LED pigtail wire colors / pad order

## Update 2026-12-24: on-board sound preferred by @user
- Storage is not the limit: 7 s is about 56 KB (8 kHz 8-bit) to 224 KB (16 kHz 16-bit); it goes in the sound chip's flash, not the ATmega.
- Candidate: Waytronic WT2003H4-16S (SOP16, UART, drives 8 ohm 0.5 W, loads audio over USB). Unverified: JLCPCB stock, price, whether built-in flash is USB-loadable or needs an external SPI flash, application circuit.
- Fit on 37x25mm unconfirmed: may need a larger board or a second assembly side.
- Proven fallback: DY-SV17F module (USB load, no SD card).
- @user 2026-12-24: board may grow, but keep within the "original footprint" if possible (to confirm: Rev1 40x40mm or Rev2 37x25mm). Speaker: wired, held in the 3D printed shell; candidate uxcell 28mm 8 ohm 1W (amazon.com/dp/B0826551ZZ, page not checked). More info to come.
- @user 2026-12-25: preferred bulk speaker https://a.co/d/01ND5jIR (specs not yet checked). Requirement: two plated through holes wired in parallel next to the speaker connector, so speakers with other plugs can be soldered in.
- Speaker chosen 2026-12-25 (from @user screenshot): Treedix 1W 8 ohm, 8 for $9.99 ($1.25 each), 2-pin "1.25mm" plug. Listing calls it "JST PH 1.25mm"; PH is 2.0mm, so treat as MX1.25 / PicoBlade-style (not GH), confirm on a sample. Diameter about 20mm per search excerpt, unconfirmed.

## Decision 2026-12-25 (@user)
Speaker goes into Rev2 itself (no separate copy). Audio chip to be reasonably compact.

## Chip choice 2026-12-25
**WT2003H4-16S-A21** (SOP16, JLCPCB C55213603, 203 in stock, $1.10, extended part). Stock checked that day.
- Source: maker's manual "WT2003HX V2.01", https://www.w1999c.com/uploadfile/2023/0204/20230204051352708.pdf, and the V1.00 SOP16 datasheet (LCSC C2894352) for the reference circuit.
- Pinout: 1 flash CS, 2 flash DAT, 3 flash CLK, 4 USB D-, 5 USB D+, 6 RXD, 7 key, 8 AGND, 9 DAC, 10 VOUT (3.3V out), 11 VCC, 12 GND, 13/14 speaker, 15 BUSY, 16 TXD.
- VCC 2.6-5.0V, absolute max 5.2V (V2.01) or 5.0V (V2.02), so it is fed through a Schottky diode. IO is 3.3V: PD1 goes through a divider.
- Audio: MP3/WAV copied over USB to the internal flash drive (180KB, about 22s at 64kbps). Unplug USB before UART commands work. Play internal file 1: `7E 05 9D 00 01 A3 EF`, after 1s power-up wait. Baud: maker manual V2.01 says default 9600, V2.02 (the one LCSC serves for C55213603) says 115200; firmware should send at both until one is confirmed on the board.
- Amp: built in, 0.5W into 8 ohm (speaker is rated 1W). No external amp.
- Suffix matters: A20 has no external flash support, A21 does. An unfitted SPI flash footprint is the fallback.
- A21 supports the on-chip USB drive per both V2.01 and V2.02 selection tables (checked 2026-12-25).
- Not verified: that the stocked lot carries that V3.00 firmware. Loudness. Baud rate.
- Rejected, 0 stock at JLCPCB: plain WT2003H4-16S, JQ8900, JQ8400, BY8301, KT404A, DY-SV17F.
