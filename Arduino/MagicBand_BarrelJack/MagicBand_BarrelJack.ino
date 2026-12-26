/*
   Magic Band -- Barrel-Jack (Wall-Powered) variant
   Target: bare ATmega328P-P, 5V/16MHz -- see PCB/MagicBand_BarrelJack/
   Derived from MagicBand_Wireless.ino, with the battery-only complexity
   removed: no sleep/wake watchdog loop, no MOSFET NeoPixel power gating.
   Continuous wall power via barrel jack -- nothing here to conserve.

   -- Pin Map (matches PCB/MagicBand_BarrelJack/MagicBand_BarrelJack.kicad_sch) --
   MFRC522 (SPI):
     RST -> D9  |  SS -> D4  |  MOSI -> D11  |  MISO -> D12  |  SCK -> D13
     VCC -> external 3.3V regulator output (MCP1700-3302)
     IRQ intentionally unconnected -- not used, PICC_IsNewCardPresent() is polled

   NeoPixels (two strips as of 2026-10-13, brightness cut repeatedly 2026-10-25/2026-11-29):
     Outer ring -> D5  |  38px, denser/smaller LEDs than the original 16px strip
       |  driven at ~5.5% brightness (setBrightness(14)) -- 50% -> 25% -> ~21%
       -> ~11% -> ~5.5% (2026-11-29, brought down to match the rainbow hold's
       effective level), to further ease current draw on the +5V rail, see
       the smoke-incident findings in WP4.3
     Inner ring -> D2  |  34px (corrected 2026-10-18, was 35px), NEW -- bodged directly to U1's DIP leg (no
       designed connector exists on rev 1; see "Build Instructions - Barrel-Jack
       Variant.md" Step 5a for the physical solder points). Rev 2 should give
       this its own connector -- see Work Packages WP4.3.  |  driven at ~10.6%
       brightness (100% -> 50% -> ~42% -> ~21% -> ~10.6%, 2026-11-29)
     Both strips' VCC wired directly to +5V, no gating -- always powered
     Rev2 boards: no strips. One cable from J6 to the LED ring board
     (PCB/MagicBand_LEDRing): 1 +5V, 2 D5 (outer), 3 D2 (mouse/inner), 4 GND.

   Momentary switch (Rev2 boards, J11):
     SWITCH -> D3, other leg -> GND  |  internal pull-up, debounced. A press
     does exactly what a card tap does. Rev 1 boards leave D3 unconnected, so
     the pull-up holds it high and nothing changes there.

   Sound chip (Rev2, U3 WT2003H4-16S-A21, one-way serial):
     TXD (D1) -> 10k/15k divider -> chip RXD. The chip plays file number 1 from
     its own flash (loaded over USB-C) on every tap or switch press. No reply
     line, so the MCU cannot tell whether it played. Rev 1 has no sound chip.
     Protocol: WT2003Hx manual V2.02, command 9D. Baud: V2.02 says 115200,
     V2.01 says 9600, so the frame is sent at both (see SOUND_BAUD).

   RF Transmitter (433MHz, D-FLIFE ASK TX):
     DATA -> D8  |  PWR IN -> external 3.3V regulator output (same rail as
     MFRC522 above -- this module is 3.3V-only, NOT the 5V bus)  |
     GND -> GND  |  short antenna

   3.3V Regulator (MCP1700-3302):
     IN -> board +5V (from barrel jack, through reverse-polarity protection)
     OUT -> MFRC522 VCC + TX module PWR IN, above  |  GND -> common ground

   Barrel jack power input has a P-channel MOSFET (Q1) reverse-polarity
   protection circuit ahead of the regulator and MCU -- added after a
   preliminary design review flagged bare wire leads with no mechanical
   keying as a real risk of a reversed/wrong adapter. See PCB Design Plan.md.

   RF codes -- INDIVIDUAL PER-OUTLET ADDRESSING, decided 2026-11-29. The
   "ALL" row (fire every outlet together) was tried first but didn't
   reliably trip outlets 2/3 even after fixing the DATA-line floating-pin
   jamming issue below -- individual per-outlet codes test clean, so
   that's the model going forward: each ornament's firmware gets flashed
   with its OWN outlet's code before shipping, not a shared universal one.
   All 4 rows captured via RF_Sniffer against the same paired 3-outlet
   remote pack (2026-08-03), confirmed repeatable, not a rolling code:
     LOT 2614 (original shipment):
       Top    (outlet #1)        -- ON 0x885A8F00 / OFF 0x845A8F00  -- pulse 613us confirmed
       Mid    (outlet #2)        -- ON 0xA05A8F00 / OFF 0xA85A8F00  -- pulse not independently confirmed
       Bottom (outlet #3)        -- ON 0x905A8F00 / OFF 0x985A8F00  -- pulse not independently confirmed
       All    (every outlet)     -- ON 0x935A8F00 / OFF 0x985A8F00 (didn't work reliably)
   **LOT 2625 (new shipment, 2026-12-03) -- genuinely different fixed
   address than 2614, same protocol/bit-length/pulse-length range; see
   Session Log 2026-12-03 for the full RF_Sniffer investigation that
   found this**:
     LOT 2625:
       Top    (outlet #1)        -- ON 0x88683400 / OFF 0x84683400  -- Kristen's board, 2026-12-08; also Jennifer's PLACEHOLDER until her real outlet arrives, pulse 613us confirmed
       Mid    (outlet #2)        -- ON 0xA0683400 / OFF 0xA8683400  <- ACTIVE BELOW (PLACEHOLDER for Jeff, 2026-12-08 -- his own outlet hasn't arrived yet), pulse 525us confirmed
       Bottom (outlet #3)        -- ON 0x90683400 / OFF 0x98683400  -- pulse 500us confirmed (Maria's board)
       All    (every outlet)     -- ON 0x93683400 / OFF 0xA3683400  -- not pulse-tuned, not in use
   Pick the row AND LOT matching the outlet THIS specific board/ornament
   pairs with, before flashing -- don't assume the row below is right
   for a different unit, and don't assume RF_PULSE_LEN below is right
   for a row other than the one it was confirmed against (each outlet's
   receiver has shown a genuinely different working pulse-length window
   this session).

   **STRATEGY CHANGE, 2026-12-09 -- "universal code" via re-pairing**: these
   outlets can be put into their own pairing/learn mode and taught to
   respond to ANY code, not just their factory-fixed one. Bench-confirmed
   on a lot 2639 outlet: fired lot 2614's Top-row ON code
   (`RF_Pair_Lot2614.ino`) once while the outlet was in learn mode, then
   validated both directions responded (`RF_ValidateCycle_Lot2614.ino`).
   Going forward, new boards get flashed with lot 2614's Top row
   (0x885A8F00 / 0x845A8F00, pulse 613us) as a UNIVERSAL code, and the
   physical outlet gets re-paired to match -- not sniffed/tuned per lot/row
   like the table above. The lot 2614/2625 table above stays as reference
   for boards already in the field on their original per-outlet codes; it's
   not being retroactively replaced.

   **Real hardware finding, open investigation as of 2026-11-29**: the RF
   TX module's DATA line (J3/D8) has no pull-down resistor anywhere in
   this design -- confirmed directly against the schematic netlist, not
   assumed. When the MCU isn't actively driving it (reset held, or the
   brief window before setup() calls enableTransmit()), it floats, and
   the TX module's RF oscillator can key on a floating/undefined input --
   broadcasting a disruptive carrier. Adding a 10k pull-down (TX DATA pin
   to GND) on the breadboard test rig measurably improved the *remote's
   own* range/reliability, confirming the floating-pin mechanism is real
   -- but outlets 2/3 were still reluctant to fire even with the pull-down
   in place, so this is NOT a confirmed complete fix, just a partial lead
   that needs more study. Not yet applied to this board or documented in
   Build Instructions/BOM.

   -- Animation sequence, as of 2026-10-13, timing fixed 2026-10-18,
   animation replaced 2026-10-25, hold-override/transition fixed 2026-10-25,
   hold replaced with rainbow glisten 2026-11-29 --
   On card tap: any hold still showing is cleared immediately (a new tap
   always overrides) -- outer ring then shows a half-ring arc that builds up
   pixel-by-pixel and rotates through 8 accelerating laps (HALFRINGACCEL,
   ported from the AnimationComparison sketch's video-reference-tuned
   version -- see that sketch's header for the real-footage timestamps this
   was built from). Both strips go straight into the rainbow-glisten hold
   the instant the spin ends -- no gap -- same as the comparison sketch's
   own animation -> hold transition. The rainbow (ported from
   MagicBand_BarrelJack_ThermalTest's tested rainbowComplementary(): both
   rings cycle the color wheel together, inner ring 128 steps/half-wheel
   ahead of outer, so the two rings are always complementary hues) steps
   forward non-blockingly in loop() rather than one-shot, so card-scanning
   during the hold still works exactly as before. The MFRC522 is then fully
   powered down BEFORE the RF outlet toggle fires (fixed 2026-10-18 --
   firing RF while the reader was still powered, sharing the same 3.3V
   rail, was the leading explanation for RF not reliably triggering the
   outlet in production despite a standalone TX-only test sketch working
   fine on the same board). Same alternating on/off RF logic as always. The
   rainbow hold lasts HOLD_MS_ON (2 hours) if this tap just switched the
   relay on, or HOLD_MS_OFF (3.5s) if it just switched it off -- but
   card-scanning reopens just 1 second after RF fires, not after the full
   hold (fixed 2026-10-18, see scanLocked/holdActive). THERMAL_TEST_MODE
   below controls how long that hold lasts -- see its comment before flashing.
*/

#include <SPI.h>
#include <MFRC522.h>
#include <Adafruit_NeoPixel.h>
#include <RCSwitch.h>
#include <math.h>

// -- LED Strip Configuration ------------------------------------------------
// Outer ring: existing strip position, now denser/smaller LEDs -- 38px (was 16).
// Inner ring: new strip, bodged to U1's D2 leg -- 35px. See header comment above.
#define LED_COUNT_OUTER  38
#define LED_COUNT_INNER  34

const uint8_t PIN_LEDS_OUTER = 5;
const uint8_t PIN_LEDS_INNER = 2;  // bodged to U1's D2 DIP leg -- carries no signal
                                    // on rev 1 boards until this firmware is flashed

Adafruit_NeoPixel ledsOuter(LED_COUNT_OUTER, PIN_LEDS_OUTER, NEO_GRB + NEO_KHZ800);
Adafruit_NeoPixel ledsInner(LED_COUNT_INNER, PIN_LEDS_INNER, NEO_GRB + NEO_KHZ800);

// -- RFID --------------------------------------------------------------------
const uint8_t RST_PIN = 9;
const uint8_t SS_PIN  = 4;
MFRC522 mfrc522(SS_PIN, RST_PIN);

// -- Momentary switch (Rev2 J11) ------------------------------------------
const uint8_t PIN_SWITCH = 3;
const uint8_t SWITCH_DEBOUNCE_MS = 25;
bool switchDown = true;  // last debounced state; starts "down" so a switch held
                         // (or shorted) at power-up doesn't fire until released

// -- Sound chip (Rev2) -----------------------------------------------------
// 0 = send at both baud rates. Once a real board shows which one plays, set
// 115200 or 9600 here to send only that.
#define SOUND_BAUD 0
// 1 = boot messages on D1 at 9600. Off by default because D1 is also the sound
// chip's input.
#define DEBUG_SERIAL 0
const uint8_t PIN_TXD = 1;
const uint16_t SOUND_BOOT_MS = 1500;  // chip needs 0.5-1s after power-up
// "Play file 1 from on-chip flash": 7E, length, 9D, track hi, lo, checksum, EF
const uint8_t CHIME_FRAME[] = {0x7E, 0x05, 0x9D, 0x00, 0x01, 0xA3, 0xEF};

// -- RF Transmitter ------------------------------------------------------------
const uint8_t RF_PIN = 8;
RCSwitch rfSwitch = RCSwitch();

// CONFIRM these match the specific outlet THIS board/ornament pairs with
// before flashing -- see the full per-outlet code table in the header
// comment above.
const unsigned long RF_CODE_ON   = 0x885A8F00;  // Lot 2614 Top row -- UNIVERSAL CODE (2026-12-09 strategy change,
                                                 // see header comment). Riley Dawson's board -- their outlet gets
                                                 // re-paired to this code via RF_Pair_Lot2614.ino before shipping.
const unsigned long RF_CODE_OFF  = 0x845A8F00;  // Lot 2614 Top row OFF -- see above
const unsigned int  RF_BITS      = 32;
const unsigned int  RF_PROTOCOL  = 2;
const unsigned int  RF_PULSE_LEN = 613;  // Lot 2614 Top row -- confirmed against the real outlet 2026-08-15
const uint8_t        RF_REPEAT   = 5;  // 433MHz is fire-and-forget, no ACK -- resend

// -- Thermal test mode ---------------------------------------------------------
// 1 = hold the rainbow-glisten state indefinitely (thermal soak test, to check
//     LED/driver temperatures under sustained load) -- deliberately halts here
//     and never returns, so card polling stops too. Power-cycle to reset.
// 0 = normal production behavior: hold the rainbow for HOLD_MS_ON/HOLD_MS_OFF
//     (whichever this tap just switched the relay to), then off, then
//     resume polling for the next tap.
// Compile-time only -- flip this and reflash, not a runtime toggle.
#define THERMAL_TEST_MODE 0

// Hold duration depends on which direction this tap just switched the
// relay: a long hold while the outlet is ON, a short hold confirming OFF.
const unsigned long HOLD_MS_ON  = 7200000UL;  // 2 hours -- hold after switching the relay ON
const unsigned long HOLD_MS_OFF = 3500UL;     // 3.5 seconds -- hold after switching the relay OFF

// Which hold style THIS build/order uses -- varies per customer order, confirm
// before flashing. 0 = solid green (classic), 1 = solid pink (new 2026-12-07),
// 2 = rainbow glisten.
// 2026-12-15 build: Riley Dawson's board, green -- universal lot-2614 code (see RF section above), fresh fused chip.
const uint8_t HOLD_STYLE = 0;
#define HOLD_STYLE_GREEN   0
#define HOLD_STYLE_PINK    1
#define HOLD_STYLE_RAINBOW 2

// -- Rainbow-glisten hold (ported from MagicBand_BarrelJack_ThermalTest's
// rainbowComplementary(), 2026-11-29) -- both rings cycle the color wheel
// together, inner ring half a wheel (128/256) ahead of outer.
const uint16_t RAINBOW_STEP_MS = 20;  // real-world ms per wheel step -- a full 256-step cycle takes ~5.1s

// -- Animation (HALFRINGACCEL, ported from AnimationComparison 2026-10-25) -----
// Whole animation's duration, INCLUDING the initial build-up -- change this
// alone, everything else rescales automatically.
const float   HALFRING_ACCEL_TOTAL_SECONDS = 1.75;
const uint8_t HALFRING_ACCEL_NUM_SPINS     = 8;    // rotations after the build-up
const float   HALFRING_ACCEL_RATIO         = 2.5;  // first rotation takes this many times longer than the last (shape, independent of total time)

// Tapers the lit arc's own leading/trailing edges to a dim fade instead of a
// hard on/off cutoff.
const uint8_t HALFRING_TAPER_PIXELS = 4;   // how many pixels at each edge of the lit half fade
const uint8_t HALFRING_TAPER_MIN    = 60;  // brightness (0-255) at the very edge pixel

// -- State -----------------------------------------------------------------------
bool treeOn = false;
bool holdActive = false;
// All timing is "start + elapsed", never an absolute end time: millis() wraps
// after 49.7 days and these boards stay powered for longer than that.
unsigned long holdStartAt = 0;
unsigned long holdLengthMs = 0;
const unsigned long SCAN_LOCKOUT_MS = 1000;
bool scanLocked = false;            // card and switch are ignored while true
unsigned long scanLockedAt = 0;
const unsigned long READER_RETRY_MS = 1000;  // at most one reader re-init per second
unsigned long readerInitAt = 0;
uint8_t rainbowJ = 0;                // current wheel phase, 0-255, wraps naturally
unsigned long rainbowLastStepAt = 0;

//*******************************************************************************//

void allOff() {
  ledsOuter.fill(0);
  ledsOuter.show();
  ledsInner.fill(0);
  ledsInner.show();
}

// Returns 0-255 brightness for a pixel at position `rel` inside a lit arc of
// length `arcLen`, fading the pixel toward the edge over
// HALFRING_TAPER_PIXELS instead of a hard cutoff.
uint8_t litArcBrightness(uint16_t rel, uint16_t arcLen) {
  uint16_t distFromEdge = min(rel, (uint16_t)(arcLen - 1 - rel));
  if (distFromEdge >= HALFRING_TAPER_PIXELS) return 255;
  return (uint8_t)(HALFRING_TAPER_MIN + (255 - HALFRING_TAPER_MIN) * (float)distFromEdge / (float)HALFRING_TAPER_PIXELS);
}

// Half-ring arc, outer ring only, white. Starts with a sequential build-up
// (the arc reveals one pixel at a time from pixel 0 upward, no rotation yet)
// then HALFRING_ACCEL_NUM_SPINS full rotations follow, accelerating from the
// first lap down to the last (HALFRING_ACCEL_RATIO:1). The build-up's speed
// is tied directly to lap 1's speed so there's no jump at the handoff: arcLen
// is exactly half of n, so giving the build-up half of lap 1's weight makes
// its per-pixel-step delay mathematically identical to lap 1's per-step
// delay. Everything sums to exactly HALFRING_ACCEL_TOTAL_SECONDS.
void spinAnimationOuter() {
  uint16_t n = ledsOuter.numPixels();
  uint16_t arcLen = n / 2;

  float lapWeights[16];  // fixed upper bound, comfortably above any realistic NUM_SPINS
  float lapWeightSum = 0;
  for (uint8_t i = 0; i < HALFRING_ACCEL_NUM_SPINS; i++) {
    float frac = (HALFRING_ACCEL_NUM_SPINS > 1) ? (float)i / (float)(HALFRING_ACCEL_NUM_SPINS - 1) : 1.0;
    lapWeights[i] = pow(HALFRING_ACCEL_RATIO, 1.0 - frac);  // starts at ratio, ends at 1
    lapWeightSum += lapWeights[i];
  }

  float buildupWeight = lapWeights[0] * 0.5;  // half of lap 1's weight, since arcLen = n/2
  float totalWeight = buildupWeight + lapWeightSum;

  // Build-up: arc fills in pixel-by-pixel, no rotation.
  float buildupSeconds = HALFRING_ACCEL_TOTAL_SECONDS * (buildupWeight / totalWeight);
  uint16_t buildupStepDelay = (uint16_t)(buildupSeconds * 1000.0 / arcLen);
  for (uint16_t f = 0; f < arcLen; f++) {
    for (uint16_t i = 0; i < n; i++) {
      uint8_t level = (i <= f) ? litArcBrightness(i, arcLen) : 0;
      level = level / 2;  // matched to the hold's brightness, 2026-11-29 -- hardcoded for now, not a shared variable
      ledsOuter.setPixelColor(i, ledsOuter.Color(level, level, level));
    }
    ledsOuter.show();
    delay(buildupStepDelay);
  }

  // The accelerating rotating laps, starting from the fully-revealed arc's
  // resting position (shift=0).
  for (uint8_t s = 0; s < HALFRING_ACCEL_NUM_SPINS; s++) {
    float lapSeconds = HALFRING_ACCEL_TOTAL_SECONDS * (lapWeights[s] / totalWeight);
    uint16_t stepDelay = (uint16_t)(lapSeconds * 1000.0 / n);

    for (uint16_t shift = 0; shift < n; shift++) {
      for (uint16_t i = 0; i < n; i++) {
        uint16_t rel = (i + n - shift) % n;
        uint8_t level = (rel < arcLen) ? litArcBrightness(rel, arcLen) : 0;
        level = level / 2;  // matched to the hold's brightness, 2026-11-29 -- hardcoded for now, not a shared variable
        ledsOuter.setPixelColor(i, ledsOuter.Color(level, level, level));
      }
      ledsOuter.show();
      delay(stepDelay);
    }
  }
}

// Rainbow-only brightness ceiling, independent of the strip-wide setBrightness()
// used everywhere else (production's half-ring spin included) -- the rainbow
// reads visually brighter than its numeric level at full saturation (every
// pixel lit, no dark half, and saturated hues popping more than white at the
// same value), so it gets its own, lower ceiling instead of touching the
// shared one.
const uint8_t RAINBOW_SCALE_PERCENT = 50;  // 50% dimmer than the raw wheel values below

uint32_t wheelOuter(uint8_t pos) {
  pos = 255 - pos;
  uint8_t r, g, b;
  if (pos < 85)  { r = 255 - pos * 3; g = 0;           b = pos * 3; }
  else if (pos < 170) { pos -= 85; r = 0;           g = pos * 3; b = 255 - pos * 3; }
  else           { pos -= 170;    r = pos * 3;      g = 255 - pos * 3; b = 0; }
  return ledsOuter.Color((r * RAINBOW_SCALE_PERCENT) / 100, (g * RAINBOW_SCALE_PERCENT) / 100, (b * RAINBOW_SCALE_PERCENT) / 100);
}

uint32_t wheelInner(uint8_t pos) {
  pos = 255 - pos;
  uint8_t r, g, b;
  if (pos < 85)  { r = 255 - pos * 3; g = 0;           b = pos * 3; }
  else if (pos < 170) { pos -= 85; r = 0;           g = pos * 3; b = 255 - pos * 3; }
  else           { pos -= 170;    r = pos * 3;      g = 255 - pos * 3; b = 0; }
  return ledsInner.Color((r * RAINBOW_SCALE_PERCENT) / 100, (g * RAINBOW_SCALE_PERCENT) / 100, (b * RAINBOW_SCALE_PERCENT) / 100);
}

// Draws one rainbow frame at the current rainbowJ phase on both rings --
// inner ring offset 128 steps (half the wheel) ahead of outer, so the two
// rings start on complementary hues. The inner index is mirrored so its colors
// travel against the outer ring's, for more glisten (2026-12-26).
void drawRainbowFrame() {
  for (uint16_t i = 0; i < ledsOuter.numPixels(); i++) {
    ledsOuter.setPixelColor(i, wheelOuter((i * 256 / ledsOuter.numPixels() + rainbowJ) & 255));
  }
  for (uint16_t i = 0; i < ledsInner.numPixels(); i++) {
    ledsInner.setPixelColor(i, wheelInner(((ledsInner.numPixels() - 1 - i) * 256 / ledsInner.numPixels() + rainbowJ + 128) & 255));
  }
  ledsOuter.show();
  ledsInner.show();
}

void holdGreenBoth() {
  // Green cut 30% (255 -> 178), 2026-11-29 -- affects only the green hold's
  // own color value, not the shared global brightness (spin/rainbow untouched).
  ledsOuter.fill(ledsOuter.Color(0, 178, 0));
  ledsOuter.show();
  ledsInner.fill(ledsInner.Color(0, 178, 0));
  ledsInner.show();
}

void holdPinkBoth() {
  // #FF0095 (255,0,149), cut to the same ~70% level as the green hold for
  // consistency across hold styles. 2026-12-09: @user specified this exact
  // hex directly (in person, judging the real LEDs), after Deep Pink read
  // too purple and Hot Pink was tried as an intermediate step.
  ledsOuter.fill(ledsOuter.Color(178, 0, 104));
  ledsOuter.show();
  ledsInner.fill(ledsInner.Color(178, 0, 104));
  ledsInner.show();
}

// Starts the rainbow hold fresh at phase 0, called once right as the hold begins.
void startRainbowHold() {
  rainbowJ = 0;
  rainbowLastStepAt = millis();
  drawRainbowFrame();
}

// Starts the hold -- green/pink/rainbow depending on HOLD_STYLE -- called
// once right as the hold begins.
void startHold() {
  if (HOLD_STYLE == HOLD_STYLE_RAINBOW) startRainbowHold();
  else if (HOLD_STYLE == HOLD_STYLE_PINK) holdPinkBoth();
  else holdGreenBoth();
}

// Advances the rainbow by however many RAINBOW_STEP_MS intervals have
// actually elapsed (not just one step per call) so the animation's real
// speed stays correct regardless of how often loop() happens to call this --
// called every loop() iteration while holdActive, non-blocking.
void stepRainbowHoldIfDue() {
  unsigned long elapsed = millis() - rainbowLastStepAt;
  if (elapsed < RAINBOW_STEP_MS) return;
  uint16_t steps = elapsed / RAINBOW_STEP_MS;
  rainbowLastStepAt += (unsigned long)steps * RAINBOW_STEP_MS;
  rainbowJ += (uint8_t)steps;  // wraps naturally at 256
  drawRainbowFrame();
}

void fireRfCode(unsigned long code) {
  rfSwitch.setProtocol(RF_PROTOCOL);
  rfSwitch.setPulseLength(RF_PULSE_LEN);
  rfSwitch.setRepeatTransmit(RF_REPEAT);
  rfSwitch.send(code, RF_BITS);
}

void sendChimeFrame(unsigned long baud) {
  Serial.end();
  Serial.begin(baud);
  delay(2);  // line idle before the start bit
  Serial.write(CHIME_FRAME, sizeof(CHIME_FRAME));
  Serial.flush();  // finish before the LED code switches interrupts off
}

// Starts the chime; returns at once and the chip plays it on its own. The sound
// chip shares the +5V rail (through D2), so it is powered whenever we are.
void playChime() {
  static bool soundBooted = false;  // latched, so a millis() wrap never waits again
  if (!soundBooted) {
    while (millis() < SOUND_BOOT_MS) {}  // only matters for a tap right at power-up
    soundBooted = true;
  }

#if SOUND_BAUD == 0
  // A frame at the wrong rate cannot decode as the 7E start byte, so the chip
  // ignores it.
  sendChimeFrame(115200);
  delay(100);
  sendChimeFrame(9600);
#else
  sendChimeFrame(SOUND_BAUD);
#endif
}

// First half of a tap (card or switch): override any hold, chime, spin, hold.
void startTapEffect() {
  // A new tap always wins -- clear any hold still showing (spinAnimationOuter()
  // below only ever touches the outer ring, so without this the inner ring's
  // rainbow from a still-active previous hold would keep showing right through
  // the new spin instead of being overridden).
  allOff();

  playChime();

  spinAnimationOuter();  // outer ring only, white, half-ring build-up + accel laps

  // Go straight to the hold the instant the spin ends, same as the
  // AnimationComparison sketch's animation -> hold transition -- no gap.
  // The MFRC522 halt/power-down + RF fire below take real time; with the
  // old blank-ending spin that gap was invisible, but this animation ends
  // on a lit arc, so doing those steps first left it frozen on screen
  // before the hold appeared. LEDs and MFRC522/RF are independent
  // peripherals, so there's no ordering requirement forcing this hold
  // after RF.
  startHold();  // both strips -- green/pink/rainbow depending on HOLD_STYLE
}

// Second half of a tap: toggle the outlet and arm the hold timeout.
// The MFRC522 must already be powered down when this is called.
void toggleOutlet() {
  // RF toggle fires right after the hold is already showing -- same
  // alternating on/off logic as always.
  treeOn = !treeOn;
  fireRfCode(treeOn ? RF_CODE_ON : RF_CODE_OFF);

#if THERMAL_TEST_MODE
  // Deliberate dead-end: thermal soak test holds the chosen style (green/
  // pink/rainbow per HOLD_STYLE) indefinitely -- same sustained per-pixel
  // current draw either way -- to check LED/driver temperatures under
  // sustained load. Never returns, so card polling stops here too --
  // power-cycle to reset. Flip THERMAL_TEST_MODE to 0 and reflash for
  // production.
  while (true) { if (HOLD_STYLE == HOLD_STYLE_RAINBOW) stepRainbowHoldIfDue(); delay(5); }
#else
  // Card-scanning (and the switch) reopens just 1s after RF fires (fixed
  // 2026-10-18) -- decoupled from how long the LEDs stay lit. The green hold
  // itself still runs the full HOLD_MS_ON/HOLD_MS_OFF, timed out separately
  // in loop() -- long hold confirming ON, short hold confirming OFF.
  scanLocked = true;
  scanLockedAt = millis();
  holdActive = true;
  holdStartAt = scanLockedAt;
  holdLengthMs = treeOn ? HOLD_MS_ON : HOLD_MS_OFF;
#endif
}

// True once per debounced press of the J11 switch.
bool switchPressed() {
  bool down = digitalRead(PIN_SWITCH) == LOW;
  if (down == switchDown) return false;
  delay(SWITCH_DEBOUNCE_MS);
  if ((digitalRead(PIN_SWITCH) == LOW) != down) return false;  // bounce/noise
  switchDown = down;
  return down;
}

// True for SCAN_LOCKOUT_MS after RF fires.
bool scanLockedOut() {
  if (scanLocked && millis() - scanLockedAt >= SCAN_LOCKOUT_MS) scanLocked = false;
  return scanLocked;
}

// The reader can reset itself (supply dip, static) and comes back with its
// antenna off, deaf to cards until re-initialised.
void checkReader() {
  if ((mfrc522.PCD_ReadRegister(MFRC522::TxControlReg) & 0x03) == 0x03) return;
  if (millis() - readerInitAt < READER_RETRY_MS) return;
  readerInitAt = millis();
  mfrc522.PCD_Init();
}

// One duty cycle: RFID powered up, briefly polled, powered back down.
// Returns true if a card was seen and handled.
bool pollCardOnce() {
  // Skip the RFID entirely during the post-fire lockout -- also means we
  // don't re-power it needlessly while a card might still be sitting on
  // the reader right after a tap.
  if (scanLockedOut()) return false;

  mfrc522.PCD_SoftPowerUp();
  delay(5);  // field and card settle time after power-up
  checkReader();

  bool sawCard = mfrc522.PICC_IsNewCardPresent() && mfrc522.PICC_ReadCardSerial();

  if (sawCard) {
    startTapEffect();

    // Power the MFRC522 all the way down BEFORE firing RF, not after (fixed
    // 2026-10-18). Both modules share the 3.3V regulator rail, and the RF
    // TX module's transmission is timing-sensitive -- leaving the reader
    // still actively powered (its own 13.56MHz field possibly still
    // settling) right when RF needs to fire is the leading explanation for
    // why a standalone TX-only test sketch (no MFRC522 at all) transmitted
    // reliably on this same board while production didn't.
    mfrc522.PICC_HaltA();
    mfrc522.PCD_StopCrypto1();
    mfrc522.PCD_SoftPowerDown();

    toggleOutlet();
    return true;  // MFRC522 already powered down above -- skip the redundant call below
  }

  mfrc522.PCD_SoftPowerDown();
  return sawCard;
}

//*******************************************************************************//

void setup() {
  // D1 is the sound chip's RX line: idle high from the start (the UART takes
  // the pin over while it is on and hands it back to this state).
  digitalWrite(PIN_TXD, HIGH);
  pinMode(PIN_TXD, OUTPUT);

#if DEBUG_SERIAL
  Serial.begin(9600);
#endif

  SPI.begin();
  mfrc522.PCD_Init();
#if DEBUG_SERIAL
  mfrc522.PCD_DumpVersionToSerial();
#endif
  mfrc522.PCD_SoftPowerDown();

  rfSwitch.enableTransmit(RF_PIN);
  pinMode(PIN_SWITCH, INPUT_PULLUP);

  ledsOuter.begin();
  // HARDWARE LIMIT: never exceed setBrightness(102) (40%) on either ring. On Rev2 the
  // LED board draws about 1.0A at 40% white and the input fuse F1 holds 1.5A.
  ledsOuter.setBrightness(14);  // outer ring at ~5.5% (halved again 2026-11-29, from 27 -- brought down to match the rainbow hold's effective level) -- also eases current draw on the +5V rail
  ledsInner.begin();
  ledsInner.setBrightness(27);  // inner ring at ~10.6% (halved again 2026-11-29, from 54 -- brought down to match the rainbow hold's effective level)
  allOff();

#if DEBUG_SERIAL
  Serial.println(F("Ready -- polling continuously, no sleep/wake."));
  Serial.flush();
#endif
}

void loop() {
  // Turns the hold off once holdLengthMs has passed (HOLD_MS_ON or
  // HOLD_MS_OFF, decided when the hold started), independent of scanning
  // (which reopens much sooner -- see scanLockedOut()).
  if (holdActive && millis() - holdStartAt >= holdLengthMs) {
    allOff();
    holdActive = false;
  }

  if (holdActive && HOLD_STYLE == HOLD_STYLE_RAINBOW) stepRainbowHoldIfDue();

  // The switch shares the card's post-fire lockout; the MFRC522 is already
  // powered down between polls, so RF can fire straight away.
  if (switchPressed() && !scanLockedOut()) {
    startTapEffect();
    toggleOutlet();
  }

  pollCardOnce();
  delay(50);  // small idle margin between soft-power-up/down cycles -- MFRC522 wasn't
              // characterized for zero-gap continuous power-cycling, so don't hammer it
}
