/* ============================================================================
 * B8Script interpreter in C: the core. See b8s.h for the interface, and
 * Appendix G of docs/implementing.md.
 * Required Notice: Copyright 2026 Robb Bates (https://github.com/robbbates)
 * Licence: PolyForm Noncommercial License 1.0.0 (LICENSE.md at the top of the
 * repository, or https://polyformproject.org/licenses/noncommercial/1.0.0)
 * Spec: docs/b8script.md.
 *
 * The inner loop is a switch on the character, and skips are remembered
 * (the skip cache, at skip()). Each command is one step;
 * a ? that waits for a key is a state (qkind), and each look at the
 * keyboard while it waits is a step, so b8s_steps() can return to a host
 * with its own main loop while a program waits. The wait for a second key
 * after Ctrl-C is a state too (bw).
 *
 * Every index into the 64 KB is a uint16_t and every stack pointer a
 * uint8_t into 256 entries, so nothing a program does, checked or not, can
 * reach outside the struct.
 *
 * The events run as in the other builds (implementing.md, "Events, /; and
 * the heap-limit cell"): a body starts with where to carry on, the body
 * itself and a stub on the return stack. The stubs are three NUL bytes in
 * the unused bottom of the 64 KB.
 * ========================================================================== */
#include <string.h>
#include "b8s.h"

#ifndef CHECKED
#define CHECKED 1
#endif

#define STUB_BRK  0x0010u
#define STUB_IDLE 0x0011u
#define STUB_END  0x0012u

/* What a step returns, besides 0 (carry on) and an error's letter */
#define R_END     0x100     /* the program ends: NUL, \ at the top */
#define R_BREAK   0x101     /* stopped by Ctrl-C: a checked build reports B */
#define R_FLAG0   0x102     /* [1 left 0 */

#define BRKWAIT(s)    ((uint8_t)((s)->brkreq - (s)->brkseen) != 0)

/* ---- memory and stacks ------------------------------------------------ */

static uint16_t rd(const b8s *s, uint16_t a)
{
    return (uint16_t)(s->m[a] | (s->m[(uint16_t)(a + 1)] << 8));
}

static void wr(b8s *s, uint16_t a, uint16_t v)
{
    s->m[a] = (uint8_t)v;
    s->m[(uint16_t)(a + 1)] = (uint8_t)(v >> 8);
}

/* A cell as a signed number, without relying on how C converts. */
static int32_t sx(uint16_t v)
{
    return (v & 0x8000u) ? (int32_t)v - 65536 : (int32_t)v;
}

#define PUSH(v)   (s->ds[s->dsp++] = (uint16_t)(v))
#define POP()     (s->ds[--s->dsp])
#define TOS       (s->ds[(uint8_t)(s->dsp - 1)])
#define NOS       (s->ds[(uint8_t)(s->dsp - 2)])
#define RPUSH(v)  (s->rs[s->rsp++] = (uint16_t)(v))
#define RPOP()    (s->rs[--s->rsp])

/* NEED(n): n cells on the data stack, or s (it then counts as empty).
 * RNEED: an entry on the return stack, or r. An unchecked build checks
 * nothing: the pointers wrap. */
#if CHECKED
#define NEED(n)   do { if (s->dsp < (n)) { s->dsp = 0; return 's'; } } while (0)
#define RNEED()   do { if (s->rsp < 1) return 'r'; } while (0)
#else
#define NEED(n)   do { } while (0)
#define RNEED()   do { } while (0)
#endif

void b8s_push(b8s *s, uint16_t v) { PUSH(v); }
uint16_t b8s_pop(b8s *s) { return POP(); }
void b8s_break(b8s *s) { s->brkreq++; }
void b8s_stop(b8s *s) { s->stopreq = 1; }

/* ---- the console ------------------------------------------------------- */

static void emit(b8s *s, int c) { s->h.emit(s->h.ctx, c & 0xFF); }

static void emits(b8s *s, const char *t)
{
    while (*t) emit(s, *t++);
}

static void unum(void (*out)(b8s *, int), b8s *s, uint32_t v)
{
    char b[12];
    int i = 0;
    do { b[i++] = (char)('0' + v % 10); v /= 10; } while (v);
    while (i) out(s, b[--i]);
}

static void snum(void (*out)(b8s *, int), b8s *s, uint16_t v)
{
    int32_t n = sx(v);
    if (n < 0) { out(s, '-'); n = -n; }
    unum(out, s, (uint32_t)n);
}

static void echar(b8s *s, int c)
{
    if (s->h.errc) s->h.errc(s->h.ctx, c & 0xFF);
    else emit(s, c);
}

static uint32_t now(b8s *s)
{
    return s->h.ms ? s->h.ms(s->h.ctx) : s->looks;
}

/* One look at the keyboard. */
static int look(b8s *s, int why)
{
    s->looks++;
    return s->h.key(s->h.ctx, why);
}

/* ---- skipping ---------------------------------------------------------- */

/* Step past a string's closing quote, from just after its opening one.
 * 0 if the text ran out first. */
static int skipstr(const b8s *s, uint16_t *p)
{
    for (;;) {
        uint8_t c = s->m[(*p)++];
        if (c == '/') {
            c = s->m[(*p)++];
            if (c) continue;
        }
        if (c == 0) return 0;
        if (c == '"') return 1;
    }
}

/* The skipper (spec, "How skipping works"): to the closer at this level,
 * brackets of both kinds counted together, strings stepped over whole.
 * Returns the closer, with *p just after it, or 0 if the text ran out. */
static int skipscan(const b8s *s, uint16_t *p)
{
    int d = 0;
    for (;;) {
        uint8_t c = s->m[(*p)++];
        if (c == '"') {
            if (!skipstr(s, p)) return 0;
        } else if (c == '(' || c == '[') {
            d++;
        } else if (c == ')' || c == ']') {
            if (d == 0) return c;
            d--;
        } else if (c == 0) {
            return 0;
        }
    }
}

/* The skip cache (spec: "A skip may be remembered"): where a skip from a
 * place in the program text ended, found by the place. A skip that runs
 * out is never kept, since the program may carry on after [0 or [2 and
 * skip from there again; nor one from the line buffer or the heap, which
 * change. */
static int skip(b8s *s, uint16_t *p)
{
    uint16_t from = *p;
    unsigned i = (from ^ (from >> 8)) & 0xFFu;
    int c;
    if (s->sc[i].from == from && from >= B8S_PROG) {
        *p = s->sc[i].to;
        return s->sc[i].closer;
    }
    c = skipscan(s, p);
    if (c && from >= B8S_PROG && from < s->progend) {
        s->sc[i].from = from;
        s->sc[i].to = *p;
        s->sc[i].closer = (uint8_t)c;
    }
    return c;
}

/* A skip from the opener at s->at, which must end at its own closer:
 * 0, or N (checked) or the end (unchecked) if it runs out or, in a checked
 * build, finds the other kind. */
static int skipto(b8s *s, int closer)
{
    int c = skip(s, &s->ip);
    if (c == 0) {
#if CHECKED
        s->eplace = s->at;
        return 'N';
#else
        return R_END;
#endif
    }
#if CHECKED
    if (c != closer) { s->eplace = s->at; return 'N'; }
#else
    (void)closer;
#endif
    return 0;
}

/* After a block completes (a false ")"): an else right after it is
 * skipped, and so is every one that follows it directly. */
static int skipelse(b8s *s)
{
    while (s->m[s->ip] == '(') {
        int r;
        s->at = s->ip++;                /* an N is reported at its "(" */
        if ((r = skipto(s, ')')) != 0) return r;
    }
    return 0;
}

/* ---- events and the break key ------------------------------------------ */

/* Run event n's body, coming back to resume ([1 and [3). */
static int call(b8s *s, unsigned n, uint16_t resume, uint16_t stub)
{
    uint16_t cell = n == 1 ? B8S_EV1 : B8S_EV3;
    uint16_t body = rd(s, cell);
    wr(s, cell, 0);
    RPUSH(resume);
    RPUSH(body);
    RPUSH(stub);
    s->ip = body;
    s->qkind = 0;
    return 0;
}

/* Ctrl-C was seen, at a poll (from 1) or while a ? waits (2). It stops the
 * program, unless [1 is set: then the wait for a second key starts. */
static int seenbreak(b8s *s, uint8_t from)
{
    s->brkseen++;
    if (!rd(s, B8S_EV1)) return R_BREAK;
    s->bw = from;
    s->bwt0 = now(s);
    return 0;
}

static int linekey(b8s *s, int k);

/* One look while waiting for the second key. A second Ctrl-C stops the
 * program; any other key is held. Then [1 runs. */
static int brkwait(b8s *s)
{
    int k;
    if (BRKWAIT(s)) { s->brkseen++; return R_BREAK; }
    k = look(s, B8S_SECOND);
    if (BRKWAIT(s)) { s->brkseen++; return R_BREAK; }
    if (k <= 0) {
        if ((uint32_t)(now(s) - s->bwt0) < 250) return 0;
        k = 0;
    }
    s->m[B8S_HELD] = (uint8_t)k;
    if (s->bw == 1) {
        s->bw = 0;
        return call(s, 1, s->ip, STUB_BRK);
    }
    s->bw = 0;
    PUSH(s->qcount);                            /* the ? runs again */
    return call(s, 1, s->qat, STUB_BRK);
}

/* The break poll: a word call, "{", a block entered, a true ")". It looks
 * at the keyboard once in 256 times; a key other than Ctrl-C is held. */
static int poll(b8s *s)
{
    int k;
    if (BRKWAIT(s)) return seenbreak(s, 1);
    if (--s->pollc) return 0;
    k = look(s, B8S_POLL);
    if (BRKWAIT(s)) return seenbreak(s, 1);
    if (k > 0) s->m[B8S_HELD] = (uint8_t)k;
    return 0;
}

/* ---- ? ----------------------------------------------------------------- */

static int linedone(b8s *s)
{
    s->line[s->qlen] = 13;
    memcpy(s->m + B8S_LINEBUF, s->line, (size_t)s->qlen + 1);
    PUSH(B8S_LINEBUF);
    s->qkind = 0;
    return 0;
}

/* A key for n~?: CR ends the line, Backspace takes one back, any other key
 * is stored while there is room. Each is echoed, the CR not, and nothing
 * when the input is redirected. */
static int linekey(b8s *s, int k)
{
    if (k == 13) return linedone(s);
    if (k == 8) {
        if (s->qlen) {
            s->qlen--;
            if (!s->h.redirected) emit(s, 8);
        }
    } else if (s->qlen < s->qn) {
        s->line[s->qlen++] = (uint8_t)k;
        if (!s->h.redirected) emit(s, k);
    }
    return 0;
}

/* One look while ? waits: a held key first, then the keyboard. Once the
 * key callback has given B8S_EOF, it isn't asked again: every read after
 * the end of redirected input is the end too. */
static int qwait(b8s *s)
{
    uint32_t t = now(s);                        /* (before the look: a key at the first
                                                 * look leaves all of n as the rest) */
    int k = s->m[B8S_HELD];
    if (k) {
        s->m[B8S_HELD] = 0;
    } else if (s->ineof) {
        k = B8S_EOF;                            /* after the end, the end again */
    } else {
        int why = s->qkind == 2 || (s->qn == 0 && !rd(s, B8S_EV3)) ? B8S_BLOCK : B8S_TIMED;
        k = look(s, why);
        if (BRKWAIT(s)) return seenbreak(s, 2);
        if (k == B8S_EOF) s->ineof = 1;
    }
    if (s->qkind == 2) {
        if (k == B8S_EOF) {                     /* a last line with no CR, or 0 */
            if (s->qlen) return linedone(s);
            PUSH(0);
            s->qkind = 0;
            return 0;
        }
        return k > 0 ? linekey(s, k) : 0;
    }
    if (k != 0) {
        PUSH(k > 0 ? k : 0);
        if (s->qn > 0) {                        /* n?: and the rest, 0 for redirected input */
            uint32_t e = t - s->qt0;
            PUSH(k < 0 || s->h.redirected || e >= (uint32_t)s->qn ? 0 : (uint16_t)(s->qn - (int32_t)e));
        }
        s->qkind = 0;
        return 0;
    }
    if (s->qn > 0) {
        if ((uint32_t)(now(s) - s->qt0) >= (uint32_t)s->qn) {
            PUSH(0);                            /* no key, and no time left */
            PUSH(0);
            s->qkind = 0;
        }
        return 0;
    }
    if (rd(s, B8S_EV3)) {                       /* 0? and no key: [3 */
        PUSH(0);
        return call(s, 3, s->qat, STUB_IDLE);
    }
    return 0;
}

/* ---- $ ----------------------------------------------------------------- */

static int dollar(b8s *s)
{
    uint16_t a;
    NEED(1);
    a = TOS;
    for (;;) {
        uint8_t c = s->m[a++];
        if (c == '"') break;
        if (c == '/') {
            c = s->m[a++];
            if (c >= 0x60 && c <= 0x7E) {
                if (c >= 'a' && c <= 'z') {
                    snum(emit, s, rd(s, (uint16_t)(B8S_LET + 2 * (c - 'A'))));
                } else if (c == '~') {
                    uint16_t row, col;
                    NEED(3);
                    col = NOS;
                    row = s->ds[(uint8_t)(s->dsp - 3)];
                    s->ds[(uint8_t)(s->dsp - 3)] = TOS;
                    s->dsp -= 2;
                    if (s->h.at) {
                        s->h.at(s->h.ctx, row, col);
                    } else {
                        emits(s, "\x1b[");
                        unum(emit, s, (uint16_t)(row + 1));
                        emit(s, ';');
                        unum(emit, s, (uint16_t)(col + 1));
                        emit(s, 'H');
                    }
                } else if (c == '{') {
                    if (s->h.cls) s->h.cls(s->h.ctx); else emits(s, "\x1b[H\x1b[J");
                } else if (c == '}') {
                    if (s->h.eol) s->h.eol(s->h.ctx); else emits(s, "\x1b[K");
                } else {                        /* | shows the cursor, ` hides it */
                    if (s->h.cursor) s->h.cursor(s->h.ctx, c == '|');
                    else emits(s, c == '|' ? "\x1b[?25h" : "\x1b[?25l");
                }
                continue;
            }
            if (c == ';') {                     /* /; : CR LF */
                emit(s, 13);
                c = 10;
            }
            c &= 0xBF;
        }
#if CHECKED
        else if (c == 0) {
            s->eplace = s->at;
            return 'Q';
        }
#endif
        emit(s, c);
    }
    (void)POP();
    return 0;
}

/* ---- one command ------------------------------------------------------- */

static int ishex(uint8_t c)
{
    return (c >= '0' && c <= '9') || ((c | 0x20) >= 'a' && (c | 0x20) <= 'f');
}

static uint8_t hexval(uint8_t c)
{
    return (uint8_t)(c <= '9' ? c - '0' : (c | 0x20) - 'a' + 10);
}

#if CHECKED
/* May ! ^ or . write n bytes at a? Only inside the program's space. */
#define STORE_OK(a, n)  ((a) >= B8S_LET && (uint32_t)(a) + (n) <= B8S_HEAPLIM)
#endif

#define C10(a) case a: case a + 1: case a + 2: case a + 3: case a + 4: \
               case a + 5: case a + 6: case a + 7: case a + 8: case a + 9
#define C26(a) C10(a): C10(a + 10): case a + 20: case a + 21: case a + 22: \
               case a + 23: case a + 24: case a + 25

static int step(b8s *s)
{
    uint16_t a, b;
    int r;
    uint8_t c;

    s->at = s->ip;
    c = s->m[s->ip++];
    switch (c) {
    case 0:
        if (s->at == STUB_BRK || s->at == STUB_IDLE) {  /* a body of [1 or [3 returns */
            RNEED();
            wr(s, s->at == STUB_BRK ? B8S_EV1 : B8S_EV3, RPOP());
            if (s->at == STUB_BRK) {
                NEED(1);
                if (!POP()) return R_FLAG0;
            }
            RNEED();
            s->ip = RPOP();
            return 0;
        }
        return R_END;

    C10('0'): {
        uint16_t v = (uint16_t)(c - '0');
        while (s->m[s->ip] >= '0' && s->m[s->ip] <= '9')
            v = (uint16_t)(v * 10u + (s->m[s->ip++] - '0'));
        PUSH(v);
        return 0;
    }

    C26('A'):
        a = rd(s, (uint16_t)(B8S_LET + 2 * (c - 'A')));
#if CHECKED
        if (!a) { s->eplace = s->at; return 'U'; }  /* never defined */
#endif
        RPUSH(s->ip);
        s->ip = a;
        return poll(s);

    C26('a'):
        PUSH(B8S_LET + 2 * (c - 'A'));
        return 0;

    case '+': NEED(2); b = POP(); TOS = (uint16_t)(TOS + b); return 0;
    case '-': NEED(2); b = POP(); TOS = (uint16_t)(TOS - b); return 0;
    case '*': NEED(2); b = POP(); TOS = (uint16_t)((uint32_t)TOS * b); return 0;
    case '&': NEED(2); b = POP(); TOS &= b; return 0;
    case '|': NEED(2); b = POP(); TOS |= b; return 0;
    case '~': NEED(1); TOS = (uint16_t)(0u - TOS); return 0;
    case '<': NEED(2); b = POP(); TOS = sx(TOS) < sx(b) ? 0xFFFFu : 0; return 0;
    case '=': NEED(2); b = POP(); TOS = TOS == b ? 0xFFFFu : 0; return 0;
    case '>': NEED(2); b = POP(); TOS = sx(TOS) > sx(b) ? 0xFFFFu : 0; return 0;

    case '/': {
        int32_t x, y, q;
#if CHECKED
        if (s->dsp > 1 && TOS == 0) { s->eplace = s->at; return 'Z'; }
#endif
        NEED(2);
        y = sx(TOS);
        x = sx(NOS);
        q = y ? x / y : 0;                      /* C99 truncates toward zero */
        NOS = (uint16_t)q;
        TOS = (uint16_t)(x - q * y);            /* the remainder, on top */
        return 0;
    }

    case ':': NEED(1); a = TOS; PUSH(a); return 0;
    case ';': NEED(1); s->dsp--; return 0;
    case '%': NEED(2); a = TOS; TOS = NOS; NOS = a; return 0;
    case '{': NEED(1); RPUSH(POP()); return poll(s);
    case '}': RNEED(); PUSH(RPOP()); return 0;

    case '@': NEED(1); TOS = rd(s, TOS); return 0;
    case ',': NEED(1); TOS = s->m[TOS]; return 0;
    case '!':
#if CHECKED
        if (s->dsp > 1 && !STORE_OK(TOS, 2)) { s->eplace = s->at; return 'O'; }
#endif
        NEED(2); a = POP(); wr(s, a, POP()); return 0;
    case '.':
#if CHECKED
        if (s->dsp > 1 && !STORE_OK(TOS, 1)) { s->eplace = s->at; return 'O'; }
#endif
        NEED(2); a = POP(); s->m[a] = (uint8_t)POP(); return 0;
    case '^':                                   /* ( n addr -- new ) */
#if CHECKED
        if (s->dsp > 1 && !STORE_OK(TOS, 2)) { s->eplace = s->at; return 'O'; }
#endif
        NEED(2); a = POP(); b = (uint16_t)(rd(s, a) + TOS); wr(s, a, b); TOS = b; return 0;

    case '_': {                                 /* ( n -- addr ): the count is signed */
        uint16_t h = rd(s, B8S_HEAPP);
#if CHECKED
        if (s->dsp) {
            int32_t t = (int32_t)h + sx(TOS);
            if (t < (int32_t)s->progend || t >= (int32_t)B8S_HEAPLIM) { s->eplace = s->at; return 'H'; }
        }
#endif
        NEED(1);
        wr(s, B8S_HEAPP, (uint16_t)(h + TOS));
        TOS = h;
        return 0;
    }

    case '(':
        NEED(1);
        if (POP()) {
            RPUSH(s->ip);
            return poll(s);
        }
        if ((r = skipto(s, ')')) != 0) return r;
        if (s->m[s->ip] == '(') {               /* ")(": the else block runs */
            RPUSH(++s->ip);
            return poll(s);
        }
        return 0;

    case ')':
        NEED(1);
        if (POP()) {
            RNEED();
            s->ip = s->rs[(uint8_t)(s->rsp - 1)];
            return poll(s);
        }
        RNEED();
        s->rsp--;
        return skipelse(s);

    case '\\':
        NEED(1);
        if (POP()) {
            r = skip(s, &s->ip);
            if (r == 0) return R_END;           /* no closer: the program ends */
            RNEED();
            if (r == ')') {                     /* leave the block, and enter a */
                s->rsp--;                       /*   "(" right after it */
                if (s->m[s->ip] == '(') RPUSH(++s->ip);
            } else {
                s->ip = RPOP();
            }
        }
        return 0;

    case '[':
        c = s->m[s->ip];
        if (c >= '0' && c <= '3') {             /* an event: [d body], or [d] */
            uint16_t cell = c == '0' ? B8S_EV0 : (uint16_t)(B8S_EV1 + 2 * (c - '1'));
            s->ip++;
            wr(s, cell, s->m[s->ip] == ']' ? 0 : s->ip);
            return skipto(s, ']');
        }
        s->ip++;
        if ((uint8_t)((c | 0x20) - 'a') < 26) { /* a letter: a word or a variable */
            wr(s, (uint16_t)(B8S_LET + 2 * (c - 'A')), s->ip);
        } else {
#if CHECKED
            if (c != ' ') { s->eplace = (uint16_t)(s->ip - 1); return 'W'; }
#endif
            PUSH(s->ip);                        /* an anonymous block */
        }
        return skipto(s, ']');

    case ']':
        RNEED();
        s->ip = RPOP();
        return 0;

    case '"':
        PUSH(s->ip);
        if (!skipstr(s, &s->ip)) {
#if CHECKED
            s->eplace = s->at;
            return 'Q';
#else
            return R_END;
#endif
        }
        return 0;

    case '$': return dollar(s);
    case '\'': NEED(1); emit(s, POP()); return 0;
    case '#': NEED(1); snum(emit, s, POP()); return 0;

    case '?': {
        int32_t n;
        NEED(1);
        s->qcount = POP();
        n = sx(s->qcount);
        s->qat = s->at;
        if (n < 0) {
            s->qkind = 2;
            s->qn = -n > 127 ? 127 : -n;
            s->qlen = 0;
        } else {
            s->qkind = 1;
            s->qn = n;
            s->qt0 = now(s);
        }
        return 0;
    }

    case '`':
        if (ishex(s->m[s->ip])) {               /* the hex loader */
            NEED(1);
            a = TOS;
            while (ishex(s->m[s->ip])) {
                uint8_t h = s->m[s->ip++];
                if (!ishex(s->m[s->ip])) break; /* an odd last digit is dropped */
                s->m[a++] = (uint8_t)(hexval(h) << 4 | hexval(s->m[s->ip++]));
            }
            s->m[a] = B8S_RETBYTE;
            TOS = a;
            return 0;
        }
        NEED(1);                                /* execute: the host's own code */
        if (s->h.mcode) {
            a = POP();
            s->h.mcode(s, a);
            return 0;
        }
#if CHECKED
        s->eplace = s->at;
        return 'U';
#else
        s->dsp--;
        return 0;
#endif

    default:
#if CHECKED
        if (c >= 0x80) { s->eplace = s->at; return 'X'; }
#endif
        return 0;                               /* control characters, space, DEL */
    }
}

/* ---- endings ----------------------------------------------------------- */

/* The line and column of an address, both from 1. Anything below the
 * program text is taken to be in the line buffer: line 0. */
static void report(b8s *s, int code, uint16_t place)
{
    uint32_t line = 1, col;
    unsigned i;
    if (place < B8S_PROG) {
        line = 0;
        col = (uint32_t)(uint16_t)(place - B8S_LINEBUF) + 1;
    } else {
        uint16_t start = B8S_PROG, p;
        for (p = B8S_PROG; p < place; p++)
            if (s->m[p] == 10) { line++; start = (uint16_t)(p + 1); }
        col = (uint32_t)(place - start) + 1;
    }
    echar(s, 13); echar(s, 10);
    echar(s, 'E'); echar(s, 'r'); echar(s, 'r'); echar(s, ' ');
    echar(s, code); echar(s, ' '); echar(s, '@'); echar(s, ' ');
    unum(echar, s, line); echar(s, ','); unum(echar, s, col);
    echar(s, 13); echar(s, 10);
    echar(s, 'D'); echar(s, ':'); unum(echar, s, s->dsp); echar(s, ':');
    i = 0;
    if (s->dsp > 8) {
        echar(s, ' '); echar(s, '.'); echar(s, '.'); echar(s, '.');
        i = s->dsp - 8u;
    }
    for (; i < s->dsp; i++) { echar(s, ' '); snum(echar, s, s->ds[i]); }
    echar(s, 13); echar(s, 10);
    echar(s, 'R'); echar(s, ':'); unum(echar, s, s->rsp);
    echar(s, 13); echar(s, 10);
}

/* [2 on every ending: both stacks cleared, and [1 and [2. 1 if it was
 * set. */
static int fireend(b8s *s)
{
    uint16_t body = rd(s, B8S_EV2);
    if (!body) return 0;
    wr(s, B8S_EV1, 0);
    wr(s, B8S_EV2, 0);
    s->dsp = 0;
    s->rsp = 0;
    RPUSH(STUB_END);
    s->ip = body;
    return 1;
}

#if CHECKED
/* [0, for an error but a break, outside [0's own text (its first character
 * to its ]). 1 if it runs. */
static int fireerror(b8s *s, int code)
{
    uint16_t body = rd(s, B8S_EV0), end = body;
    if (!body || skipscan(s, &end) != ']') return 0;
    if (s->eplace >= body && s->eplace < end) return 0;
    s->dsp = 0;
    PUSH(s->eplace);
    PUSH(code);
    s->rsp = 0;
    RPUSH(STUB_END);
    s->ip = body;
    return 1;
}
#endif

/* A step ended the program, stopped it or found an error. 1 if the
 * program is over; 0 if [0 or [2 now runs. */
static int finish(b8s *s, int r)
{
    s->qkind = 0;
    s->bw = 0;
    if (r < 0x100) {
#if CHECKED
        if (r == 's') s->dsp = 0;
        if (r == 'r') s->rsp = 0;
        if (r == 's' || r == 'r' || r == 'S' || r == 'R') s->eplace = s->at;
        if (fireerror(s, r)) return 0;
#endif
        s->err = (uint8_t)r;
        report(s, r, s->eplace);
    } else if (r == R_BREAK) {
        s->err = 'B';
#if CHECKED
        report(s, 'B', s->at);
#endif
    }
    return !fireend(s);
}

/* ---- the interface ----------------------------------------------------- */

void b8s_init(b8s *s, const b8s_host *h)
{
    memset(s, 0, sizeof *s);
    s->h = *h;
    s->over = 1;
}

int b8s_load(b8s *s, const void *text, size_t len)
{
    b8s_host h = s->h;
    if (len > (size_t)(B8S_HEAPLIM - B8S_PROG - 5)) return -1;
    memset(s, 0, sizeof *s);
    s->h = h;
    memcpy(s->m + B8S_PROG, text, len);
    s->progend = (uint16_t)(B8S_PROG + len + 1);    /* after the NUL */
    wr(s, B8S_HEAPP, s->progend);
    wr(s, s->progend, B8S_HEAPLIM);                 /* the heap limit, in the first heap cell */
    wr(s, s->progend + 2, B8S_VCELL(CHECKED));      /* the version-and-flags cell, the second */
    s->ip = B8S_PROG;
    return 0;
}

int b8s_steps(b8s *s, uint32_t n)
{
    while (n--) {
        int r;
        if (s->stopreq) { s->stopreq = 0; return B8S_STOPPED; }
        if (s->over) return B8S_END;
        r = s->bw ? brkwait(s) : s->qkind ? qwait(s) : step(s);
#if CHECKED
        if (!r) {
            if (s->dsp > B8S_DMAX) { s->eplace = s->at; r = 'S'; }
            else if (s->rsp > B8S_RMAX) { s->eplace = s->at; r = 'R'; }
        }
#endif
        if (r && finish(s, r)) {
            s->over = 1;
            return B8S_END;
        }
    }
    return s->over ? B8S_END : B8S_MORE;
}

int b8s_run(b8s *s)
{
    int r;
    while ((r = b8s_steps(s, 0xFFFFFFFFu)) == B8S_MORE)
        ;
    return r;
}
