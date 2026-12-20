; =============================================================================
;  B8S Lite, stage 3
;  Z80, CP/M 2.2.   Usage:  LITE NAME.B8S
;  Commands: 0-9 a-z A-Z [ ]  + - * < = > &  : ; % { }  @ ! , .  ( ) )(  1?
;            " $ # '  `
;  Proper code is assumed: nothing is checked, and characters that are not
;  commands must not appear outside strings.
;
;  Registers while a program runs:
;    BC  the IP: the address of the next program character
;    HL  TOS: the top cell of the data stack, kept in a register
;    SP  the rest of the data stack (the Z80's own stack: PUSH and POP)
;    IY  the return stack pointer, growing down (blocks, words, { })
;    IX  the address of "next", so every handler ends with JP (IX): two
;        bytes, like a JR, but it reaches from anywhere (and is faster)
;
;  The letter cells: each letter's cell is at VARS + 2 * the letter's code,
;  so a-z are variables and A-Z hold words' addresses, in one page.
;
;  Layout: the loader; the routines; the dispatch loop and the handlers it
;  reaches without TABLE; then one page that holds the handlers reached
;  through TABLE and TABLE itself. The table holds only the low byte of each
;  address, so every one of those handlers must START in that page, and the
;  table must be whole in it: "next" then sets the page once for both.
;  That page begins at h_drop, which must not start below 200h: if the code
;  before it shrinks too far, h_drop slips into the page below and build.sh
;  says so. A piece of a TABLE handler that is only jumped to (as the false
;  branch of ")" is) can be moved up in front of it to push it back.
; =============================================================================
BDOS:   EQU     5
FCB:    EQU     5Ch             ; the CCP puts the command line's file name here

        ORG     100h

; ---- loader: read the file named on the command line into PROG, add a NUL --
start:  LD      SP,(BDOS+1)     ; the data stack starts at the top of memory
        LD      DE,FCB
        LD      C,15            ; BDOS 15: open the file
        CALL    BDOS
        XOR     A
        LD      (FCB+32),A      ; read from its first record
        LD      HL,PROG
        PUSH    HL              ; (kept for the IP: see the POP BC below)
ld1:    PUSH    HL
        EX      DE,HL
        LD      C,26            ; BDOS 26: the next record goes to DE
        CALL    BDOS
        LD      DE,FCB
        LD      C,20            ; BDOS 20: read one 128-byte record
        CALL    BDOS
        POP     HL
        OR      A               ; A = 0: a record was read
        JR      NZ,ld2
        LD      DE,128
        ADD     HL,DE           ; on to the next record's place
        JR      ld1
ld2:    LD      (HL),0          ; end of file: a NUL ends the program
        POP     BC              ; the IP starts at the program's first byte:
                                ; PROG, pushed before the loop
        LD      IY,RTOP         ; the return stack is empty
        LD      IX,next         ; for JP (IX)
        JP      (IX)

; =============================================================================
;  Routines
; =============================================================================

; skip: the IP is just past an opener, "(" or "[": step past its matching
; closer. Both kinds of bracket count. skip calls itself at every opener it
; meets and returns at every closer, so the closer that ends the first call
; is the matching one. (Each level still open takes two bytes of the data
; stack while the skip lasts.) An inner call comes back with a closer in A,
; which the tests after the call let pass.
; Strings are stepped over whole, so a bracket in one is only text.
skip:   LD      A,(BC)
        INC     BC
        CP      22h
        CALL    Z,skipstr       ; a string: step past it
        CP      ')'
        RET     Z               ; a closer: this level is done
        CP      ']'
        RET     Z
        CP      '('
        CALL    Z,skip          ; an opener: skip that whole level
        CP      '['
        CALL    Z,skip
        JR      skip

; skipstr: the IP is just past an opening quote: step past the closing one.
; A "/" escapes the next character, so /" does not end the string.
; Returns with A = 22h (which skip counts on: not a bracket).
skipstr:LD      A,(BC)
        INC     BC
        CP      22h
        RET     Z               ; the closing quote
        CP      '/'
        JR      NZ,skipstr
        INC     BC              ; "/": step over the next character too
        JR      skipstr

; pdec: print HL as an unsigned number. It divides by 10: the remainder is
; the last digit, and the quotient's digits are printed first, by calling
; pdec again on it (each call keeps its digit on the stack meanwhile).
; The division is long division, one bit at a time: each round shifts the
; next bit of HL into A; when A reaches 10, 10 comes off it and a 1 goes
; into the quotient, which fills HL from the bottom as the dividend leaves
; from the top. Counts in D. It ends with HL = HL / 10, A = the last digit.
pdec:   XOR     A
        LD      D,16
dv1:    ADD     HL,HL           ; the top bit of HL into the carry ...
        RLA                     ; ... and into A
        CP      10
        JR      C,dv2
        SUB     10
        INC     L               ; a quotient bit
dv2:    DEC     D
        JR      NZ,dv1
        PUSH    AF
        LD      A,H
        OR      L
        CALL    NZ,pdec         ; the digits before it come first
        POP     AF
        ADD     A,'0'
                                ; (on into putc, which prints it and returns)
; putc: print A. Keeps BC and HL (BDOS may change them); DE is lost.
putc:   PUSH    BC
        PUSH    HL
        LD      E,A
        LD      C,6             ; BDOS 6: direct console output
        CALL    BDOS
        POP     HL
        POP     BC
        RET

; =============================================================================
;  The dispatch loop: read a character, sort it by range, and jump.
;    00h          the end of the program
;    01h-20h      ignored (control characters, space)
;    21h-40h      ! to @, digits included: jump through TABLE
;    41h-5Ah      A-Z: call the word       5Bh [  define    5Dh ]  return
;    61h-7Ah      a-z: push the variable   7Bh {            7Dh }
; =============================================================================
next:   LD      A,(BC)
        INC     BC
        CP      'a'
        JR      NC,nx61         ; a-z, { }
        CP      'A'
        JR      NC,nx41         ; A-Z, [ ]
        SUB     21h             ; ! to @: places 0-31 in TABLE
        JR      C,nx0           ; below "!"
        ADD     A,TABLE & 0FFh  ; (TABLE never crosses a page)
        LD      E,A
        LD      D,HPAGE         ; TABLE's page ...
        LD      A,(DE)          ; the handler's low byte
        LD      E,A             ; ... is the handlers' page too, so D is
        PUSH    DE              ; already right: DE = the handler
        RET                     ; "return" to the handler: a jump to DE
nx0:    CP      0-21h           ; A = the character - 21h: was it NUL?
        JR      NZ,next         ; control characters, space: ignored
        RST     0               ; NUL: the end; RST 0 calls address 0, the
                                ; warm boot: back to CP/M
nx41:   CP      '['
        JR      C,h_upper       ; A-Z
        JR      Z,h_def         ; [
        CP      '`'
        JR      Z,h_exec        ; `
                                ; ] (proper code: \ ^ _ never appear)
; "]" returns: pop the return address into the IP.
h_ret:  LD      C,(IY+0)
        LD      B,(IY+1)
        JR      rdrop           ; "}" ends the same way: the cell is dropped

nx61:   CP      '{'
        JR      C,h_lower       ; a-z
        JR      Z,h_tor         ; {
                                ; } (proper code: | and ~ never appear)
h_fromr:PUSH    HL              ; "}"  the return stack's top to TOS
        LD      L,(IY+0)
        LD      H,(IY+1)
rdrop:  INC     IY              ; drop the return stack's top cell
        INC     IY
        JP      (IX)

; "`" ( addr -- ) calls the machine code at addr. The data stack is above
; the return address; on return the top cell becomes TOS. The code must keep
; BC, IX and IY. (In B8Script a hex digit after ` loads hex instead: always
; follow ` with a space or another non-hex character.)
; The return address pushed is h_drop, so the code's RET lands there, and
; h_drop does what must follow: the next cell becomes TOS, then next.
h_exec: LD      DE,h_drop
        PUSH    DE
        JP      (HL)

; a-z: push the address of that letter's cell (A holds the letter)
h_lower:PUSH    HL
        ADD     A,A             ; the cell: VARS + 2 * the letter
        LD      L,A
        LD      H,VARS / 256
        JP      (IX)

; "[" plus a letter: the body's address (the IP, past the letter) goes in
; that letter's cell (A-Z: a word; a-z: a variable); then skip to the "]".
; HL is borrowed to point at the cell: TOS waits on the data stack, and
; ending in h_drop brings it back.
h_def:  PUSH    HL
        LD      A,(BC)          ; the letter
        INC     BC
        ADD     A,A             ; HL = its cell
        LD      L,A
        LD      H,VARS / 256
        LD      (HL),C          ; store the IP there
        INC     L
        LD      (HL),B
        CALL    skip            ; past the matching "]"
        JR      h_drop          ; TOS comes back

; The false branch of ")" (see h_close). It is here, and not with h_close,
; to fill this page: the handlers TABLE points to must start in the next.
cl1:    INC     IY              ; false: drop the block start
        INC     IY
cl2:    LD      A,(BC)
        CP      '('
        JR      NZ,op3          ; no else after it: carry on
        INC     BC              ; an else: skip it, then look again
        CALL    skip
        JR      cl2

; A-Z: call the word: the return address (the IP) goes on the return stack,
; and the IP becomes the address in the letter's cell.
; The return address is put in HL, with TOS waiting on the data stack; then
; the code runs on into "{", which moves HL to the return stack and brings
; TOS back. (PUSH BC then EX (SP),HL: the IP goes on the data stack and
; changes places with TOS, so HL = the IP and TOS waits on the stack.)
h_upper:PUSH    BC
        EX      (SP),HL         ; HL = the return address
        ADD     A,A             ; DE = the letter's cell
        LD      E,A
        LD      D,VARS / 256
        LD      A,(DE)          ; the IP = the word's body
        LD      C,A
        INC     E
        LD      A,(DE)
        LD      B,A
                                ; (on into h_tor)
; "{"  TOS to the return stack. This is also the one place that pushes on
; the return stack: words (above) and blocks ("enter") come here with the
; IP in HL and the real TOS on the data stack.
h_tor:  DEC     IY
        DEC     IY
        LD      (IY+0),L
        LD      (IY+1),H
                                ; (on into h_drop: the next cell becomes TOS)

; =============================================================================
;  Handlers reached through TABLE. On entry HL = TOS; A, DE are free.
;  Every one starts in this page, and TABLE is in it too.
; =============================================================================
h_drop: POP     HL              ; ";"  (also the end of "{", "$", "#", "!",
        JP      (IX)            ; "[" and "`")

; ---- blocks -------------------------------------------------------------------
; "(" ( flag -- ): true enters the block: its start (the IP) goes on the
; return stack. False skips to the matching ")"; if a "(" follows that ")"
; at once, it is an else, and is entered as a true "(" would be.
h_open: LD      A,H
        OR      L               ; zero: the flag is false
        POP     HL              ; the next cell becomes TOS (POP keeps flags)
        JR      Z,op2
enter:  PUSH    BC              ; the block start goes on the return stack:
        EX      (SP),HL         ; TOS waits on the data stack, HL = the IP
                                ; (as in h_upper), and "{" does the rest
        JR      h_tor
op2:    CALL    skip            ; the IP is now past the matching ")"
        LD      A,(BC)
        CP      '('
        JR      NZ,op3          ; no else: carry on
        INC     BC              ; an else: step into it ...
        JR      enter           ; ... and enter it
op3:    JP      (IX)

; ")" ( flag -- ): true goes back to the block start, which stays on the
; return stack. False ends the block: its start is dropped, and any blocks
; written right after it, "(" at once after ")", are elses: skipped.
h_close:LD      A,H
        OR      L
        POP     HL
        JR      Z,cl1           ; false: cl1 is above, before h_upper
        LD      C,(IY+0)        ; true: the IP goes back to the block start
        LD      B,(IY+1)
        JP      (IX)

; "!" ( n addr -- ) stores the cell n; "." ( c addr -- ) stores only the low
; byte of c. So "!" stores its high byte itself, steps back, puts n back on
; the data stack, and runs on into ".", which stores the low byte.
h_store:POP     DE              ; "!"  DE = n
        INC     HL
        LD      (HL),D          ; the high byte, at addr + 1
        DEC     HL
        PUSH    DE              ; n goes back, for "." to take
h_cstore:POP    DE              ; "."  E = the byte
        LD      (HL),E
        JR      h_drop          ; the next cell becomes TOS

; ---- screen and keyboard ------------------------------------------------------
; "$" prints the string at TOS, up to its closing quote. "/" plus a character
; prints that character with bit 6 cleared: /M is CR, /J is LF; //, /" give
; themselves (neither "/" nor the quote has a bit 6 to clear).
h_print:LD      A,(HL)
        INC     HL
        CP      22h
        JR      Z,h_drop        ; the closing quote: done; drop the address
        CP      '/'
        JR      NZ,pr1
        LD      A,(HL)          ; the escaped character
        INC     HL
        AND     0BFh            ; clear bit 6
pr1:    CALL    putc
        JR      h_print

; "#" prints TOS as a signed decimal number.
h_num:  BIT     7,H
        JR      Z,hn1           ; not negative
        LD      A,'-'
        CALL    putc
        XOR     A               ; HL = 0 - HL
        SUB     L
        LD      L,A
        SBC     A,A
        SUB     H
        LD      H,A
hn1:    CALL    pdec
        JR      h_drop          ; drop the number

; "'" ( c -- ) prints the character c: its low byte. (BDOS 6 takes FFh as
; "read a key", so FFh prints nothing.)
h_emit: LD      A,L
        CALL    putc
        JR      h_drop          ; drop c

; "?" here is only 1?  ( 1 -- key rest ): look once for a key, without
; waiting. A key leaves the key and 1; none leaves 0 and 0. (B8Script's 1?
; waits up to 1 ms and leaves the same two cells.) No echo. To wait for a
; key, loop:  0 1( ; 1?; :0= )  leaves the key.
; BDOS 6 reads a key when E = FFh, and putc is a BDOS 6 call with E = A that
; keeps BC: so "print FFh" is the key read, and BDOS's answer comes back in A.
h_key:  LD      A,0FFh
        CALL    putc            ; A = a key, or 0 if none
        LD      L,A             ; the key, or 0, goes under ...
        LD      H,0
        PUSH    HL
        OR      A
        JR      Z,ky1           ; ... no key: rest = 0 (HL is 0 already)
        LD      L,1             ; a key: rest = 1
ky1:    JP      (IX)

; 22h (a double quote) pushes the address of the text after it and steps past
; the closing quote.
h_str:  PUSH    BC              ; the IP goes on the stack and changes places
        EX      (SP),HL         ; with TOS: TOS = the text's address
        CALL    skipstr
        JP      (IX)

; ---- arithmetic and compares: ( a b -- result ), a under b -------------------
h_add:  POP     DE              ; "+"  DE = a, HL = b
        ADD     HL,DE
        JP      (IX)

h_sub:  POP     DE              ; "-"  DE = a, HL = b
        EX      DE,HL           ; HL = a, DE = b
        OR      A               ; clear the carry
        SBC     HL,DE           ; a - b
        JP      (IX)

; "*" ( a b -- a*b ): the low 16 bits, the same for signed and unsigned.
; b's bits are taken from the top down, out of A and C: for each one the
; sum in HL doubles, and a is added if the bit was 1. HL is not cleared
; first: it still holds b, but 16 doublings push all of that out of the top.
; B counts the bits, so the IP waits on the data stack.
h_mul:  POP     DE              ; DE = a
        PUSH    BC
        LD      A,H             ; A and C = b
        LD      C,L
        LD      B,16
mu1:    ADD     HL,HL           ; the sum doubles
        SLA     C               ; b's top bit into the carry
        RLA
        JR      NC,mu2
        ADD     HL,DE           ; a 1: add a
mu2:    DJNZ    mu1
        POP     BC
        JP      (IX)

; "=" ends in the compares' last step, which turns the carry into -1 or 0.
; H OR L is zero only if a = b, and taking 1 from zero is the one case that
; sets the carry.
h_eq:   POP     DE              ; "="
        OR      A
        SBC     HL,DE           ; HL = 0 if a = b
        LD      A,H
        OR      L               ; A = 0 if a = b
        SUB     1               ; carry if a = b
        JR      cm1             ; -1 if carry, else 0

; Signed compares. Flipping the sign bit of both numbers turns a signed
; compare into an unsigned one; then SBC sets the carry when HL < DE.
; ">" has HL = b, DE = a, so the carry is b < a.
h_lt:   EX      (SP),HL         ; "<"  a < b is b > a: swap them, then as ">"
h_gt:   POP     DE              ; ">"  HL = the top one, DE = the one under it
cmp:    LD      A,H
        XOR     80h
        LD      H,A
        LD      A,D
        XOR     80h             ; (XOR also clears the carry, for SBC)
        LD      D,A
        SBC     HL,DE           ; carry if HL < DE
cm1:    SBC     HL,HL           ; HL - HL - carry: -1 if carry, else 0
        JP      (IX)

; ---- stack and memory: a cell is two bytes, low byte first -------------------
h_dup:  PUSH    HL              ; ":"
        JP      (IX)

h_swap: EX      (SP),HL         ; "%"  TOS and the cell under it change places
        JP      (IX)

h_and:  POP     DE              ; "&"  ( a b -- a AND b )
        LD      A,H
        AND     D
        LD      H,A
        LD      A,L
        AND     E
        LD      L,A
        JP      (IX)

h_fetch:LD      E,(HL)          ; "@"  ( addr -- n )
        INC     HL
        LD      D,(HL)
        EX      DE,HL
fe1:    JP      (IX)

h_cfetch:LD     L,(HL)          ; ","  ( addr -- c )  the byte there, 0-255
        LD      H,0
        JP      (IX)

; ---- digits: read the whole number --------------------------
h_digit:DEC     BC              ; back onto the first digit
        PUSH    HL              ; the old TOS goes down
        LD      HL,0
dg1:    LD      A,(BC)
        SUB     '0'
        CP      10
        JR      NC,fe1          ; not a digit: the number is done (next is
                                ; too far for a JR; any JP (IX) will do)
        INC     BC
        LD      D,H             ; HL = HL * 10 ...
        LD      E,L
        ADD     HL,HL           ;   x2
        ADD     HL,HL           ;   x4
        ADD     HL,DE           ;   x5
        ADD     HL,HL           ;   x10
        LD      E,A             ; ... + the digit
        LD      D,0
        ADD     HL,DE
        JR      dg1


HPAGE:  EQU     h_add / 256     ; the page every TABLE handler starts in
                                ; (asm80 rounds it down where it is used)

; ---- the dispatch table: 21h to 40h, the low byte of each handler ------------
; NX marks characters that are not commands: proper code never reaches them.
NX:     EQU     0
DG:     EQU     h_digit & 0FFh
TABLE:  DB      h_store&0FFh, h_str&0FFh, h_num&0FFh, h_print&0FFh ; ! " # $
        DB      h_swap&0FFh, h_and&0FFh, h_emit&0FFh, h_open&0FFh ; % & ' (
        DB      h_close&0FFh, h_mul&0FFh, h_add&0FFh, h_cfetch&0FFh ; ) * + ,
        DB      h_sub&0FFh,  h_cstore&0FFh,  NX                ; - . /
        DB      DG, DG, DG, DG, DG, DG, DG, DG, DG, DG         ; 0-9
        DB      h_dup&0FFh,  h_drop&0FFh,  h_lt&0FFh           ; : ; <
        DB      h_eq&0FFh,  h_gt&0FFh,  h_key&0FFh             ; = > ?
        DB      h_fetch&0FFh                                   ; @

IMGEND:

; ---- RAM ----------------------------------------------------------------------
VARS:   EQU     (IMGEND + 255) & 0FF00h ; letter cells: 82h-B5h A-Z, C2h-F5h a-z
RTOP:   EQU     VARS + 80h      ; the return stack: down from here (64 cells)
PROG:   EQU     VARS + 256      ; the program text, then free memory
