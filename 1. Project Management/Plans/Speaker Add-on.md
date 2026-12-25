# Speaker Add-on

Status: Evaluating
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
- [ ] Sound: one chime or two, or music / several selectable?
- [ ] Offer sound from this order, or a later one?
- [ ] Where can a speaker sit, and how big?
- [ ] What can you charge extra for sound?
- [ ] (Rev2) Where does the RFID module sit: off the left edge or on long pins?
- [ ] (Rev2) How many boards, by when?
- [ ] (Rev2) LED pigtail wire colors / pad order
