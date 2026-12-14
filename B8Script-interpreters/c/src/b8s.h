/* ============================================================================
 * B8Script interpreter in C: the core.
 * Required Notice: Copyright 2026 Robb Bates (https://github.com/robbbates)
 * Licence: PolyForm Noncommercial License 1.0.0 (LICENSE.md at the top of the
 * repository, or https://polyformproject.org/licenses/noncommercial/1.0.0)
 * Spec: docs/b8script.md. How to embed it: Appendix G of docs/implementing.md.
 *
 * C99, with no dynamic allocation and nothing from the C library but
 * <stdint.h>, <stddef.h> and <string.h>. The host supplies the console
 * through the callbacks in b8s_host, and runs the interpreter with b8s_run()
 * or a few steps at a time with b8s_steps().
 *
 * The machine is the spec's 64 KB one, held in b8s.m: a B8Script address is
 * an offset into it. The memory map is the Windows build's (Appendix E):
 * the B8S_ constants below.
 *
 * One switch, set when b8s.c is compiled: CHECKED (1, the default: every
 * error in the spec's table stops the program with the report; 0: no
 * checks). This header is the same for both.
 * ========================================================================== */
#ifndef B8S_H
#define B8S_H

#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* The memory map (B8Script addresses) */
#define B8S_LET      0x0100u    /* letter page: A-Z at +00h, a-z at +40h */
#define B8S_EV0      0x013Eu    /* the error event's cell, [0 */
#define B8S_EV1      0x0174u    /* break, end and idle: [1, [2, [3 */
#define B8S_EV2      0x0176u
#define B8S_EV3      0x0178u
#define B8S_HELD     0x017Au    /* the held key */
#define B8S_HEAPP    0x017Cu    /* the heap pointer */
#define B8S_LINEBUF  0x0180u    /* n~?'s line buffer: 127 characters and CR */
#define B8S_PROG     0x0200u    /* the program text */
#define B8S_HEAPLIM  0xFF00u    /* the heap limit */
#define B8S_RETBYTE  0xC9u      /* what the hex loader writes after its bytes */

/* The version-and-flags cell, the second heap cell: the spec's version (a
 * count from 0: 0 is 1.0), the CPU (6, the C interpreter) and its sub ID
 * (0), and bit 0 set in a checked build. */
#define B8S_VERSION  0
#define B8S_VCELL(checked)  ((B8S_VERSION << 8) | (6 << 4) | ((checked) ? 1 : 0))

/* The stacks, outside the 64 KB. A checked build stops past these depths;
 * an unchecked one holds 256 of each and wraps round past that. */
#define B8S_DMAX     250
#define B8S_RMAX     250

/* What the key callback is asked for (its "why") */
#define B8S_POLL     0          /* the break poll: the program is busy */
#define B8S_SECOND   1          /* after Ctrl-C: a wait of about 250 ms for a second key */
#define B8S_TIMED    2          /* ? waits with a time limit (n?), or 0? with [3 set */
#define B8S_BLOCK    3          /* ? waits with no time limit (0?, n~?) */

#define B8S_EOF      (-1)       /* the key callback: the end of redirected input */

/* What b8s_steps() and b8s_run() return */
#define B8S_END      0          /* the program has ended */
#define B8S_MORE     1          /* the steps ran out: call again */
#define B8S_STOPPED  2          /* the host called b8s_stop() */

typedef struct b8s b8s;

typedef struct {
    void *ctx;                  /* handed to every callback but mcode */

    /* Required */
    void (*emit)(void *ctx, int c);         /* print a byte */
    int (*key)(void *ctx, int why);         /* a key (1-255) without waiting, or 0 for
                                             * none, or B8S_EOF at the end of redirected
                                             * input. A host whose input is a file or a
                                             * pipe returns 0 for B8S_POLL and B8S_SECOND:
                                             * the break check never reads that input.
                                             * After B8S_EOF the core doesn't ask for a key
                                             * again: every later read is the end too. A
                                             * host gives B8S_EOF for a 00h byte as well */
    uint32_t (*ms)(void *ctx);              /* the time in milliseconds, from anywhere;
                                             * it may wrap. NULL: each look counts as 1 ms */

    /* Optional: NULL for the default */
    void (*errc)(void *ctx, int c);         /* the error report's bytes (NULL: emit) */
    void (*cls)(void *ctx);                 /* the console escapes, for a screen without */
    void (*eol)(void *ctx);                 /*   ANSI. NULL: each sends its ANSI sequence */
    void (*cursor)(void *ctx, int show);    /*   through emit. at() gets the row and the */
    void (*at)(void *ctx, unsigned row, unsigned col);  /* column as cells, from 0 */
    void (*mcode)(b8s *s, uint16_t addr);   /* ` executing: the host's own code for addr.
                                             * NULL: a checked build stops with U, an
                                             * unchecked one drops the address */
    int redirected;                         /* 1: the input is a file or a pipe, so n~?
                                             * doesn't echo it */
} b8s_host;

struct b8s {
    uint8_t m[65536];           /* the machine */
    uint16_t ds[256];           /* data stack: ds[dsp-1] is the top */
    uint16_t rs[256];           /* return stack */
    uint8_t dsp, rsp;
    uint16_t ip;                /* the reading position */
    uint16_t at;                /* the character being run */
    uint16_t progend;           /* the first address after the program's NUL */
    uint16_t eplace;            /* where an error is reported */
    uint8_t over;               /* the program has ended */
    uint8_t err;                /* the last error's letter, 'B' for a break, or 0 */
    uint8_t pollc;              /* counts break polls: a look at every 256th */
    uint8_t stopreq;
    volatile uint8_t brkreq;    /* b8s_break() counts up, the core counts brkseen */
    uint8_t brkseen;            /*   up to it: a break is waiting while they differ */
    /* a ? that waits */
    uint8_t qkind;              /* 0 none, 1 a key (n? and 0?), 2 a line (n~?) */
    uint16_t qat;               /* where the ? is */
    uint16_t qcount;            /* the count it took */
    int32_t qn;                 /* its count; for a line, the most characters */
    uint32_t qt0;               /* when it started */
    uint8_t qlen;               /* the line so far */
    uint8_t ineof;              /* the key callback gave B8S_EOF: the input has ended */
    uint8_t line[128];
    /* after Ctrl-C, the wait for a second key */
    uint8_t bw;                 /* 0 none, else where it came from: 1 a poll, 2 a ? */
    uint32_t bwt0;
    uint32_t looks;             /* the count of looks, for a host without a clock */
    struct { uint16_t from, to; uint8_t closer; } sc[256];  /* the skip cache */
    b8s_host h;
};

/* Set up, with the host's callbacks: the memory is cleared. */
void b8s_init(b8s *s, const b8s_host *h);

/* Load a program and make ready to run it: the memory, the stacks and the
 * events are cleared, the text is copied to B8S_PROG with a NUL after it,
 * the heap starts after the NUL and its limit is written in the first heap
 * cell. Returns 0, or -1 if the text doesn't fit. */
int b8s_load(b8s *s, const void *text, size_t len);

/* Run the program until it ends (B8S_END) or the host stops it. */
int b8s_run(b8s *s);

/* Run at most n steps: a step is a command, or one look at the keyboard
 * while ? waits. Returns B8S_MORE if there is more to do. */
int b8s_steps(b8s *s, uint32_t n);

/* The break key was pressed. Safe to call from a signal or an interrupt
 * handler, and from the key callback. */
void b8s_break(b8s *s);

/* Make b8s_run() or b8s_steps() return B8S_STOPPED at the next step, as if
 * the power went off: the program doesn't end, [2 doesn't run. Calling
 * b8s_steps() again carries on. */
void b8s_stop(b8s *s);

/* For the host's own code (mcode): the data stack. */
void b8s_push(b8s *s, uint16_t v);
uint16_t b8s_pop(b8s *s);

#ifdef __cplusplus
}
#endif
#endif
