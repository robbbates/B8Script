/* ============================================================================
 * B8SSerial: a B8Script program held in flash, run over the serial port.
 * For the Raspberry Pi Pico (the arduino-pico core) and the ESP32: any board
 * with about 70 KB of RAM free, since the B8Script machine is 64 KB.
 * Required Notice: Copyright 2026 Robb Bates (https://github.com/robbbates)
 * Licence: PolyForm Noncommercial License 1.0.0 (LICENSE.md at the top of the
 * repository, or https://polyformproject.org/licenses/noncommercial/1.0.0)
 * See Appendix G of docs/implementing.md.
 *
 * The program is Tiny BASIC (programs/TINYBAS.B8S), in program.h. For
 * another one: python3 b8s2h.py PROG.B8S examples/B8SSerial/program.h
 *
 * Connect a terminal at 115200 baud. Keys come from the serial port; a 03h
 * (Ctrl-C) is the break key, so it goes to b8s_break() and not to the
 * program. When the program ends, a key runs it again.
 * ========================================================================== */
#include <b8s.h>
#include "program.h"

static b8s vm;                  /* the machine: 64 KB and the stacks */
static int ended;

static void emitc(void *ctx, int c) { (void)ctx; Serial.write((uint8_t)c); }

static int keyc(void *ctx, int why) {
    (void)ctx; (void)why;
    if (!Serial.available()) return 0;
    int c = Serial.read();
    if (c == 3) { b8s_break(&vm); return 0; }
    return c & 0xFF;            /* a 00h byte is a look that found no key */
}

static uint32_t msc(void *ctx) { (void)ctx; return (uint32_t)millis(); }

static const b8s_host host = {
    NULL, emitc, keyc, msc,
    NULL, NULL, NULL, NULL, NULL,   /* errc, cls, eol, cursor, at: ANSI */
    NULL,                           /* mcode: none, so ` stops with U */
    0                               /* the serial port is a terminal */
};

static void start(void) {
    b8s_init(&vm, &host);
    b8s_load(&vm, B8S_PROGRAM, B8S_PROGRAM_LEN);
    ended = 0;
}

void setup() {
    Serial.begin(115200);
    while (!Serial) delay(10);  /* USB serial: wait for the terminal */
    start();
}

void loop() {
    if (ended) {                /* a key runs the program again */
        if (Serial.available()) { Serial.read(); start(); }
        return;
    }
    /* A few thousand steps, then back to the board's own loop. */
    if (b8s_steps(&vm, 2000) == B8S_END) ended = 1;
}
