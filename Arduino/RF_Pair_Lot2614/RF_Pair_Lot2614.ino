/*
   RF Pair (Lot 2614) — fires lot 2614's Top-row (outlet #1) ON code ONCE on
   boot, to re-pair a newer-lot outlet (e.g. lot 2639) onto the original,
   well-established lot-2614 code family instead of sniffing/tuning each new
   lot individually.

   Put the target outlet into its pairing/learn mode first (per its own
   manual — usually a button held on the outlet itself), THEN power/reset
   this Nano so the single burst below fires during that window.

   ── Wiring (D-FLIFE TX module) ────────────────────────────────────────────
     Antenna → short spring antenna
     GND     → GND
     PWR IN  → 3.3V (NOT 5V)
     DATA    → D8
     EN      → leave disconnected

   ── Usage ─────────────────────────────────────────────────────────────────
   Flash, then power-cycle/reset the Nano once the target outlet is in
   pairing mode. Sends exactly one burst (REPEAT_COUNT repeats, same as a
   single real button press) and then does nothing — loop() is empty, so
   resetting the board is the only way to fire it again.
*/

#include <RCSwitch.h>

const uint8_t TX_DATA_PIN = 8;

RCSwitch rfSwitch = RCSwitch();

// Lot 2614, Top row (outlet #1), ON — the original, longest-confirmed code family.
const unsigned long CODE        = 0x885A8F00;
const unsigned int  BITS        = 32;
const unsigned int  PROTOCOL    = 2;
const unsigned int  PULSE_LEN   = 613; // lot 2614 Top row — confirmed against the real outlet 2026-08-15
const uint8_t        REPEAT_COUNT = 8; // matches a single real remote button press (RF_TXRX_Loopback.ino header)

void setup() {
  Serial.begin(9600);
  unsigned long t0 = millis();
  while (!Serial && millis() - t0 < 2000);

  rfSwitch.enableTransmit(TX_DATA_PIN);
  rfSwitch.setProtocol(PROTOCOL);
  rfSwitch.setPulseLength(PULSE_LEN);
  rfSwitch.setRepeatTransmit(REPEAT_COUNT);

  rfSwitch.send(CODE, BITS);

  Serial.print(F("Sent lot 2614 Top-row ON once: "));
  Serial.print(CODE);
  Serial.print(F(" (0x"));
  Serial.print(CODE, HEX);
  Serial.println(F(")"));
  Serial.println(F("Done — reset the board to fire again."));
}

void loop() {
  // Intentionally empty — one sequence per boot only.
}
