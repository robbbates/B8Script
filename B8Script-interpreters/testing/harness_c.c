/* The test host for the C interpreter (../c/src/b8s.c): run_c.py builds it
 * with the core, checked and unchecked, and harness_c.py drives it.
 *
 * It reads a run from standard input: a line "flags maxsteps ntimed", then
 * for each timed key a line "n len" and its len bytes, then a line
 * "proglen inplen" and the program and the input. flags: 1 the input is
 * redirected, 2 the console callbacks (the screen without ANSI), 4 the host
 * code for ` (below).
 *
 * It writes a line "ended looks nout ns" (ended: exit, needkey or budget; ns:
 * how long the run took, in nanoseconds), then the nout bytes printed, then a
 * byte for each: o (emit) or e (the report).
 *
 * The keyboard is modelled as the other harnesses and ref.py model it.
 * The timed keys are pressed once the output holds n bytes, and each look
 * takes the next pressed key; Ctrl-C among them calls b8s_break(). The
 * input is typed: a key from it is given only to a look that waits (any but
 * B8S_POLL), and a typed Ctrl-C calls b8s_break() there, as a terminal's
 * would. A wait that gets nothing ends at once (the clock jumps), as
 * ref.py's n? gives 0 at once; but one that waits with no time limit
 * (B8S_BLOCK) stops the run, as the harnesses stop a build that waits for
 * input: "needkey". A typed 00h is a look that finds no key.
 *
 * With the input redirected, the typed bytes are the file: given to ? only
 * (B8S_TIMED and B8S_BLOCK), with B8S_EOF at the end and for a 00h byte.
 * After a 00h it would give the bytes after it: the core must hold the end
 * itself, and not ask again.
 * The pressed keys are the terminal's: only Ctrl-C counts.
 *
 * The host code for `: the byte at the address says what it does: 01h
 * doubles the top cell, 02h pushes 7, anything else (the RET byte the
 * loader writes) does nothing.
 */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include "b8s.h"

static b8s vm;
static unsigned char *out, *chan;
static size_t nout, cap;
static unsigned char *inp;
static size_t ninp, iinp;
static unsigned long *tn;
static unsigned char **tk;
static size_t *tl, nt, it;
static unsigned char pressed[4096];
static size_t np, ip;
static uint32_t clk;
static int redirected;
static const char *ended = "exit";

static void put(int c, int ch)
{
    if (nout == cap) {
        cap = cap ? cap * 2 : 65536;
        out = realloc(out, cap);
        chan = realloc(chan, cap);
        if (!out || !chan) exit(2);
    }
    out[nout] = (unsigned char)c;
    chan[nout++] = (unsigned char)ch;
}

static void h_emit(void *c, int k) { (void)c; put(k, 'o'); }
static void h_errc(void *c, int k) { (void)c; put(k, 'e'); }
static void puts_o(const char *t) { while (*t) put(*t++, 'o'); }
static void h_cls(void *c) { (void)c; puts_o("\x1b[H\x1b[J"); }
static void h_eol(void *c) { (void)c; puts_o("\x1b[K"); }
static void h_cursor(void *c, int show) { (void)c; puts_o(show ? "\x1b[?25h" : "\x1b[?25l"); }

static void h_at(void *c, unsigned row, unsigned col)
{
    char b[32];
    (void)c;
    sprintf(b, "\x1b[%u;%uH", (row + 1) & 0xFFFF, (col + 1) & 0xFFFF);
    puts_o(b);
}

static uint32_t h_ms(void *c) { (void)c; return clk; }

static void h_mcode(b8s *s, uint16_t a)
{
    if (s->m[a] == 1) {
        uint16_t v = b8s_pop(s);
        b8s_push(s, (uint16_t)(v * 2));
    } else if (s->m[a] == 2) {
        b8s_push(s, 7);
    }
}

static int h_key(void *c, int why)
{
    (void)c;
    while (it < nt && nout >= tn[it]) {
        if (np - ip + tl[it] > sizeof pressed) exit(3);
        memmove(pressed, pressed + ip, np - ip);
        np -= ip;
        ip = 0;
        memcpy(pressed + np, tk[it], tl[it]);
        np += tl[it++];
    }
    if (ip < np) {
        int k = pressed[ip++];
        if (k == 3) { b8s_break(&vm); return 0; }
        if (!redirected) return k;
    }
    if (why == B8S_POLL) return 0;
    if (redirected) {
        if (why == B8S_SECOND) { clk += 1000000; return 0; }
        if (iinp < ninp && inp[iinp]) return inp[iinp++];
        if (iinp < ninp) iinp++;
        return B8S_EOF;
    }
    if (iinp < ninp && inp[iinp] == 3) {        /* a typed Ctrl-C is the terminal's */
        iinp++;
        b8s_break(&vm);
        return 0;
    }
    if (iinp < ninp && inp[iinp]) return inp[iinp++];
    if (iinp < ninp) iinp++;            /* a typed 00h: no key */
    else if (why == B8S_BLOCK) {
        ended = "needkey";
        b8s_stop(&vm);
        return 0;
    }
    clk += 1000000;
    return 0;
}

static unsigned char *readn(size_t n)
{
    unsigned char *p = malloc(n + 1);
    if (!p || fread(p, 1, n, stdin) != n) exit(2);
    return p;
}

int main(void)
{
    unsigned long flags, n, l, lp, li;
    double maxsteps;
    size_t i;
    b8s_host h;
    unsigned char *prog;
    int r = B8S_MORE;
    struct timespec t0, t1;

    if (scanf("%lu %lf %lu", &flags, &maxsteps, &n) != 3 || getchar() != '\n') return 2;
    nt = n;
    tn = calloc(nt + 1, sizeof *tn);
    tk = calloc(nt + 1, sizeof *tk);
    tl = calloc(nt + 1, sizeof *tl);
    for (i = 0; i < nt; i++) {
        if (scanf("%lu %lu", &n, &l) != 2 || getchar() != '\n') return 2;
        tn[i] = n;
        tl[i] = l;
        tk[i] = readn(l);
    }
    if (scanf("%lu %lu", &lp, &li) != 2 || getchar() != '\n') return 2;
    prog = readn(lp);
    inp = readn(li);
    ninp = li;
    redirected = flags & 1;

    memset(&h, 0, sizeof h);
    h.emit = h_emit;
    h.key = h_key;
    h.ms = h_ms;
    h.errc = h_errc;
    if (flags & 2) {
        h.cls = h_cls;
        h.eol = h_eol;
        h.cursor = h_cursor;
        h.at = h_at;
    }
    if (flags & 4) h.mcode = h_mcode;
    h.redirected = redirected;
    b8s_init(&vm, &h);
    if (b8s_load(&vm, prog, lp)) return 2;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    while (maxsteps > 0 && r == B8S_MORE) {
        uint32_t k = maxsteps > 1000000 ? 1000000 : (uint32_t)maxsteps;
        r = b8s_steps(&vm, k);
        maxsteps -= k;
    }
    clock_gettime(CLOCK_MONOTONIC, &t1);
    if (r == B8S_MORE) ended = "budget";
    printf("%s %lu %lu %.0f\n", ended, (unsigned long)vm.looks, (unsigned long)nout,
           (t1.tv_sec - t0.tv_sec) * 1e9 + (t1.tv_nsec - t0.tv_nsec));
    fwrite(out, 1, nout, stdout);
    fwrite(chan, 1, nout, stdout);
    return 0;
}
