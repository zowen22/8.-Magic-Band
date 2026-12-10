/*
   RF Validate Cycle (Lot 2614) — continuously fires lot 2614's Top-row
   (outlet #1) ON, waits, then OFF, waits, repeat — to visually confirm a
   newly re-paired outlet (e.g. a lot 2639 unit paired via
   RF_Pair_Lot2614.ino) actually responds to both directions on the original
   lot-2614 code family, not just ON, without needing a manual reset between
   cycles.

   ── Wiring (D-FLIFE TX module) ────────────────────────────────────────────
     Antenna → short spring antenna
     GND     → GND
     PWR IN  → 3.3V (NOT 5V)
     DATA    → D8
     EN      → leave disconnected

   ── Usage ─────────────────────────────────────────────────────────────────
   Flash and watch — runs ON/OFF/ON/OFF... indefinitely, CYCLE_DELAY_MS
   between each. Reset just restarts the loop, doesn't stop it.
*/

#include <RCSwitch.h>

const uint8_t TX_DATA_PIN = 8;

RCSwitch rfSwitch = RCSwitch();

// Lot 2614, Top row (outlet #1) — same family used by RF_Pair_Lot2614.ino.
const unsigned long CODE_ON  = 0x885A8F00;
const unsigned long CODE_OFF = 0x845A8F00;
const unsigned int  BITS       = 32;
const unsigned int  PROTOCOL   = 2;
const unsigned int  PULSE_LEN  = 613; // lot 2614 Top row — confirmed against the real outlet 2026-08-15
const uint8_t        REPEAT_COUNT = 8; // matches a single real remote button press

const unsigned long CYCLE_DELAY_MS = 1000; // quick — just long enough to see each state before it flips

void sendCode(unsigned long code, const __FlashStringHelper *label) {
  rfSwitch.send(code, BITS);
  Serial.print(F("Sent "));
  Serial.print(label);
  Serial.print(F(": 0x"));
  Serial.println(code, HEX);
}

void setup() {
  Serial.begin(9600);
  unsigned long t0 = millis();
  while (!Serial && millis() - t0 < 2000);

  rfSwitch.enableTransmit(TX_DATA_PIN);
  rfSwitch.setProtocol(PROTOCOL);
  rfSwitch.setPulseLength(PULSE_LEN);
  rfSwitch.setRepeatTransmit(REPEAT_COUNT);
}

void loop() {
  sendCode(CODE_ON, F("ON"));
  delay(CYCLE_DELAY_MS);
  sendCode(CODE_OFF, F("OFF"));
  delay(CYCLE_DELAY_MS);
}
