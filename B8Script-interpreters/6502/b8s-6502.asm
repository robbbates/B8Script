; =============================================================================
;  B8Script interpreter for the 6502 (NMOS opcodes only)
;  Required Notice: Copyright 2026 Robb Bates (https://github.com/robbbates)
;  Licence: PolyForm Noncommercial License 1.0.0 (LICENSE.md at the top of
;  the repository, or https://polyformproject.org/licenses/noncommercial/1.0.0)
;  Spec: docs/b8script.md (2026-12-14). n~? does no more editing than
;        Backspace. Ctrl-C stops every build (see the console layer). The
;        events [0 error (checked builds), [1 break, [2 end and [3 idle are
;        in every build (see "Events"). At the start of a run the heap limit
;        is written in the first heap cell, so 0_@ reads it, and the
;        version-and-flags cell (VFLAGS) in the second, for 0_2+@.
;  Design follows the Z80 interpreter; see b8s-z80.asm for the common ideas.
;
;  This interpreter keeps the data stack in pages 2 and 3 (252 cells) and
;  uses 10 bytes of zero page ($00-$09). b8s-6502-zp.asm is a smaller interpreter that
;  keeps the stack in zero page instead (112 cells); its memory map and
;  machine-code contract differ.
;
;  The switches, set in the EQU lines below:
;    CHECKED  0 = no checks: whatever the spec calls unsafe is not caught
;             1 = a checked build, as in the spec's "Errors and checked
;                 builds": at startup every word cell points at 0000h (see
;                 pushn) and the variables and the interpreter's cells are
;                 0. It stops with S s R r (stack over/underflow), H (heap),
;                 O (a store outside the program's space), U (undefined
;                 word), Q (no closing quote), W (bad character after [), X
;                 (a reserved byte), Z (divide by zero), N (brackets) or B
;                 (Ctrl-C), printing a report: in the small and base builds
;                 the short one, the letter and the place as a byte offset
;                 (Z6535), and in the fast build the full one:
;                   Err Z @ 3,4
;                   D:2: 5 0
;                   R:0
;                 and then goes to EXIT.
;    ANSI     what the console escapes of '$' (/{ /} /| /` /~) do:
;             1 = send ANSI (VT100) sequences through CONOUT
;             0 = call the machine's own routines CONCLS, CONEOL, CONCUR and
;                 CONAT (see the equates)
;    SPEED    0 = small: the smallest build
;             1 = base, the default: the speed-ups that cost bytes: a skip
;                 cache, a faster skip, '*' and '/' quicker for small and
;                 power-of-two operands, and more (see "Speed-ups")
;             2 = fast: base and a dispatch table besides, with no size
;                 limit (see "The fast build").
;  The base and fast builds use one more RAM page, for the skip cache: the page
;  at the heap limit, which is DF00h in them (E000h in the others).
;
;  Assembler: asm80, C6502 mode.
; =============================================================================

CHECKED EQU     0               ; 1 = checked build
ANSI    EQU     0               ; 1 = the console escapes send ANSI sequences
SPEED   EQU     1               ; 0 = small, 1 = base, 2 = fast (see "Speed-ups")
FAST    EQU     SPEED/2         ; (1: the fast build)
SBASE   EQU     SPEED-FAST*2    ; (1: the base build)
QK      EQU     SBASE+FAST-SBASE*FAST ; (the speed-ups: base, or the fast build)
SBASEU  EQU     QK*(1-CHECKED)*(1-FAST) ; (and those that only the unchecked
                                ;  builds take; the fast build has its own)
SHORTR  EQU     CHECKED*(1-FAST) ; (1: the short error report: the small and
                                ;   base builds, checked)
FULLR   EQU     CHECKED-SHORTR  ; (1: the full report: the fast build, checked)
VERSION EQU     0               ; the spec's version, a count from 0: 1.0 is 0
VFLAGS  EQU     VERSION*256+30h+CHECKED ; the version-and-flags cell: the
                                ;   version, CPU 3 (the 6502), sub ID 0, bit 0
                                ;   if checked

; -----------------------------------------------------------------------------
;  Registers and zero page
;
;    IP      zero-page pointer to the next program character (16 bits)
;    TL/TH   the top data-stack cell (TOS) lives in zero page, not in memory
;    X       data-stack index. The stack is two byte-planes, grows down, and
;            holds everything under TOS: NOS is DSL,X (low) and DSH,X (high).
;            The stack never leaves its planes because X is 8 bits.
;    S       the hardware stack is the RETURN stack: a word call or "(" pushes
;            the reading position (high byte first, then low) and "]" or ")"
;            pulls it. 100 entries (200 bytes) fit with room to spare.
;    Y, A    scratch. Y is 0 after peek/getc, and the zero-page indirect reads
;            (IP),Y rely on that.
;
;  Dispatch: step is called with JSR, so a handler ends with a plain RTS and
;  lands on "JMP next" in the loop. Punctuation goes through PTAB with the
;  RTS trick (push handler-1, RTS). Handlers that use the return stack ( ( ) \
;  ] { } and word calls ) first pull the 2-byte JSR frame off (PLA PLA) and end
;  with JMP next instead.
;  The fast build (SPEED = 2) dispatches through a full table instead: see
;  "The fast build" at the end.
;
;  Every punctuation handler starts with the carry clear (the range sort in
;  step leaves it so). Several of them count on that, where the comments say.
;
;  Machine-code contract (the grave): the code at TOS is entered as a
;  subroutine, by JMP (T0) with the loop's return address on the hardware
;  stack, so it ends with RTS (60h, which the hex loader appends). On entry
;  TL/TH ($02/$03) hold the new TOS (the address is already consumed) and X is
;  the data-stack index: NOS is DSL,X (low) and DSH,X (high), which is
;  $0200,X and $0300,X.
;  To push: DEX, store TL/TH at DSL,X/DSH,X, then set TL/TH. To drop: load
;  TL/TH from DSL,X/DSH,X and INX. The code may change A, Y, X (it is the
;  stack index, so it must stay consistent on return) and zero page $04-$06
;  and $08-$09; it must keep IP ($00/$01), $10-$15 and the hardware stack
;  balanced. On return TL/TH are the TOS. Zero page $0A-$0F is free for the
;  code's own use.
; -----------------------------------------------------------------------------
IP      EQU     00h             ; 00-01 reading position
TL      EQU     02h             ; TOS low
TH      EQU     03h             ; TOS high
T0      EQU     04h             ; scratch
T1      EQU     05h
T2      EQU     06h
D0      EQU     08h             ; divisor (division, number printing)
D1      EQU     09h
SKE     EQU     T1              ; (QK) 05: the skip cache's entry for this skip
V       EQU     T0              ; (FAST) 04-05 the dispatcher's jump vector
        IF      1-CHECKED
KEYBUF  EQU     07h             ; a key held back by the break check (0: none)
        ENDIF
        IF      CHECKED
PLACE   EQU     06h             ; 06-07 (T2 and $07) the address of the
                                ;   character being run, for the error report:
                                ;   no handler of the checked build uses T2.
                                ;   (Machine code may change T2: that matters
                                ;   only if it also leaves a stack overrun,
                                ;   whose report then shows a wrong place.)
RSV     EQU     LET+35h         ; S as it was before this character
KEYBUF  EQU     14h             ; a key held back by the break check (0: none)
; The error report runs after the program, so it may use the zero page that
; machine code has ($0A-$0F):
CL      EQU     0Ah             ; 0A-0B where the reported line starts
        ENDIF

; -----------------------------------------------------------------------------
;  Memory map
;
;    0000-00FF  zero page: the variables above, and HEAP at 10-11, PEND at
;               12-13 (checked), KEYBUF at 14 (checked) and CDOWN at 15
;    0100-01FF  hardware stack = return stack, S starts at FF
;    0200       DSL, data stack, low bytes (X = FC when empty: 252 cells)
;    0300       DSH, data stack, high bytes
;    0400       LET  letter cells: A..Z at +00..+33, a..z at +40..+73 (a word
;               cell is 64 bytes below its variable), the n~? line buffer
;               at +80..+FF. In the gaps: the checked build's RSV at +35,
;               and every build's event cells: EVL at +3A..+3D, EVH at
;               +74..+77.
;    0500       PROG the program text, NUL-terminated; the heap follows,
;               and its first two cells hold the heap limit and the
;               version-and-flags cell when a run starts
;    DF00       CPAGE (QK builds only): the skip cache, at the heap limit
;    E000       the interpreter (ROM). In the fast build its first two
;               pages are the dispatch table, and start is at E200
;
;  The stacks sit below the letter page, so "the program's own space" (what
;  the checked build lets ! and . write) is the page range LETPAGE..HEAPLIM-1.
; -----------------------------------------------------------------------------
KEY     EQU     0FF06h          ; a waiting key in A, or A = 0 if none is
                                ;   waiting. The Z flag must match A (it does
                                ;   if the routine ends with LDA / RTS).
CONOUT  EQU     0FF03h          ; print the character in A
EXIT    EQU     0FF09h          ; where to go when the program ends
;   KEY and CONOUT must preserve X and Y.
        IF      1-ANSI
; With ANSI = 0 the console escapes of '$' call these. All four must keep X;
; they may change A, Y and the flags.
CONCLS  EQU     0FF0Ch          ; /{  clear the screen, the cursor to the top left
CONEOL  EQU     0FF0Fh          ; /}  clear from the cursor to the end of the line
CONCUR  EQU     0FF12h          ; /| and /`  show the cursor if the carry is set,
                                ;     hide it if the carry is clear
CONAT   EQU     0FF15h          ; /~  the cursor to row A, column Y, both
                                ;     counted from 0
        ENDIF
DSL     EQU     0200h           ; data stack, low bytes
DSH     EQU     0300h           ; data stack, high bytes
DSE     EQU     0FCh            ; X when the data stack is empty
LETPAGE EQU     04h
LET     EQU     LETPAGE*256
PROG    EQU     0500h           ; where the loader puts the program text (it
                                ;   must start a page: see error)
PROG1   EQU     PROG+1
HEAPLIM EQU     0E0h-QK         ; the heap must stay below E000h (a page);
                                ;   below DF00h in the QK builds, where
CPAGE   EQU     HEAPLIM         ;   DF00h is the skip cache's page: the page
                                ;   at the heap limit, which the heap never reaches
HEAP    EQU     10h             ; 10-11 the heap pointer (the heap top)
; The four event cells, 16 bits each, in two planes so that Y = the
; event number indexes both: the low bytes at +3Ah-+3Dh (a gap above Z), the
; high bytes at +74h-+77h (the gap
; above z). An event is set when its high byte is not 0: a body is never in
; page 0. The checked build's startup clears them with the rest of the letter
; page; the unchecked one clears the three that it uses.
EVL     EQU     LET+3Ah
EVH     EQU     LET+74h
CDOWN   EQU     15h             ; the break check's countdown (see pnext)
PEND    EQU     12h             ; 12-13 checked: the program's end, where the
                                ;   heap starts: it may not be released below it
LINEBUF EQU     LET+80h         ; n~? text, ending in CR
RSLIM   EQU     20h             ; lowest S allowed (checked build)
MSLOOP  EQU     40              ; n? inner loop count for about 1 ms; tune it
                                ;   (each pass calls KEY once; the wait for a
                                ;   second Ctrl-C uses it too: 250 ms)
CWAIT   EQU     250*MSLOOP/256  ; (that wait, in 256s)

; The fast build's dispatcher (SPEED = 2; see "The fast build"), inline at
; the end of its own entries. NEXTF reads the next character and jumps
; through the table:
;     LDY #0 / LDA (IP),Y / INC IP / BNE $+4 / INC IP+1 / TAY /
;     LDA DTL,Y / STA V / LDA DTH,Y / STA V+1 / JMP (V)
; NEXTA is the same from INC IP on: the character is already in A, and IP is
; still at it (it skips the LDY and the LDA); NEXTY is the same with the
; character in Y (it skips the TAY too). In the checked build all three are
; JMP fnext, which checks the stacks first. (The bytes are written out with
; DS, because asm80 does not nest an IF in a macro inside another IF; and
; DS takes the addresses as these equates.)
        IF      FAST
ADTL    EQU     DTL
ADTH    EQU     DTH
AFNX    EQU     fnext
        ENDIF
        IF      1-FAST
ADTL    EQU     0
ADTH    EQU     0
AFNX    EQU     0
        ENDIF
.macro  NEXTF
        DS      1-CHECKED,0A0h  ; LDY #0
        DS      1-CHECKED,0
        DS      1-CHECKED,0B1h  ; LDA (IP),Y
        DS      1-CHECKED,IP
        DS      1-CHECKED,0E6h  ; INC IP
        DS      1-CHECKED,IP
        DS      1-CHECKED,0D0h  ; BNE $+4
        DS      1-CHECKED,2
        DS      1-CHECKED,0E6h  ; INC IP+1
        DS      1-CHECKED,IP+1
        DS      1-CHECKED,0A8h  ; TAY
        DS      1-CHECKED,0B9h  ; LDA DTL,Y
        DS      1-CHECKED,ADTL&0FFh
        DS      1-CHECKED,ADTL/256
        DS      1-CHECKED,85h   ; STA V
        DS      1-CHECKED,V
        DS      1-CHECKED,0B9h  ; LDA DTH,Y
        DS      1-CHECKED,ADTH&0FFh
        DS      1-CHECKED,ADTH/256
        DS      1-CHECKED,85h   ; STA V+1
        DS      1-CHECKED,V+1
        DS      1-CHECKED,6Ch   ; JMP (V)
        DS      1-CHECKED,V
        DS      1-CHECKED,0
        DS      CHECKED,4Ch     ; JMP fnext (checked)
        DS      CHECKED,AFNX&0FFh
        DS      CHECKED,AFNX/256
.endm
.macro  NEXTA
        DS      1-CHECKED,0E6h  ; INC IP
        DS      1-CHECKED,IP
        DS      1-CHECKED,0D0h  ; BNE $+4
        DS      1-CHECKED,2
        DS      1-CHECKED,0E6h  ; INC IP+1
        DS      1-CHECKED,IP+1
        DS      1-CHECKED,0A8h  ; TAY
        DS      1-CHECKED,0B9h  ; LDA DTL,Y
        DS      1-CHECKED,ADTL&0FFh
        DS      1-CHECKED,ADTL/256
        DS      1-CHECKED,85h   ; STA V
        DS      1-CHECKED,V
        DS      1-CHECKED,0B9h  ; LDA DTH,Y
        DS      1-CHECKED,ADTH&0FFh
        DS      1-CHECKED,ADTH/256
        DS      1-CHECKED,85h   ; STA V+1
        DS      1-CHECKED,V+1
        DS      1-CHECKED,6Ch   ; JMP (V)
        DS      1-CHECKED,V
        DS      1-CHECKED,0
        DS      CHECKED,4Ch     ; JMP fnext (checked)
        DS      CHECKED,AFNX&0FFh
        DS      CHECKED,AFNX/256
.endm
.macro  NEXTY
        DS      1-CHECKED,0E6h  ; INC IP
        DS      1-CHECKED,IP
        DS      1-CHECKED,0D0h  ; BNE $+4
        DS      1-CHECKED,2
        DS      1-CHECKED,0E6h  ; INC IP+1
        DS      1-CHECKED,IP+1
        DS      1-CHECKED,0B9h  ; LDA DTL,Y
        DS      1-CHECKED,ADTL&0FFh
        DS      1-CHECKED,ADTL/256
        DS      1-CHECKED,85h   ; STA V
        DS      1-CHECKED,V
        DS      1-CHECKED,0B9h  ; LDA DTH,Y
        DS      1-CHECKED,ADTH&0FFh
        DS      1-CHECKED,ADTH/256
        DS      1-CHECKED,85h   ; STA V+1
        DS      1-CHECKED,V+1
        DS      1-CHECKED,6Ch   ; JMP (V)
        DS      1-CHECKED,V
        DS      1-CHECKED,0
        DS      CHECKED,4Ch     ; JMP fnext (checked)
        DS      CHECKED,AFNX&0FFh
        DS      CHECKED,AFNX/256
.endm

FTAB    EQU     0E000h          ; (FAST: the fast build's table, two pages,
        ORG     FTAB+FAST*512   ;   comes first, and the code after it)

; =============================================================================
;  Startup: find the NUL, the heap starts after it
; =============================================================================
start:  LDX     #0FFh
        TXS                     ; return stack empty
        INX
        TXA                     ; A = 0, X = 0
        IF      CHECKED
        ; The letter page is zeroed: every variable, every cell of the
        ; interpreter's own (no key held back), and every word cell, which
        ; then points at 0000h: calling an undefined word stops with U (see
        ; pushn). The line buffer, the page's upper half, goes with it.
        ; The same loop empties the skip cache (QK): a start of 0000h matches
        ; no skip.
stz:    STA     LET,X
        ENDIF
        IF      CHECKED*QK
        STA     CPAGE*256,X
        ENDIF
        IF      CHECKED
        INX
        BNE     stz
        ENDIF
        IF      QK*(1-CHECKED)
skc:    STA     CPAGE*256,X     ; an empty skip cache (a start of 0000h
        INX                     ;   matches no skip)
        BNE     skc
        ENDIF
        STA     IP              ; IP = PROG (A = 0: PROG starts a page)
        LDA     #>PROG
        STA     IP+1
st1:    JSR     getc
        BNE     st1             ; IP ends just past the NUL
        STA     KEYBUF          ; (A = 0) no key held
        IF      1-CHECKED
        LDY     #3              ; none of the events [1-[3 is set (the
sev:    STA     EVH,Y           ;   checked build cleared them above)
        DEY
        BNE     sev
        ENDIF
        LDY     #3              ; the two system cells (SYSC): the heap
st2:    LDA     SYSC,Y          ;   limit in the first, for 0_@, and the
        STA     (IP),Y          ;   version-and-flags cell in the second,
        DEY                     ;   for 0_2+@
        BPL     st2
        LDA     IP
        STA     HEAP
        IF      CHECKED
        STA     PEND
        ENDIF
        LDA     IP+1
        STA     HEAP+1
        IF      CHECKED
        STA     PEND+1
        ENDIF
        INY                     ; (Y was FFh) IP = PROG again
        STY     IP
        LDA     #>PROG
        STA     IP+1
        LDX     #DSE
        BNE     pnext           ; always

        IF      PROG&0FFh
        .ERROR  PROG must start a page
        ENDIF

; =============================================================================
;  The inner loop
; =============================================================================
; push and '(' sit here, before the loop: psh runs on into pnext.
push:   DEX                     ; ':' and every push (keeps Y)
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
opr:    RTS                     ; (and h_open's)


; '(' ( flag -- ): true pushes the block start and enters; false skips to
; the matching ')'. A '(' right after that ')' is the else block, ")(": a
; false '(' enters it, as a true '(' enters its own block.
h_open: JSR     flag            ; (keeps the carry clear)
        BNE     pushn
opf:                            ; (the checked fast build's false '(' too)
        IF      1-CHECKED
        JSR     skip
        ENDIF
        IF      CHECKED
        JSR     skpar
        ENDIF
        LDA     (IP),Y          ; (skip leaves Y = 0)
        CMP     #'('
        BNE     opr             ; (an RTS) no else
        JSR     incip           ; the else: past its '(', and in
        CLC
; pushn: take the step frame off, push the reading position on the return
; stack, and go on, into pnext. With the carry set (a word call) the reading
; position then becomes the address in the letter cell at LET,Y. The word
; cells of undefined words hold 0000h, and no program is in page zero: the
; small and base checked builds stop here with U, while PLACE is still the
; call letter.
pushn:  PLA
        PLA                     ; drop the step frame
psh:    LDA     IP+1            ; ('\' comes here from rdrop, with no frame)
        PHA
        LDA     IP
        PHA
        BCC     pnext
        LDA     LET,Y
        STA     IP
        LDA     LET+1,Y
        STA     IP+1
        IF      SHORTR
        BEQ     e_undef         ; a cell in page zero: the word is undefined
        ENDIF                   ; (and on into pnext)

; -----------------------------------------------------------------------------
;  The break key. A running program reads the keyboard only through getk
;  (for '?') and pnext (the break check), which between them give the break
;  key its rules:
;    - Ctrl-C (03h) stops the program: silently to EXIT in the unchecked
;      build, with the report (B) in the checked one;
;    - any other key that the break check reads is held in KEYBUF for the
;      next '?', and a newer one takes its place;
;    - '?' (getk) takes the held key first;
;    - with [1 set, Ctrl-C runs it, but two within about 250 ms still stop
;      the program.
;  KEY is the host's: a waiting key in A, or A = 0 with the zero flag set.
; -----------------------------------------------------------------------------
; pnext: the break check, then (falling through) next. A word call, a true
; '(' and a true ')' end here, but the keyboard is looked at only once in 256
; of them: CDOWN counts them down. A key found is held; a Ctrl-C goes on to ctlc. (Startup
; comes here too, which does no harm.)
pnext:  DEC     CDOWN
        BNE     next
pkey:   JSR     KEY
        BEQ     next            ; no key
        STA     KEYBUF          ; held for the next '?'
        JSR     chk3            ; (Ctrl-C: back only through [1)
next:
        IF      FAST
        JMP     fnext           ; (the fast build: see "The fast build")
        ENDIF
        IF      CHECKED*(1-FAST)
        ; Both stacks are checked once per character, after it has run. The
        ; return stack has overrun when S is below RSLIM: an overflow leaves
        ; it at 1Eh or 1Fh, an underflow wraps it to 01h (no handler pulls
        ; more than one entry). The data stack has when X is above DSE: an
        ; underflow moves X up to FDh or FEh (no handler moves X by more
        ; than 2, but '$', whose /~ escapes each look first), and an
        ; overflow wraps it from 00h to FFh.
        ; The place of the character about to run is kept in PLACE.
        TXA                     ; TSX trashes X: keep it in A
        TSX
        CPX     #RSLIM
        TAX                     ; TAX leaves the carry alone
        BCC     e_rstack
        CPX     #DSE+1
        BCS     e_stack
        LDA     IP
        STA     PLACE
        LDA     IP+1
        STA     PLACE+1
        ENDIF
        IF      1-FAST
        JSR     step
        JMP     next
        ENDIF
        IF      CHECKED
; S/R are overflows, s/r underflows. After an underflow that stack counts as
; empty.
e_rstack:
        ENDIF
        IF      FULLR
        LDA     RSV             ; (the fast build keeps S in RSV, for the
        CMP     #10h            ;   full report's R: line)
        LDA     #'R'
        BCS     ejmp            ; S is 1Eh-1Fh: an overflow
        LDA     #0FFh
        STA     RSV             ; S wrapped to 01h: R:0
        LDA     #'r'
        BNE     ejmp            ; always
        ENDIF
        IF      SHORTR
        TSX                     ; S is 1Eh-1Fh after an overflow, 01h after
        TXA                     ;   an underflow: bit 4 tells them apart,
        AND     #10h            ;   and 'R' and 'r' differ in bit 5 (X is
        ASL                     ;   free: the program has stopped)
        EOR     #'r'
        BNE     ejmp            ; always
        ENDIF
        IF      FULLR
e_stack:CPX     #0FFh
        LDA     #'S'
        BCS     ejmp            ; X wrapped from 00h to FFh: an overflow
        LDX     #DSE            ; an underflow: D:0 (eve2 clears X anyway,
        LDA     #'s'            ;   and an X out of range stays in pages 2-3)
        ENDIF
        IF      SHORTR
e_stack:LDA     #'s'            ; (X is free: the program has stopped)
        INX
        BNE     ejmp            ; X was not FFh: an underflow
        LDA     #'S'            ; X wrapped from 00h to FFh: an overflow
        DB      2Ch             ; (BIT abs: hides the next instruction)
e_undef:LDA     #'U'            ; an undefined word (from psh)
        ENDIF
        IF      CHECKED
ejmp:   JMP     error
        ENDIF

; The handlers that work on the return stack sit here, where short branches
; reach next and pnext.

; '{' TOS to the return stack, '}' return stack to TOS
h_tor:  PLA
        PLA
        LDA     TH
        PHA
        LDA     TL
        PHA
        JSR     drop
tor9:   BNE     next            ; always

h_fromr:PLA
        PLA
        JSR     push
        PLA
        STA     TL
        PLA
        STA     TH
        BCC     next            ; always: the carry is clear on the way in

; ')' ( flag -- ): true jumps back to the block start (and keeps it); false
; drops it and carries on. It shares ']'s code: with the carry clear, as
; it is here, the address popped is pushed back.
h_close:JSR     flag
        BEQ     rdrop
        IF      1-QK
        DB      24h             ; (BIT zp: steps over the SEC)
        ENDIF
        IF      QK
        JMP     closeq          ; (QK: see Speed-ups)
        ENDIF
; ']' returns: pull an address and jump to it.
h_ret:  SEC
        PLA
        PLA                     ; drop the step frame
hret2:  PLA                     ; (evend comes here, the carry set)
        STA     IP
        PLA
        STA     IP+1
        BCS     next
        PHA                     ; ')': keep the block start
        LDA     IP
        PHA
        BCC     pnext           ; always: a loop-back, with the break check

        IF      CHECKED
; cmpip: the carry is clear if PLACE is below IP (error's). It sits here for
; its RTS, which '\' branches to.
cmpip:  LDA     PLACE
        CMP     IP
        LDA     PLACE+1
        SBC     IP+1
cmp9:   RTS                     ; (and h_break's)
        ENDIF

; '\' ( flag -- ): true skips to the next ')' or ']' at this level; ']'
; returns; ')' drops the block start and enters a block written right after
; it (rdrop, with the carry set by the CMP).
h_break:JSR     flag
        IF      1-CHECKED
        BEQ     gk9             ; (an RTS)
        ENDIF
        IF      CHECKED
        BEQ     cmp9            ; (an RTS)
        LDA     #0              ; \ takes either closer
        ENDIF
        JSR     skip
        CMP     #')'
        BNE     h_ret
rdrop:  PLA
        PLA
        PLA
        PLA
; The block ends: a false ')' (the carry clear, as on the way in to every
; handler), or a true '\' that found ')' (the carry set). A '(' right after
; its ')' is the next block, ")(". A false ')' skips it, as a false '('
; skips, and so each one that follows it directly; '\' enters it, as a
; false '(' enters its else (psh). Y is 0 on the way in (flag leaves a false
; flag in it, and skip leaves 0 too). (EOR, not CMP: it keeps the carry.)
relse:  LDA     (IP),Y
        EOR     #'('
        IF      1-CHECKED
        BNE     next
        ENDIF
        IF      CHECKED
        BNE     tor9            ; (next, through h_tor's branch: out of reach)
        ENDIF
rels:                           ; (the unchecked fast build's false ')' too)
        IF      CHECKED
        ; An N in the else is reported at its '(', with the stacks as the
        ; block end left them: R: without the block start.
        ENDIF
        IF      FULLR
        TXA                     ; (TSX trashes X)
        TSX
        STX     RSV
        TAX
        ENDIF
        IF      CHECKED
        LDA     IP
        STA     PLACE
        LDA     IP+1
        STA     PLACE+1
        ENDIF
        JSR     incip
        BCS     brkin           ; '\': the next block is entered
        IF      1-CHECKED
        JSR     skip
        ENDIF
        IF      CHECKED
        JSR     skpar           ; (] is the wrong closer, as for a false '(')
        ENDIF
        CLC                     ; (a skip may leave the carry set)
        BNE     relse           ; always: a skip ends with Z clear and Y = 0
brkin:  CLC
        JMP     psh

; =============================================================================
;  The error report (checked builds), the break key, and the events. They sit
;  together, so that each runs on into the next: e_break into the short
;  report, ctlc into evbrk, and step's NUL straight into evend.
; =============================================================================
        IF      CHECKED
; error: an error was found. A = the letter, PLACE = the place, X = the
; data stack to show, RSV = S for the R: line.
; First [0: if its cell is set and the place is not in [0's own text (from
; its body's first character to its ']': found by a skip from the body, a
; \'s skip, which takes either closer and stops with no N), the stacks are
; cleared, the place and the code are pushed, and [0 runs instead of the
; report. It stays set. A break never comes here (see e_break). (IP is free
; here: the program has stopped, and [0 sets it again.)
; Otherwise the report, then evend (the end). Nothing here relies on S: an
; overflowed or underflowed hardware stack wraps inside its page, and only
; its depth is shown.
error:  PHA                     ; the letter
        LDY     #0
        JSR     ldip            ; IP = [0's body
        BEQ     er1x            ; no [0: the report
        JSR     cmpip
        BCC     er0             ; the place is before it: [0 runs
        TYA                     ; (0: \ takes either closer)
        JSR     skip            ; IP = just past its ']'
        JSR     cmpip
        BCC     er1x            ; the place is in [0's text: the report
er0:    LDX     #DSE            ; the data stack is cleared: the place,
        LDA     PLACE
        LDY     PLACE+1
        JSR     pushay
        PLA                     ;   and the code on top
        LDY     #0
        JSR     pushay          ; (it keeps Y)
        JSR     ldip            ; IP = the body again
        JMP     evgo
e_break:LDA     #'B'            ; Ctrl-C (the stacks as they stand): the
        PHA                     ;   report, never [0
er1x:
        ENDIF
        IF      FULLR
        JMP     er1             ; (the full report is at the end)
        ENDIF
        IF      SHORTR
; The short report: CR LF, the letter, and the place as a byte offset: how
; far it is from the program's first byte, or from the line buffer's for a
; place below the program (a line read by n~? and run). PROG starts a page,
; and the line buffer is the 128 bytes below it.
        ENDIF
        IF      SHORTR*ANSI
        LDY     #M_NL-MSG
        JSR     prs             ; CR LF
        ENDIF
        IF      SHORTR*(1-ANSI)
        LDA     #13             ; (with ANSI = 0, prs and its messages would
        JSR     CONOUT          ;   serve only this)
        LDA     #10
        JSR     CONOUT
        ENDIF
        IF      SHORTR
        PLA
        JSR     CONOUT          ; the letter
        SEC
        LDA     PLACE+1
        SBC     #>PROG
        TAY
        LDA     PLACE
        BCS     er2             ; in the program, or above it
        ADC     #PROG-LINEBUF   ; below: from the line buffer's first byte
        BCC     er2
        INY
er2:    JSR     pushay
        JSR     pn1             ; unsigned
        JMP     evend           ; the end (running [2)
        ENDIF

; getk: a key for '?' in A (zero flag clear), or A = 0 with the zero flag
; set when there is none. Keeps X and Y. The held key goes first, and is
; taken out of KEYBUF.
getk:   LDA     KEYBUF
        BEQ     gk1
        PHA
        LDA     #0
        STA     KEYBUF
        PLA
        RTS
gk1:    JSR     KEY
        BEQ     gk9
; chk3: a key in A (not 0). A Ctrl-C goes on to ctlc, which never comes
; back: the program stops, or [1 runs.
chk3:   CMP     #3
        BEQ     ctlc
gk9:    RTS

; ctlc: Ctrl-C has been read. If [1 is not set, that is the end. Otherwise
; wait about 250 ms (about 250 times MSLOOP looks: Y counts the 256s, D1
; runs on from whatever it holds) for one more key: a second Ctrl-C is the
; end too; any other key is held (the newest wins), and with none, the
; Ctrl-C the poll held goes. Then [1 runs. (Y is free: the poll is between
; commands, and a '?' that was waiting starts again.)
ctlc:   LDA     EVH+1           ; [1 not set: the end
        BEQ     cbreak
        LDY     #CWAIT+1
ct2:    JSR     KEY
        BNE     ct3
        DEC     D1
        BNE     ct2
        DEY
        BNE     ct2             ; (none came: A = 0)
ct3:    CMP     #3
        BEQ     cbreak
        STA     KEYBUF          ; (and on into evbrk)
        IF      1-CHECKED
cbreak  EQU     evend           ; the unchecked build stops without a word
        ENDIF
        IF      CHECKED
cbreak  EQU     e_break         ; the checked build reports B
        ENDIF

; =============================================================================
;  Events
;
;    [d body]  gives the body to event d, 0-3; [d] clears it (see h_def).
;              [4 to [9 are reserved: the checked build stops with W, the
;              unchecked one takes them as '[ '.
;    [0 error  checked builds, every error but B: both stacks are cleared,
;              ( addr code -- ) is pushed, and its ']' ends the program
;              (running [2). It stays set. An error whose place is in [0's
;              own text, from its first character to its ']', does not run
;              it: it is reported, and the program ends.
;    [1 break  Ctrl-C, at the break poll or while '?' waits. Its ']' takes a
;              flag: 0 ends the program (running [2), else it carries on.
;    [2 end    every ending: the NUL, '\' with no closer, a stop by Ctrl-C or
;              by an error (after its report). Both stacks are cleared
;              first, and [1 and [2, so a Ctrl-C during it stops at once.
;    [3 idle   while 0? waits with no key; its ']' goes back to the '?'.
;
;  While [1 or [3 runs, its own cell is clear: the event behaves as unset.
;  The body goes back in its cell when it returns. Such a body is called
;  with three entries on the return stack (the hardware stack): where to
;  carry on, the body (to put back), and a stub, a NUL in this image. ']' reaches
;  the NUL, the inner loop goes to endprog as for any NUL, and evend tells
;  the stubs apart by the IP. [0 and [2 push only the end stub: they never
;  come back.
;
;  A body runs between commands: at the break poll (pkey), at an ending, or
;  after '?' has been abandoned, with the IP back on the '?' so that it runs
;  again, with the same count, when the body returns. The poll and '?' are
;  told apart by where ctlc was called from (see evbrk).
; =============================================================================
;  The stubs are four NULs in one page, one for each event number: evgo2
;  pushes evst + the event, and evend finds the event again from the IP.
; =============================================================================
; evbrk: Ctrl-C with [1 set (ctlc runs on into it). On the stack: where ctlc
; was called from, pkey (the poll) or a getk in '?' (in h_key and line, which
; follow h_key). Its page tells them apart: pkey is in a page below h_key's,
; a long way down. From the poll the program carries on at the IP; from '?'
; the '?' runs again: its count is still TOS (h_key counts down a copy,
; and line puts minus the count back).
evbrk:  PLA
        PLA                     ; the return address's high byte
        CMP     #>h_key
        LDY     #1              ; (the event)
        BCC     evcall          ; the poll
        IF      ((next&0FF00h)-(h_key&0FF00h))=0
        .ERROR  evbrk: the break poll and h_key are in the same page
        ENDIF
; evq: abandon the '?' (Y = the event): the step frame goes, the IP is back
; on the '?', and the body is called.
evq:    PLA
        PLA
        LDA     IP
        BNE     evq1
        DEC     IP+1
evq1:   DEC     IP              ; (and on into evcall)
; evcall: run the body of [1 or [3 and come back. Y = the event (1 or 3), IP
; = where to carry on. The data stack is kept.
evcall: LDA     IP+1
        PHA
        LDA     IP
        PHA                     ; where to carry on
        JSR     ldip
        PHA
        LDA     IP
        PHA                     ; the body, to put back
        LDA     #0
        STA     EVH,Y           ; and its cell is clear while it runs
        BEQ     evgo2           ; always: the stub, and into the body
; evend: every ending comes here (step's NUL, error, \ with no closer). A NUL
; that was the stub of [1 or [3 is a body returning: the IP is just past it,
; and the IP's low byte less evst + 1 is the event.
evend:  LDA     IP+1
        CMP     #>evst
        BNE     eve2
        LDA     IP
        SBC     #(evst+1)&0FFh  ; (the carry is set)
        TAY                     ; the event, if it is 1 or 3
        AND     #0FDh
        CMP     #1
        BNE     eve2            ; an end stub, or no stub at all
        PLA
        PLA                     ; the step frame
        PLA
        STA     EVL,Y
        PLA
        STA     EVH,Y           ; the body goes back
        CPY     #3
        BEQ     evr             ; idle: carry on (the carry is set)
        SEC
        JSR     flag            ; (it keeps the carry)
        BEQ     eve2            ; break, with 0: the end
evr:    JMP     hret2           ; IP = where to carry on: ']' does the rest
; The end: run [2 if it is set, with both stacks cleared. [1 and [2 are
; cleared, so a Ctrl-C now stops at once.
eve2:   LDY     #2
        JSR     ldip            ; IP = [2's body
        BEQ     eve9
        LDA     #0
        STA     EVH+1
        STA     EVH+2
        LDX     #DSE            ; the data stack is cleared
; evgo: the return stack is cleared, the end stub is pushed, and the body at
; IP runs. X = the data stack, cleared ([0 has pushed onto it). Y = the
; event, 0 or 2.
evgo:   TXA
        LDX     #0FFh
        TXS
        TAX
; evgo2: push the stub of event Y, and run the body at IP.
evgo2:  LDA     #>evst
        PHA
        TYA
        CLC
        ADC     #evst&0FFh
        PHA
        JMP     next
eve9:   JMP     EXIT
; The stubs: NULs, which a body's ']' returns to. evst + the event: [0 and
; [2 end the program, [1 is a break body, [3 an idle body. The IP just past
; the last one must be in their page too: the pad sees to that
; (testing/chktab6502.py checks it).
evpad:
        DS      (((evpad&0FFh)+4)&100h)/256*(256-(evpad&0FFh))
evst:   DB      0               ; an error body returns here: the end
evstb:  DB      0               ; a break body returns here,
        DB      0               ;   an end body here: the end
evsti:  DB      0               ;   and an idle body here

        IF      FULLR
; e_undef (the fast build): the word cells of undefined words hold 0000h. A
; call there reads the byte at 0000h, which is IP's own low byte: 00h while
; IP is 0000h, so the call reads a NUL with IP in page zero, where no program
; can be. The call is undone first: the step frame and the return address
; come off the hardware stack, and the place is the call letter (the return
; address - 1).
e_undef:PLA
        PLA                     ; the step frame
        PLA
        SEC
        SBC     #1
        STA     PLACE
        PLA
        SBC     #0
        STA     PLACE+1
        INC     RSV
        INC     RSV             ; R: does not count the call
        LDA     #'U'
        JMP     error
endprog:LDA     IP+1            ; IP in page zero: an undefined word
        BEQ     e_undef
        JMP     evend           ; every ending goes through evend
        ENDIF

; step: read one character and sort it by range.
;    00h          end of program
;    01h-20h, 7Fh-FFh   ignored
;    30h-39h      digit: read a whole number
;    41h-5Ah      A-Z: call the word in that letter's cell
;    61h-7Ah      a-z: push the address of that letter's cell
;    the rest     punctuation: jump through PTAB, 32 entries, in code order
; Every way out of the sort has the carry clear, except "ignored". A checked
; build stops on 80h-FFh (X) and still ignores DEL.
step:   JSR     getc            ; flags follow A
        BEQ     endprog
        SEC
        SBC     #21h            ; A = c - 21h
        BCC     ign             ; 01h-20h
        CMP     #0Fh
        BCC     punct           ; 21h-2Fh: index 0-14
        SBC     #0Fh            ; (carry set) A = c - 30h
        CMP     #10
        BCC     digit
        CMP     #11h
        BCC     p3a             ; 3Ah-40h
        SBC     #11h            ; (carry set) A = c - 41h
        CMP     #1Ah
        BCC     upper           ; 41h-5Ah
        CMP     #20h
        BCC     p5b             ; 5Bh-60h
        CMP     #3Ah
        IF      1-SBASEU
        BCC     lower           ; 61h-7Ah: A = 20h-39h
        ENDIF
        IF      SBASEU
        BCC     lowq            ; 61h-7Ah: A = 20h-39h
        ENDIF
        CMP     #3Eh
        IF      1-CHECKED
        BCS     ign             ; 7Fh-FFh
        ENDIF
        IF      CHECKED
        BEQ     ign             ; 7Fh
        BCS     e_resv          ; 80h-FFh: reserved
        ENDIF
        ; The three adjustments below chain. Each ADC adds the carry the one
        ; before it left, which the constants allow for.
        SBC     #1Ah            ; 7Bh-7Eh: (carry clear: -1Bh) index 28-31
p5b:    ADC     #0F6h           ; 5Bh-60h: -10 (-9 when chained), index 22-27
p3a:    ADC     #5              ; 3Ah-40h: +5 (+6 when chained), index 15-21
punct:  ASL                     ; (the index is small: the carry stays clear)
        TAY
        LDA     PTAB+1,Y
        PHA
        LDA     PTAB,Y
        PHA
ign:    RTS                     ; RTS trick: goes to the handler. Reached
                                ; directly, it just ends an ignored character.
        IF      1-FULLR
endprog EQU     evend           ; every ending goes through evend
        ENDIF

; SYSC: the two system cells, copied at the start of every run (no code
; falls into it)
SYSC:   DB      0,HEAPLIM,VFLAGS&0FFh,VFLAGS/256 ; the two system cells

; A-Z: call the word. The return address (the IP after the letter) goes on
; the return stack, and the IP becomes the address in the letter's cell.
upper:  ASL
        TAY
        SEC
        JMP     pushn           ; (out of a branch's reach: as fast as BCS)


; Digits: the first one is in A; read the rest of the number.
digit:  LDY     #0
        JSR     pushay
        JMP     rdnum

; a-z: push the cell's address (the cell is the variable)
lower:  ASL
        LDY     #>LET
        BNE     pushay          ; always

puship: LDA     IP              ; push the reading position
        LDY     IP+1
; pushay: push a cell: A = its low byte, Y = its high byte
pushay: PHA
        JSR     push
        PLA
        STA     TL
        STY     TH
        RTS

        IF      SBASEU
; a-z, in the unchecked QK builds: a variable followed by '@', '!' or '^'
; is fetched, stored or added to in the same step (x@ is the commonest pair in most
; programs). A checked build checks the stacks between the two, so it keeps
; them apart. (pvar calls lower, which only pushes.)
lowq:   ASL
        STA     T0              ; the cell's offset in the letter page
        LDY     #0
        LDA     (IP),Y
        CMP     #'@'
        BEQ     lwf
        CMP     #'!'
        BEQ     lws
        CMP     #'^'
        BEQ     lwu
        LDA     T0
        LDY     #>LET
        BNE     pushay          ; always: the address
lwu:    JSR     incip           ; x^: push the address, and on into '^'
        LDA     T0
        LDY     #>LET
        JSR     pushay
        CLC
        JMP     h_upd
lwf:    JSR     incip           ; x@: TOS = the cell's value
        JSR     push
        LDY     T0
        LDA     LET,Y
        STA     TL
        LDA     LET+1,Y
        STA     TH
        RTS
lws:    JSR     incip           ; x!: the cell = TOS, and NOS comes up
        LDY     T0
        LDA     TL
        STA     LET,Y
        LDA     TH
        STA     LET+1,Y
        JMP     drop
        ENDIF

        IF      QK
;  ---- Speed-ups (QK builds) ---------------------------------------------
;  The skip cache and the faster skip are at skip, '*' at h_mul and '/' at
;  udiv; x@ and x! (unchecked) at lowq, above.
        ENDIF




; '[' followed by a letter stores the body's address in that letter's cell:
; uppercase is a word, lowercase a variable. Followed by a digit 0-3 it
; stores it in that event's cell (see "Events"), or 0 for '[d]', which
; clears it. Followed by a space it pushes the body's address instead.
; Either way it then skips to the matching ']'. (The unchecked build takes
; anything else as the space; the checked build stops on it.)
; evdef: not a letter. Y = the character - 'A', and the carry is set.
evdef:  TYA
        ADC     #'A'-'0'-1      ; a digit gives 0-9
        CMP     #4
        IF      1-CHECKED
        BCS     def2            ; not an event: an anonymous block
        ENDIF
        IF      CHECKED
        BCS     def1            ; not an event
        ENDIF
        STA     T0              ; the event
        JSR     peek
        EOR     #']'            ; '[d]': the high byte 0 clears it
        BEQ     evd1
        LDA     IP+1            ; (not 0: no body is in page zero)
evd1:   LDY     T0
        STA     EVH,Y
        LDA     IP
        STA     EVL,Y
        BCC     skdef           ; always: the carry is clear (CMP #4)
        IF      CHECKED
def1:   CPY     #' '-'A'+256
        BEQ     def2
; W: anything but a letter or a space after [. The place is that character,
; one past the [.
        INC     PLACE
        BNE     eb1
        INC     PLACE+1
eb1:    LDA     #'W'
        DB      2Ch             ; (BIT abs: hides the next instruction)
e_resv: LDA     #'X'            ; a reserved byte, 80h-FFh (from step)
        JMP     error
        ENDIF

        IF      QK
; A true ')' reads the block start where it is, under the step frame,
; instead of popping it and pushing it back. The break key is looked at as
; pnext would.
closeq: TXA                     ; (TSX trashes X)
        TSX
        LDY     103h,X
        STY     IP
        LDY     104h,X
        STY     IP+1
        TAX
        DEC     CDOWN
        BEQ     cq1
        RTS                     ; into the loop
cq1:    PLA
        PLA                     ; the step frame
        JMP     pkey
        ENDIF

        IF      CHECKED
; A false ( skips: the wrong closer for it is ].
skpar:  LDA     #']'
        BNE     skip            ; always
        ENDIF
h_def:  JSR     getc
        SEC
        SBC     #'A'            ; a letter gives 0-25 or 32-57: lowercase
        TAY                     ;   lands 64 bytes up
        AND     #0DFh           ; fold case: 0-25 only for a letter
        CMP     #26
        BCS     evdef           ; not a letter
        TYA
        ASL
        TAY                     ; Y -> the cell
        LDA     IP
        STA     LET,Y
        LDA     IP+1
        STA     LET+1,Y
        BNE     skdef           ; always: no program is in page zero
def2:   JSR     puship          ; an anonymous block: push its address
skdef:
        IF      CHECKED
        LDA     #')'            ; the wrong closer for [
        ENDIF

; skip: read past text to the closer at this level, and return it in A,
; with Y = 0 and Z clear (h_open and relse count on both). Brackets of both
; kinds count together; strings are stepped over whole. A NUL first ends the
; program.
; In the checked build A holds, on the way in, the wrong closer for the
; opener that started the skip, kept in T0: ] for (, ) for [, and 0 for \,
; which takes either. Meeting the wrong closer at this level, or the end
; (a NUL, or a string that runs into it), stops with N, except for \,
; which then ends the program as before.
skip:
        IF      CHECKED
        STA     T0
        ENDIF
        IF      1-QK
        LDA     #0
        STA     D1              ; depth
sk1:    JSR     getc
        ENDIF
        IF      (1-QK)*(1-CHECKED)
        BEQ     sknu            ; (endprog is out of reach)
        ENDIF
        IF      (1-QK)*CHECKED
        BEQ     sknul
        ENDIF
        IF      1-QK
        CMP     #22h
        BNE     sk2
        JSR     skipstr         ; leaves A = 22h (11h when checked), which
                                ;   matches nothing below
        ENDIF
        IF      (1-QK)*CHECKED
        BEQ     sknul           ; the string ran into the end
        ENDIF
        IF      1-QK
sk2:    CMP     #'('
        BEQ     sk3
        CMP     #'['
        BEQ     sk3
        CMP     #')'
        BEQ     sk4
        CMP     #']'
        BNE     sk1
sk4:    DEC     D1
        BPL     sk1
        ENDIF
        IF      (1-QK)*CHECKED
        CMP     T0
        BEQ     e_nest          ; the wrong kind
        ENDIF
        IF      1-QK
        RTS                     ; the closer at this level
sk3:    INC     D1
        BNE     sk1
        ENDIF
        IF      (1-QK)*(1-CHECKED)
sknu:   JMP     evend           ; a NUL: the end of the program
        ENDIF
        IF      QK
; The skip cache (QK builds). Nearly every skip is one that has happened
; before (a loop skips the same false block on every pass), so the first
; scan from each place is remembered: 64 entries of {start, the closer's
; address}, in CPAGE, found by the start's low byte times 4. Only skips that
; start in the program text are kept (the line buffer changes); the cache is
; emptied when the program starts. A program that changes its own text while
; it runs is not looked after. A miss writes the start into its entry at
; once, and keeps the entry's place in SKE (3, which no entry has, for a skip
; that is not kept), so that the end can go in when the scan finds it. A scan
; that fails (a NUL, or the wrong closer) clears the entry's start (skf), so
; that a half-written entry is never found: [0 or [2 may skip from the same
; place again.
        LDY     #3              ; (no entry)
        LDA     IP+1
        CMP     #>PROG
        BCC     sks             ; below the program text: no cache
        LDA     IP
        ASL
        ASL
        TAY                     ; Y -> the entry
        LDA     IP
        CMP     CPAGE*256,Y
        BNE     skm
        LDA     IP+1
        CMP     CPAGE*256+1,Y
        BNE     skm
        LDA     CPAGE*256+2,Y   ; a hit: the IP goes to the closer, which is
        STA     IP              ;   read
        LDA     CPAGE*256+3,Y
        STA     IP+1
        LDY     #0
        LDA     (IP),Y
        JMP     incip
skm:    LDA     IP              ; a miss: the entry's start now, its end when
        STA     CPAGE*256,Y     ;   the scan has found it
        LDA     IP+1
        STA     CPAGE*256+1,Y
sks:    STY     SKE             ; the entry, or 3 for none
        LDY     #0
        STY     D1              ; depth
; The scan reads at IP+Y. Most characters are nothing to it, and two range
; tests rule them out: * to Z, and ^ and up. Only NUL " ( ) [ ] count.
sq1:    LDA     (IP),Y
        INY
        BEQ     sqw
sq2:    CMP     #5Eh
        BCS     sq1             ; ^ _ ` a-z { | } ~ and up: nothing
        CMP     #5Bh
        BCS     sqb             ; [ \ ]
        CMP     #2Ah
        BCS     sq1             ; * to Z: nothing
        CMP     #28h
        BEQ     sqo             ; (
        BCS     sqc             ; )
        CMP     #22h
        BEQ     sqq             ; a string
        CMP     #1
        BCS     sq1             ; the rest below '(': nothing
        ENDIF
        IF      QK
; skf: the scan has failed. The entry gets a start of 00xxh, which matches
; no skip. (With no entry, SKE is 3, and the 0 goes into the low byte of
; entry 1's start: that entry is for starts whose low byte is 01h, 41h, 81h
; or C1h, so it matches no skip either, and is only lost.) Then a NUL ends
; the program; in the checked build ( and [ stop with N.
skf:    LDY     SKE
        LDA     #0
        STA     CPAGE*256+1,Y
        ENDIF
        IF      QK*CHECKED
        LDA     T0
        BNE     e_nest          ; ( and [ stop with N
        ENDIF
        IF      QK
        JMP     evend           ; NUL, or \ with no closer: the end
        ENDIF
        IF      QK
sqw:    INC     IP+1            ; Y went round: on into the next page
        BNE     sq2             ; always
sqq:    JSR     sqip            ; a string: step over it
        JSR     skipstr
        ENDIF
        IF      QK*CHECKED
        BEQ     skf             ; the string ran into the end
        ENDIF
        IF      QK
        LDY     #0
        BEQ     sq1             ; always
sqo:    INC     D1              ; an opener
        JMP     sq1
sqb:    CMP     #5Ch
        BEQ     sq1             ; '\' is nothing here
        BCC     sqo             ; [
sqc:    DEC     D1              ; ) ]
        BPL     sq1
        JSR     sqip            ; the closer at this level: the IP past it
        ENDIF
        IF      QK*CHECKED
        CMP     T0
        BEQ     skf             ; the wrong kind (T0 is not 0: N)
        ENDIF
        IF      QK
        PHA
        LDY     SKE             ; the entry, if the skip is kept
        CPY     #3
        BEQ     sq9
        LDA     IP
        SEC
        SBC     #1
        STA     CPAGE*256+2,Y   ; the closer's address
        LDA     IP+1
        SBC     #0
        STA     CPAGE*256+3,Y
sq9:    LDY     #0              ; (Y = 0 and Z clear on the way out, as the
        PLA                     ;   other skips leave them)
        RTS                     ; the closer at this level
; sqip: IP = IP + Y. Keeps A.
sqip:   PHA
        TYA
        CLC
        ADC     IP
        STA     IP
        BCC     sp1
        INC     IP+1
sp1:    PLA
        RTS
        ENDIF
        IF      CHECKED*(1-QK)
sknul:  LDA     T0
        BNE     e_nest          ; ( and [ stop with N
        JMP     evend           ; \ ends the program
        ENDIF
        IF      CHECKED
; The end of '$' (h_print): the string's address goes back into TOS; then a
; closing quote drops it, and a NUL (the carry clear) is Q.
pq:
        ENDIF
        IF      FULLR
        PLA
        STA     TL
        PLA
        STA     TH
        ENDIF
        IF      CHECKED
        BCS     pdrop
        CPX     #DSE            ; a NUL: Q, unless '$' had nothing on the
pqs:    LDA     #'s'            ;   stack at all (X at the empty mark): s
        BCS     ejmp2
e_quote:LDA     #'Q'            ; a string runs into the end
        DB      2Ch             ; (BIT abs: hides the next instruction)
e_nest: LDA     #'N'            ; a skip from ( or [ found the wrong closer
ejmp2:  JMP     error           ;   or the end: the place is the opener
        ENDIF

; 22h pushes the address of the text after it and skips the string.
h_str:  JSR     puship
        IF      CHECKED
        JSR     skipstr
        BEQ     e_quote         ; it ran into the end: the place is the 22h
        RTS
        ENDIF
; skipstr: IP is inside a string; step past its closing quote. '/' escapes
; the next character, so '/"' does not end it.
; Unchecked, it returns with Z set and A = 22h, and it does not look for the
; end. Checked, it returns with Z clear and A = 11h, or with Z set if the
; text ended first (a NUL, also one just after '/').
        IF      1-CHECKED
skipstr:JSR     getc
        CMP     #'/'
        BEQ     ss0
        CMP     #22h
        BNE     skipstr
        RTS
ss0:    JSR     incip
        BNE     skipstr         ; A is '/' here
        ENDIF
        IF      CHECKED
skipstr:JSR     getc
        BEQ     ss9             ; the end
        CMP     #'/'
        BNE     ss1
        JSR     getc            ; the escaped character
        BNE     skipstr
ss9:    RTS                     ; the end, just after '/'
ss1:    CMP     #22h
        BNE     skipstr
        LSR                     ; A = 11h, Z clear
        RTS
        ENDIF

; =============================================================================
;  Console
; =============================================================================

; '$' prints the string at TOS, decoding escapes: '/' plus a character from
; 60h to 7Eh is one of the escapes at pesc; /; is CR LF; '/' plus any other
; character clears that character's bit 6 (/M is CR, /? is DEL's '?'; '/'
; and '"' have no bit 6, so // and /" give themselves). TOS walks along the
; string; the checked build keeps the address on the hardware stack
; meanwhile, for a Q report (see pq).
        IF      FULLR
h_print:LDA     TH
        PHA
        LDA     TL
        PHA
        BCC     pr0             ; always: the carry is clear on the way in
        ENDIF
        IF      1-FULLR
h_print EQU     pr0
        ENDIF
pesc0:  JSR     pesc            ; (an escape, and back into the loop)
pr0:    JSR     tosget
        CMP     #22h
        IF      1-CHECKED
        BEQ     pdrop
        ENDIF
        IF      CHECKED
        BEQ     pq              ; the closing quote, with the carry set
        TAY                     ; (Y is free here)
        BEQ     pq              ; a NUL, with the carry clear
        ENDIF
        CMP     #'/'
        BNE     pr1
        JSR     tosget
        CMP     #60h
        BCC     pr2
        CMP     #7Fh
        BCC     pesc0           ; 60h-7Eh, and the carry is clear
pr2:    CMP     #'#'            ; /# /$ /% (23h-25h) go to pesc too
        BCC     pr4
        CMP     #'%'+1
        BCC     pesc0           ; (the carry is clear)
pr4:    CMP     #';'            ; /; is CR LF
        BNE     pr3
        LDA     #13
        JSR     CONOUT
        LDA     #10
pr3:    AND     #0BFh
pr1:    JSR     CONOUT
        JMP     pr0

h_emit: LDA     TL              ; "'"
        JSR     CONOUT
pdrop:  JMP     drop

; tosget: A = the byte at TOS, and TOS moves on.  inctos: TOS moves on.
tosget: LDY     #0
        LDA     (TL),Y
inctos: INC     TL
        BNE     tg1
        INC     TH
tg1:    RTS

; pesc: the escapes of '$'. A = the character after the '/', 60h to 7Eh or
; 23h to 25h, and the carry is clear. Each returns into the loop.
;    /a-/z   print the variable, as '#' does
;    /# /$ /%  ( n addr -- addr ): print the cell under the string's address
;            signed, in hex (four digits) or unsigned, and drop it
;    /{      clear the screen, the cursor to the top left
;    /}      clear from the cursor to the end of the line
;    /|  /`  show the cursor, hide it
;    /~      ( row col addr -- addr ): the cursor to that row and column,
;            from 0. The two cells under TOS (the string's address) go.
; A - 7Bh sorts them: { 0, | 1, } 2, ~ 3 with the carry set, and # A8h,
; $ A9h, % AAh, ` E5h, a-z E6h-FFh with it clear.
        IF      1-ANSI
; With ANSI = 0 the machine's routines do the work.
pesc:   SBC     #7Ah            ; (the carry is clear: - 7Bh)
        BCC     pe1
        BEQ     pcls            ; {
        LSR                     ; | 0, } 1, ~ 1; the carry set for | and ~
        BEQ     pcur            ; |  show: the carry is set
        BCS     pat             ; ~
        JMP     CONEOL          ; }
pcls:   JMP     CONCLS
pe1:    CMP     #0E6h
        BCS     pvar
        CMP     #0E5h
        BCC     pnum            ; # $ %
pcur:   JMP     CONCUR          ; `  hide: the carry is clear
        ENDIF
; /~: the column is NOS, the row the cell under it.
pat:
        IF      CHECKED
        CPX     #DSE-2          ; fewer than two cells under TOS: s
        ENDIF
        IF      CHECKED-SHORTR*ANSI
        BCS     e_atu
        ENDIF
        IF      SHORTR*ANSI
        BCS     pqs             ; (pq's s, with the carry set: in reach here)
        ENDIF
        IF      1-ANSI
        LDY     DSL,X           ; the column
        LDA     DSL+1,X         ; the row
        INX
        INX
        JMP     CONAT
        ENDIF
        IF      ANSI
; ESC [ row+1 ; col+1 H (ANSI counts from 1). The row's cell and TOS change
; places first: then '#' prints the row and drops it, prints the column and
; drops it, and TOS is the string's address again.
        INX
        JSR     h_swap
        DEX
        LDY     #M_CSI-MSG
        JSR     prs             ; ESC [
        JSR     inctos
        JSR     h_num           ; the row + 1
        LDA     #';'
        JSR     CONOUT
        JSR     inctos
        JSR     h_num           ; the column + 1
        LDA     #'H'
        JMP     CONOUT
        ENDIF
        IF      CHECKED-SHORTR*ANSI
e_atu:  JMP     e_stack         ; (X is FAh-FCh: an underflow)
        ENDIF
; a-z: the carry is set. A + 3Ah is the letter - 41h, as step hands it to
; lower: that pushes the variable's address, '@' fetches it, and '#' (next)
; prints it and drops it: TOS is the string's address again.
pvar:   ADC     #39h
        JSR     lower
        JSR     h_fetch

; '#' prints TOS as a signed decimal number, with no space after it. The
; digits are divided off and held on the hardware stack, ended by a 0.
h_num:  LDA     TH
        BPL     pn1
        LDA     #'-'
        JSR     CONOUT
        JSR     neg
pn1:    LDA     #10
        STA     D0
        LDA     #0
        STA     D1
        PHA                     ; the end marker
pn2:    JSR     udiv
        LDA     T0              ; the remainder
        ORA     #'0'
        PHA
        LDA     TL
        ORA     TH
        BNE     pn2
pn3:    PLA
        BEQ     pdrop
        JSR     CONOUT
        JMP     pn3

; pnum: /# /$ /% (from pesc). A = A8h, A9h or AAh. The cell and the string's address change
; places; then '#', its unsigned part (pn1) or phex prints the cell and drops
; it, and TOS is the string's address again.
pnum:
        IF      CHECKED
        CPX     #DSE-1          ; no cell under TOS: s
        ENDIF
        IF      CHECKED-SHORTR*ANSI
        BCS     e_atu
        ENDIF
        IF      SHORTR*ANSI
        BCS     pqs
        ENDIF
        PHA
        JSR     h_swap
        PLA
        CMP     #0A9h
        BEQ     phex            ; $
        BCS     pn1             ; %: unsigned
        BCC     h_num           ; #: signed
; phex: print TOS as four hex digits, and drop it.
phex:   LDA     TH
        JSR     phb
        LDA     TL
        JSR     phb
        JMP     drop
; phb: print A as two hex digits. phd: print A (0-15) as one.
phb:    PHA
        LSR
        LSR
        LSR
        LSR
        JSR     phd
        PLA
        AND     #0Fh
phd:    CMP     #0Ah
        BCC     phd1
        ADC     #6              ; A-F: + 7 with the carry, then '0' below
phd1:   ADC     #'0'
        JMP     CONOUT

        IF      ANSI
; With ANSI = 1 they are sequences, each a message at MSG, printed by prs,
; which pesc runs on into. (It sits here, just above prs, for that.)
pesc:   SBC     #7Ah            ; (the carry is clear: - 7Bh). Y is 0, as
                                ;   tosget leaves it, and M_CLS is the first
                                ;   message: Y already points at it
        BCC     pe1
        BEQ     prs             ; {  ESC [ H ESC [ J
        LDY     #M_SHOW-MSG
        LSR                     ; | 0, } 1, ~ 1; the carry set for ~
        BEQ     prs             ; |  ESC [ ? 2 5 h
        BCS     pat             ; ~
        LDY     #M_EOL-MSG      ; }  ESC [ K
        BNE     prs             ; always
pe1:    CMP     #0E6h
        BCS     pvar
        CMP     #0E5h
        BCC     pnum            ; # $ %
        LDY     #M_HIDE-MSG     ; `  ESC [ ? 2 5 l, and on into prs
        ENDIF
        IF      FULLR+ANSI
; prs: print the message at MSG+Y; its last byte has bit 7 set. Y ends just
; past it, at the next message.
prs:    LDA     MSG,Y
        PHA
        AND     #7Fh
        JSR     CONOUT
        INY
        PLA
        BPL     prs
        RTS

MSG:
        ENDIF
        IF      ANSI
M_CLS:  DB      27,'[','H',27,'[','J'+80h ; (the first: pesc counts on it)
M_SHOW: DB      27,'[','?','2','5','h'+80h
M_HIDE: DB      27,'[','?','2','5','l'+80h
M_EOL:  DB      27,'[','K'+80h
M_CSI:  DB      27,'['+80h
        ENDIF
        IF      FULLR
M_ERR:  DB      13,10,'Err',' '+80h
        DB      ' @',' '+80h
        ENDIF
        IF      FULLR+SHORTR*ANSI
M_NL:   DB      13,10+80h
        ENDIF
        IF      FULLR
M_STK:  DB      13,10,'D'
M_C:    DB      ':'+80h         ; (M_STK's last byte)
M_CD:   DB      ': ..','.'+80h
M_RTN:  DB      13,10,'R',':'+80h
        ENDIF





; rdnum: TOS = TOS*10 + digit for each digit at IP. Wraps at 16 bits. The
; test is at the bottom so the loop closes with a branch. Returns with the
; carry set.
rd1:    JSR     incip           ; (keeps A = the digit)
        ASL     TL
        ROL     TH              ; x2
        CLC
        ADC     TL
        STA     T0
        LDA     TH
        ADC     #0
        TAY                     ; Y:T0 = x2 + digit
        ASL     TL
        ROL     TH
        ASL     TL
        ROL     TH              ; x8
        CLC
        LDA     TL
        ADC     T0
        STA     TL
        TYA
        ADC     TH
        STA     TH              ; x8 + x2 + digit
rdnum:  JSR     isdig
        BCC     rd1
        RTS

; ldip: IP = the body in event cell Y. Returns with A = its high byte and
; the zero flag set if the cell is clear. Keeps X and Y.
ldip:   LDA     EVL,Y
        STA     IP
        LDA     EVH,Y
        STA     IP+1
        RTS

; isdig: A = the character at IP minus '0'; the carry is clear if it is a
; digit. Y = 0.
isdig:  JSR     peek
        SEC
        SBC     #'0'
        CMP     #10
        RTS

; =============================================================================
;  Reading the program
;    peek: A = the character at IP, IP unchanged, Y = 0
;    getc: the same, then IP moves on; flags follow A
;    incip: IP moves on; keeps A, the carry and Y
; =============================================================================
; rdhex: if IP is at a hex digit (0-9, A-F, a-f), return its value in A with
; the carry clear and IP moved on; otherwise the carry is set and IP stays.
; Y = 0.
rdhex:  JSR     isdig
        BCC     rh1
        AND     #0DFh
        SBC     #11h            ; (the carry is set)
        CMP     #6
        BCS     rh9
        ADC     #10
rh1:    BCC     incip           ; always: the carry is clear
rh9:    RTS

peek:   LDY     #0
        LDA     (IP),Y
        RTS
getc:   JSR     peek
incip:  INC     IP
        BNE     ic1
        INC     IP+1
ic1:    ORA     #0
        RTS

        IF      FULLR
; rstip: point IP at the start of the program (for the full report)
rstip:  LDA     #<PROG
        STA     IP
        LDA     #>PROG
        STA     IP+1
        RTS
        ENDIF

; =============================================================================
;  Stack
; =============================================================================

; flag: pops TOS and returns with Z set if it was 0. Keeps the carry.
flag:   LDA     TL
        ORA     TH
        JSR     drop
        TAY                     ; (drop's INX changed the flags)
        RTS

; '!' ( n addr -- ) is '.' plus the high byte. Both end in drop.
h_store:
        IF      CHECKED
        JSR     chka1           ; both bytes must be in the program's space
        ENDIF
        LDA     DSH,X
        LDY     #1
        STA     (TL),Y
h_cstore:                       ; '.' ( c addr -- )
        IF      CHECKED
        LDA     TH
        JSR     chkst
        ENDIF
        LDA     DSL,X
        LDY     #0
        STA     (TL),Y
        INX                     ; falls into drop

; drop: ';' and every drop. It works through Y, so A and the carry are kept;
; it returns with Z clear.
drop:   LDY     DSL,X
        STY     TL
        LDY     DSH,X
        STY     TH
        INX
        RTS


; =============================================================================
;  Arithmetic and logic. Effects are ( NOS TOS -- result ).
; =============================================================================
; The logic operators leave the carry as they found it, clear, so they can
; branch to fin.
h_and:  LDA     DSL,X
        AND     TL
        STA     TL
        LDA     DSH,X
        AND     TH
        BCC     fin             ; always

; The dispatch table: one handler per punctuation character, in code order.
; Entries are handler-1 for the RTS trick. It must be in one page: a read of
; it that crosses a page costs a cycle (testing/chktab6502.py checks it).
PTAB:   DW      h_store-1       ; !
        DW      h_str-1         ; "
        DW      h_num-1         ; #
        DW      h_print-1       ; $
        DW      h_swap-1        ; %
        DW      h_and-1         ; &
        DW      h_emit-1        ; '
        DW      h_open-1        ; (
        DW      h_close-1       ; )
        DW      h_mul-1         ; *
        DW      h_add-1         ; +
        DW      h_cfetch-1      ; ,
        DW      h_sub-1         ; -
        DW      h_cstore-1      ; .
        DW      h_div-1         ; /
        DW      push-1          ; :
        DW      drop-1          ; ;
        DW      h_lt-1          ; <
        DW      h_eq-1          ; =
        DW      h_gt-1          ; >
        DW      h_key-1         ; ?
        DW      h_fetch-1       ; @
        DW      h_def-1         ; [
        DW      h_break-1       ; \
        DW      h_ret-1         ; ]
        DW      h_upd-1         ; ^
        DW      h_alloc-1       ; _
        DW      h_grave-1       ; `
        DW      h_tor-1         ; {
        DW      h_or-1          ; |
        DW      h_fromr-1       ; }
        DW      h_neg-1         ; ~

h_or:   LDA     DSL,X
        ORA     TL
        STA     TL
        LDA     DSH,X
        ORA     TH
        BCC     fin             ; always

; '^' ( n addr -- new ): add n to the cell at addr, store the sum there and
; leave it. It wraps at 16 bits, as '+' does. The checked build tests the
; address as '!' does, before anything comes off the stack.
h_upd:
        IF      CHECKED
        JSR     chka1           ; both bytes must be in the program's space
        ENDIF                   ;   (and the carry is still clear)
        LDY     #0
        LDA     (TL),Y
        ADC     DSL,X           ; (the carry is clear)
        STA     (TL),Y
        PHA
        INY
        LDA     (TL),Y
        ADC     DSH,X
        STA     (TL),Y
        STA     TH
        PLA
        STA     TL
        INX
        RTS

h_sub:  JSR     neg             ; a - b = a + (-b)
h_add:  CLC
        LDA     DSL,X
        ADC     TL
        STA     TL
        LDA     DSH,X
        ADC     TH              ; falls into fin

; fin: finish a two-operand op: A = the high byte of the result
fin:    STA     TH
        INX
        RTS

; absv: TOS = |TOS|.  negm: TOS = -TOS if the N flag is set.
absv:   LDA     TH
negm:   BPL     ab9
; neg: TOS = -TOS, and '~'
h_neg:
neg:    SEC
        LDA     #0
        SBC     TL
        STA     TL
        LDA     #0
        SBC     TH
        STA     TH
ab9:    RTS

; Signed compares: a - b sets N and V; N xor V is "a < b". The carry ends up
; clear for true, and bool turns it into -1 (true) or 0 (both pop NOS first).
h_gt:   JSR     h_swap          ; a > b is b < a
h_lt:   LDA     DSL,X
        CMP     TL
        LDA     DSH,X
        SBC     TH
        BVS     lt1
        EOR     #80h
lt1:    ASL
        INX                     ; (keeps the carry; never leaves X at 0)
        BNE     bool            ; always

h_eq:   JSR     h_sub           ; a - b: zero if equal; A = its high byte
        ORA     TL
        CMP     #1              ; carry clear if A = 0
bool:   LDA     #0
        ADC     #0FFh           ; carry clear: FF, set: 00
        STA     TL
        STA     TH
        RTS

; '*': the classic shift-right multiply. The multiplier leaves TH:TL from the
; bottom while the product comes in at the top, through A:T0 above it; after
; 16 rounds TH:TL hold the low 16 bits, which are all that is kept.
        IF      FAST
; (the fast build: as QK below, the rounds unrolled, with Y for the upper
; half's high byte while the low one is added)
h_mul:  LDA     TH
        BEQ     mq8
        LDA     DSH,X
        BEQ     mqs
        JMP     mq16            ; (out of a branch's reach)
mqs:    JSR     h_swap
mq8:    LDA     #0
        STA     T0
        LSR     TL
        BCC     mu0
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mu0:    ROR
        ROR     T0
        ROR     TL
        BCC     mu1
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mu1:    ROR
        ROR     T0
        ROR     TL
        BCC     mu2
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mu2:    ROR
        ROR     T0
        ROR     TL
        BCC     mu3
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mu3:    ROR
        ROR     T0
        ROR     TL
        BCC     mu4
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mu4:    ROR
        ROR     T0
        ROR     TL
        BCC     mu5
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mu5:    ROR
        ROR     T0
        ROR     TL
        BCC     mu6
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mu6:    ROR
        ROR     T0
        ROR     TL
        BCC     mu7
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mu7:    ROR
        ROR     T0
        ROR     TL
        LDA     T0
        STA     TH
        INX
        RTS
mq16:   LDA     #0
        STA     T0
        LSR     TH
        ROR     TL
        BCC     mw0
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw0:    ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw1
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw1:    ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw2
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw2:    ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw3
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw3:    ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw4
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw4:    ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw5
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw5:    ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw6
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw6:    ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw7
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw7:    ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw8
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw8:    ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw9
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw9:    ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw10
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw10:   ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw11
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw11:   ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw12
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw12:   ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw13
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw13:   ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw14
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw14:   ROR
        ROR     T0
        ROR     TH
        ROR     TL
        BCC     mw15
        TAY
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        TYA
        ADC     DSH,X
mw15:   ROR
        ROR     T0
        ROR     TH
        ROR     TL
        INX
        RTS
        ENDIF
        IF      QK*(1-FAST)
; (QK: with an operand below 256, 8 rounds, not 16: that one becomes the
; multiplier, so the product's low byte comes out of TL and its high byte is
; left in T0. Most multiplications have one: a count or a small constant.)
h_mul:  LDA     TH
        BEQ     mq8             ; the multiplier is below 256
        LDA     DSH,X
        BNE     mq16
        JSR     h_swap          ; the multiplicand is: it becomes the multiplier
mq8:    LDY     #8
        LDA     #0
        STA     T0
        LSR     TL
mq1:    BCC     mq2
        STA     T1
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        LDA     T1
        ADC     DSH,X
mq2:    ROR
        ROR     T0
        ROR     TL
        DEY
        BNE     mq1
        LDA     T0
        STA     TH
        INX
        RTS
mq16:
        ENDIF
        IF      1-QK
h_mul:
        ENDIF
        IF      1-FAST
        LDY     #16             ; the round count
        LDA     #0
        STA     T0              ; A:T0 = the upper half
        LSR     TH
        ROR     TL              ; the first multiplier bit
ml1:    BCC     ml2
        STA     T1
        CLC
        LDA     T0
        ADC     DSL,X
        STA     T0
        LDA     T1
        ADC     DSH,X           ; upper half += the multiplicand
ml2:    ROR
        ROR     T0
        ROR     TH
        ROR     TL              ; everything one place right; next bit out
        DEY
        BNE     ml1
        INX                     ; drop the multiplicand
        RTS
        ENDIF

h_swap: LDY     DSL,X           ; '%'
        LDA     TL
        STA     DSL,X
        STY     TL
        LDY     DSH,X
        LDA     TH
        STA     DSH,X
        STY     TH
        RTS

; udiv: unsigned TOS / D (D <= 8000h). TOS becomes the quotient and T0/T1
; the remainder. The low byte of each trial subtraction waits on the
; hardware stack.
; Dividing by 2 is one shift (the spec wants that fast).
udiv:   LDA     #0
        STA     T0
        STA     T1
        IF      1-QK
        LDA     D0
        EOR     #2
        ORA     D1
        BNE     ud0
        LSR     TH
        ROR     TL              ; the quotient
        ROL     T0              ; the remainder: the bit that fell out
        RTS
        ENDIF
        IF      QK
; (QK: any power of two is shifts: 2, and 32, 64, 256 and the like, which
; fixed point and byte work use all the time.)
        LDY     D0
        LDA     D1
        BNE     uq1             ; 256 and up
        ENDIF
        IF      QK*(1-CHECKED)
        TYA                     ; (a checked build never gets here with 0:
        BEQ     ud0             ;   h_div stops first) by 0: the long way (it
        ENDIF                   ;   means nothing anyway)
        IF      QK
        DEY
        TYA
        AND     D0
        BNE     ud0             ; not a power of two
        TYA                     ; by 2^k below 256: r = a & (2^k - 1),
        AND     TL
        STA     T0
        LDA     D0              ;   and q = a >> k
        BNE     uq2             ; always
uq1:    TYA
        BNE     ud0             ; not a power of two
        LDY     D1
        DEY
        TYA
        AND     D1
        BNE     ud0             ; not a power of two
        TYA                     ; by 2^k, 256 and up: r = a & (2^k - 1),
        AND     TH
        STA     T1
        LDA     TL
        STA     T0
        LDA     TH              ;   and q = (a >> 8) >> (k - 8)
        STA     TL
        LDA     #0
        STA     TH
        LDA     D1
uq2:    LSR                     ; a bit of 2^k: one shift for each 0 below
        BCS     uq9             ;   the 1
uq3:    LSR     TH
        ROR     TL
        LSR
        BCC     uq3
uq9:    RTS
        ENDIF
        IF      FAST
ud0:                            ; (the fast build: the 16 rounds unrolled)
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv0
        STA     T1
        STY     T0
        INC     TL
uv0:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv1
        STA     T1
        STY     T0
        INC     TL
uv1:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv2
        STA     T1
        STY     T0
        INC     TL
uv2:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv3
        STA     T1
        STY     T0
        INC     TL
uv3:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv4
        STA     T1
        STY     T0
        INC     TL
uv4:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv5
        STA     T1
        STY     T0
        INC     TL
uv5:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv6
        STA     T1
        STY     T0
        INC     TL
uv6:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv7
        STA     T1
        STY     T0
        INC     TL
uv7:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv8
        STA     T1
        STY     T0
        INC     TL
uv8:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv9
        STA     T1
        STY     T0
        INC     TL
uv9:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv10
        STA     T1
        STY     T0
        INC     TL
uv10:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv11
        STA     T1
        STY     T0
        INC     TL
uv11:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv12
        STA     T1
        STY     T0
        INC     TL
uv12:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv13
        STA     T1
        STY     T0
        INC     TL
uv13:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv14
        STA     T1
        STY     T0
        INC     TL
uv14:
        ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        TAY
        LDA     T1
        SBC     D1
        BCC     uv15
        STA     T1
        STY     T0
        INC     TL
uv15:
        RTS
        ENDIF
        IF      1-FAST
ud0:    LDY     #16
ud1:    ASL     TL
        ROL     TH
        ROL     T0
        ROL     T1
        SEC
        LDA     T0
        SBC     D0
        PHA
        LDA     T1
        SBC     D1
        BCC     ud2
        STA     T1
        PLA
        STA     T0
        INC     TL              ; the quotient bit (TL's bit 0 is free)
        DB      24h             ; (BIT zp: steps over the PLA)
ud2:    PLA
        DEY
        BNE     ud1
        RTS
        ENDIF

; =============================================================================
;  '@' (',' is with the keyboard, at the end)
; =============================================================================

h_fetch:LDY     #1              ; '@'
        LDA     (TL),Y
        PHA                     ; the high byte, while ',' gets the low one
        JSR     h_cfetch
        PLA
        STA     TH
        RTS





        IF      FULLR
; =============================================================================
;  Checked build: the full error report (error and the short report are with
;  the events)
; =============================================================================
;   CR LF
;   Err X @ line,col CR LF
;   D:n: [...] and the top 8 cells at most, bottom to top  CR LF
;   R:n CR LF
; The numbers go through '#' (h_num), each pushed over the data stack first
; and popped again by '#', so the stack is shown as it was.
er1:
        ENDIF
        IF      FULLR
    LDY     #M_ERR-MSG
        JSR     prs             ; CR LF "Err "
        PLA
        JSR     CONOUT
        JSR     prs             ; " @ " (it follows M_ERR)
; The line and the column of the place, both from 1. The line is counted in
; a cell pushed over the data stack (TOS). A place below the program is in
; the n~? line buffer: line 0, and the column is the place in the buffer.
; Otherwise IP (free now: the program has stopped) runs from PROG to the
; place, counting LFs; CL keeps where the last line started, and the column
; is the place minus that, plus 1.
        LDA     #<LINEBUF
        STA     CL
        LDA     #>LINEBUF
        STA     CL+1
        LDA     #0
        TAY
        JSR     pushay          ; TOS = the line, 0 so far
        LDA     PLACE+1         ; (PROG starts a page: the place's page
        CMP     #>PROG          ;   alone tells)
        BCC     lc9             ; below the program: line 0
        INC     TL
        JSR     rstip
lc3:    LDA     IP              ; a line starts here
        STA     CL
        LDA     IP+1
        STA     CL+1
lc1:    JSR     getc
        TAY
        JSR     cmpip
        BCC     lc9             ; that was the place: it doesn't count
        CPY     #10
        BNE     lc1
        JSR     inctos          ; an LF: a new line starts after it
        BNE     lc3             ; always (Z clear: fewer than 65536 lines)
lc9:    JSR     h_num           ; the line (and it is dropped)
        LDA     #','
        JSR     CONOUT
        SEC
        LDA     PLACE
        SBC     CL
        PHA
        LDA     PLACE+1
        SBC     CL+1
        TAY
        PLA
        JSR     pushay
        JSR     inctos          ; + 1
        JSR     h_num           ; the column
        LDY     #M_STK-MSG
        JSR     prs             ; CR LF "D:"
        TXA
        EOR     #0FFh
        SEC
        SBC     #0FFh-DSE       ; the depth, DSE - X (FFh, an overflow: 253)
        PHA
        JSR     prnum8
        PLA
        LDY     #M_C-MSG        ; ":"
        CMP     #9
        BCC     er3
        LDA     #8              ; more than 8: ": ..." and the top 8
        LDY     #M_CD-MSG
er3:    STA     T2              ; T2 = how many cells to show (the place
                                ;   is no longer needed)
        JSR     prs
        JSR     push            ; TOS into memory with the rest: cell i from
                                ;   the top is at DSL+X+i now
er4:    LDA     T2              ; cells T2-1 down to 0, the top last
        BEQ     er5
        DEC     T2
        LDA     #' '
        JSR     CONOUT
        TXA
        CLC
        ADC     T2
        TAY
        LDA     DSL,Y
        PHA
        LDA     DSH,Y
        TAY
        PLA
        JSR     prnum
        BNE     er4             ; always: prnum ends in drop
er5:    LDY     #M_RTN-MSG
        JSR     prs             ; CR LF "R:"
        LDA     RSV
        EOR     #0FFh
        LSR                     ; (FFh - S) / 2 entries
        JSR     prnum8
        LDY     #M_NL-MSG
        JSR     prs
        JMP     evend           ; the end (running [2)

; prnum: print the number A (low), Y (high), signed, keeping the data stack.
; prnum8: the same for A alone, 0-255.
prnum8: LDY     #0
prnum:  JSR     pushay
        JMP     h_num

        ENDIF

; =============================================================================
;  The fast build (SPEED = 2)
;
;  The inner loop is a table: 256 entries, the low bytes of the handlers'
;  addresses in one page (DTL) and the high bytes in the next (DTH). The
;  dispatcher, NEXTF, is inline at the end of the fast build's own entries,
;  so there is no JSR and no RTS per character:
;      LDY #0 / LDA (IP),Y / INC IP / BNE $+4 / INC IP+1 / TAY /
;      LDA DTL,Y / STA V / LDA DTH,Y / STA V+1 / JMP (V)
;  The letters and digits have one entry each, which knows its cell or its
;  value already; the commonest punctuation is written for the table; the
;  rest reach the ordinary handlers through a thunk (CLC / JSR handler /
;  NEXTF, or JMP fnext for the rare ones), which gives them the step frame
;  and the clear carry they expect.
;  The ordinary handlers that end at next or pnext go to fnext, the same
;  dispatcher. In the checked build NEXTF is JMP fnext, which checks the
;  stacks first, as next does in the other builds.
;  Everything here is read-only: the image can be ROM, as the others are.
;  The table takes the image's first two pages (E000h-E1FFh); the code
;  starts after it. The image must end below FF00h, where the machine's
;  routines are (KEY, CONOUT and the rest): the unchecked build comes
;  closest, so its rarer or slower entries ('~', '*', '/', '[') end in
;  JMP fnext, the shared dispatcher, rather than an inline copy.
; =============================================================================
        IF      FAST
; fnext: the dispatcher, after the checks of the checked build
fnext:
        ENDIF
        IF      FAST*CHECKED
        ; (the same checks as next in the other checked builds)
        TXA                     ; TSX trashes X: keep it in A
        TSX
        STX     RSV
        CPX     #RSLIM
        TAX
        BCS     fn1
        JMP     e_rstack
fn1:    CPX     #DSE+1
        BCC     fn3
        JMP     e_stack
fn3:    LDA     IP
        STA     PLACE
        LDA     IP+1
        STA     PLACE+1
        ENDIF
        IF      FAST
        LDY     #0
        LDA     (IP),Y
        INC     IP
        BNE     fn4
        INC     IP+1
fn4:    TAY
        LDA     DTL,Y
        STA     V
        LDA     DTH,Y
        STA     V+1
        JMP     (V)

; The thunks: the rest of the punctuation, through the ordinary handlers
ft_str: CLC                     ; "
        JSR     h_str
        JMP     fnext           ; (rare enough: the shared dispatcher)
ft_num: CLC                     ; #
        JSR     h_num
        JMP     fnext           ; (rare enough: the shared dispatcher)
ft_prt: CLC                     ; $
        JSR     h_print
        JMP     fnext           ; (rare enough: the shared dispatcher)
ft_emit:CLC                     ; '
        JSR     h_emit
        JMP     fnext           ; (rare enough: the shared dispatcher)
ft_div: CLC                     ; /
        JSR     h_div
        JMP     fnext           ; (slow anyway: the shared dispatcher)
ft_key: CLC                     ; ?
        JSR     h_key
        JMP     fnext           ; (rare enough: the shared dispatcher)
ft_def: CLC                     ; [
        JSR     h_def
        JMP     fnext           ; (rare enough: the shared dispatcher)
ft_brk: CLC                     ; \
        JSR     h_break
        NEXTF
ft_alc: CLC                     ; _
        JSR     h_alloc
        JMP     fnext           ; (rare enough: the shared dispatcher)
ft_grv: CLC                     ; `
        JSR     h_grave
        JMP     fnext           ; (rare enough: the shared dispatcher)
ft_tor: CLC                     ; {
        JSR     h_tor
        JMP     fnext           ; (rare enough: the shared dispatcher)
ft_frr: CLC                     ; }
        JSR     h_fromr
        JMP     fnext           ; (rare enough: the shared dispatcher)
        ENDIF
        IF      FAST*CHECKED
ft_sto: CLC                     ; ! (checked: it checks the address)
        JSR     h_store
        JMP     fnext
ft_cst: CLC                     ; . (the same)
        JSR     h_cstore
        JMP     fnext
ft_upd: CLC                     ; ^ (the same)
        JSR     h_upd
        JMP     fnext
fs_upd  EQU     ft_upd
        ENDIF
        IF      FAST

; The commonest punctuation, written for the table
fs_add: CLC                     ; +
        LDA     DSL,X
        ADC     TL
        STA     TL
        LDA     DSH,X
        ADC     TH
        STA     TH
        INX
        NEXTF
fs_sub: SEC                     ; -
        LDA     DSL,X
        SBC     TL
        STA     TL
        LDA     DSH,X
        SBC     TH
        STA     TH
        INX
        NEXTF
fs_dup: DEX                     ; :
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        NEXTF
fs_drp: LDA     DSL,X           ; ;
        STA     TL
        LDA     DSH,X
        STA     TH
        INX
        NEXTF
fs_swp: LDY     DSL,X           ; %
        LDA     TL
        STA     DSL,X
        STY     TL
        LDY     DSH,X
        LDA     TH
        STA     DSH,X
        STY     TH
        NEXTF
fs_fet: LDY     #1              ; @
        LDA     (TL),Y
        STA     T1
        DEY
        LDA     (TL),Y
        STA     TL
        LDA     T1
        STA     TH
        NEXTF
fs_cft: LDY     #0              ; ,
        LDA     (TL),Y
        STA     TL
        STY     TH
        NEXTF
fs_lt:  LDA     DSL,X           ; < (as h_lt)
        CMP     TL
        LDA     DSH,X
        SBC     TH
        BVS     flt1
        EOR     #80h
flt1:   ASL
        INX
        LDA     #0
        ADC     #0FFh
        STA     TL
        STA     TH
        NEXTF
fs_gt:  LDA     TL              ; > (b < a)
        CMP     DSL,X
        LDA     TH
        SBC     DSH,X
        BVS     fgt1
        EOR     #80h
fgt1:   ASL
        INX
        LDA     #0
        ADC     #0FFh
        STA     TL
        STA     TH
        NEXTF
fs_eq:  LDY     #0              ; =
        LDA     DSL,X
        CMP     TL
        BNE     feq1
        LDA     DSH,X
        CMP     TH
        BNE     feq1
        DEY
feq1:   STY     TL
        STY     TH
        INX
        NEXTF
fs_and: LDA     DSL,X           ; &
        AND     TL
        STA     TL
        LDA     DSH,X
        AND     TH
        STA     TH
        INX
        NEXTF
fs_or:  LDA     DSL,X           ; |
        ORA     TL
        STA     TL
        LDA     DSH,X
        ORA     TH
        STA     TH
        INX
        NEXTF
fs_neg: SEC                     ; ~
        LDA     #0
        SBC     TL
        STA     TL
        LDA     #0
        SBC     TH
        STA     TH
        JMP     fnext           ; (the shared dispatcher, for room)
fs_mul: JSR     h_mul           ; *
        JMP     fnext           ; (the same; '*' is slow anyway)
fs_opn: LDA     TL              ; (
        ORA     TH
        LDY     DSL,X
        STY     TL
        LDY     DSH,X
        STY     TH
        INX
        TAY
        BEQ     fop1
fopt:   LDA     IP+1            ; true: the block starts at the IP
        PHA
        LDA     IP
        PHA
        DEC     CDOWN
        BNE     fop2
        JMP     pkey
fop2:   NEXTF
        ENDIF
        IF      FAST*(1-CHECKED)
fop1:   JSR     skip            ; false: skip to the matching )
        LDA     (IP),Y          ; (Y = 0) a '(' right after it: the else
        CMP     #'('            ;   block, ")(", which is entered as a
        BNE     fop3            ;   true '(' enters its own
        JSR     incip
        BNE     fopt            ; always: A is '('
fop3:   NEXTA                   ; (A = the next character, the IP at it)
        ENDIF
        IF      FAST*CHECKED
fop1:   JSR     opf             ; false: h_open's, from its skip on (opf
        NEXTF                   ;   pops this call to enter an else)
        ENDIF
        IF      FAST
fs_cls: LDA     TL              ; )
        ORA     TH
        LDY     DSL,X
        STY     TL
        LDY     DSH,X
        STY     TH
        INX
        TAY
        BEQ     fcl1
        TXA                     ; true: the block start, read where it is
        TSX
        LDY     101h,X
        STY     IP
        LDY     102h,X
        STY     IP+1
        TAX
        DEC     CDOWN
        BNE     fcl2
        JMP     pkey
fcl2:   NEXTF
fcl1:   PLA                     ; false: drop it
        PLA
        ENDIF
        IF      FAST*(1-CHECKED)
        LDA     (IP),Y          ; (Y = 0: the flag) a '(' next: an else,
        CMP     #'('            ;   ")(", to skip
        BEQ     fcl3
        NEXTA                   ; (A = the next character, the IP at it)
fcl3:   CLC                     ; (the carry clear: skip it, not enter it)
        JMP     rels
        ENDIF
        IF      FAST*CHECKED
        CLC                     ; (the carry clear: an else is skipped)
        JMP     relse           ; (an else may follow; Y = 0: the flag)
        ENDIF
        IF      FAST
fs_ret: PLA                     ; ]
        STA     IP
        PLA
        STA     IP+1
        NEXTF
        ENDIF
        IF      FAST*(1-CHECKED)
; ! and . (unchecked)
ft_sto: LDY     #0              ; !
        LDA     DSL,X
        STA     (TL),Y
        INY
        LDA     DSH,X
        STA     (TL),Y
        INX
        LDA     DSL,X
        STA     TL
        LDA     DSH,X
        STA     TH
        INX
        NEXTF
ft_cst: LDY     #0              ; .
        LDA     DSL,X
        STA     (TL),Y
        INX
        LDA     DSL,X
        STA     TL
        LDA     DSH,X
        STA     TH
        INX
        NEXTF
        ENDIF
        IF      FAST

; 0-9: push the digit; more digits go on through rdnum. A character that
; is not a digit is dispatched from A, as it has been read already.
fd0:    DEX                     ; 0
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDY     #0
        STY     TH
        STY     TL
        LDA     (IP),Y
        CMP     #3Ah
        BCS     fd0a
        CMP     #30h
        BCC     fd0a
        JMP     fdm             ; more digits
fd0a:   NEXTA
fd1:    DEX                     ; 1
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDY     #0
        STY     TH
        LDA     #1
        STA     TL
        LDA     (IP),Y
        CMP     #3Ah
        BCS     fd1a
        CMP     #30h
        BCC     fd1a
        JMP     fdm             ; more digits
fd1a:   NEXTA
fd2:    DEX                     ; 2
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDY     #0
        STY     TH
        LDA     #2
        STA     TL
        LDA     (IP),Y
        CMP     #3Ah
        BCS     fd2a
        CMP     #30h
        BCC     fd2a
        JMP     fdm             ; more digits
fd2a:   NEXTA
fd3:    DEX                     ; 3
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDY     #0
        STY     TH
        LDA     #3
        STA     TL
        LDA     (IP),Y
        CMP     #3Ah
        BCS     fd3a
        CMP     #30h
        BCC     fd3a
        JMP     fdm             ; more digits
fd3a:   NEXTA
fd4:    DEX                     ; 4
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDY     #0
        STY     TH
        LDA     #4
        STA     TL
        LDA     (IP),Y
        CMP     #3Ah
        BCS     fd4a
        CMP     #30h
        BCC     fd4a
        JMP     fdm             ; more digits
fd4a:   NEXTA
fd5:    DEX                     ; 5
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDY     #0
        STY     TH
        LDA     #5
        STA     TL
        LDA     (IP),Y
        CMP     #3Ah
        BCS     fd5a
        CMP     #30h
        BCC     fd5a
        JMP     fdm             ; more digits
fd5a:   NEXTA
fd6:    DEX                     ; 6
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDY     #0
        STY     TH
        LDA     #6
        STA     TL
        LDA     (IP),Y
        CMP     #3Ah
        BCS     fd6a
        CMP     #30h
        BCC     fd6a
        JMP     fdm             ; more digits
fd6a:   NEXTA
fd7:    DEX                     ; 7
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDY     #0
        STY     TH
        LDA     #7
        STA     TL
        LDA     (IP),Y
        CMP     #3Ah
        BCS     fd7a
        CMP     #30h
        BCC     fd7a
        JMP     fdm             ; more digits
fd7a:   NEXTA
fd8:    DEX                     ; 8
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDY     #0
        STY     TH
        LDA     #8
        STA     TL
        LDA     (IP),Y
        CMP     #3Ah
        BCS     fd8a
        CMP     #30h
        BCC     fd8a
        JMP     fdm             ; more digits
fd8a:   NEXTA
fd9:    DEX                     ; 9
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDY     #0
        STY     TH
        LDA     #9
        STA     TL
        LDA     (IP),Y
        CMP     #3Ah
        BCS     fd9a
        CMP     #30h
        BCC     fd9a
        JMP     fdm             ; more digits
fd9a:   NEXTA
fdm:    JSR     rdnum           ; more digits
        NEXTF

; A-Z: call the word. The return address goes on the return stack, the
; IP becomes the word's body, and the break key is looked at as pnext would.
fuA:    LDA     IP+1            ; A
        PHA
        LDA     IP
        PHA
        LDA     LET+0
        STA     IP
        LDA     LET+1
        STA     IP+1
        DEC     CDOWN
        BNE     fuAa
        JMP     pkey
fuAa:   NEXTF
fuB:    LDA     IP+1            ; B
        PHA
        LDA     IP
        PHA
        LDA     LET+2
        STA     IP
        LDA     LET+3
        STA     IP+1
        DEC     CDOWN
        BNE     fuBa
        JMP     pkey
fuBa:   NEXTF
fuC:    LDA     IP+1            ; C
        PHA
        LDA     IP
        PHA
        LDA     LET+4
        STA     IP
        LDA     LET+5
        STA     IP+1
        DEC     CDOWN
        BNE     fuCa
        JMP     pkey
fuCa:   NEXTF
fuD:    LDA     IP+1            ; D
        PHA
        LDA     IP
        PHA
        LDA     LET+6
        STA     IP
        LDA     LET+7
        STA     IP+1
        DEC     CDOWN
        BNE     fuDa
        JMP     pkey
fuDa:   NEXTF
fuE:    LDA     IP+1            ; E
        PHA
        LDA     IP
        PHA
        LDA     LET+8
        STA     IP
        LDA     LET+9
        STA     IP+1
        DEC     CDOWN
        BNE     fuEa
        JMP     pkey
fuEa:   NEXTF
fuF:    LDA     IP+1            ; F
        PHA
        LDA     IP
        PHA
        LDA     LET+10
        STA     IP
        LDA     LET+11
        STA     IP+1
        DEC     CDOWN
        BNE     fuFa
        JMP     pkey
fuFa:   NEXTF
fuG:    LDA     IP+1            ; G
        PHA
        LDA     IP
        PHA
        LDA     LET+12
        STA     IP
        LDA     LET+13
        STA     IP+1
        DEC     CDOWN
        BNE     fuGa
        JMP     pkey
fuGa:   NEXTF
fuH:    LDA     IP+1            ; H
        PHA
        LDA     IP
        PHA
        LDA     LET+14
        STA     IP
        LDA     LET+15
        STA     IP+1
        DEC     CDOWN
        BNE     fuHa
        JMP     pkey
fuHa:   NEXTF
fuI:    LDA     IP+1            ; I
        PHA
        LDA     IP
        PHA
        LDA     LET+16
        STA     IP
        LDA     LET+17
        STA     IP+1
        DEC     CDOWN
        BNE     fuIa
        JMP     pkey
fuIa:   NEXTF
fuJ:    LDA     IP+1            ; J
        PHA
        LDA     IP
        PHA
        LDA     LET+18
        STA     IP
        LDA     LET+19
        STA     IP+1
        DEC     CDOWN
        BNE     fuJa
        JMP     pkey
fuJa:   NEXTF
fuK:    LDA     IP+1            ; K
        PHA
        LDA     IP
        PHA
        LDA     LET+20
        STA     IP
        LDA     LET+21
        STA     IP+1
        DEC     CDOWN
        BNE     fuKa
        JMP     pkey
fuKa:   NEXTF
fuL:    LDA     IP+1            ; L
        PHA
        LDA     IP
        PHA
        LDA     LET+22
        STA     IP
        LDA     LET+23
        STA     IP+1
        DEC     CDOWN
        BNE     fuLa
        JMP     pkey
fuLa:   NEXTF
fuM:    LDA     IP+1            ; M
        PHA
        LDA     IP
        PHA
        LDA     LET+24
        STA     IP
        LDA     LET+25
        STA     IP+1
        DEC     CDOWN
        BNE     fuMa
        JMP     pkey
fuMa:   NEXTF
fuN:    LDA     IP+1            ; N
        PHA
        LDA     IP
        PHA
        LDA     LET+26
        STA     IP
        LDA     LET+27
        STA     IP+1
        DEC     CDOWN
        BNE     fuNa
        JMP     pkey
fuNa:   NEXTF
fuO:    LDA     IP+1            ; O
        PHA
        LDA     IP
        PHA
        LDA     LET+28
        STA     IP
        LDA     LET+29
        STA     IP+1
        DEC     CDOWN
        BNE     fuOa
        JMP     pkey
fuOa:   NEXTF
fuP:    LDA     IP+1            ; P
        PHA
        LDA     IP
        PHA
        LDA     LET+30
        STA     IP
        LDA     LET+31
        STA     IP+1
        DEC     CDOWN
        BNE     fuPa
        JMP     pkey
fuPa:   NEXTF
fuQ:    LDA     IP+1            ; Q
        PHA
        LDA     IP
        PHA
        LDA     LET+32
        STA     IP
        LDA     LET+33
        STA     IP+1
        DEC     CDOWN
        BNE     fuQa
        JMP     pkey
fuQa:   NEXTF
fuR:    LDA     IP+1            ; R
        PHA
        LDA     IP
        PHA
        LDA     LET+34
        STA     IP
        LDA     LET+35
        STA     IP+1
        DEC     CDOWN
        BNE     fuRa
        JMP     pkey
fuRa:   NEXTF
fuS:    LDA     IP+1            ; S
        PHA
        LDA     IP
        PHA
        LDA     LET+36
        STA     IP
        LDA     LET+37
        STA     IP+1
        DEC     CDOWN
        BNE     fuSa
        JMP     pkey
fuSa:   NEXTF
fuT:    LDA     IP+1            ; T
        PHA
        LDA     IP
        PHA
        LDA     LET+38
        STA     IP
        LDA     LET+39
        STA     IP+1
        DEC     CDOWN
        BNE     fuTa
        JMP     pkey
fuTa:   NEXTF
fuU:    LDA     IP+1            ; U
        PHA
        LDA     IP
        PHA
        LDA     LET+40
        STA     IP
        LDA     LET+41
        STA     IP+1
        DEC     CDOWN
        BNE     fuUa
        JMP     pkey
fuUa:   NEXTF
fuV:    LDA     IP+1            ; V
        PHA
        LDA     IP
        PHA
        LDA     LET+42
        STA     IP
        LDA     LET+43
        STA     IP+1
        DEC     CDOWN
        BNE     fuVa
        JMP     pkey
fuVa:   NEXTF
fuW:    LDA     IP+1            ; W
        PHA
        LDA     IP
        PHA
        LDA     LET+44
        STA     IP
        LDA     LET+45
        STA     IP+1
        DEC     CDOWN
        BNE     fuWa
        JMP     pkey
fuWa:   NEXTF
fuX:    LDA     IP+1            ; X
        PHA
        LDA     IP
        PHA
        LDA     LET+46
        STA     IP
        LDA     LET+47
        STA     IP+1
        DEC     CDOWN
        BNE     fuXa
        JMP     pkey
fuXa:   NEXTF
fuY:    LDA     IP+1            ; Y
        PHA
        LDA     IP
        PHA
        LDA     LET+48
        STA     IP
        LDA     LET+49
        STA     IP+1
        DEC     CDOWN
        BNE     fuYa
        JMP     pkey
fuYa:   NEXTF
fuZ:    LDA     IP+1            ; Z
        PHA
        LDA     IP
        PHA
        LDA     LET+50
        STA     IP
        LDA     LET+51
        STA     IP+1
        DEC     CDOWN
        BNE     fuZa
        JMP     pkey
fuZa:   NEXTF
        ENDIF
        IF      FAST*(1-CHECKED)
; a-z, unchecked: a variable followed by @ or ! is fetched or stored in the
; same step; otherwise its address is pushed, and the character after it,
; read already, is dispatched from A or Y.
fva:    LDY     #0              ; a
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvaf
        CMP     #'!'
        BEQ     fvas
        CMP     #'^'
        BEQ     fvau
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #40h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvaf:   LDY     #40h
        JMP     fvat
fvas:   LDY     #40h
        JMP     fvst
fvau:   LDY     #40h
        JMP     fvup
fvb:    LDY     #0              ; b
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvbf
        CMP     #'!'
        BEQ     fvbs
        CMP     #'^'
        BEQ     fvbu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #42h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvbf:   LDY     #42h
        JMP     fvat
fvbs:   LDY     #42h
        JMP     fvst
fvbu:   LDY     #42h
        JMP     fvup
fvc:    LDY     #0              ; c
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvcf
        CMP     #'!'
        BEQ     fvcs
        CMP     #'^'
        BEQ     fvcu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #44h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvcf:   LDY     #44h
        JMP     fvat
fvcs:   LDY     #44h
        JMP     fvst
fvcu:   LDY     #44h
        JMP     fvup
fvd:    LDY     #0              ; d
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvdf
        CMP     #'!'
        BEQ     fvds
        CMP     #'^'
        BEQ     fvdu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #46h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvdf:   LDY     #46h
        JMP     fvat
fvds:   LDY     #46h
        JMP     fvst
fvdu:   LDY     #46h
        JMP     fvup
fve:    LDY     #0              ; e
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvef
        CMP     #'!'
        BEQ     fves
        CMP     #'^'
        BEQ     fveu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #48h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvef:   LDY     #48h
        JMP     fvat
fves:   LDY     #48h
        JMP     fvst
fveu:   LDY     #48h
        JMP     fvup
fvf:    LDY     #0              ; f
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvff
        CMP     #'!'
        BEQ     fvfs
        CMP     #'^'
        BEQ     fvfu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #4Ah
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvff:   LDY     #4Ah
        JMP     fvat
fvfs:   LDY     #4Ah
        JMP     fvst
fvfu:   LDY     #4Ah
        JMP     fvup
fvg:    LDY     #0              ; g
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvgf
        CMP     #'!'
        BEQ     fvgs
        CMP     #'^'
        BEQ     fvgu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #4Ch
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvgf:   LDY     #4Ch
        JMP     fvat
fvgs:   LDY     #4Ch
        JMP     fvst
fvgu:   LDY     #4Ch
        JMP     fvup
fvh:    LDY     #0              ; h
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvhf
        CMP     #'!'
        BEQ     fvhs
        CMP     #'^'
        BEQ     fvhu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #4Eh
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvhf:   LDY     #4Eh
        JMP     fvat
fvhs:   LDY     #4Eh
        JMP     fvst
fvhu:   LDY     #4Eh
        JMP     fvup
fvi:    LDY     #0              ; i
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvif
        CMP     #'!'
        BEQ     fvis
        CMP     #'^'
        BEQ     fviu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #50h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvif:   LDY     #50h
        JMP     fvat
fvis:   LDY     #50h
        JMP     fvst
fviu:   LDY     #50h
        JMP     fvup
fvj:    LDY     #0              ; j
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvjf
        CMP     #'!'
        BEQ     fvjs
        CMP     #'^'
        BEQ     fvju
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #52h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvjf:   LDY     #52h
        JMP     fvat
fvjs:   LDY     #52h
        JMP     fvst
fvju:   LDY     #52h
        JMP     fvup
fvk:    LDY     #0              ; k
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvkf
        CMP     #'!'
        BEQ     fvks
        CMP     #'^'
        BEQ     fvku
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #54h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvkf:   LDY     #54h
        JMP     fvat
fvks:   LDY     #54h
        JMP     fvst
fvku:   LDY     #54h
        JMP     fvup
fvl:    LDY     #0              ; l
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvlf
        CMP     #'!'
        BEQ     fvls
        CMP     #'^'
        BEQ     fvlu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #56h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvlf:   LDY     #56h
        JMP     fvat
fvls:   LDY     #56h
        JMP     fvst
fvlu:   LDY     #56h
        JMP     fvup
fvm:    LDY     #0              ; m
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvmf
        CMP     #'!'
        BEQ     fvms
        CMP     #'^'
        BEQ     fvmu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #58h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvmf:   LDY     #58h
        JMP     fvat
fvms:   LDY     #58h
        JMP     fvst
fvmu:   LDY     #58h
        JMP     fvup
fvn:    LDY     #0              ; n
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvnf
        CMP     #'!'
        BEQ     fvns
        CMP     #'^'
        BEQ     fvnu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #5Ah
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvnf:   LDY     #5Ah
        JMP     fvat
fvns:   LDY     #5Ah
        JMP     fvst
fvnu:   LDY     #5Ah
        JMP     fvup
fvo:    LDY     #0              ; o
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvof
        CMP     #'!'
        BEQ     fvos
        CMP     #'^'
        BEQ     fvou
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #5Ch
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvof:   LDY     #5Ch
        JMP     fvat
fvos:   LDY     #5Ch
        JMP     fvst
fvou:   LDY     #5Ch
        JMP     fvup
fvp:    LDY     #0              ; p
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvpf
        CMP     #'!'
        BEQ     fvps
        CMP     #'^'
        BEQ     fvpu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #5Eh
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvpf:   LDY     #5Eh
        JMP     fvat
fvps:   LDY     #5Eh
        JMP     fvst
fvpu:   LDY     #5Eh
        JMP     fvup
fvq:    LDY     #0              ; q
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvqf
        CMP     #'!'
        BEQ     fvqs
        CMP     #'^'
        BEQ     fvqu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #60h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvqf:   LDY     #60h
        JMP     fvat
fvqs:   LDY     #60h
        JMP     fvst
fvqu:   LDY     #60h
        JMP     fvup
fvr:    LDY     #0              ; r
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvrf
        CMP     #'!'
        BEQ     fvrs
        CMP     #'^'
        BEQ     fvru
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #62h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvrf:   LDY     #62h
        JMP     fvat
fvrs:   LDY     #62h
        JMP     fvst
fvru:   LDY     #62h
        JMP     fvup
fvs:    LDY     #0              ; s
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvsf
        CMP     #'!'
        BEQ     fvss
        CMP     #'^'
        BEQ     fvsu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #64h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvsf:   LDY     #64h
        JMP     fvat
fvss:   LDY     #64h
        JMP     fvst
fvsu:   LDY     #64h
        JMP     fvup
fvt:    LDY     #0              ; t
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvtf
        CMP     #'!'
        BEQ     fvts
        CMP     #'^'
        BEQ     fvtu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #66h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvtf:   LDY     #66h
        JMP     fvat
fvts:   LDY     #66h
        JMP     fvst
fvtu:   LDY     #66h
        JMP     fvup
fvu:    LDY     #0              ; u
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvuf
        CMP     #'!'
        BEQ     fvus
        CMP     #'^'
        BEQ     fvuu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #68h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvuf:   LDY     #68h
        JMP     fvat
fvus:   LDY     #68h
        JMP     fvst
fvuu:   LDY     #68h
        JMP     fvup
fvv:    LDY     #0              ; v
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvvf
        CMP     #'!'
        BEQ     fvvs
        CMP     #'^'
        BEQ     fvvu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #6Ah
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvvf:   LDY     #6Ah
        JMP     fvat
fvvs:   LDY     #6Ah
        JMP     fvst
fvvu:   LDY     #6Ah
        JMP     fvup
fvw:    LDY     #0              ; w
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvwf
        CMP     #'!'
        BEQ     fvws
        CMP     #'^'
        BEQ     fvwu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #6Ch
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvwf:   LDY     #6Ch
        JMP     fvat
fvws:   LDY     #6Ch
        JMP     fvst
fvwu:   LDY     #6Ch
        JMP     fvup
fvx:    LDY     #0              ; x
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvxf
        CMP     #'!'
        BEQ     fvxs
        CMP     #'^'
        BEQ     fvxu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #6Eh
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvxf:   LDY     #6Eh
        JMP     fvat
fvxs:   LDY     #6Eh
        JMP     fvst
fvxu:   LDY     #6Eh
        JMP     fvup
fvy:    LDY     #0              ; y
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvyf
        CMP     #'!'
        BEQ     fvys
        CMP     #'^'
        BEQ     fvyu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #70h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvyf:   LDY     #70h
        JMP     fvat
fvys:   LDY     #70h
        JMP     fvst
fvyu:   LDY     #70h
        JMP     fvup
fvz:    LDY     #0              ; z
        LDA     (IP),Y
        CMP     #'@'
        BEQ     fvzf
        CMP     #'!'
        BEQ     fvzs
        CMP     #'^'
        BEQ     fvzu
        TAY                     ; not @ or !: push the address
        DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #72h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTY
fvzf:   LDY     #72h
        JMP     fvat
fvzs:   LDY     #72h
        JMP     fvst
fvzu:   LDY     #72h
        JMP     fvup
; fvat: x@, and fvst: x!, for the cell at LET+Y. The IP is at the @ or !.
fvat:   INC     IP
        BNE     fva1
        INC     IP+1
fva1:   DEX
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     LET,Y
        STA     TL
        LDA     LET+1,Y
        STA     TH
        NEXTF
fvst:   INC     IP
        BNE     fvs1
        INC     IP+1
fvs1:   LDA     TL
        STA     LET,Y
        LDA     TH
        STA     LET+1,Y
        LDA     DSL,X
        STA     TL
        LDA     DSH,X
        STA     TH
        INX
        NEXTF
fvup:   INC     IP              ; x^: add TOS to the cell, and leave the sum
        BNE     fvu1
        INC     IP+1
fvu1:   CLC
        LDA     LET,Y
        ADC     TL
        STA     LET,Y
        STA     TL
        LDA     LET+1,Y
        ADC     TH
        STA     LET+1,Y
        STA     TH
        NEXTF
fs_upd: LDY     #0              ; ^ (unchecked)
        CLC
        LDA     (TL),Y
        ADC     DSL,X
        STA     (TL),Y
        PHA
        INY
        LDA     (TL),Y
        ADC     DSH,X
        STA     (TL),Y
        STA     TH
        PLA
        STA     TL
        INX
        NEXTF
fhi     EQU     fign            ; 80h-FFh: nothing
        ENDIF
        IF      FAST*CHECKED
; a-z, checked: push the cell's address (a checked build checks the stacks
; between the variable and what follows it, so it keeps them apart)
fva:    DEX                     ; a
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #40h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvb:    DEX                     ; b
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #42h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvc:    DEX                     ; c
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #44h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvd:    DEX                     ; d
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #46h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fve:    DEX                     ; e
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #48h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvf:    DEX                     ; f
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #4Ah
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvg:    DEX                     ; g
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #4Ch
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvh:    DEX                     ; h
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #4Eh
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvi:    DEX                     ; i
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #50h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvj:    DEX                     ; j
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #52h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvk:    DEX                     ; k
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #54h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvl:    DEX                     ; l
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #56h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvm:    DEX                     ; m
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #58h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvn:    DEX                     ; n
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #5Ah
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvo:    DEX                     ; o
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #5Ch
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvp:    DEX                     ; p
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #5Eh
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvq:    DEX                     ; q
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #60h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvr:    DEX                     ; r
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #62h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvs:    DEX                     ; s
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #64h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvt:    DEX                     ; t
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #66h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvu:    DEX                     ; u
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #68h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvv:    DEX                     ; v
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #6Ah
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvw:    DEX                     ; w
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #6Ch
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvx:    DEX                     ; x
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #6Eh
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvy:    DEX                     ; y
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #70h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fvz:    DEX                     ; z
        LDA     TL
        STA     DSL,X
        LDA     TH
        STA     DSH,X
        LDA     #72h
        STA     TL
        LDA     #>LET
        STA     TH
        NEXTF
fhi     EQU     e_resv          ; 80h-FFh: reserved (X)
        ENDIF
        IF      FAST
; NUL: the end of the program, a body of [1 or [3 returning to its stub, or
; (checked) an undefined word. evend and e_undef take a step frame off
; first: two bytes are pushed for it.
fnul:   PHA
        PHA
        JMP     endprog
fign:   NEXTF                   ; 01h-20h and DEL: nothing
        ENDIF

; =============================================================================
;  ',' and the keyboard, '/' and '_', and the grave
;
;  These come last, after the fast build's handlers. Each is cold, or is
;  reached through the table or by a JSR, so its place costs it nothing; and
;  with them here, the loops and the dispatch code before them sit clear of
;  the page boundaries (a branch that crosses a page costs a cycle).
; =============================================================================
; '?' ( n -- key rest ), ( 0 -- c ) or ( -n -- addr )
;   n > 0: wait about n ms for a key; leave it, or 0 if none came, and on
;          top the ms that were left (D): n for a key in the first ms, 0 if
;          the time ran out
;   n = 0: wait for a key
;   n < 0: read a line of at most -n characters, with echo. The buffer
;          holds 127 characters and the CR: a bigger count is taken as 127.
; The count stays in TOS while '?' waits, for [1 (see evbrk): n? counts down
; a copy in D (ctlc may change D, but '?' is over when ctlc returns).
h_key:  LDA     TL
        STA     D0
        LDA     TH
        STA     D1
        BMI     line
kt1:    LDY     #MSLOOP         ; one millisecond, roughly
kt2:    JSR     getk
        BNE     kt3
        DEY
        BNE     kt2
        LDA     D0              ; count the millisecond off:
        BNE     kt4
        LDA     D1
        BNE     kt5
        LDA     EVH+3           ; 0? never counts down: it waits, or with
        BEQ     kt1             ;   [3 set the '?' is left with its 0 on
        LDY     #3              ;   top, and runs again when the body
        JMP     evq             ;   returns
kt5:    DEC     D1
kt4:    DEC     D0
        BNE     kt1
        LDA     D1
        BNE     kt1             ; A = 0 if the time ran out
kt3:    LDY     TL              ; TOS is still the count: 0 for 0?, which
        BNE     kt6             ;   leaves the key alone
        LDY     TH
        BEQ     cf2             ; (Y = 0: TOS = A)
kt6:    LDY     #0
        JSR     cf2             ; n?: TOS = the key, and on top of it
        LDA     D0              ;   the rest
        LDY     D1
        JMP     pushay

h_cfetch:                       ; ','
        LDY     #0
        LDA     (TL),Y
cf2:    STA     TL              ; TOS = A (low), Y (high)
        STY     TH
        RTS

; line: the line read of '?' with n < 0. It follows h_key, as evbrk needs,
; and cf2, which its last branch reaches. Backspace takes the last character back (and is
; echoed as it is), CR ends (stored, not echoed), every other key is stored
; and echoed until the line is full. Y = the length so far; T1 = the most
; allowed. TOS keeps minus the count, for [1.
line:   JSR     neg             ; TOS = the count, and A = its high byte
        BNE     ln0
        LDA     TL
        BPL     ln1
ln0:    LDA     #127            ; more than 127 is taken as 127
ln1:    STA     T1
        JSR     neg             ; minus the count again
        LDY     #0
        BEQ     ln2             ; always
ln3:    JSR     CONOUT
ln2:    JSR     getk
        BEQ     ln2
        CMP     #13
        BEQ     ln5
        CMP     #8
        BEQ     ln4
        CPY     T1
        BCS     ln2             ; full
        STA     LINEBUF,Y
        INY
        BNE     ln3             ; always: echo it
ln4:    DEY                     ; Backspace: one back, and echo it,
        BPL     ln3
        INY                     ;   unless the line was empty
        BEQ     ln2             ; always
ln5:    STA     LINEBUF,Y       ; A = CR
        LDA     #<LINEBUF
        LDY     #>LINEBUF
        BNE     cf2             ; always: TOS = the line's address

; '/' ( a b -- q r ): the remainder is on top. Truncates toward zero; r takes
; a's sign. Divide |a| by |b|, then q gets the sign of a XOR b, r is pushed
; and gets the sign of a. Unchecked, dividing by zero returns two cells of no
; meaning; checked, it stops with Z.
h_div:
        IF      CHECKED
        LDA     TL
        ORA     TH
        BEQ     e_zero
        ENDIF
        LDA     DSH,X
        PHA                     ; a's sign: for r
        EOR     TH
        PHA                     ; a xor b: for q
        JSR     absv
        LDA     TL
        STA     D0
        LDA     TH
        STA     D1              ; D = |b|
        JSR     drop            ; TOS = a
        JSR     absv            ; TOS = |a|
        JSR     udiv            ; TOS = q, T0/T1 = r
        PLA
        JSR     negm            ; q's sign
        LDA     T0
        LDY     T1
        JSR     pushay          ; r on top
        PLA
        JMP     negm            ; r's sign


; =============================================================================
;  Storage
; =============================================================================
; '_' ( n -- addr ): the heap top moves by n, which is signed: a negative
; count releases. TOS becomes the old top. (The carry is clear on the way in.)
        IF      1-CHECKED
h_alloc:LDA     HEAP
        TAY
        ADC     TL
        STA     HEAP
        STY     TL
        LDA     HEAP+1
        TAY
        ADC     TH
        STA     HEAP+1
        STY     TH
        RTS
        ENDIF
; The checked build works the new top out first, in T0 and Y, and stops with
; H, the count still on the stack, if it is at or past the limit, below the
; program's end, or if the 16-bit add wrapped. A wrap is the V flag of the
; high bytes' add with the old top's sign bit flipped: that makes the old top
; a signed number from -8000h, so the add overflows exactly when the true
; sum leaves 0000h-FFFFh.
        IF      CHECKED
h_alloc:LDA     HEAP
        ADC     TL
        STA     T0
        LDA     HEAP+1
        EOR     #80h
        ADC     TH
        BVS     e_heap          ; wrapped
        EOR     #80h            ; the new top's high byte
        CMP     #HEAPLIM
        BCS     e_heap          ; at or past the limit
        TAY
        LDA     T0
        CMP     PEND
        TYA
        SBC     PEND+1
        BCC     e_heap          ; below the program's end
        LDA     HEAP
        STA     TL
        LDA     T0
        STA     HEAP
        LDA     HEAP+1
        STA     TH
        STY     HEAP+1
        RTS
; Errors found by handlers. The stacks are as they were before the handler.
e_zero: LDA     #'Z'            ; divide by zero
        DB      2Ch             ; (BIT abs: hides the next instruction)
e_heap: LDA     #'H'            ; heap past the limit or below the program
        DB      2Ch
e_store:LDA     #'O'            ; a store outside the program's space
        JMP     error

; chka1: chkst for the page of TOS+1, for '!' and '^', which write two
; bytes (the carry is clear on the way in, as for every handler).
; chkst: stop unless the page in A is in the program's own space, from the
; letter page up to the heap limit. Keeps Y, and returns with the carry
; clear.
chka1:  LDA     TL
        ADC     #1
        LDA     TH
        ADC     #0
chkst:  CMP     #LETPAGE
        BCC     e_store
        CMP     #HEAPLIM
        BCS     e_store
        RTS
        ENDIF

; =============================================================================
;  Machine code: the grave
; =============================================================================
; '`' plus a hex digit loads bytes: ( addr -- addr' ). Pairs of hex digits
; are stored from addr until a non-hex character; then a RET (60h) is
; written and its address is left. An odd last digit is consumed and dropped.
; '`' plus anything else calls the machine code at TOS: ( addr -- ); see the
; contract in the header.
h_grave:JSR     rdhex
        BCS     exec
hx1:    ASL
        ASL
        ASL
        ASL
        STA     T0
        JSR     rdhex
        BCS     hx2             ; odd digit: already consumed, dropped
        ORA     T0
        STA     (TL),Y          ; Y is 0 after rdhex (never checked)
        JSR     inctos
        JSR     rdhex
        BCC     hx1
hx2:    LDA     #60h
        STA     (TL),Y
        RTS

exec:   LDA     TL
        STA     T0
        LDA     TH
        STA     T1
        JSR     drop            ; the address is consumed
        JMP     (T0)

        IF      FAST
; the table: low bytes, then high bytes, each a page, in the image's first
; two pages (the code starts after them: see the ORG at start)
        ORG     FTAB
DTL:
        DB      fnul&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh     ; 00h
        DB      fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh     ; 08h
        DB      fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh     ; 10h
        DB      fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh,fign&0FFh     ; 18h
        DB      fign&0FFh,ft_sto&0FFh,ft_str&0FFh,ft_num&0FFh,ft_prt&0FFh,fs_swp&0FFh,fs_and&0FFh,ft_emit&0FFh; 20h
        DB      fs_opn&0FFh,fs_cls&0FFh,fs_mul&0FFh,fs_add&0FFh,fs_cft&0FFh,fs_sub&0FFh,ft_cst&0FFh,ft_div&0FFh; 28h
        DB      fd0&0FFh,fd1&0FFh,fd2&0FFh,fd3&0FFh,fd4&0FFh,fd5&0FFh,fd6&0FFh,fd7&0FFh             ; 30h
        DB      fd8&0FFh,fd9&0FFh,fs_dup&0FFh,fs_drp&0FFh,fs_lt&0FFh,fs_eq&0FFh,fs_gt&0FFh,ft_key&0FFh; 38h
        DB      fs_fet&0FFh,fuA&0FFh,fuB&0FFh,fuC&0FFh,fuD&0FFh,fuE&0FFh,fuF&0FFh,fuG&0FFh          ; 40h
        DB      fuH&0FFh,fuI&0FFh,fuJ&0FFh,fuK&0FFh,fuL&0FFh,fuM&0FFh,fuN&0FFh,fuO&0FFh             ; 48h
        DB      fuP&0FFh,fuQ&0FFh,fuR&0FFh,fuS&0FFh,fuT&0FFh,fuU&0FFh,fuV&0FFh,fuW&0FFh             ; 50h
        DB      fuX&0FFh,fuY&0FFh,fuZ&0FFh,ft_def&0FFh,ft_brk&0FFh,fs_ret&0FFh,fs_upd&0FFh,ft_alc&0FFh; 58h
        DB      ft_grv&0FFh,fva&0FFh,fvb&0FFh,fvc&0FFh,fvd&0FFh,fve&0FFh,fvf&0FFh,fvg&0FFh          ; 60h
        DB      fvh&0FFh,fvi&0FFh,fvj&0FFh,fvk&0FFh,fvl&0FFh,fvm&0FFh,fvn&0FFh,fvo&0FFh             ; 68h
        DB      fvp&0FFh,fvq&0FFh,fvr&0FFh,fvs&0FFh,fvt&0FFh,fvu&0FFh,fvv&0FFh,fvw&0FFh             ; 70h
        DB      fvx&0FFh,fvy&0FFh,fvz&0FFh,ft_tor&0FFh,fs_or&0FFh,ft_frr&0FFh,fs_neg&0FFh,fign&0FFh ; 78h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; 80h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; 88h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; 90h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; 98h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; A0h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; A8h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; B0h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; B8h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; C0h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; C8h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; D0h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; D8h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; E0h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; E8h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; F0h
        DB      fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh,fhi&0FFh             ; F8h
DTH:
        DB      fnul/256,fign/256,fign/256,fign/256,fign/256,fign/256,fign/256,fign/256             ; 00h
        DB      fign/256,fign/256,fign/256,fign/256,fign/256,fign/256,fign/256,fign/256             ; 08h
        DB      fign/256,fign/256,fign/256,fign/256,fign/256,fign/256,fign/256,fign/256             ; 10h
        DB      fign/256,fign/256,fign/256,fign/256,fign/256,fign/256,fign/256,fign/256             ; 18h
        DB      fign/256,ft_sto/256,ft_str/256,ft_num/256,ft_prt/256,fs_swp/256,fs_and/256,ft_emit/256; 20h
        DB      fs_opn/256,fs_cls/256,fs_mul/256,fs_add/256,fs_cft/256,fs_sub/256,ft_cst/256,ft_div/256; 28h
        DB      fd0/256,fd1/256,fd2/256,fd3/256,fd4/256,fd5/256,fd6/256,fd7/256                     ; 30h
        DB      fd8/256,fd9/256,fs_dup/256,fs_drp/256,fs_lt/256,fs_eq/256,fs_gt/256,ft_key/256      ; 38h
        DB      fs_fet/256,fuA/256,fuB/256,fuC/256,fuD/256,fuE/256,fuF/256,fuG/256                  ; 40h
        DB      fuH/256,fuI/256,fuJ/256,fuK/256,fuL/256,fuM/256,fuN/256,fuO/256                     ; 48h
        DB      fuP/256,fuQ/256,fuR/256,fuS/256,fuT/256,fuU/256,fuV/256,fuW/256                     ; 50h
        DB      fuX/256,fuY/256,fuZ/256,ft_def/256,ft_brk/256,fs_ret/256,fs_upd/256,ft_alc/256      ; 58h
        DB      ft_grv/256,fva/256,fvb/256,fvc/256,fvd/256,fve/256,fvf/256,fvg/256                  ; 60h
        DB      fvh/256,fvi/256,fvj/256,fvk/256,fvl/256,fvm/256,fvn/256,fvo/256                     ; 68h
        DB      fvp/256,fvq/256,fvr/256,fvs/256,fvt/256,fvu/256,fvv/256,fvw/256                     ; 70h
        DB      fvx/256,fvy/256,fvz/256,ft_tor/256,fs_or/256,ft_frr/256,fs_neg/256,fign/256         ; 78h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; 80h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; 88h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; 90h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; 98h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; A0h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; A8h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; B0h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; B8h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; C0h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; C8h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; D0h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; D8h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; E0h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; E8h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; F0h
        DB      fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256,fhi/256                     ; F8h
        ENDIF
; ==== end of the fast build
