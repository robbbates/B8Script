/* ============================================================================
 * b8s: the command-line runner for the C interpreter. b8s PROG.B8S loads
 * the file, runs it and exits. See Appendix G of docs/implementing.md.
 * Required Notice: Copyright 2026 Robb Bates (https://github.com/robbbates)
 * Licence: PolyForm Noncommercial License 1.0.0 (LICENSE.md at the top of the
 * repository, or https://polyformproject.org/licenses/noncommercial/1.0.0)
 *
 * For POSIX terminals (Linux, macOS, the BSDs) and the Windows console.
 * Build: cc -std=c99 -O2 -DCHECKED=1 -Isrc -o b8s main.c src/b8s.c
 * (CHECKED=0 for the unchecked b8su; see the Makefile).
 *
 * The keyboard. At a terminal the keys are read raw, unechoed, one at a
 * time, and Ctrl-C is one of them: it calls b8s_break(). When the input is
 * a file or a pipe, ? reads its bytes instead (every byte is data, 03h
 * too), the break check never reads it, and its end (or a 00h byte) is
 * the end of input, for good. Then Ctrl-C at the terminal still breaks,
 * as a signal (SIGINT, or the console's Ctrl-C event on Windows).
 *
 * The output goes to standard output, a checked build's report to standard
 * error. The output is held in a buffer, written out whenever the program
 * looks at the keyboard, when the buffer fills and at the end. The exit
 * status is 0, or 1 if the program was stopped by an error or a break; 2 if
 * the file can't be read.
 * ========================================================================== */
#if !defined(_WIN32)
#define _POSIX_C_SOURCE 200809L
#endif
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "b8s.h"

static b8s vm;
static int redirected;

/* ---- the platform: plat_init, plat_restore, plat_write, plat_key, plat_ms */

#if defined(_WIN32)
#include <windows.h>

#ifndef ENABLE_VIRTUAL_TERMINAL_INPUT
#define ENABLE_VIRTUAL_TERMINAL_INPUT 0x0200
#endif
#ifndef ENABLE_VIRTUAL_TERMINAL_PROCESSING
#define ENABLE_VIRTUAL_TERMINAL_PROCESSING 0x0004
#endif
#ifndef CREATE_WAITABLE_TIMER_HIGH_RESOLUTION
#define CREATE_WAITABLE_TIMER_HIGH_RESOLUTION 0x00000002
#endif

static HANDLE hin, hout, herr, htimer;
static DWORD inmode;
static int incon;
static LARGE_INTEGER qpf;

static BOOL WINAPI onctrl(DWORD ev)
{
    if (ev == CTRL_C_EVENT || ev == CTRL_BREAK_EVENT) {
        b8s_break(&vm);
        return TRUE;
    }
    return FALSE;
}

static void plat_init(void)
{
    DWORD m;
    hin = GetStdHandle(STD_INPUT_HANDLE);
    hout = GetStdHandle(STD_OUTPUT_HANDLE);
    herr = GetStdHandle(STD_ERROR_HANDLE);
    incon = GetConsoleMode(hin, &inmode) != 0;
    redirected = !incon;
    if (incon) {
        /* raw keys: no line input, no echo, Ctrl-C as a key; arrows as ESC [ x */
        if (!SetConsoleMode(hin, ENABLE_VIRTUAL_TERMINAL_INPUT)) SetConsoleMode(hin, 0);
    }
    if (GetConsoleMode(hout, &m))   /* ANSI sequences, as the Windows builds ask */
        SetConsoleMode(hout, ENABLE_PROCESSED_OUTPUT | ENABLE_WRAP_AT_EOL_OUTPUT
                       | ENABLE_VIRTUAL_TERMINAL_PROCESSING);
    SetConsoleCtrlHandler(onctrl, TRUE);
    htimer = CreateWaitableTimerExW(NULL, NULL, CREATE_WAITABLE_TIMER_HIGH_RESOLUTION, TIMER_ALL_ACCESS);
    QueryPerformanceFrequency(&qpf);
}

static void plat_restore(void)
{
    if (incon) SetConsoleMode(hin, inmode);
}

static void plat_write(int err, const void *b, size_t n)
{
    DWORD w;
    WriteFile(err ? herr : hout, b, (DWORD)n, &w, NULL);
}

static uint32_t plat_ms(void)
{
    LARGE_INTEGER t;
    QueryPerformanceCounter(&t);
    return (uint32_t)(t.QuadPart * 1000 / qpf.QuadPart);
}

/* Wait up to ms for the console's input (0: just look). */
static int conwait(DWORD ms)
{
    if (ms && htimer) {
        HANDLE hs[2];
        LARGE_INTEGER due;
        due.QuadPart = -10000LL * ms;
        SetWaitableTimer(htimer, &due, 0, NULL, NULL, FALSE);
        hs[0] = hin;
        hs[1] = htimer;
        return WaitForMultipleObjects(2, hs, FALSE, INFINITE) == WAIT_OBJECT_0;
    }
    return WaitForSingleObject(hin, ms) == WAIT_OBJECT_0;
}

static int plat_key(int why)
{
    if (!incon) {                   /* a file or a pipe: only ? reads it */
        unsigned char b;
        DWORD n;
        if (why == B8S_POLL) return 0;
        if (why == B8S_SECOND) { Sleep(1); return 0; }
        if (!ReadFile(hin, &b, 1, &n, NULL) || n == 0 || b == 0) return B8S_EOF;
        return b;
    }
    while (conwait(why == B8S_POLL ? 0 : why == B8S_BLOCK ? 50 : 1)) {
        INPUT_RECORD rec;
        DWORD n;
        if (!ReadConsoleInputA(hin, &rec, 1, &n) || n == 0) return 0;
        if (rec.EventType == KEY_EVENT && rec.Event.KeyEvent.bKeyDown) {
            int c = (unsigned char)rec.Event.KeyEvent.uChar.AsciiChar;
            if (c == 3) { b8s_break(&vm); return 0; }
            if (c) return c;
        }
        if (why != B8S_POLL) return 0;  /* not a key: look again next time */
    }
    return 0;
}

#else   /* POSIX */
#include <unistd.h>
#include <termios.h>
#include <poll.h>
#include <signal.h>
#include <time.h>
#include <errno.h>

static struct termios tin, tout;
static int rawin, rawout;

static void plat_restore(void)
{
    if (rawout) tcsetattr(1, TCSADRAIN, &tout);
    if (rawin) tcsetattr(0, TCSAFLUSH, &tin);
}

static void onint(int sig)
{
    (void)sig;
    b8s_break(&vm);
}

static void onterm(int sig)
{
    plat_restore();
    _exit(128 + sig);
}

static void plat_init(void)
{
    struct sigaction sa;
    struct termios t;
    int out = isatty(1) && tcgetattr(1, &tout) == 0;   /* (both first: they may be one terminal) */
    redirected = !isatty(0);
    if (!redirected && tcgetattr(0, &tin) == 0) {
        /* raw keys: one at a time, no echo, CR as CR, Ctrl-C, ^S and ^Q as keys */
        t = tin;
        t.c_iflag &= ~(tcflag_t)(IGNBRK | BRKINT | PARMRK | ISTRIP | INLCR | IGNCR | ICRNL | IXON | IXOFF);
        t.c_lflag &= ~(tcflag_t)(ECHO | ECHONL | ICANON | ISIG | IEXTEN);
        t.c_cflag = (t.c_cflag & ~(tcflag_t)(CSIZE | PARENB)) | CS8;
        t.c_cc[VMIN] = 1;
        t.c_cc[VTIME] = 0;
        rawin = tcsetattr(0, TCSAFLUSH, &t) == 0;
    }
    if (out) {
        /* the output as it is: LF moves down, CR goes to the start of the line */
        tcgetattr(1, &t);
        t.c_oflag &= ~(tcflag_t)OPOST;
        rawout = tcsetattr(1, TCSADRAIN, &t) == 0;
    }
    memset(&sa, 0, sizeof sa);
    sigemptyset(&sa.sa_mask);
    sa.sa_handler = onint;          /* no SA_RESTART: a wait ends at once */
    sigaction(SIGINT, &sa, NULL);
    sa.sa_handler = onterm;
    sigaction(SIGTERM, &sa, NULL);
    sigaction(SIGHUP, &sa, NULL);
}

static void plat_write(int err, const void *b, size_t n)
{
    const char *p = b;
    while (n) {
        ssize_t w = write(err ? 2 : 1, p, n);
        if (w < 0) {
            if (errno == EINTR) continue;
            return;
        }
        p += w;
        n -= (size_t)w;
    }
}

static uint32_t plat_ms(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint32_t)((uint64_t)t.tv_sec * 1000u + (uint64_t)t.tv_nsec / 1000000u);
}

static int plat_key(int why)
{
    unsigned char b;
    ssize_t n;
    if (redirected) {               /* a file or a pipe: only ? reads it */
        if (why == B8S_POLL) return 0;
        if (why == B8S_SECOND) {
            struct timespec d = {0, 1000000};
            nanosleep(&d, NULL);
            return 0;
        }
        n = read(0, &b, 1);
        if (n < 0 && errno == EINTR) return 0;  /* Ctrl-C: the core sees it */
        return n == 1 && b ? b : B8S_EOF;
    } else {
        struct pollfd p;
        p.fd = 0;
        p.events = POLLIN;
        if (poll(&p, 1, why == B8S_POLL ? 0 : why == B8S_BLOCK ? 50 : 1) <= 0) return 0;
        n = read(0, &b, 1);
        if (n == 0) return B8S_EOF;     /* the terminal hung up */
        if (n < 0) return 0;
        if (b == 3) { b8s_break(&vm); return 0; }
        return b;
    }
}
#endif

/* ---- the callbacks ----------------------------------------------------- */

static char obuf[4096];
static size_t on;

static void flush(void)
{
    if (on) plat_write(0, obuf, on);
    on = 0;
}

static void emit(void *c, int k)
{
    (void)c;
    if (on == sizeof obuf) flush();
    obuf[on++] = (char)k;
}

static void errc(void *c, int k)
{
    char b = (char)k;
    (void)c;
    flush();
    plat_write(1, &b, 1);
}

static int key(void *c, int why)
{
    (void)c;
    flush();
    return plat_key(why);
}

static uint32_t ms(void *c)
{
    (void)c;
    return plat_ms();
}

/* ---- main -------------------------------------------------------------- */

static unsigned char text[B8S_HEAPLIM];

int main(int argc, char **argv)
{
    FILE *f;
    size_t n;
    b8s_host h;

    if (argc != 2) {
        fprintf(stderr, "usage: b8s PROG.B8S\n");
        return 2;
    }
    f = fopen(argv[1], "rb");
    if (!f) {
        fprintf(stderr, "b8s: can't open %s\n", argv[1]);
        return 2;
    }
    n = fread(text, 1, sizeof text, f);
    fclose(f);
    memset(&h, 0, sizeof h);
    h.emit = emit;
    h.key = key;
    h.ms = ms;
    h.errc = errc;
    b8s_init(&vm, &h);
    if (b8s_load(&vm, text, n)) {
        fprintf(stderr, "b8s: %s is too big\n", argv[1]);
        return 2;
    }
    plat_init();
    vm.h.redirected = redirected;
    atexit(plat_restore);
    b8s_run(&vm);
    flush();
    return vm.err ? 1 : 0;
}
