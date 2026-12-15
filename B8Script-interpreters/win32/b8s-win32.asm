; =============================================================================
;  B8Script interpreter for 32-bit Windows (x86, console subsystem)
;  Required Notice: Copyright 2026 Robb Bates (https://github.com/robbbates)
;  Licence: PolyForm Noncommercial License 1.0.0 (LICENSE.md at the top of
;  the repository, or https://polyformproject.org/licenses/noncommercial/1.0.0)
;  Spec: docs/b8script.md (2026-12-14).
;
;  Assembler: NASM 2.16, flat binary output: the PE header is laid out by
;  hand at the top of this file, so the output IS the .EXE:
;
;      nasm -f bin -DCHECKED=1 -o B8S.EXE b8s-win32.asm
;      nasm -f bin -o B8SU.EXE b8s-win32.asm
;      nasm -f bin -DEDITOR=1 -DCHECKED=1 -o B8SE.EXE b8s-win32.asm
;      nasm -f bin -DEDITOR=1 -o B8SUE.EXE b8s-win32.asm
;
;  Those are the base builds. Add -DSPEED=0 for the small ones (B8SS.EXE,
;  B8SUS.EXE, B8SSE.EXE, B8SUSE.EXE) or -DSPEED=2 for the fast ones (B8SF*).
;
;  Three switches (the defaults below, or -D on the command line):
;    CHECKED  0 = no checks (spec: the programmer is responsible)
;             1 = starts with every variable at 0 and every word undefined,
;                 and stops on every error in the spec's table (and Ctrl-C)
;                 with the three-line report, on the standard error handle.
;    EDITOR   0 = a runner: B8S PROG.B8S loads the file, runs it, exits
;             1 = the line editor of the spec's suggested standard (the same
;                 editor as the Z80's, key for key); the file named on the
;                 command line is the program to start with.
;    SPEED    0 = small: the smallest build
;             1 = base, the default: the speed-ups that cost few bytes: a
;                 skip cache, a faster skip, '/' by a power of two as shifts,
;                 and (unchecked) a variable then '@' or '!' in one step (see
;                 "Speed-ups")
;             2 = fast: base, and a 256-entry jump table besides, with no
;                 size limit (see "The fast build")
;             Each goes with either setting of the other two.
;
;  In every build Ctrl-C stops a running program (an unchecked runner stops
;  without a word): see the console layer for the rules and the held key.
;
;  Every build has the events, [0 error (checked builds only), [1 break, [2
;  end and [3 idle (see "Events"); '/;' in a printed string, which prints CR
;  LF; and the heap limit in the first heap cell and the version-and-flags
;  cell (VFLAGS) in the second at the start of every run.
;
;  The console escapes of '$' (/{ /} /| /` /~) always send ANSI (VT100)
;  sequences: the output's console mode asks for them to be obeyed (see
;  the startup).
; =============================================================================

%ifndef CHECKED
%define CHECKED 0
%endif
%ifndef EDITOR
%define EDITOR  0
%endif
%ifndef SPEED
%define SPEED   1               ; 0 = small, 1 = base, 2 = fast
%endif
%assign FAST    SPEED/2         ; (1: the fast build)
%assign SBASE   SPEED-FAST*2    ; (1: the base build)
%if SBASE || FAST
 %define QK     1               ; (the speed-ups: base, or the fast build)
%else
 %define QK     0
%endif
%if QK && !CHECKED && !FAST
 %define SBASEU 1               ; (and those that only the unchecked base
%else                           ;   builds take; the fast build has its own)
 %define SBASEU 0
%endif

; -----------------------------------------------------------------------------
;  The machine model
;
;  B8Script is defined for a 64 KB machine with 16-bit cells, and that is what
;  runs here. The 64 KB arena sits at ARENA (00410000h), a multiple of 64 KB,
;  inside the image (its last 64 KB of uninitialised space): the B8Script
;  address a is the byte at ARENA + a. Because the arena is 64 KB aligned,
;  "ARENA + a" is simply a 32-bit register whose high word is 0041h and whose
;  low word is a. Every cell the interpreter keeps in a 32-bit register or
;  stack slot is kept in that form, so it is at once the 16-bit cell (its low
;  word) and a pointer to that cell's address:
;
;    EBX  TOS. 16-bit operations work on BX; EBX's high word is always 0041h,
;         so [EBX] is the byte TOS points at.
;    ESI  IP: a pointer to the next program character (LODSB reads it).
;    ESP  the data stack: one dword per cell, low word the cell, high word
;         0041h. [ESP] is NOS. It is the thread's own stack (the API calls
;         push their arguments below it). V_DSTOP holds ESP for the empty
;         stack.
;    EDI  the return stack pointer: dword entries (IP values and cells parked
;         with '{', all in the same form), growing down from RSTOP. A pop is
;         MOV r,[EDI] / SCASD (SCASD only steps EDI on by 4).
;    EBP  the address of `next`: every handler ends with JMP EBP (2 bytes),
;         and the interpreter's own variables, the import address table
;         and the pointers to the routines called most (see CALLP) lie
;         within 127 bytes of `next`, so [EBP+d8] reaches them in 3-byte
;         instructions. (V() below names them.)
;    EAX ECX EDX  scratch. (The Windows API keeps EBX, ESI, EDI and EBP.)
;
;  Memory map of the arena (B8Script addresses):
;    0000h-00FFh  page zero: unused, and left zero. An undefined word's cell
;                 holds 0000h, so calling it runs into the NUL at 0000h; the
;                 checked build sees that the IP is 0001h there and reports U.
;    0100h        the letter page: A-Z at +00h..+33h, a-z at +40h..+73h (a
;                 word's cell is 64 bytes below its variable's), the event
;                 cells in the gaps ([0 at +3Eh; [1, [2 and [3 at +74h, +76h
;                 and +78h), the held key at +7Ah (+7Bh is free), the heap
;                 pointer at +7Ch, and the n~? line buffer at
;                 +80h..+FFh (127 characters and CR; the editor's input line
;                 uses it too)
;    0200h        PROG: the program text, ending in NUL; the heap starts after
;                 the NUL and may grow up to the heap limit, FF00h. A run
;                 starts with the limit in the heap's first cell (0_@ reads
;                 it) and VFLAGS in the second (0_2+@); the heap top stays
;                 where it is
;    FF00h-FFFFh  above the limit: not the program's (unused)
;  The stacks are outside the arena: the return stack is 112 entries below
;  RSTOP (in the image's uninitialised space below the arena) and the data
;  stack is the thread's stack (127 cells in the checked builds, as deep as
;  the 1 MB stack reserve allows in the others). The base and fast builds
;  keep their skip cache (64 entries, 512 bytes) after the interpreter's
;  variables, in the image's uninitialised space below NAMEBUF.
;
;  The whole image (code, arena) is one section, readable, writable and
;  executable, so machine code can run in the arena (see h_grave).
; -----------------------------------------------------------------------------

IB      equ     400000h         ; ImageBase
SECTVA  equ     1000h           ; the section's RVA
ARENA   equ     410000h         ; the 64 KB B8Script memory (RVA 10000h)
IMGSIZE equ     20000h          ; SizeOfImage: the arena is its last 64 KB

LET     equ     0100h           ; the letter page (a B8Script address)
HELD    equ     LET+7Ah         ; a key read by the break check, held for the
                                ;   next '?' (0: none)
HEAP    equ     LET+7Ch         ; the heap pointer (a cell)
EV0     equ     LET+3Eh         ; the event cells, in gaps of the letter page:
EV1     equ     LET+74h         ;   the body's address, or 0 if the event is
EV2     equ     LET+76h         ;   not set (a body is never in page zero, so
EV3     equ     LET+78h         ;   the high byte alone says which)
LINEBUF equ     LET+80h         ; the n~? line buffer
PROG    equ     0200h           ; the program text
HEAPLIM equ     0FFh            ; the heap limit, as a page: FF00h
LIMIT   equ     HEAPLIM*256
MAXFILE equ     LIMIT-PROG-7    ; the most a file may bring (room for CR LF,
                                ;   NUL and the two system cells); a longer
                                ;   one is refused
VERSION equ     0               ; the version: a count from 0 (1.0 is 0)
VFLAGS  equ     VERSION*256+50h+2+CHECKED ; the version-and-flags cell: the
                                ;   version, CPU 5 (x86), sub ID 1 (Windows),
                                ;   and bit 0 set in a checked build

RSTOP   equ     IB+0FF00h       ; the empty return stack (it grows down)
RSMAX   equ     112             ; return stack entries (checked builds)
DSMAX   equ     127             ; data stack cells (checked builds)
NAMEBUF equ     IB+0F000h       ; the file's name, as typed (up to 3.5 KB)
%if QK
NSKC    equ     64              ; the skip cache's entries (base)
%endif

; -----------------------------------------------------------------------------
;  The PE header, by the documented rules: a 64-byte DOS header whose
;  e_lfanew points at the PE signature, the COFF header, the PE32 optional
;  header with its 16 data directories, and one section header. Then zeros
;  up to SizeOfHeaders (200h, one FileAlignment).
; -----------------------------------------------------------------------------
        bits    32
        section hdr start=0 vstart=IB
        dw      'MZ'                    ; e_magic
        times   3Ch-($-$$) db 0
        dd      pe-IB                   ; e_lfanew
pe:     db      'PE',0,0
        dw      14Ch                    ; Machine: i386
        dw      1                       ; NumberOfSections
        dd      0                       ; TimeDateStamp
        dd      0, 0                    ; no COFF symbols
        dw      opthdr_end-opthdr       ; SizeOfOptionalHeader (224)
        dw      010Fh                   ; RELOCS_STRIPPED, EXECUTABLE_IMAGE,
                                        ;   LINE_NUMS_STRIPPED,
                                        ;   LOCAL_SYMS_STRIPPED, 32BIT_MACHINE
opthdr: dw      10Bh                    ; PE32
        db      1, 0                    ; linker version
        dd      RAWSIZE                 ; SizeOfCode
        dd      RAWSIZE                 ; SizeOfInitializedData
        dd      0                       ; SizeOfUninitializedData
        dd      start-IB                ; AddressOfEntryPoint
        dd      SECTVA                  ; BaseOfCode
        dd      SECTVA                  ; BaseOfData
        dd      IB                      ; ImageBase
        dd      1000h                   ; SectionAlignment
        dd      200h                    ; FileAlignment
        dw      4, 0                    ; OS version 4.0
        dw      0, 0                    ; image version
        dw      4, 0                    ; subsystem version 4.0
        dd      0                       ; Win32VersionValue
        dd      IMGSIZE                 ; SizeOfImage
        dd      200h                    ; SizeOfHeaders
        dd      0                       ; CheckSum
        dw      3                       ; Subsystem: Windows console
        dw      0                       ; DllCharacteristics: none
        dd      100000h, 1000h          ; stack reserve, commit
        dd      100000h, 1000h          ; heap reserve, commit
        dd      0                       ; LoaderFlags
        dd      16                      ; NumberOfRvaAndSizes
        dd      0, 0                    ; 0 export
        dd      idesc-IB, idesc_end-idesc ; 1 import
        times   10*2 dd 0               ; 2-11
        dd      iat-IB, iat_end-iat     ; 12 IAT
        times   3*2 dd 0                ; 13-15
opthdr_end:
        db      '.text',0,0,0           ; the one section
        dd      IMGSIZE-SECTVA          ; VirtualSize: code, then zeros up to
                                        ;   the arena's end
        dd      SECTVA                  ; VirtualAddress
        dd      RAWSIZE                 ; SizeOfRawData
        dd      200h                    ; PointerToRawData
        dd      0, 0                    ; no relocations, no line numbers
        dw      0, 0
        dd      0E0000060h              ; code, initialised data, execute,
                                        ;   read, write
        times   200h-($-$$) db 0

; =============================================================================
;  The code
; =============================================================================
        section text start=200h vstart=IB+SECTVA
tstart:
%define V(x) ebp+(x)-next               ; a variable or IAT slot near `next`

; The routines called from many places are called through a pointer near
; `next` (CALL [EBP+d8], 3 bytes, instead of 5): the pointers are at ptrs,
; after the IAT. P_x says whether routine x has one in this build.
%define P_putc  1
%define P_waitk EDITOR
%define P_ekey  EDITOR
%define P_rdnum EDITOR
%define P_find  EDITOR
%define P_pmsg  CHECKED
%define P_pdec  CHECKED
%define P_hexc  1
%define P_skip  !QK                     ; (small; base and fast call it direct)
%macro  CALLP 1
 %if P_%1
        call    [V(p_%1)]
 %else
        call    %1
 %endif
%endmacro
%macro  JMPP 1
 %if P_%1
        jmp     [V(p_%1)]
 %else
        jmp     %1
 %endif
%endmacro
%define NEXTJ   jmp ebp                 ; (how DIVCODE ends: the fast build's
                                        ;   own '/' has the dispatcher there)

; NEXTF (the fast build): the dispatcher. It is `next`, and it is inline at
; the end of the fast build's own handlers, so they never jump back to it.
; Every handler is entered with EAX = its character, zero-extended. NEXTD is
; the one after a digit: through dtabd, where a digit goes on with the number.
%macro  NEXTF 0
%if CHECKED
        call    chkstk                  ; both stacks, once per character
%endif
        movzx   eax,byte [esi]
        inc     esi
        jmp     [dtab+eax*4]
%endmacro
%macro  NEXTD 0
        movzx   eax,byte [esi]
        inc     esi
        jmp     [dtabd+eax*4]
%endmacro

; run0: start running at ESI. The heap starts after the stored program's
; NUL; its first cell gets the heap limit and its second the version and
; flags. TOS is popped: the data stack
; is as the last line left it. (The runner's startup runs on into it; in the
; editor builds it follows ^G, and each run starts with no event set.)
%macro  RUN0CODE 0
run0:   mov     edx,ARENA+PROG
.st1:   inc     edx
        cmp     byte [edx-1],0
        jne     .st1
        mov     [ARENA+HEAP],dx
        mov     dword [edx],VFLAGS*10000h+LIMIT ; the heap limit and the
                                        ;   version-and-flags cell
%if EDITOR
        xor     eax,eax                 ; (a runner's memory starts as zeros)
        mov     [ARENA+EV0],ax          ; no event is set ...
        mov     [ARENA+EV1],eax         ;   ([1 and [2)
        mov     [ARENA+EV3],ax
        mov     [V(v_evbad)],al         ; ... and nothing has gone wrong yet
%endif
%if CHECKED
        movzx   eax,dx                  ; '_' may not release below this
        mov     [V(v_npend)],eax
%endif
%if QK
        lea     eax,[edx-(ARENA+PROG)]  ; the text's length, NUL included: only
        mov     [v_tlen],eax            ;   skips that start inside it are kept
        push    edi                     ; the skip cache is emptied (a start of
        mov     edi,skc                 ;   0 matches no skip: every IP is in
        mov     ecx,2*NSKC              ;   the arena)
        xor     eax,eax
        rep     stosd
        pop     edi
%endif
        pop     ebx
        jmp     ebp
%endmacro

; ---- startup ----------------------------------------------------------------
; The data stack starts empty; the cell pushed here stands for TOS, as when
; the editor has the stack in memory: the run starts by popping it.
start:  mov     ebp,next
        mov     esi,ARENA+PROG
        mov     [V(v_dstop)],esp
        push    esi                     ; (the cell that stands for TOS)
        push    -10                     ; STD_INPUT_HANDLE
        call    [V(iat_GetStdHandle)]
        mov     [V(v_hin)],eax
        xchg    eax,edi                 ; (EDI = the input handle, for now)
        ; ANSI escape sequences: the output mode becomes processed output,
        ; wrap at the end of a line and virtual terminal processing (1+2+4),
        ; so the console obeys ESC [ ... as a terminal does. 1+2 is the
        ; console's usual output mode. On Windows before 10, or when the
        ; output is not a console, the call fails and nothing changes. The
        ; mode is left on at the end, which does no harm. (The arguments
        ; are pushed now, and the call made after the input's two.)
        push    7
        push    -11                     ; STD_OUTPUT_HANDLE
        call    [V(iat_GetStdHandle)]
        mov     [V(v_outh)],eax
        push    eax
        ; Raw keys: no echo, no line editing, Ctrl-C as a key (mode 0). If
        ; the input is not a console, GetConsoleMode fails, and the keys are
        ; read as bytes with ReadFile (see waitk).
        lea     ecx,[V(v_mode)]
        push    ecx
        push    edi
        call    [V(iat_GetConsoleMode)]
        mov     [V(v_iscon)],al
        push    0
        push    edi
        call    [V(iat_SetConsoleMode)]
        call    [V(iat_SetConsoleMode)] ; (the output's, pushed above)
        ; A high-resolution waitable timer for the timed waits of '?' (Windows
        ; 10 1803 and later). A plain wait only ends on the system's tick,
        ; every 15.6 ms, so 1? would take about 16 ms. Older Windows refuses
        ; the flag; then v_htm is 0 and the waits are plain ones.
        push    1F0003h                 ; TIMER_ALL_ACCESS
        push    2                       ; CREATE_WAITABLE_TIMER_HIGH_RESOLUTION
        push    0
        push    0
        call    [V(iat_CreateWaitableTimerExW)]
        mov     [V(v_htm)],eax
        ; The performance counter's counts in a millisecond, for n?'s rest.
        push    eax
        push    eax                     ; the 64-bit frequency is read into
        push    esp                     ;   these, counts a second
        call    [iat_QueryPerformanceFrequency]
        pop     eax
        pop     edx
        push    1000
        pop     ecx
        div     ecx
        mov     [v_qms],eax
        ; The command line: the program's own name, then the file's.
        call    [V(iat_GetCommandLineA)]
        xchg    eax,esi
        call    token
        call    token
        call    load                    ; (no file, or no such file: no text)
%if EDITOR
        mov     eax,6835323Fh           ; ESC [ ? 2 5 h: the editor shows the
        call    pseq                    ;   cursor when it starts, as after an
        jmp     edit                    ;   error or a break (edit0)
%else
        mov     edi,RSTOP               ; the return stack is empty
        mov     esi,ARENA+PROG          ; the IP
        RUN0CODE                        ; (on into run0)
%endif

; token: copy the next word of the command line at ESI to NAMEBUF, ending
; in NUL. A word is ended by a space, or is in double quotes. ESI is left
; after it (on the NUL at the end of the line, so another token is empty).
token:  mov     edi,NAMEBUF
.sp:    lodsb
        cmp     al,' '
        je      .sp
        mov     ah,' '
        cmp     al,22h
        jne     .ch
        mov     ah,al                   ; a quoted word ends at the quote
        lodsb
.ch:    test    al,al
        jz      .nul
        cmp     al,ah
        je      .end
        stosb
        lodsb
        jmp     .ch
.nul:   dec     esi
.end:   mov     byte [edi],0
        ret

; load: read the file named in NAMEBUF into PROG, and end the text with a
; NUL. No such file (or no name): no text, since ReadFile on the failed
; handle reads nothing (it sets the count to 0 first). A file too long to
; leave room for the NUL and the two system cells below the heap limit (more
; than MAXFILE bytes: one more is read to tell) is no text too. The editor's ^R
; (cread) runs on into it, after setname.
%if EDITOR
cread:  call    setname
%endif
load:   xor     eax,eax
        push    eax                     ; hTemplateFile
        push    eax                     ; dwFlagsAndAttributes
        push    3                       ; OPEN_EXISTING
        push    eax                     ; lpSecurityAttributes
        push    1                       ; FILE_SHARE_READ
        push    80000000h               ; GENERIC_READ
        push    NAMEBUF
        call    [V(iat_CreateFileA)]
        push    eax                     ; (for CloseHandle)
        push    0
        lea     ecx,[V(v_cnt)]
        push    ecx
        push    MAXFILE+1
        push    ARENA+PROG
        push    eax
        call    [V(iat_ReadFile)]
%if EDITOR
        call    [V(iat_CloseHandle)]
%else
        pop     eax                     ; (the handle stays open)
%endif
        mov     eax,[V(v_cnt)]
        cmp     eax,MAXFILE
        jbe     .ld0
        xor     eax,eax                 ; too long: no text
.ld0:   mov     byte [ARENA+PROG+eax],0 ; the end of the file counts as NUL
%if EDITOR
        ; The editor's text ends at the file's first ^Z (as in the CP/M
        ; builds) or NUL, and every line must end in LF: a last line
        ; without one is given a CR LF.
        mov     esi,ARENA+PROG
        mov     al,10                   ; (a file with no text needs nothing)
.ld1:   mov     ah,al                   ; AH = the character before
        lodsb
        cmp     al,1Ah
        je      .ld2
        test    al,al
        jnz     .ld1
.ld2:   dec     esi
        cmp     ah,10
        je      .ld3
        mov     word [esi],0A0Dh
        inc     esi
        inc     esi
.ld3:   mov     byte [esi],0
%endif
        ret


; ---- before the window: what its handlers jump to, within a short jump --
; A-Z: call the word. The return address (the IP after the letter) goes on
; the return stack, and the IP becomes the address in the letter's cell.
upper:  mov     edx,esi
        mov     si,[ARENA+LET+eax*2]

; rpush: push EDX on the return stack, then next. Everything that pushes the
; return stack ends here, and the true ')' comes to rpoll.
;
; The break key is looked at here, so at every word call and loop-back (and
; block entry and '{'), but only one time in 256: V_PCNT counts them. (The
; fast build's own handlers come to rpcall. Ctrl-C with [1 set knows the
; poll by its return address, rpnx: see evbrk.)
rpush:  sub     edi,4
        mov     [edi],edx
rpoll:  dec     byte [V(v_pcnt)]
        jnz     rpnx
rpcall: call    pollk
rpnx:   jmp     ebp

%if FAST == 0
; The else: a '(' written directly after a ')' takes no flag; it is the
; next block. A block that completes (a false ')') skips every block written
; right after it; one that does not (a false '(', or a true '\' at its ')')
; hands over to the next one, which is entered. Nothing is stored: each
; place that ends a block looks at the byte after its ')'. (The fast build
; has its own, in fs_open, fs_close and fs_break.) ") (" with a space is no
; else.
;
; opf: a false '(' skips to its ')'. A '(' right after it is the else, which
; runs: it is entered just as a true '(' enters (at h_open.t, so the break
; key's count too), its start the address after that '('. brkel: a true
; '\' that found its ')' drops the block start, then does the same.
opf:    CALLP   skip
        db      3Ch                     ; (cmp al,imm8: steps over the scasd)
brkel:  scasd                           ; (backslash: the block start goes)
        cmp     byte [esi],'('
        jne     rpnx
        inc     esi
        jmp     h_open.t

; clse: a block completes (a false ')'): its start goes, and then every '(' that directly follows is an else, not
; run: skipped from the address after it, as a false '(' skips (the same
; skip, so the checked build's N is at that '(', and the base build caches
; it).
clse:   scasd
skel:   cmp     byte [esi],'('
        jne     rpnx
        inc     esi
        CALLP   skip
        jmp     skel
%endif


; '_' ( n -- addr ): the heap pointer moves by n, a signed count; TOS is
; the old pointer. The checked build stops with H if the new top is not
; below the limit or is below the program's end (done in 32 bits, so a top
; that wraps round is caught too).
%macro  ALLOCCODE 0
alloc1: movzx   edx,word [ARENA+HEAP]
%if CHECKED
        movsx   eax,bx
        add     eax,edx
        cmp     eax,LIMIT
        jae     e_heap
        cmp     eax,[V(v_npend)]
        jb      e_heap
%endif
        add     [ARENA+HEAP],bx
        mov     bx,dx
        jmp     ebp
%endmacro

; '/' ( a b -- q r ): truncates toward zero, and r takes a's sign: x86's
; IDIV does exactly that. It is done in 32 bits, so that -32768 / -1 (whose
; quotient, 32768, does not fit in 16) wraps as the spec says instead of
; faulting. Dividing by 0 skips the IDIV in an unchecked build (two cells of
; no meaning: a and its sign); the checked build stops with Z. (The handler
; itself in an unchecked build; in a checked or base one its body, div1;
; the fast build's fs_div is another copy.)
%macro  DIVCODE 0
%if CHECKED
        test    bx,bx
        jz      e_zero
%endif
        pop     eax
        movsx   ecx,bx
%if QK
        lea     edx,[ecx-1]             ; (base: b a power of two? See DIVQ)
        test    edx,ecx
        jz      %%p
%%o:
%endif
        cwde
        cdq
%if CHECKED=0
        jecxz   %%z
%endif
        idiv    ecx
%%z:    mov     bx,ax
        push    ebx                     ; q
        mov     bx,dx                   ; r on top
        NEXTJ
%if QK
%%p:    DIVQ    %%o, %%z
%endif
%endmacro

; DIVQ (base): '/' by a power of two, 2^k with k from 0 to 14, is shifts,
; with IDIV's results: |a| >> k and |a| & (b - 1), both negated if a < 0
; (-32768 is its own |a|, as an unsigned 16 bits). EAX = a (its low word),
; ECX = b, EDX = b - 1. (A power of two or 0: an unchecked build divides by
; 0 the regular way, at %1.) On to %2 with AX = q and DX = r. Shifts cost
; more instructions than one IDIV, but far fewer cycles: IDIV takes 20 to
; 40 (12 on the newest), the shifts a handful.
%macro  DIVQ 2
%if CHECKED=0
        jecxz   %1
%endif
        bsf     ecx,ecx                 ; k
        test    ax,ax
        js      %%n
        and     dx,ax                   ; r
        shr     ax,cl                   ; q
        jmp     %2
%%n:    neg     ax                      ; |a|
        and     dx,ax
        shr     ax,cl
        neg     ax                      ; q
        neg     dx                      ; r
        jmp     %2
%endmacro

; PRLOOPCODE: the loop of '$' (h_print; in a checked build the routine
; prstr). It prints from EBX to the closing quote.
%macro  PRLOOPCODE 0
%%pr:   mov     al,[ebx]
        inc     ebx
        cmp     al,22h
%if CHECKED
        je      %%pr9
        test    al,al
        jz      e_dollar                ; a NUL first: Q
%else
        je      h_drop
%endif
        cmp     al,'/'
        jne     prput
        movzx   eax,byte [ebx]
        inc     ebx
        cmp     al,60h
        jb      %%pr0
        cmp     al,7Fh
        jb      pesc
%%pr0:  cmp     al,';'
        jne     %%pr1
        mov     al,13                   ; /; is CR LF
        CALLP   putc
        mov     al,10
%%pr1:  and     al,0BFh
prput:  CALLP   putc                    ; (/~ comes here with its 'H')
        jmp     %%pr
%if CHECKED
%%pr9:  ret
%endif
%endmacro

; PESCCODE: prstr (checked builds) and the escapes of '$'. (After the
; bodies of '[' and '`' in an unchecked build, so that h_print's loop
; reaches pesc; after the report in a checked one.)
%macro  PESCCODE 0
%if CHECKED
; prstr: print the string at EBX, to its closing quote, decoding '/' (this
; is '$', and the texts of the report). EBX is left past the quote. A NUL
; first is an error: Q.
prstr:  PRLOOPCODE
PRLOOP  equ     prstr                   ; (where the escapes go back to)
%else
PRLOOP  equ     h_print
%endif

; /~ ( row col addr -- ): the two cells under the string's address go.
; It comes before pesc: from there the short jumps reach h_print's loop.
; In a checked build the loop is the routine prstr: its return address
; goes, and hp1 calls it again afterwards. There each /~ first looks that
; its two cells are there, and is s if not, before it prints anything.
pat:
%if CHECKED
        pop     eax
        lea     eax,[esp+8]             ; ESP + 8 at the empty mark or above:
        cmp     eax,[V(v_dstop)]        ;   the row or the column isn't there
        jae     e_under
%endif
        call    pcsi
        pop     eax                     ; the column
        xchg    eax,[esp]               ; the row (the column waits)
        call    psgn1
        mov     al,';'
        CALLP   putc
        pop     eax
        call    psgn1
        mov     al,'H'
%if CHECKED
        CALLP   putc
        jmp     hp1
%else
        jmp     prput
%endif

; pesc: the escapes of '$'. EAX = the character after the '/', 60h to 7Eh,
; and EBX points past it. Each goes back into the loop (PRLOOP), but /~ has
; the stack to see to.
;    /a-/z   print the variable, as '#' does
;    /{      clear the screen, the cursor to the top left: ESC [ H ESC [ J
;    /}      clear from the cursor to the end of the line: ESC [ K
;    /|  /`  show the cursor, hide it: ESC [ ? 2 5 h, ESC [ ? 2 5 l
;    /~      ( row col -- ) the cursor to that row and column, from 0:
;            ESC [ row+1 ; col+1 H
pesc:   cmp     al,7Eh
        je      pat
        push    PRLOOP                  ; (the others return into the loop)
        cmp     al,7Bh
        jae     pcon
        cmp     al,60h
        je      phide
        mov     ax,[ARENA+LET-2*41h+eax*2]  ; a-z: the variable's cell (as in
        jmp     psgn                    ;   `lower`)
pcon:   mov     eax,[ptails-4*7Bh+eax*4] ; { | }
pseq:   push    eax                     ; ESC [ and then the bytes of EAX
        call    pcsi
        pop     eax
        jmp     pch
phide:  mov     eax,6C35323Fh           ; ? 2 5 l
        jmp     pseq
ptails: dd      4A5B1B48h               ; {  H ESC [ J
        dd      6835323Fh               ; |  ? 2 5 h
        dd      4Bh                     ; }  K
; pcsi: print ESC [. pch: print the bytes of EAX, from the low one up to the
; last that is not 0 (at least one). Both use EAX.
pcsi:   mov     eax,5B1Bh
pch:    CALLP   putc
        shr     eax,8
        jnz     pch
        ret
%endmacro

; =============================================================================
;  Punctuation handlers. PTAB holds one byte per character: its handler's
;  distance from hbase, so every handler starts in the 256 bytes from hbase
;  (PT checks it). Only the starts must be there: the last handler, '$',
;  runs on past the window, and '[', '`' (and '_' in a checked build, and
;  '/' in a checked or base one) are stubs that jump to their bodies after
;  it. Each handler starts
;  with EBX = TOS and EAX, ECX, EDX free, and ends with JMP EBP.
;  (Two other layouts were tried: handlers 2-aligned with the table holding
;  half the distance, which costs a NOP after every handler of odd length,
;  about 22 bytes; and the Z80's two 256-byte windows, whose dispatcher is 7
;  bytes longer and whose handlers must be in table order, which costs near
;  jumps.)
; =============================================================================
hbase:
%if FAST == 0                           ; (the fast build has its own: fs_)
; '\' ( flag -- ): true skips to the next ')' or ']' at this level; ')'
; drops the block start and enters a block written right after it (brkel),
; ']' returns (on into h_ret, and looks at nothing after it). No closer at
; all ends the program.
h_break:test    bx,bx
        pop     ebx
        jz      nx
        CALLP   skip
        test    al,al                   ; skip returns 0 for ')'
        jz      brkel
%endif

; ']' returns: pop an address and jump to it.
h_ret:  mov     esi,[edi]
rdrop:  scasd                           ; drop the return stack's top
nx:     jmp     ebp

%if FAST == 0
; ')' ( flag -- ): true jumps back to the block start (and keeps it), and
; never looks ahead; false drops it, skips the elses after it (clse) and
; carries on. The loop-back looks at the break key.
h_close:test    bx,bx
        pop     ebx
        jz      clse
        mov     esi,[edi]
        jmp     rpoll

; '(' ( flag -- ): true pushes the block start and enters; false skips to
; the matching ')', and runs the else if one follows (opf).
h_open: test    bx,bx
        pop     ebx
        jz      opf
.t:     mov     edx,esi
        jmp     rpush
%endif

; '{' TOS to the return stack, '}' back.
h_tor:  mov     edx,ebx
        pop     ebx
        jmp     rpush
h_fromr:push    ebx
        mov     ebx,[edi]
        jmp     rdrop

; '@' fetches a cell.
h_fetch:mov     bx,[ebx]
        jmp     ebp

; ---- arithmetic and logic: ( NOS TOS -- result ) ---------------------------
h_sub:  neg     bx                      ; a - b = a + (-b): on into '+'
h_add:  pop     edx
        add     bx,dx
        jmp     ebp

h_and:  pop     edx
        and     bx,dx
        jmp     ebp
h_or:   pop     edx
        or      bx,dx
        jmp     ebp
; '^' ( n addr -- new ): add n to the cell at addr, store the sum there and
; leave it. It wraps at 16 bits, as '+' does. The checked build tests the
; address as '!' does, before anything comes off the stack.
h_upd:
%if CHECKED
        call    chkst2
%endif
        pop     edx
        add     [ebx],dx
        mov     bx,[ebx]
        jmp     ebp
h_neg:  neg     bx                      ; '~'
        jmp     ebp
h_mul:  pop     edx
        imul    bx,dx                   ; the low 16 bits, signed or not
        jmp     ebp

; Signed compares. '<' swaps the two cells and is then '>': a > b is b < a.
; Flipping both sign bits turns the signed compare into an unsigned one, and
; SBB turns the carry into -1 or 0 with no branch.
h_lt:   xchg    ebx,[esp]
h_gt:   pop     edx                     ; DX = a, BX = b
        xor     bh,80h
        xor     dh,80h
        cmp     bx,dx                   ; carry if b < a
tf:     sbb     bx,bx
        jmp     ebp
h_eq:   pop     edx
        sub     bx,dx
        cmp     bx,1                    ; carry only if a - b = 0
        jmp     tf


%if CHECKED || QK
h_div:  jmp     div1                    ; ('/': its body is after the window)
%else
h_div:  DIVCODE
%endif

; ---- stack and storage -----------------------------------------------------
h_dup:  push    ebx
        jmp     ebp
h_swap: xchg    ebx,[esp]
        jmp     ebp

; (The checked build tests the address before it takes the value off the
; stack, so that the report shows both.)
h_cstore:
%if CHECKED
        call    chkst1
%endif
        pop     edx
        mov     [ebx],dl
        jmp     short h_drop
h_store:
%if CHECKED
        call    chkst2
%endif
        pop     edx
        mov     [ebx],dx
h_drop: pop     ebx
        jmp     ebp

; ---- console ---------------------------------------------------------------
; '"' pushes the address of the text after it and skips the string.
h_str:  push    ebx
        mov     ebx,esi
        call    skipstr
%if CHECKED
        test    al,al                   ; 0: the text ran out first
        jz      e_quote
%endif
        jmp     ebp

; "'" emits the low byte; '#' prints TOS as a signed number.
h_emit: mov     al,bl
        CALLP   putc
        jmp     h_drop
h_num:  mov     eax,ebx
        call    psgn
        jmp     h_drop

; ',' fetches a byte. It shares the end of '?'.
h_cfetch:mov    al,[ebx]
kt3:    mov     bl,al
        mov     bh,0
        jmp     ebp


; '[' and '`' (and '_' in a checked build): their bodies are after '$',
; the last handler, outside the window.
h_def:  jmp     short def1
h_grave:jmp     short grave1
%if CHECKED
h_alloc:jmp     short alloc1
%else
h_alloc:ALLOCCODE
%endif

; '?' ( n -- c ) or ( -n -- addr )
;   n > 0: wait about n ms for a key; 0 if none came
;   n = 0: wait for a key (and run [3 while none comes, if it is set)
;   n < 0: read a line of at most -n characters (127 at most), with echo
; (Both are after the window: keyn and line.)
h_key:  test    bh,bh
        js      line
        jmp     keyn

; '$' prints the string at TOS, decoding escapes: '/' plus a character from
; 60h to 7Eh is one of the escapes at pesc; '/;' prints CR LF; '/' plus any
; other character clears that character's bit 6 (/M is CR, /? is DEL's '?';
; '/' and '"' have no bit 6, so // and /" give themselves). EBX itself steps
; along the string. It is the last handler: it runs on past the window.
%if CHECKED
; (The checked build has the loop as a routine, prstr, which the report's
; texts use too. The address is kept at V_STR meanwhile, for a Q report: it
; shows the stack as before the '$'. /~ comes back to hp1.)
h_print:mov     [V(v_str)],ebx
hp1:    call    prstr
        jmp     h_drop
%else
h_print:PRLOOPCODE
%endif


; '[' followed by a letter stores the body's address in that letter's cell:
; uppercase is a word, lowercase a variable. Followed by a digit 0-3 it
; stores it in that event's cell, and followed by a space it pushes it
; instead (evdef). Either way it then skips to the matching ']'.
def1:   xor     eax,eax
        lodsb
        sub     al,'A'                  ; a letter gives 0-25 or 32-57:
        mov     edx,eax                 ;   lowercase lands 64 bytes up
        and     al,0DFh                 ; (fold case)
        cmp     al,26
        jae     .nl
        mov     [ARENA+LET+edx*2],si
        jmp     short .sk
.nl:    jmp     evdef                   ; (not a letter: see evdef)
.sk:
%if CHECKED
        dec     esi                     ; back onto the letter: skip finds its
%endif                                  ;   opener, '[', just before it
skipo:  CALLP   skip
        jmp     ebp

%if CHECKED
        ALLOCCODE
%endif

; ---- machine code: the grave -----------------------------------------------
; '`' plus a hex digit loads bytes: ( addr -- addr' ). Pairs of hex digits
; are stored from addr until a non-hex character; then a RET (C3h) is
; written and its address is left. An odd last digit is consumed and its
; byte is overwritten by the RET. (Never range-checked: the spec says so.)
; '`' plus anything else calls the machine code at TOS: ( addr -- ).
;
; The machine-code contract: the code is entered by CALL, with the return
; address at [ESP] and the data stack above it: [ESP+4] is the top cell
; (the one under the address, which was consumed), [ESP+8] the next, one
; dword per cell, the cell in the low word. EBX holds the code's own
; address (ARENA + addr), and its high word is the arena's (0041h): a
; B8Script address a is the byte at ARENA + a. The code may push and pop
; dwords, and may change EAX, EBX, ECX, EDX and the flags; it must keep
; ESI, EDI and EBP, leave the direction flag clear, and return with RET
; (C3h, which the loader writes). On return the dword on top of the stack
; becomes TOS. Only the low word of each cell counts: the interpreter puts
; the arena's high word back into every cell on the stack.
grave1: CALLP   hexc
        jnc     .ex
.hx1:   mov     [ebx],al                ; the high digit goes in first ...
        CALLP   hexc
        jnc     .hx2                    ; odd digit: consumed, and the RET
        shl     byte [ebx],4            ;   overwrites it
        or      [ebx],al                ; ... and the low one joins it
        inc     ebx
        CALLP   hexc
        jc      .hx1
.hx2:   mov     byte [ebx],0C3h
        jmp     ebp
.ex:    call    ebx
        mov     eax,esp                 ; (the stack holds one cell at least,
.ex1:   mov     word [eax+2],ARENA>>16  ;   the one that stands for TOS)
        add     eax,4
        cmp     eax,[V(v_dstop)]
        jb      .ex1
        pop     ebx
        jmp     ebp

%if CHECKED=0
        PESCCODE
%endif

%if CHECKED || QK
div1:   DIVCODE
%endif

; ---- Speed-ups (base builds) ---------------------------------------------
; base takes what pays on x86 of the Z80's base: the skip cache and the
; faster skip (at skip), '/' by a power of two as shifts (DIVQ), and in the
; unchecked build a variable then '@', '!' or '^' in one step (here). The Z80's
; '*' in 8 rounds has nothing to do here: x86 has IMUL. Nor has its true
; ')': this ')' reads the block start where it is in every build.
%if SBASEU
; a-z, in the unchecked base build: a variable followed by '@', '!' or '^'
; is fetched, stored or added to in the same step (x@ is the commonest pair in most
; programs). (A checked build checks the stacks between the two, so it keeps
; them apart.)
lower:  lea     edx,[ARENA+LET+eax*2]   ; EDX -> the cell
        mov     al,[esi]
        cmp     al,'@'
        je      .lw1
        cmp     al,'!'
        je      .lw2
        cmp     al,'^'
        je      .lw3
        push    ebx                     ; none of them: push the cell's address
        mov     ebx,edx
        jmp     ebp
.lw3:   inc     esi                     ; x^: the cell + TOS, into both
        add     [edx],bx
        mov     bx,[edx]
        jmp     ebp
.lw1:   inc     esi                     ; x@: TOS = the cell's value
        push    ebx
        mov     bx,[edx]
        jmp     ebp
.lw2:   inc     esi                     ; x!: the cell = TOS, and NOS comes up
        mov     [edx],bx
        pop     ebx
        jmp     ebp
%endif

; =============================================================================
;  Checked build: the checks and the error report (here, so that the
;  handlers' bodies above reach the error entries with short jumps)
; =============================================================================
%if CHECKED
e_zero: mov     al,'Z'                  ; dividing by zero
        jmp     error
e_heap: mov     al,'H'                  ; the heap
        jmp     error

; chkst1, chkst2: stop with O unless the 1 or 2 bytes at TOS are in the
; program's space: from the letter page up to the heap limit. Memory above
; the heap top but below the limit is the program's own: Tiny BASIC keeps
; its lines there.
chkst2: mov     eax,ebx
        sub     ax,LET
        cmp     ax,LIMIT-LET-1
        jmp     short chs1
chkst1: mov     eax,ebx
        sub     ax,LET
        cmp     ax,LIMIT-LET
chs1:   jae     e_store
        ret

; chkstk: both stacks are checked once per character, not in every handler.
; A character can pop a cell or two too many, or push one too many, before
; it is seen here: the data stack has the caller's frame above it and the
; thread's stack below, and the return stack has the image's spare space on
; both sides.
chkstk: lea     eax,[esp+4]
        sub     eax,[V(v_dstop)]        ; minus 4 x the depth
        jg      e_under
        cmp     eax,-4*DSMAX
        jl      e_over
        cmp     di,RSTOP & 0FFFFh       ; (the return stack is in one 64K: only
        ja      e_rund                  ;   the low word changes)
        cmp     di,(RSTOP-4*RSMAX) & 0FFFFh
        jb      e_rover
        ret
e_under:mov     esp,[V(v_dstop)]        ; data stack underflow: it counts as
        mov     al,'s'                  ;   empty
        jmp     short error
e_rund: mov     edi,RSTOP               ; return stack underflow: the same.
        or      esi,ARENA               ;   (A ']' or ')' may have taken an IP
        mov     al,'r'                  ;   of 0 from below the stack: keep the
                                        ;   place readable)
        jmp     short errp
e_rover:mov     al,'R'
        jmp     short errp
e_over: mov     al,'S'
        jmp     short errp
e_break:mov     al,'B'                  ; Ctrl-C (inside pollk or getk)
        jmp     short errp
e_store:mov     al,'O'                  ; a store outside the program's space
        jmp     short errp
; e_dollar: '$' ran into a NUL: Q, with the string's address TOS again. But
; if its /~ escapes took cells that weren't there, that is s (as the next
; character's check would have said).
e_dollar:pop    edx                     ; prstr's return address
        cmp     esp,[V(v_dstop)]        ; (ESP = v_dstop: the cell that stands
        jae     e_under                 ;   for TOS was taken too)
        mov     ebx,[V(v_str)]
        mov     al,'Q'
        jmp     short error
; errp: an error found inside a routine: drop its return address first.
errp:   pop     edx
        jmp     short error
e_quote:mov     esi,ebx                 ; an unclosed string: its address, one
        mov     al,'Q'                  ;   past the quote, is the place
        jmp     short error
e_brack:mov     al,'W'                  ; bad character after [

; error: AL = the letter, ESI = one past the place, EBX = TOS, and both
; stacks as the report is to show them. With [0 set, the error is not B and
; its place is not in [0's own text (from the body's first character up to
; the byte after its ']', which skip finds again, as '[' found it), [0 runs
; instead: both stacks are cleared, the place and the letter are pushed,
; and only the end stub is on the return stack.
error:  cmp     al,'B'
        je      erep                    ; Ctrl-C is not an error [0 handles
        movzx   edx,word [ARENA+EV0]
        test    edx,edx
        jz      erep                    ; no [0
        push    eax
        push    esi
        lea     esi,[ARENA+edx-1]       ; skip from the digit, as '[' did
        CALLP   skip
        mov     ecx,esi                 ; ECX = just past [0's ']'
        pop     esi
        pop     eax
        movzx   edx,word [ARENA+EV0]    ; EDX = the body
        sub     ecx,edx                 ; CX = the end - the body
        push    esi
        dec     esi
        sub     esi,edx                 ; SI = the place - the body
        cmp     si,cx
        pop     esi
        jb      erep                    ; in its own text: the report
        mov     esp,[V(v_dstop)]        ; both stacks cleared
        mov     edi,RSTOP-4
        mov     dword [edi],evste
        dec     esi
        mov     ebx,ARENA
        mov     bx,si
        push    ebx                     ; (the cell an empty stack holds)
        push    ebx                     ; the place,
        mov     bl,al                   ;   and the letter on top
        mov     bh,0
        lea     esi,[ARENA+edx]         ; the IP: the body
        jmp     ebp

; erep: the report, then the end ([2, if set). The report is:
;
;   Err X @ line,col
;   D:n: the top 8 cells at most, bottom to top
;   R:n
;
; It goes to the standard error handle. (The letter is written into the
; text of the first line. The texts end at a quote; prstr prints them, and
; their CR LF are the bytes themselves.)
erep:   push    ebx                     ; now the whole data stack is in memory
        mov     [erlet],al
        push    -12                     ; STD_ERROR_HANDLE
        call    [V(iat_GetStdHandle)]
        mov     [V(v_outh)],eax
        CALLP   pmsg
        db      13,10,'Err '
erlet:  db      'X @ ',22h
        dec     esi                     ; ESI = the place
        ; The line and column. A place below the program is in the line
        ; buffer: line 0. Otherwise count the LFs from the program's start;
        ; ECX = the line's number, EDX = where it starts.
        xor     ecx,ecx
        mov     edx,ARENA+LINEBUF
        cmp     si,PROG
        jb      .er3
        mov     dx,PROG
        mov     eax,edx
.er1:   inc     ecx                     ; a new line starts at EAX
        mov     edx,eax
.er2:   cmp     eax,esi
        jae     .er3                    ; reached the place
        inc     eax
        cmp     byte [eax-1],10
        jne     .er2
        jmp     .er1
.er3:   push    edx
        xchg    eax,ecx
        CALLP   pdec                    ; the line
        mov     al,','
        CALLP   putc
        pop     edx
        mov     eax,esi
        sub     eax,edx
        movzx   eax,ax
        inc     eax
        CALLP   pdec                    ; the column
        ; D:n: the top 8 cells at most, bottom to top
        ; R:n
        ; The depth is 1 less than the dwords down to V_DSTOP (the cell
        ; that stands for TOS when the stack is empty).
        CALLP   pmsg
        db      13,10,'D:',22h
        mov     eax,[V(v_dstop)]
        sub     eax,esp
        shr     eax,2
        dec     eax
        push    eax
        CALLP   pdec                    ; the depth
        mov     al,':'
        CALLP   putc
        pop     ecx
        cmp     ecx,9
        jb      .ps1
        CALLP   pmsg
        db      ' ...',22h
        push    8
        pop     ecx
.ps1:   jecxz   .ps3                    ; ECX = the number of cells to show
.ps2:   mov     al,' '
        CALLP   putc
        mov     eax,[esp+ecx*4-4]
        push    ecx
        call    psgn
        pop     ecx
        loop    .ps2
.ps3:   CALLP   pmsg
        db      13,10,'R:',22h
        mov     eax,RSTOP
        sub     eax,edi
        shr     eax,2
        CALLP   pdec
        CALLP   pmsg
        db      13,10,22h
 %if EDITOR
        jmp     evbad                   ; ([2, then) back to the editor, stacks
 %else                                  ;   cleared
        jmp     evend                   ; ([2, then) the end
 %endif
%endif


%if CHECKED
        PESCCODE
%endif

; psgn: print the low word of EAX as a signed number (psgn1: of EAX + 1).
; pdec: print EAX unsigned, by recursion on EAX / 10 (the stack holds the
; digits). All use EAX, ECX and EDX.
psgn1:  inc     eax
psgn:   cwde
        test    eax,eax
        jns     pdec
        push    eax
        mov     al,'-'
        CALLP   putc
        pop     eax
        neg     eax
pdec:   xor     edx,edx
        push    10
        pop     ecx
        div     ecx
        push    edx
        test    eax,eax
        jz      .pd1
        call    pdec
.pd1:   pop     eax
        add     al,'0'                  ; (on into putc)

; =============================================================================
;  Console layer
;
;  putc prints AL. waitk is the host's key routine: it waits up to EAX ms
;  (0: just a look; -1: for ever) for a key, and returns it in AL with the
;  zero flag clear, or AL = 0 with the zero flag set if none came. Both keep
;  every register but EAX (putc keeps EAX too).
;
;  A running program reads the keyboard only through getk and pollk, which
;  between them give the break key its rules:
;    - Ctrl-C stops the program. Only the console's: when the input is a
;      file or a pipe, getk gives its bytes as data, 03h too, and the
;      break check, which only looks, never reads it;
;    - any other key that the break check reads is held at HELD for the
;      next '?', and a newer one takes its place;
;    - '?' (getk) takes the held key first;
;    - with [1 set, Ctrl-C runs it (evbrk), but two within about 250 ms
;      still stop the program.
;  Both are called straight from a handler (or from rpoll), never from a
;  routine under one: the checked build's report counts on finding one
;  return address above the data stack, and evbrk looks at that address.
; =============================================================================

; putc: WriteFile to the output handle (standard output; the checked
; report switches it to standard error), one byte. PUSHAD saves everything;
; the byte is AL in the saved EAX, and the count goes in the slot of the
; saved ESP, which POPAD ignores.
putc:   pushad
        lea     ecx,[esp+12]
        lea     edx,[esp+28]
        push    0                       ; lpOverlapped
        push    ecx                     ; lpNumberOfBytesWritten
        push    1
        push    edx
        push    dword [V(v_outh)]
        call    [V(iat_WriteFile)]
        popad
        ret

; waitk. At a console: a wait on the input handle for the time (EAX: 0
; just looks, -1 is INFINITE), then ReadConsoleInputA for one event. The
; wait is WaitForMultipleObjects, on v_hin alone or on v_hin and v_htm,
; which follow each other. A timed wait (1 ms or more) sets the
; high-resolution timer once for the whole time and waits for the input or
; the timer, with no time of its own; without the timer it is a plain wait
; on the input for the time, which starts again with its whole time after
; each event passed over. Only key-down events count: their character,
; or for the left and right arrow keys (virtual keys 25h and 27h, which
; have none) 1Ch and 1Eh, which the editor takes for them (a typed ^B or ^F
; does nothing there). Anything else is passed over.
; Input that is not a console (a pipe or a file) is read a byte at a time
; with ReadFile, and only by a wait that is not just a look (a look would
; eat the input). The byte is read into a zero cell on the stack, so the
; end of the input (no byte) and a 00h byte both give 0, and either is the
; end for good: the input handle becomes 0, which is no handle, so every
; ReadFile after it fails and reads nothing. Then none comes: AL = 0 and
; the zero flag set, as for a wait that times out.
waitk:  pushad
        xchg    eax,ebx                 ; EBX = the time
        push    1
        pop     esi                     ; ESI = the handles: the input
        mov     edi,[V(v_htm)]          ; the timer, if there is one
        lea     eax,[ebx-1]
        cmp     eax,7FFFFFFEh
        jae     .wk1                    ; 1 ms or more, and not INFINITE,
        test    edi,edi                 ;   uses it
        jz      .wk1
        imul    eax,ebx,-10000          ; relative, in 100 ns units
        cdq
        push    edx
        push    eax                     ; the due time, 64 bits
        mov     ecx,esp
        xor     edx,edx
        push    edx                     ; fResume
        push    edx                     ; lpArgToCompletionRoutine
        push    edx                     ; pfnCompletionRoutine
        push    edx                     ; lPeriod
        push    ecx                     ; lpDueTime
        push    edi
        call    [V(iat_SetWaitableTimer)]
        pop     eax
        pop     eax
        inc     esi                     ; the input and the timer,
        or      ebx,-1                  ;   INFINITE: the timer ends it
.wk1:   cmp     byte [V(v_iscon)],0
        je      .wk6
        push    ebx                     ; the time
        push    0                       ; any one of them
        lea     eax,[V(v_hin)]
        push    eax
        push    esi
        call    [V(iat_WaitForMultipleObjects)]
        test    eax,eax
        jnz     .wk8                    ; the timer, or WAIT_TIMEOUT: no key
        lea     eax,[V(v_cnt)]
        push    eax
        push    1
        lea     eax,[V(v_rec)]
        push    eax
        push    dword [V(v_hin)]
        call    [V(iat_ReadConsoleInputA)]
        cmp     byte [V(v_rec)],1       ; KEY_EVENT
        jne     .wk1
        cmp     byte [V(v_rec)+4],0     ; bKeyDown
        je      .wk1
        mov     al,[V(v_rec)+14]        ; uChar.AsciiChar
        test    al,al
        jnz     .wk9
        mov     al,[V(v_rec)+10]        ; wVirtualKeyCode
        sub     al,25h                  ; VK_LEFT 0, VK_RIGHT 2
        test    al,0FDh
        jnz     .wk1                    ; anything else: passed over
        add     al,1Ch                  ; 1Ch, 1Eh
        jmp     .wk9
.wk6:   test    ebx,ebx                 ; not a console: a look finds nothing
        jz      .wk8
        push    0                       ; the cell the byte is read into
        mov     eax,esp
        push    0                       ; lpOverlapped
        lea     ecx,[V(v_cnt)]
        push    ecx
        push    1
        push    eax
        push    dword [V(v_hin)]
        call    [V(iat_ReadFile)]
        pop     eax                     ; the byte, or 0 if none came
        test    eax,eax
        jnz     .wk9
        mov     [V(v_hin)],eax          ; a 00h or the end: the end for good
.wk8:   xor     eax,eax
.wk9:   mov     [esp+28],eax            ; (POPAD gives it back in EAX)
        popad
        test    al,al
        ret

; keyn: '?' with n >= 0 (h_key): getk waits up to n ms, or for ever. n?
; (n > 0) leaves ( key rest ): the key, or 0, and the ms that were left of
; n, by the performance counter (qpc) from before the wait to after it;
; 0 when no key came, or when the input is not a console (every byte comes
; at once). The start goes in v_q0, not on the stack, so that a Ctrl-C (ctlc,
; evbrk) finds the stack as it was at the '?'. 0? leaves the key alone. But
; 0? with [3 set, at a console, waits 1 ms at a time: if no key came, the
; '?' is left, with its 0 on the stack, to run again when [3's body returns.
keyn:   movzx   ecx,bx                  ; the wait in ms (0: for ever)
        jecxz   .kn1
        call    qpc
        mov     [v_q0],eax              ; the time at the start
        mov     [v_q0+4],edx
        call    getk                    ; (keeps ECX: n)
        mov     bl,al                   ; (EBX's high word is the arena's,
        mov     bh,0                    ;   as a cell's must be)
        push    ebx                     ; the key, or 0, under the rest
        jz      .kn3                    ; none came: none left
        cmp     byte [V(v_iscon)],0
        je      .kn3                    ; not a console: none left
        call    qpc
        sub     eax,[v_q0]
        sbb     edx,[v_q0+4]            ; the counts that went by
        cmp     edx,[v_qms]
        jae     .kn3                    ; (more than 2^32 ms: all of it)
        div     dword [v_qms]           ; EAX: the ms that went by
        sub     ecx,eax
        jnc     .kn4
.kn3:   xor     ecx,ecx
.kn4:   mov     bx,cx                   ; (EBX's high word stays the arena's)
        jmp     ebp
.kn0:   call    getk
        jmp     kt3
.kn1:   cmp     byte [ARENA+EV3+1],0
        je      .kn0                    ; no [3
        cmp     byte [V(v_iscon)],0
        je      .kn0                    ; not a console: nothing to wait for
        inc     ecx                     ; 1 ms
        call    getk
        jnz     kt3                     ; a key
        dec     esi                     ; none: back on the '?' (TOS is its 0)
        mov     edx,ARENA+EV3
        mov     eax,evsti
        jmp     evcall

; qpc: the performance counter in EDX:EAX. Keeps ECX.
qpc:    push    ecx
        push    eax
        push    eax                     ; the 64-bit count is read into these
        push    esp
        call    [iat_QueryPerformanceCounter]
        pop     eax
        pop     edx
        pop     ecx
        ret

; getk: a key for '?', waiting up to ECX ms (0: for ever); or AL = 0 and
; the zero flag if none came. A held key goes first, and is taken out.
; Keeps ECX and EDX.
getk:   xor     eax,eax
        xchg    al,[ARENA+HELD]
        test    al,al
        jnz     gk9
        mov     eax,ecx
        test    eax,eax
        jnz     .gk1
        dec     eax                     ; (-1: INFINITE)
.gk1:   CALLP   waitk
        jz      gk9                     ; none: a timeout, or the input's end
        cmp     byte [V(v_iscon)],0
        jne     pk1                     ; from the console: Ctrl-C? If not,
        test    al,al                   ;   that is the key. From a file or a
gk9:    ret                             ;   pipe every byte is data, 03h too
; pollk: the break check (see rpoll).
pollk:  xor     eax,eax
        CALLP   waitk
        jz      gk9                     ; no key
        mov     [ARENA+HELD],al         ; held for the next '?'
pk1:    cmp     al,3
        jne     gk9
; ctlc: Ctrl-C has been read. If [1 is not set, that is the end. If it is,
; wait about 250 ms for one more key: a second Ctrl-C is the end too; any
; other key is held (the newest wins). Then [1 runs (evbrk, which follows).
ctlc:   cmp     byte [ARENA+EV1+1],0
.ct0:   jz      brk
        xor     eax,eax
        mov     al,250
        CALLP   waitk
        cmp     al,3
        je      .ct0                    ; (the zero flag takes the JZ there)
        mov     [ARENA+HELD],al         ; the second key is held; with none,
                                        ;   the Ctrl-C a poll held goes
; evbrk: Ctrl-C with [1 set (ctlc falls in here). On the stack: where pollk
; or getk was called from. From the poll (rpnx) the program carries on at
; the IP when the body returns; from '?' the '?' runs again, with its count.
evbrk:  pop     eax
        cmp     eax,rpnx
        je      .eb2                    ; the poll
        dec     esi                     ; '?': back on it
        cmp     eax,line.lnr
        jne     .eb2
        mov     ebx,[V(v_qtos)]         ; n~?: its count, as it was
.eb2:   mov     edx,ARENA+EV1
        mov     eax,evstb
; evcall: run the body of the event whose cell is at EDX (it is set), and
; come back to ESI, through the stub at EAX. TOS is kept.
evcall: sub     edi,12
        mov     [edi+8],esi             ; where to carry on,
        movzx   esi,word [edx]
        or      esi,ARENA
        mov     [edi+4],esi             ; the body, to put back,
        mov     [edi],eax               ; and the stub, on top
        mov     word [edx],0            ; the cell is clear while it runs
        jmp     ebp

%if CHECKED=0
 %if EDITOR
brk     equ     evbad                   ; the editor: [2, then back to the
                                        ;   editor, both stacks cleared
 %else
brk     equ     evend                   ; the runner stops without a word
                                        ;   (after [2)
 %endif
%else
brk     equ     e_break                 ; the checked build reports B (then [2)
%endif

; =============================================================================
;  Events
;
;    [d body]  gives the body to event d, 0-3 (def1); [d] clears it. [4 to
;              [9: the checked build stops with W, the unchecked one takes
;              them as '[ '.
;    [0 error  checked builds (error): both stacks are cleared, ( addr code
;              -- ) is pushed, and its ']' ends the program (running [2).
;              Not for B. It stays set, but an error in its own text, from
;              its first character up to its ']', is reported as usual.
;    [1 break  Ctrl-C, at the break poll or while '?' waits, after the wait
;              for a second key (ctlc, evbrk). Its ']' takes a flag: 0 ends
;              the program (running [2), else it carries on.
;    [2 end    every ending (evend): the NUL, '\' with no closer, a stop by
;              Ctrl-C or an error (after its report). Both stacks are
;              cleared first, and so are [1 and [2 (evfire). Its ']' ends
;              the program.
;    [3 idle   0? at a console, while no key comes (keyn). Its ']' goes back
;              to the '?'. (Input that is not a console is never waited
;              for: 0? reads a byte, or 0 at its end.)
;
;  While [1 or [3 runs its own cell is clear: the event behaves as unset,
;  and the cell is put back when the body returns. A body is called with
;  three entries on the return stack (evcall): where to carry on, the body
;  (to put back), and a stub, one of three NUL bytes in the code. Its ']'
;  returns to the stub; the inner loop reads the NUL and goes to endprog, as
;  for any NUL, and endprog tells the stubs apart by the IP. [0 and [2 have
;  only the end stub on the return stack: they never come back.
;
;  A body runs between commands: at the break poll, at an ending, or after a
;  '?' has been left, with the IP back on the '?' and its count back on the
;  stack, so that it runs again when the body returns.
;
;  The stubs share a page, as on the other CPUs (the build fails here if
;  they don't), though endprog compares the whole address.
; =============================================================================
evstb:  db      0                       ; a break body returns here,
evsti:  db      0                       ;   an idle body here,
evste:  db      0                       ;   and an error or end body here
        times   -(((evstb-tstart)>>8) != ((evste-tstart)>>8)) db 0
evcell: db      EV0-LET, EV1-LET, EV2-LET, EV3-LET  ; (for evdef)

; evdef: '[' and not a letter (from def1; EDX = the character - 'A'). A
; digit 0-3 is an event: its cell gets the body's address, or 0 for '[d]',
; with nothing in it. A space (or, in the unchecked build, anything else)
; is an anonymous block: its address is pushed. The checked build stops on
; anything else with W.
evdef:  lea     ecx,[edx+'A'-'0']       ; a digit gives 0-9
        cmp     cl,4
        jb      .ed1
%if CHECKED
        cmp     dl,' '-'A'
        jne     e_brack                 ; anything but a letter, 0-3 or a space
%endif
        push    ebx                     ; an anonymous block: its address
        mov     ebx,esi
        jmp     def1.sk
.ed1:   movzx   ecx,cl
        movzx   ecx,byte [evcell+ecx]   ; the event's cell
        mov     eax,esi                 ; the body,
        cmp     byte [esi],']'
        jne     .ed2
        xor     eax,eax                 ;   or 0 for an empty one
.ed2:   mov     [ARENA+LET+ecx],ax
        jmp     def1.sk

; endprog: the inner loop read a NUL. At one of the three stubs it is an
; event body returning (evstub); anywhere else the program has ended
; (EVNUL, which runs [2 first). In the checked build an IP of 0001h means
; the NUL at 0000h, where every undefined word's cell points: U, with the
; call undone, so the place is the call itself.
endprog:lea     eax,[esi-(evstb+1)]
        cmp     eax,2
%if CHECKED
        jbe     evstub
        cmp     si,1                    ; (ESI is in the arena)
        jne     EVNUL
        mov     esi,[edi]
        scasd
        mov     al,'U'
        jmp     error
%else
        ja      EVNUL
%endif

; evstub: a body has returned to a stub. EAX = 0 (break), 1 (idle) or 2
; (end). On the return stack: the body, to put back in its cell, and then
; where to carry on.
evstub: cmp     al,2
        je      EVNUL                   ; the end stub: the program has ended
        mov     ecx,[edi]               ; the body,
        mov     esi,[edi+4]             ;   and where to carry on
        add     edi,8
        test    al,al
        jnz     .es1
        mov     [ARENA+EV1],cx          ; break: [1 is put back, and its flag
        test    bx,bx                   ;   taken: 0 is the end
        pop     ebx
        jz      EVNUL
        jmp     ebp
.es1:   mov     [ARENA+EV3],cx          ; idle: [3 is put back, and the '?'
        jmp     ebp                     ;   runs again

; The endings. Each runs [2 first if it is set (evfire), and goes on where
; the build goes at the end once [2 is clear: the runner leaves (exit). The
; editor goes back to its loop: through edend after an end (TOS joins the
; stack), skend after an end inside skip (its return address goes), and
; edit0 once there has been an error or a break in this run (V_EVBAD),
; which clears both stacks and shows the cursor.
%if EDITOR
evbad:  mov     byte [V(v_evbad)],1     ; an error or a break (error, brk)
evnul:  mov     eax,edend               ; an end: the NUL, a stub (endprog)
        jmp     short evend
evskp:  mov     eax,skend               ; an end inside skip (SKEND)
evend:  cmp     byte [V(v_evbad)],0
        je      .ee1
        mov     eax,edit0
.ee1:   cmp     byte [ARENA+EV2+1],0
        jne     evfire
        jmp     eax
EVNUL   equ     evnul
SKEND   equ     evskp
%else
evend:  cmp     byte [ARENA+EV2+1],0
        je      exit
EVNUL   equ     evend
SKEND   equ     evend
%endif
; evfire: run [2. [1 and [2 are cleared first, so that a Ctrl-C during it
; stops at once, and so are both stacks.
evfire: movzx   esi,word [ARENA+EV2]
        or      esi,ARENA               ; the IP: the body
        xor     eax,eax
        mov     [ARENA+EV1],eax         ; [1 and [2
        mov     esp,[V(v_dstop)]
        mov     ebx,esi                 ; (no TOS, but a cell in the arena)
        mov     edi,RSTOP-4             ; only the end stub on the return
        mov     dword [edi],evste       ;   stack
%if CHECKED
        push    -11                     ; STD_OUTPUT_HANDLE: after a report,
        call    [V(iat_GetStdHandle)]   ;   back to standard output
        mov     [V(v_outh)],eax
%endif
        jmp     ebp

; exit: put the console's input mode back as it was, and leave.
exit:   push    dword [V(v_mode)]
        push    dword [V(v_hin)]
        call    [V(iat_SetConsoleMode)]
        push    0
        call    [V(iat_ExitProcess)]

; skipstr: IP is inside a string; step past its closing quote. '/' escapes
; the next character, so '/"' does not end it. Leaves AL = 22h.
%if CHECKED=0
ss0:    inc     esi
skipstr:lodsb
        cmp     al,'/'
        je      ss0
        cmp     al,22h
        jne     skipstr
        ret
%else
; The checked build never steps over a NUL: if the text runs out first it
; returns AL = 0 with the IP on the NUL.
skipstr:mov     al,[esi]
        test    al,al
        jz      .ss9
        inc     esi
        cmp     al,22h
        je      .ss9
        cmp     al,'/'
        jne     skipstr
        mov     al,[esi]                ; the escaped character
        test    al,al
        jz      .ss9
        inc     esi
        jmp     skipstr
.ss9:   ret
%endif

; skip: read past text to the closer at this level, and return AL = 0 if it
; was ')' and 2 if it was ']'. Brackets of both kinds count together;
; strings are stepped over whole. A NUL first ends the program (for '\' with
; no closer; anything else that runs into the NUL had unbalanced brackets
; anyway). ECX counts the open levels, from 1 for the one we are in.
;
; The checked build also looks at the character the skip was started by,
; which is always the one just before where it starts: '(' must end at ')',
; '[' at ']', and neither may run into the NUL (N); a string with no closing
; quote counts as running into it. '\' takes either closer. V_SKAT keeps the
; place where the skip started, for the report.
%if QK == 0
skip:
%if CHECKED
        mov     [V(v_skat)],esi
        mov     ah,[esi-1]              ; AH = the opener: ( [ or backslash
%endif
        xor     ecx,ecx
.sk3:   inc     ecx                     ; an opener: one deeper
.sk1:
%if CHECKED
        mov     al,[esi]
        test    al,al
        jz      .sk6                    ; (the IP stays on the NUL)
        inc     esi
%else
        lodsb
        test    al,al
        jz      SKEND                   ; (the end of the program)
%endif
        cmp     al,22h
        jne     .sk2
        call    skipstr                 ; leaves AL = 22h, which matches
.sk2:   sub     al,'('                  ;   nothing below (or 0: then the
        jz      .sk3                    ;   NUL is read next)
        dec     al                      ; ')'
        jz      .sk4
        sub     al,'['-')'
        jz      .sk3
        cmp     al,']'-'['
        jne     .sk1
.sk4:   dec     ecx
        jnz     .sk1
%if CHECKED
        xor     ah,al                   ; the closer at this level: 0 or 2. Bit
        and     ah,6                    ;   1 of the opener is 0 for '(' and 1
        cmp     ah,2                    ;   for '[', and only the backslash has
        je      .sk7                    ;   bit 2: so this is 2 for the wrong
                                        ;   closer, and only then
        ret
.sk6:   test    ah,4                    ; the text ran out:
        jnz     SKEND                   ;   '\' with no closer ends the program
.sk7:   mov     esi,[V(v_skat)]         ; N. The place is the opener
        mov     al,'N'
        jmp     errp                    ; (errp drops skip's return address)
%else
        ret
%endif
%else
; The skip cache (base). Nearly every skip is one that has happened before
; (a loop skips the same false block on every pass), so the first scan from
; each place is remembered: 64 entries of {start, end} at skc, found by the
; start's low 6 bits. Only skips that start inside the program text are kept
; (the line buffer changes, and so may the heap); the cache is emptied
; whenever a run starts (run0). A program that changes its own text while it
; runs is not looked after. A hit returns AL = 0 for ')' and not 0 for ']'.
skip:   mov     ecx,esi
        and     ecx,NSKC-1
        cmp     [skc+ecx*8],esi
        jne     .sk0
        mov     esi,[skc+ecx*8+4]       ; a hit: the IP is past the closer
        mov     al,[esi-1]
        sub     al,')'
        ret
; The scan. EDX = where it starts (the cache's key, and in the checked build
; the place for N; the opener is the character before it).
%if FAST
; (The fast build: a table of the six characters that count, NUL " ( ) [ ],
; so the rest cost a load and a test each.)
.sk0:   mov     edx,esi
        xor     eax,eax                 ; (EAX indexes the table)
        xor     ecx,ecx
.sk3:   inc     ecx                     ; an opener: one deeper
.sk1:   lodsb
        test    byte [sktab+eax],1
        jz      .sk1
        cmp     al,'('
        je      .sk3
        cmp     al,'['
        je      .sk3
        cmp     al,')'
        je      .skc
        cmp     al,22h
        je      .skq
        test    al,al
        jz      .skn
        mov     al,2                    ; ]
        jmp     short .sk4
%else
; (Two range tests rule out most characters, '^' and up and '*' to 'Z',
; before the six that count, NUL " ( ) [ ], are looked for.)
.sk0:   mov     edx,esi
        xor     ecx,ecx
.sk3:   inc     ecx                     ; an opener: one deeper
.sk1:   lodsb
        cmp     al,5Eh
        jae     .sk1                    ; ^ _ ` a-z { | } ~ and 7Fh-FFh: nothing
        cmp     al,2Ah
        jb      .sk5
        cmp     al,5Bh
        jb      .sk1                    ; * to Z: nothing
        sub     al,5Ch                  ; [ -1, backslash 0, ] 1
        jz      .sk1                    ; (backslash is nothing here)
        jc      .sk3                    ; [
        mov     al,2                    ; ]
        jmp     short .sk4
.sk5:   cmp     al,28h
        je      .sk3                    ; (
        ja      .skc                    ; )
        cmp     al,22h
        je      .skq
        test    al,al
        jnz     .sk1                    ; the rest below '*': nothing
        jmp     short .skn
%endif
.skc:   mov     al,0                    ; )
.sk4:   dec     ecx                     ; a closer: AL = 0 for ')', 2 for ']'
        jnz     .sk1
%if CHECKED
        mov     ah,[edx-1]              ; the closer at this level (as above):
        xor     ah,al                   ;   2 here means the wrong closer
        and     ah,6
        cmp     ah,2
        je      .sk7
%endif
        lea     ecx,[edx-(ARENA+PROG)]  ; remember it, if it started inside the
        cmp     ecx,[v_tlen]            ;   program text
        jae     .sk9
        and     ecx,NSKC-1              ; (PROG is a multiple of 64: the same
        mov     [skc+ecx*8],edx         ;   entry as the lookup's)
        mov     [skc+ecx*8+4],esi
.sk9:   ret
.skq:   call    skipstr                 ; a string: stepped over whole
        jmp     .sk1
.skn:                                   ; NUL: the text ran out
%if CHECKED
        dec     esi                     ; (the IP stays on the NUL)
        test    byte [edx-1],4
        jnz     SKEND                   ; '\' with no closer ends the program
.sk7:   mov     esi,edx                 ; N. The place is the opener
        mov     al,'N'
        jmp     errp                    ; (errp drops skip's return address)
%else
        jmp     SKEND                   ; (the end of the program)
%endif
%endif

; n~?: Backspace takes the last character back (and is echoed as it is),
; CR ends (stored, not echoed), every other key is stored and echoed until
; the line is full. Redirected input is not echoed. The buffer is at offset 80h of the letter page, so DL
; alone is the place in the line; BL is the DL of a full line. (V_QTOS keeps
; TOS as it was, for a '?' that [1 leaves: see evbrk.)
line:   mov     [V(v_qtos)],ebx
        neg     bx                      ; the count (8000h for -32768)
        cmp     bx,127
        jbe     .ln1
        mov     bl,127
.ln1:   add     bl,80h
        mov     edx,ARENA+LINEBUF
        xor     ecx,ecx                 ; getk waits for ever
.ln2:   call    getk
.lnr:   jz      .ln6                    ; the input's end (or a 00h in it)
        cmp     al,13
        je      .ln5
        cmp     al,8
        je      .ln4
        cmp     dl,bl
        je      .ln2                    ; full
        mov     [edx],al
        inc     edx
.ln3:   cmp     byte [V(v_iscon)],0
        je      .ln2                    ; a file or a pipe: no echo
        CALLP   putc
        jmp     .ln2
.ln4:   dec     dl                      ; Backspace: one back, and echo it,
        js      .ln3                    ;   unless the line was empty (DL left
        inc     dl                      ;   the upper half of the page)
        jmp     .ln2
.ln5:   mov     [edx],al                ; the CR
        mov     bx,LINEBUF
        jmp     ebp
.ln6:   mov     al,13                   ; the input's end: a last line with
        cmp     dl,80h                  ;   no CR is a line,
        jne     .ln5
        xor     bx,bx                   ;   and with nothing read, address 0
        jmp     ebp

; =============================================================================
;  Routines
; =============================================================================

; hexc: if the character at IP is a hex digit (0-9, A-F, a-f), step over it
; and return its value in AL with the carry set; otherwise leave the IP and
; return with the carry clear.
hexc:   mov     al,[esi]
        sub     al,'0'
        cmp     al,10
        jb      .hc1
        and     al,0DFh
        sub     al,11h
        cmp     al,6
        jae     .hc2
        sub     al,0F6h                 ; + 10, and sets the carry
.hc1:   inc     esi
.hc2:   ret

; rdnum: read decimal digits at IP into BX (and DX); IP is left on the
; first non-digit. Values wrap at 16 bits, as the spec says.
rdnum:  xor     edx,edx
.rn1:   movzx   eax,byte [esi]
        sub     al,'0'
        cmp     al,10
        jae     .rn2
        inc     esi
        imul    edx,edx,10
        add     edx,eax
        jmp     .rn1
.rn2:   mov     bx,dx
        ret


%if CHECKED
; pmsg: print the text that follows the CALL, to its closing quote (through
; prstr), and carry on after it. Uses EBX.
pmsg:   pop     ebx
        call    prstr
        jmp     ebx
%endif


; =============================================================================
;  The line editor (EDITOR = 1)
;
;  The interpreter starts here, and a program that ends comes back here.
;  There is no prompt. It follows the spec's suggested standard for a line
;  editor (docs/b8script.md, Environments), and is the Z80's editor, key for
;  key. Type a line and press Return:
;
;    n text    put the text in as line n; the lines from n on move down. A
;              number past the end (or 0) adds the line at the end.
;    n         take line n out
;    anything else is run at once, as B8Script. (Start such a line with a
;    space if it would begin with a digit.)
;
;  A command key ends the line too, and takes what was typed as its argument:
;
;    ^G        run the program
;    n ^L      list from line n (no number: all of it). Any key holds the
;              list until another key is pressed; Ctrl-C ends it.
;    n ^E      put line n in the input line; Return puts it back, changed
;    name ^R   read the file of that name (no name: the current one: the
;              one from the command line, or the last one typed)
;    name ^W   write the program to that file (no name: the current one)
;    ^N        new: no program
;    ^X        leave
;
;  Any other control key does nothing.
;
;  In the line: the left and right arrow keys move the cursor (^B and ^F do
;  nothing);
;  a character goes in at the cursor; Backspace and DEL take out the one
;  before it; Esc drops the line (after Esc it waits 5 ms for a '[': Esc [ C
;  and Esc [ D are right and left too). Only CR, LF, BS and printing
;  characters are sent to the terminal.
;
;  Lines are counted, not numbered. A typed line holds 125 characters; the
;  one character after a line number separates it from the text and is not
;  stored. The text is kept as typed, each line ending in CR LF, at PROG. A
;  file is read up to its first ^Z, and a last line with no line end is
;  given one; it is written as it is, with no padding.
;
;  What lasts from one line to the next: the program, the words, the
;  variables and the data stack (TOS is kept pushed while the editor runs).
;  An error or a break clears both stacks. The return stack starts empty for
;  every line.
;
;  Registers in the editor: EBX = the cursor, EDX = the end of the line
;  (pointers into the line buffer); EDI is free (edit resets it).
; =============================================================================
%if EDITOR
; ^E: line n goes into the input line, to be changed. V_EDLN remembers
; which line it was: Return puts the text back in its place.
cedln:  CALLP   rdnum
        xchg    eax,edx                 ; (find and V_EDLN use only the low
        push    eax                     ;   word)
        CALLP   find                    ; EDI -> the line, or the NUL
        pop     eax
        cmp     byte [edi],0
        je      .ce9
        mov     [V(v_edln)],eax
        mov     ebx,ARENA+LINEBUF
.ce1:   mov     al,[edi]                ; copy it, and show it, up to its CR
        cmp     al,13                   ;   (or LF)
        je      .ce2
        cmp     al,10
        je      .ce2
        mov     [ebx],al
        CALLP   putc
        inc     edi
        inc     ebx
        cmp     bl,0FDh                 ; (a longer line is cut at 125)
        jne     .ce1
.ce2:   mov     edx,ebx                 ; the cursor is at the line's end
        pop     eax                     ; (not back to edit: on with the line)
        jmp     ed1
.ce9:   ret

; right arrow: one to the right, by printing the character there
right:  cmp     ebx,edx
        je      ed1                     ; at the end
        mov     al,[ebx]
        inc     ebx
        jmp     short lf1

; Esc: alone it drops the line. An arrow key sends Esc [ and a letter, so
; wait about 5 ms for a second key: after a '[' read on to the letter that
; ends the sequence, and act on C (right) and D (left).
esc:    push    5
        pop     eax
        CALLP   waitk
        jnz     .es2
        call    fin                     ; no second key: the line is dropped
        jmp     edit
.es2:   cmp     al,'['
        jne     ed1                     ; not a sequence known here
.es3:   CALLP   ekey
        cmp     al,40h
        jb      .es3                    ; (its parameters)
        sub     al,'C'
        je      right
        dec     al                      ; 'D'?
        jne     ed1                     ; no: on into left
; left arrow: the cursor goes one to the left
left:   cmp     bl,80h
        je      ed1                     ; at the start
        dec     ebx
        mov     al,8
lf1:    CALLP   putc
        jmp     ed1

; edit0: an error or a break: both stacks are cleared, and the cursor is
;   shown, in case the program had hidden it and could not show it again.
; skend: a program that ended inside skip: its return address goes.
; edend: a program that ended: TOS joins the rest of the data stack.
edit0:  mov     esp,[V(v_dstop)]
 %if CHECKED
        push    -11                     ; the report went to stderr: back to
        call    [V(iat_GetStdHandle)]   ;   stdout
        mov     [V(v_outh)],eax
        mov     ebx,esi                 ; (the report's texts moved EBX out of
 %endif                                 ;   the arena: the cell for TOS)
        mov     eax,6835323Fh           ; ESC [ ? 2 5 h: show the cursor
        call    pseq
        db      3Ch                     ; (CMP AL,n: steps over the POP)
skend:  pop     eax
edend:  push    ebx
; edit: start a new input line.
edit:   mov     edi,RSTOP               ; the return stack is empty
        xor     eax,eax
        mov     [ARENA+HELD],al         ; no key is held
        mov     [V(v_edln)],eax         ; no line is being edited
        mov     ebx,ARENA+LINEBUF       ; EBX = the cursor,
        mov     edx,ebx                 ;   EDX = the end of the line
ed1:    CALLP   ekey
        cmp     al,7Fh
        je      bsp                     ; DEL
        cmp     al,' '
        jae     insc
        cmp     al,9
        je      insc                    ; Tab is text
        cmp     al,8
        je      bsp
        cmp     al,1Ch
        je      left                    ; the left arrow key (see waitk)
        cmp     al,1Eh
        je      right                   ; the right arrow key
        cmp     al,1Bh
        je      esc
        push    edi                     ; a command key? Look it up
        mov     edi,ckeys
        push    NCMD
        pop     ecx
        repne   scasb
        pop     edi
        jne     ed1                     ; no: the key is ignored
        push    edit                    ; the command returns to edit
        mov     eax,ebp                 ; the command's address (the high word
        mov     ax,[ctabr+ecx*2]        ;   is next's): fin returns to it
        push    eax
; fin: end the input line: CR LF and a NUL after it, and a new line on the
; terminal. Leaves ESI -> the line.
fin:    mov     word [edx],0A0Dh
        mov     esi,edx
        call    prl                     ; (prints the CR LF)
        mov     byte [esi],0
        mov     esi,ARENA+LINEBUF
        ret

; Backspace, DEL: the character before the cursor goes. The cursor moves
; left, the rest of the line moves down over it, and the last place (now a
; space) is printed over along with the rest.
bsp:    cmp     bl,80h
        je      ed1                     ; at the start
        dec     ebx
        mov     al,8
        CALLP   putc
        mov     ecx,ebx
.bs1:   mov     al,[ecx+1]
        mov     [ecx],al
        inc     ecx
        cmp     ecx,edx
        jne     .bs1
        mov     byte [ecx-1],' '
        dec     edx
        jmp     short ic2
; A character goes in at the cursor: it ripples up through the rest of the
; line, the cursor moves on, and the rest is printed again.
insc:   cmp     dl,0FDh
        je      ed1                     ; the line is full: 125 characters
        CALLP   putc
        mov     ecx,ebx
.ic1:   xchg    al,[ecx]
        inc     ecx
        cmp     ecx,edx
        jbe     .ic1
        inc     ebx
        inc     edx
        mov     ecx,edx
; ic2: print the line from the cursor to ECX, and bring the cursor back
; with backspaces. Nothing at all if the cursor is at ECX.
ic2:    mov     esi,ebx
.ta1:   cmp     esi,ecx
        je      .ta2
        lodsb
        CALLP   putc
        jmp     .ta1
.ta2:   cmp     esi,ebx
        je      .ta3
        mov     al,8
        CALLP   putc
        dec     esi
        jmp     .ta2
.ta3:   jmp     ed1

; ekey: wait for a key. The editor ends at the end of its input
ekey:   or      eax,-1
        CALLP   waitk
        jz      exit
        ret

; The command keys, and where each goes (after fin, which returns to the
; command; the command returns to edit, which is under it on the stack).
; REPNE SCASB leaves ECX = the number of keys after the one found, so the
; table is backwards. (The addresses are kept as their low words: the code
; is all in the one 64 KB as `next`.)
ckeys:  db      13, 7, 12, 5, 18, 23, 14, 24
NCMD    equ     $-ckeys
ctabr:  dw      exit-IB                 ; ^X
        dw      cnew-IB                 ; ^N
        dw      cwrite-IB               ; ^W
        dw      cread-IB                ; ^R
        dw      cedln-IB                ; ^E
        dw      clist-IB                ; ^L
        dw      crun-IB                 ; ^G
        dw      cret-IB                 ; Return

; ^N: no program
cnew:   mov     byte [ARENA+PROG],0
        ret

; delln: take line EAX out: copy everything after it down over it. Keeps ESI.
delln:  push    esi
        CALLP   find
        push    edi
        call    nxl                     ; EDI -> the next line
        mov     esi,edi
        pop     edi
.de1:   lodsb
        stosb
        test    al,al
        jnz     .de1
        pop     esi
        ret

; Return. If ^E put a line here, the text goes back in its place. If not:
; a number and text is a line to put in, a number alone a line to take out,
; and anything else is run where it is.
cret:   push    edx                     ; the end of what was typed
        mov     eax,[V(v_edln)]
        test    eax,eax
        jz      .cr1
        push    eax
        call    delln
        pop     eax
        jmp     short ins
.cr1:   CALLP   rdnum                   ; DX = the number it starts with
        mov     eax,esi                 ; ESI's low byte is still 80h if there
        cmp     al,80h                  ;   was no number:
        je      runln                   ;   then run the line
        xchg    eax,edx
        cmp     byte [esi],13
        jne     .cr2
        pop     edx                     ; the number alone: take that line out
        jmp     delln
.cr2:   inc     esi                     ; step over the one character after it

; Put the text at ESI in as line EAX: open a gap of its length there, CR
; and LF included, and copy it in.
ins:    CALLP   find                    ; EDI -> where it goes
        pop     ecx                     ; the end of what was typed
        inc     ecx
        inc     ecx
        sub     ecx,esi                 ; the length, with its CR LF
        push    esi                     ; the text
        push    ecx                     ; its length
        push    edi                     ; where it goes
        mov     esi,edi
.in1:   lodsb                           ; find the program's NUL
        test    al,al
        jnz     .in1
        dec     esi
        mov     ecx,esi
        sub     ecx,edi
        inc     ecx                     ; the bytes to move up, NUL included
        mov     edi,esi
        add     edi,[esp+4]             ; the NUL's new place
        std
        rep     movsb                   ; move the rest of the program up
        cld
        pop     edi
        pop     ecx
        pop     esi
        rep     movsb
        ret

; ^G: run the program. runln: run the typed line (ESI -> it).
crun:   mov     esi,ARENA+PROG
        db      3Ch                     ; (CMP AL,n: steps over the POP)
runln:  pop     eax                     ; (the end of what was typed)
        pop     eax                     ; (the return to edit: a program that
                                        ;   ends goes to edend)
        RUN0CODE

; ^L: list from line n. EDX = the number of the line at ESI.
clist:  CALLP   rdnum                   ; DX = n, or 0 if there was none:
        movzx   eax,dx
        test    eax,eax
        jnz     .li0
        inc     eax                     ;   then from line 1
.li0:   push    eax
        CALLP   find
        pop     edx
        mov     esi,edi
.li1:   cmp     byte [esi],0
        je      .li9                    ; the end of the text
        xor     eax,eax
        CALLP   waitk
        jz      .li3                    ; no key: carry on
        cmp     al,3
        je      .li9                    ; Ctrl-C ends the list,
        CALLP   ekey                    ;   any other key holds it until the
        cmp     al,3                    ;   next (and a Ctrl-C then ends it)
.li9:   je      fi9
.li3:   push    edx
        xchg    eax,edx
        CALLP   pdec                    ; the line's number,
        mov     al,' '
        CALLP   putc                    ;   a space,
        pop     edx
        inc     edx
        call    prl                     ;   and the line
        jmp     .li1

; find: EAX = a line number. Returns EDI -> that line, or -> the NUL at the
; end of the text if there are fewer lines (or the number is 0). Keeps ESI.
find:   xchg    eax,ecx
        mov     edi,ARENA+PROG
.fi1:   dec     cx
        jz      fi9
        call    nxl
        jnz     .fi1
fi9:    ret

; nxl: step EDI over one line, to just past its LF (and return not-zero),
; or stop at the NUL that ends the text (and return zero).
nxl:    mov     al,[edi]
        test    al,al
        jz      .nx1
        inc     edi
        cmp     al,10
        jne     nxl
        test    al,al
.nx1:   ret

; prl: print the line at ESI, to its LF; ESI -> just past it.
prl:    lodsb
        CALLP   putc
        cmp     al,10
        jne     prl
        ret

; ^R: read the file (cread, at load). ^W: write the file (made anew, or
; emptied first). A name typed before the key is the file's name from now
; on. (A file that can't be made or written is not noticed: nothing is
; written.)
cwrite: call    setname
        mov     edi,ARENA+PROG
        xor     eax,eax
        or      ecx,-1
        repne   scasb
        not     ecx
        dec     ecx                     ; the length of the text
        push    ecx
        push    eax                     ; hTemplateFile
        push    eax                     ; dwFlagsAndAttributes
        push    2                       ; CREATE_ALWAYS
        push    eax                     ; lpSecurityAttributes
        push    eax                     ; no sharing
        push    40000000h               ; GENERIC_WRITE
        push    NAMEBUF
        call    [V(iat_CreateFileA)]
        pop     ecx
        push    eax                     ; (for CloseHandle)
        push    0
        lea     edx,[V(v_cnt)]
        push    edx
        push    ecx
        push    ARENA+PROG
        push    eax
        call    [V(iat_WriteFile)]
        call    [V(iat_CloseHandle)]
        ret

; setname: if a name was typed (the line does not start with its CR), it is
; the file's name from now on, as typed (a Windows path).
setname:mov     esi,ARENA+LINEBUF
        cmp     byte [esi],13
        je      .sn2
        mov     edi,NAMEBUF
.sn1:   lodsb
        stosb
        cmp     al,13
        jne     .sn1
        mov     byte [edi-1],0          ; (the CR becomes the NUL)
.sn2:   ret
%endif

; The dispatch table: each handler's distance from hbase (an error if it
; is not in the window).
%macro  PT 1
        db      (%1-hbase) & 0FFh
        times   -((%1-hbase) > 255) db 0
%endmacro
%if FAST == 0
ptab:   PT h_store      ; !
        PT h_str        ; "
        PT h_num        ; #
        PT h_print      ; $
        PT h_swap       ; %
        PT h_and        ; &
        PT h_emit       ; '
        PT h_open       ; (
        PT h_close      ; )
        PT h_mul        ; *
        PT h_add        ; +
        PT h_cfetch     ; ,
        PT h_sub        ; -
        PT h_cstore     ; .
        PT h_div        ; /
        PT h_dup        ; :
        PT h_drop       ; ;
        PT h_lt         ; <
        PT h_eq         ; =
        PT h_gt         ; >
        PT h_key        ; ?
        PT h_fetch      ; @
        PT h_def        ; [
        PT h_break      ; backslash
        PT h_ret        ; ]
        PT h_upd        ; ^
        PT h_alloc      ; _
        PT h_grave      ; `
        PT h_tor        ; {
        PT h_or         ; |
        PT h_fromr      ; }
        PT h_neg        ; ~
%else
; =============================================================================
;  The fast build (SPEED = 2)
;
;  The inner loop is a table of 256 handlers, one per character, and the
;  dispatcher (NEXTF: MOVZX EAX,BYTE [ESI] / INC ESI / JMP [dtab+EAX*4]) is
;  `next` and is inline at the end of the fast build's own handlers. Those
;  are: one per letter and digit, which knows its cell or its value, and the
;  commonest punctuation (fs_). The rest of the table is the shared
;  handlers, which end with JMP EBP, into `next`.
;
;  A digit's handler pushes its value; the character after it goes through
;  dtabd, which is dtab but for the digits: those go on with the number
;  (fdm). (In the checked build anything else in dtabd is fdx, which goes back
;  through `next`, for its check of the stacks once the number is read.)
; =============================================================================
%assign i 0
%rep 10
fd%[i]: push    ebx                     ; 0-9: a number starts
        mov     ebx,ARENA+i
        NEXTD
%assign i i+1
%endrep
fdm:    imul    bx,bx,10                ; another digit (EAX = it)
        sub     al,'0'
        add     bx,ax
        NEXTD
%if CHECKED
fdx:    dec     esi                     ; the number has ended: the character
        jmp     ebp                     ;   after it goes through next
%endif

; A-Z: call the word. The return address goes on the return stack, the IP
; becomes the word's body, and the break key is looked at as at rpush.
%assign i 0
%rep 26
fu%[i]: sub     edi,4
        mov     [edi],esi
        mov     si,[ARENA+LET+2*i]
        dec     byte [V(v_pcnt)]
        jz      fpoll
        NEXTF
%assign i i+1
%endrep
fpoll   equ     rpcall                  ; (one time in 256)

; a-z: push the cell's address. In the unchecked build a variable followed
; by '@', '!' or '^' is fetched, stored or added to in the same step.
%assign i 0
%rep 26
%if CHECKED
fv%[i]: push    ebx
        mov     ebx,ARENA+LET+40h+2*i
        NEXTF
%else
fv%[i]: cmp     byte [esi],'@'
        jne     .v1
        push    ebx                     ; x@
        mov     bx,[ARENA+LET+40h+2*i]
        inc     esi
        NEXTF
.v1:    cmp     byte [esi],'!'
        jne     .v2
        mov     [ARENA+LET+40h+2*i],bx  ; x!
        pop     ebx
        inc     esi
        NEXTF
.v2:    cmp     byte [esi],'^'
        jne     .v3
        add     [ARENA+LET+40h+2*i],bx  ; x^
        mov     bx,[ARENA+LET+40h+2*i]
        inc     esi
        NEXTF
.v3:    push    ebx
        mov     ebx,ARENA+LET+40h+2*i
        NEXTF
%endif
%assign i i+1
%endrep

; The commonest punctuation, written for the fast build (as the shared
; handlers, but with the dispatcher inline; and '%' without XCHG with
; memory, which is locked, and slow).
fs_add: pop     edx                     ; +
        add     bx,dx
        NEXTF
fs_sub: pop     edx                     ; -
        sub     dx,bx
        mov     bx,dx
        NEXTF
fs_mul: pop     edx                     ; *
        imul    bx,dx
        NEXTF
%undef  NEXTJ
%define NEXTJ   NEXTF
fs_div: DIVCODE                         ; /
%undef  NEXTJ
%define NEXTJ   jmp ebp
fs_and: pop     edx                     ; &
        and     bx,dx
        NEXTF
fs_or:  pop     edx                     ; |
        or      bx,dx
        NEXTF
fs_neg: neg     bx                      ; ~
        NEXTF
fs_lt:  pop     edx                     ; <  (DX = a, BX = b: carry if a < b)
        xor     dh,80h
        xor     bh,80h
        cmp     dx,bx
        sbb     bx,bx
        NEXTF
fs_gt:  pop     edx                     ; >  (carry if b < a)
        xor     dh,80h
        xor     bh,80h
        cmp     bx,dx
        sbb     bx,bx
        NEXTF
fs_eq:  pop     edx                     ; =
        sub     bx,dx
        cmp     bx,1
        sbb     bx,bx
        NEXTF
fs_dup: push    ebx                     ; :
        NEXTF
fs_drop:pop     ebx                     ; ;
        NEXTF
fs_swap:pop     edx                     ; %
        push    ebx
        mov     ebx,edx
        NEXTF
fs_fet: mov     bx,[ebx]                ; @
        NEXTF
fs_cfet:mov     bl,[ebx]                ; ,
        mov     bh,0
        NEXTF
fs_store:                               ; !
%if CHECKED
        call    chkst2
%endif
        pop     edx
        mov     [ebx],dx
        pop     ebx
        NEXTF
fs_cstore:                              ; .
%if CHECKED
        call    chkst1
%endif
        pop     edx
        mov     [ebx],dl
        pop     ebx
        NEXTF
fs_upd:                                 ; ^
%if CHECKED
        call    chkst2
%endif
        pop     edx
        add     [ebx],dx
        mov     bx,[ebx]
        NEXTF
; '(' ')' and backslash, with the else (see clse: the same rules, with the
; dispatcher inline where the else isn't).
fs_open:test    bx,bx                   ; (
        pop     ebx
        jz      .op1
.op0:   sub     edi,4                   ; the block start
        mov     [edi],esi
        dec     byte [V(v_pcnt)]
        jz      fpoll
        NEXTF
.op1:   call    skip
.op5:   cmp     byte [esi],'('          ; (and backslash at ')': fs_break)
        je      .op2
        NEXTF
.op2:   inc     esi                     ; ")(": the else runs, entered as a
        jmp     .op0                    ;   true '(' enters
fs_close:test   bx,bx                   ; )
        pop     ebx
        jz      .cl1
        mov     esi,[edi]               ; the block start, read where it is
        dec     byte [V(v_pcnt)]
        jz      fpoll
        NEXTF
.cl1:   add     edi,4                   ; (a false ')')
.cl2:   cmp     byte [esi],'('
        je      .cl3
        NEXTF
.cl3:   inc     esi                     ; ")(": the else is skipped, as a false
        call    skip                    ;   '(' skips, and so is the next
        jmp     .cl2
fs_ret: mov     esi,[edi]               ; ]
        add     edi,4
        NEXTF
fs_break:test   bx,bx                   ; backslash
        pop     ebx
        jz      .br2
        call    skip
        test    al,al                   ; ')': the block start goes, and the
        jz      .br1                    ;   next block is entered; ']' returns
        mov     esi,[edi]
        add     edi,4
.br2:   NEXTF
.br1:   add     edi,4
        jmp     fs_open.op5
fs_tor: sub     edi,4                   ; {
        mov     [edi],ebx
        pop     ebx
        dec     byte [V(v_pcnt)]
        jz      fpoll
        NEXTF
fs_fromr:push   ebx                     ; }
        mov     ebx,[edi]
        add     edi,4
        NEXTF
fign:   NEXTF                           ; control characters, space, DEL (and
                                        ;   80h-FFh unchecked): nothing

; The tables. The punctuation's handlers, by character:
%define FP_33   fs_store                ; !
%define FP_34   h_str                   ; "
%define FP_35   h_num                   ; #
%define FP_36   h_print                 ; $
%define FP_37   fs_swap                 ; %
%define FP_38   fs_and                  ; &
%define FP_39   h_emit                  ; '
%define FP_40   fs_open                 ; (
%define FP_41   fs_close                ; )
%define FP_42   fs_mul                  ; *
%define FP_43   fs_add                  ; +
%define FP_44   fs_cfet                 ; ,
%define FP_45   fs_sub                  ; -
%define FP_46   fs_cstore               ; .
%define FP_47   fs_div                  ; /
%define FP_58   fs_dup                  ; :
%define FP_59   fs_drop                 ; ;
%define FP_60   fs_lt                   ; <
%define FP_61   fs_eq                   ; =
%define FP_62   fs_gt                   ; >
%define FP_63   h_key                   ; ?
%define FP_64   fs_fet                  ; @
%define FP_91   h_def                   ; [
%define FP_92   fs_break                ; backslash
%define FP_93   fs_ret                  ; ]
%define FP_94   fs_upd                  ; ^
%define FP_95   h_alloc                 ; _
%define FP_96   h_grave                 ; `
%define FP_123  fs_tor                  ; {
%define FP_124  fs_or                   ; |
%define FP_125  fs_fromr                ; }
%define FP_126  fs_neg                  ; ~
; DENT c, after: the entry for character c in dtab (after 0) or dtabd (1)
%macro  DENT 2
 %assign c %1
 %if c >= 30h && c <= 39h
  %if %2
        dd      fdm
  %else
   %assign d c-30h
        dd      fd%[d]
  %endif
 %elif %2 && CHECKED
        dd      fdx
 %elif c == 0
        dd      endprog                 ; NUL: the end of the program
 %elif c < 21h || c == 7Fh
        dd      fign
 %elif c >= 80h
  %if CHECKED
        dd      e_hi                    ; reserved (X)
  %else
        dd      fign
  %endif
 %elif c >= 41h && c <= 5Ah
  %assign d c-41h
        dd      fu%[d]
 %elif c >= 61h && c <= 7Ah
  %assign d c-61h
        dd      fv%[d]
 %else
        dd      FP_%[c]
 %endif
%endmacro
        align   4, db 0
dtab:
%assign j 0
%rep 256
        DENT    j, 0
%assign j j+1
%endrep
dtabd:
%assign j 0
%rep 256
        DENT    j, 1
%assign j j+1
%endrep
; sktab: for skip, 1 for the six characters that count there
sktab:
%assign j 0
%rep 256
 %if j == 0 || j == 22h || j == 28h || j == 29h || j == 5Bh || j == 5Dh
        db      1
 %else
        db      0
 %endif
%assign j j+1
%endrep
%endif

; =============================================================================
;  The imports: kernel32.dll only. An import directory entry, the import
;  lookup table, the hint/name entries and the DLL's name; then the import
;  address table, which the loader fills in, right below `next` (with the
;  routine pointers after it), so that CALL [EBP+d8] reaches it.
; =============================================================================
%macro  IMPORTS 1
        IMP     QueryPerformanceFrequency       ; (out of CALL [EBP+d8]'s reach:
        IMP     QueryPerformanceCounter         ;   called by their addresses)
        IMP     GetStdHandle
        IMP     GetConsoleMode
        IMP     SetConsoleMode
        IMP     GetCommandLineA
        IMP     CreateFileA
        IMP     ReadFile
        IMP     WriteFile
%if EDITOR
        IMP     CloseHandle             ; (a runner leaves its file open)
%endif
        IMP     WaitForMultipleObjects
        IMP     CreateWaitableTimerExW
        IMP     SetWaitableTimer
        IMP     ReadConsoleInputA
        IMP     ExitProcess
%endmacro
        align   4, db 0
idesc:  dd      ilt-IB                  ; OriginalFirstThunk: the lookup table
        dd      0                       ; TimeDateStamp
        dd      0                       ; ForwarderChain
        dd      dllname-IB              ; Name
        dd      iat-IB                  ; FirstThunk: the IAT
        times   20 db 0                 ; the null entry that ends the list
idesc_end:
%macro  IMP 1
        dd      hn_%1-IB
%endmacro
ilt:    IMPORTS 0
        dd      0
%macro  IMP 1
hn_%1:  dw      0                       ; hint
        db      %str(%1),0
        align   2, db 0
%endmacro
        IMPORTS 0
dllname:db      'KERNEL32.dll',0
        align   4, db 0
%macro  IMP 1
iat_%1: dd      hn_%1-IB
%endmacro
iat:    IMPORTS 0
        dd      0
iat_end:

; The pointers for CALLP (see the top).
%macro  PTR 1
 %if P_%1
p_%1:   dd      %1
 %endif
%endmacro
ptrs:   PTR     putc
        PTR     waitk
        PTR     ekey
        PTR     rdnum
        PTR     find
        PTR     pmsg
        PTR     pdec
        PTR     hexc
        PTR     skip

; =============================================================================
;  The inner loop: read one character and sort it by range.
;
;    00h          end of program
;    01h-20h, 7Fh-FFh   ignored (control, space, DEL, high bytes; the checked
;                 build stops on 80h-FFh: X)
;    30h-39h      digit: read a whole number
;    41h-5Ah      A-Z: call the word in that letter's cell
;    61h-7Ah      a-z: push the address of that letter's cell
;    the rest     punctuation: jump through PTAB, 32 entries
;
;  (The fast build has none of this: `next` is its table's dispatcher. See
;  "The fast build".)
; =============================================================================
%if FAST == 0
; Digits: step back onto the first digit and read the whole number.
digit:  push    ebx
        dec     esi
        CALLP   rdnum
        jmp     ebp

 %if SBASEU == 0
; a-z: push the cell's address (the cell is the variable). (The unchecked
; base build does x@ and x! in one step: its `lower` is after the window.)
lower:  push    ebx
        lea     ebx,[ARENA+LET+eax*2]
        jmp     ebp
 %endif
; (digit, lower and ctl are here, before next, to keep the variables after
; next in reach)
ctl:    add     al,21h                  ; back to c; zero only for NUL
        jnz     next                    ; the rest are ignored
        jmp     endprog
%endif
%if CHECKED
e_hi:   mov     al,'X'                  ; a reserved byte outside a string
        jmp     error
%endif
%if FAST
next:   NEXTF                           ; (the fast build: through the table)
%else
next:
%if CHECKED
        call    chkstk                  ; both stacks, once per character
%endif
        xor     eax,eax
        lodsb
        sub     al,21h                  ; AL = c - 21h
        jb      ctl                     ; c < 21h: NUL ends, the rest are ignored
        cmp     al,0Fh
        jb      punct                   ; 21h-2Fh: PTAB index 0-14
        sub     al,0Fh                  ; AL = c - 30h
        cmp     al,0Ah
        jb      digit                   ; 30h-39h
        cmp     al,11h
        jb      p3a                     ; 3Ah-40h
        sub     al,11h                  ; AL = c - 41h
        cmp     al,1Ah
        jb      upper                   ; 41h-5Ah: AL = letter index 0-25
        cmp     al,20h
        jb      p5b                     ; 5Bh-60h
        cmp     al,3Ah
        jb      lower                   ; 61h-7Ah: AL = 20h-39h (cell +64 bytes)
        cmp     al,3Eh
%if CHECKED
        je      next                    ; 7Fh, DEL: ignored
        jae     e_hi                    ; 80h-FFh: reserved
%else
        jae     next                    ; 7Fh-FFh: ignored
%endif
        sub     al,1Ah                  ; 7Bh-7Eh: -1Eh in all, index 28-31
p5b:    sub     al,9                    ; 5Bh-60h: -4 in all, index 22-27
p3a:    add     al,5                    ; 3Ah-40h: index 15-21
punct:  mov     al,[ptab+eax]
        lea     eax,[hbase+eax]
        jmp     eax
%endif

codeend:

rawend:
RAWSIZE equ     (rawend-tstart+1FFh) & ~1FFh
        times   (-(rawend-tstart)) & 1FFh db 0

; ---- the interpreter's variables, after the code (zero at the start) -------
; They are in the zeros that pad the section to its FileAlignment, or past
; them in the uninitialised part: within 127 bytes of `next` either way.
        absolute rawend
v_cnt:  resd    1               ; a count for ReadFile and the like
v_hin:  resd    1               ; the standard input handle
v_htm:  resd    1               ; the timer, or 0 (must follow v_hin)
v_outh: resd    1               ; the handle putc writes to
v_dstop:resd    1               ; ESP for the empty data stack
v_iscon:resb    1               ; non-zero if the input is a console
v_pcnt: resb    1               ; the break key's countdown
v_mode: resd    1               ; the console's input mode at the start
%if CHECKED
v_npend:resd    1               ; the heap's first address (checked '_')
v_skat: resd    1               ; where the skip started (checked N)
v_str:  resd    1               ; the address '$' prints from (checked Q)
%endif
%if EDITOR
v_edln: resd    1               ; the editor: the line ^E put in the input
%endif
v_rec:  resb    20              ; an INPUT_RECORD. (Last
                                ;   in reach: only its first 15 bytes need be)
        times   -((v_rec+15-next) > 127) db 0   ; (an error if out of reach)
        times   -((next-iat_GetStdHandle) > 128) db 0
v_qtos: resd    1               ; TOS at n~?, for a '?' that [1 leaves
v_q0:   resd    2               ; the performance counter at the start of n?
v_qms:  resd    1               ; its counts in a millisecond
%if EDITOR
v_evbad:resb    1               ; the editor: an error or a break in this run
%endif
%if QK
v_tlen: resd    1               ; the program text's length, NUL included
        alignb  8
skc:    resd    2*NSKC          ; the skip cache: {start, end}, 64 of them
        times   -((skc+8*NSKC-tstart) > NAMEBUF-(IB+SECTVA)) db 0
%endif
