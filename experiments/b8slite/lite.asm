; =============================================================================
;  B8S Lite, stage 3
;  Z80, CP/M 2.2.   Usage:  LITE NAME.B8S
;  Commands: 0-9 a-z A-Z [ ]  + - * < = > &  : ; % { }  @ ! , .  ( ) )(
;            0? 1?  " $ # '  `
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
;  Layout: the loader, which runs on into the dispatch loop; the routines
;  and the handlers the loop reaches without TABLE; then one page that holds
;  the handlers reached through TABLE and TABLE itself. The table holds only
;  the low byte of each address, so every one of those handlers must START
;  in that page (not below 200h). TABLE sits at 21h in that page, the code
;  of its first character, so a character is the low byte of its own
;  entry's address. build.sh checks all of this.
;  The order of the pieces is set by three things: what runs on into what,
;  what each JR can reach, and the two addresses above. Two pieces of TABLE
;  handlers that are only jumped to (op2 and cl1) sit before the page, to
;  fill the space up to it. A change in any size means fitting it again.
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
                                ; (on into next: the program starts)

; =============================================================================
;  The dispatch loop: read a character, sort it by range, and jump.
;    00h          the end of the program
;    01h-20h      ignored (control characters, space)
;    21h-40h      ! to @, digits included: jump through TABLE
;    41h-5Ah      A-Z: call the word       5Bh [  define    5Dh ]  return
;    60h          ` call machine code
;    61h-7Ah      a-z: push the variable   7Bh {            7Dh }
; =============================================================================
next:   LD      A,(BC)
        INC     BC
        CP      'a'
        JR      NC,nx61         ; a-z, { }
        CP      'A'
        JR      NC,nx41         ; A-Z, [ ] `
        CP      21h
        JR      C,nx0           ; below "!"
        LD      E,A             ; ! to @: TABLE starts at 21h in its page, so
        LD      D,HPAGE         ; the character is the low byte of its entry
        LD      A,(DE)          ; the handler's low byte
        LD      E,A             ; TABLE's page is the handlers' page too, so
        PUSH    DE              ; D is already right: DE = the handler
        RET                     ; "return" to the handler: a jump to DE

; ---- routines -------------------------------------------------------------------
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

; ---- the handlers "next" reaches without TABLE ----------------------------------
; a-z: push the address of that letter's cell (A holds the letter)
h_lower:PUSH    HL
        ADD     A,A             ; the cell: VARS + 2 * the letter
        LD      L,A
        LD      H,VARS / 256
        JP      (IX)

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

nx0:    OR      A               ; below "!": was it NUL?
        JR      NZ,next         ; control characters, space: ignored
quit:   RST     0               ; NUL: the end; RST 0 calls address 0, the
                                ; warm boot: back to CP/M (Ctrl-C comes here
                                ; too, from h_key)
nx41:   CP      '['
        JR      C,h_upper       ; A-Z
        JR      Z,h_def         ; [
        RRA                     ; left are ] (5Dh) and ` (60h); proper code:
        JR      NC,h_exec       ; \ ^ _ never appear. Bit 0 tells them apart:
                                ; RRA puts it in the carry; 60h has it clear
; "]" returns: pop the return address into the IP.
h_ret:  LD      C,(IY+0)
        LD      B,(IY+1)
        JR      rdrop           ; "}" ends the same way: the cell is dropped

; "`" ( addr -- ) calls the machine code at addr. The data stack is above
; the return address; on return the top cell becomes TOS. The code must keep
; BC, IX and IY. (In B8Script a hex digit after ` loads hex instead: always
; follow ` with a space or another non-hex character.)
; The return address pushed is h_drop, so the code's RET lands there, and
; h_drop does what must follow: the next cell becomes TOS, then next.
h_exec: LD      DE,h_drop
        PUSH    DE
        JP      (HL)

; "[" plus a letter: the body's address (the IP, past the letter) goes in
; that letter's cell (A-Z: a word; a-z: a variable). "[" plus a space: the
; body's address is pushed instead (an anonymous block). Then skip to the
; "]".
; TOS is pushed, and the body's address on top of it. A letter takes the
; address back off and stores it; a space leaves it there. The code then
; runs on into skip with h_drop as its return address, and h_drop makes the
; top cell TOS: the old TOS for a letter, the body's address for a space.
h_def:  PUSH    HL
        LD      A,(BC)          ; the letter, or a space
        INC     BC
        PUSH    BC              ; the body's address
        CP      'A'
        JR      C,df1           ; a space
        ADD     A,A             ; a letter: HL = its cell
        LD      L,A
        LD      H,VARS / 256
        POP     DE              ; the body's address
        LD      (HL),E          ; store it there
        INC     L
        LD      (HL),D
df1:    LD      DE,h_drop       ; skip's last RET will go to h_drop
        PUSH    DE
                                ; (on into skip)
; skip: the IP is just past an opener, "(" or "[": step past its matching
; closer. Both kinds of bracket count. skip calls itself at every opener it
; meets and returns at every closer, so the closer that ends the first call
; is the matching one. (Each level still open takes two bytes of the data
; stack while the skip lasts.)
; The four brackets are tested on A = the character - ")": that is zero for
; ")", and one INC makes it zero for "(", the code just below ")".
; An inner call comes back with 0 or 34h in A (it met a closer), which the
; tests after the call let pass.
; Strings are stepped over whole, so a bracket in one is only text.
skip:   LD      A,(BC)
        INC     BC
        CP      22h
        CALL    Z,skipstr       ; a string: step past it
        SUB     ')'
        RET     Z               ; ")": this level is done
        CP      34h             ; "]" - ")"
        RET     Z               ; "]": the same
        INC     A
        CALL    Z,skip          ; "(": skip that whole level
        CP      33h             ; "[" - ")" + 1
        CALL    Z,skip          ; "[": the same
        JR      skip

; The false branch of "(" (see h_open). It is here, and not with h_open,
; to fill this page: the handlers TABLE points to must start in the next.
op2:    CALL    skip            ; the IP is now past the matching ")"
        LD      A,(BC)
        CP      '('
        JR      NZ,op3          ; no else: carry on
        INC     BC              ; an else: step into it ...
        JR      enter           ; ... and enter it
op3:    JP      (IX)

; The false branch of ")" (see h_close), here for the same reason.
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
h_drop: POP     HL              ; ";"  (also the end of "{", "$", "#", "'",
        JP      (IX)            ; "!", ".", "0?", "[" and "`")

; "?" is 0? and 1? only: TOS must be 0 or 1.
;   1?  ( 1 -- key rest ): look once for a key, without waiting. A key
;       leaves the key and 1; none leaves 0 and 0. (B8Script's 1? waits up
;       to 1 ms and leaves the same two cells.)
;   0?  ( 0 -- key ): wait for a key.
; No echo. Ctrl-C (03h) ends the program: it is never given to it.
; BDOS 6 reads a key when E = FFh, and putc is a BDOS 6 call with E = A that
; keeps BC and HL: so "print FFh" is the key read, and BDOS's answer comes
; back in A, with the count still in HL.
h_key:  LD      A,0FFh
        CALL    putc            ; A = a key, or 0 if none
        CP      3
        JR      Z,quit          ; Ctrl-C: the warm boot
        LD      E,A
        OR      L               ; key OR count: zero only if 0? has no key
        JR      Z,h_key         ; so it looks again
        LD      D,H             ; H is 0: DE = the key, or 0, as a cell
        PUSH    DE
        DEC     L               ; the count less 1: zero for 1?
        JR      NZ,h_drop       ; 0?: the key just pushed comes back as TOS
        XOR     A               ; 1?: HL is 0 now. 0 - key borrows (sets the
        CP      E               ; carry) only if there is a key ...
        ADC     HL,HL           ; ... and 0 + 0 + carry is the rest: 1 or 0
        JP      (IX)

h_cfetch:LD     L,(HL)          ; ","  ( addr -- c )  the byte there, 0-255
        LD      H,0
        JP      (IX)

; ---- the dispatch table: 21h to 40h, the low byte of each handler ------------
; It must start at 21h in this page (see "next"). NX marks the one character
; that is not a command: proper code never reaches it.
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

; ---- blocks -------------------------------------------------------------------
; "(" ( flag -- ): true enters the block: its start (the IP) goes on the
; return stack. False skips to the matching ")"; if a "(" follows that ")"
; at once, it is an else, and is entered as a true "(" would be.
h_open: LD      A,H
        OR      L               ; zero: the flag is false
        POP     HL              ; the next cell becomes TOS (POP keeps flags)
        JR      Z,op2           ; false: op2 is above, before h_upper
enter:  PUSH    BC              ; the block start goes on the return stack:
        EX      (SP),HL         ; TOS waits on the data stack, HL = the IP
        JR      h_tor           ; (as in h_upper), and "{" does the rest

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

; ---- screen -----------------------------------------------------------------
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

; "'" ( c -- ) prints the character c: its low byte. (BDOS 6 takes FFh as
; "read a key", so FFh prints nothing.)
h_emit: LD      A,L
        CALL    putc
        JR      h_drop          ; drop c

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

; 22h (a double quote) pushes the address of the text after it and steps past
; the closing quote. It runs on into skipstr with "next" as the return
; address (PUSH IX), so skipstr's RET ends the command.
h_str:  PUSH    BC              ; the IP goes on the stack and changes places
        EX      (SP),HL         ; with TOS: TOS = the text's address
        PUSH    IX
                                ; (on into skipstr)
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

; Signed compares: is HL < DE? If their signs differ, HL is the smaller
; exactly when it is the negative one, so HL's own sign bit is the answer.
; If the signs are the same, HL - DE cannot overflow, so its sign bit is
; the answer. Either way ADD HL,HL moves that sign bit into the carry.
h_lt:   EX      (SP),HL         ; "<"  a < b is b > a: swap them, then as ">"
h_gt:   POP     DE              ; ">"  HL = the top one, DE = the one under it
        LD      A,H
        XOR     D               ; bit 7: the signs differ (the carry is clear)
        JP      M,cm0           ; they differ: leave HL as it is
        SBC     HL,DE           ; the same: HL - DE
cm0:    ADD     HL,HL           ; the sign bit into the carry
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

IMGEND:

; ---- RAM ----------------------------------------------------------------------
VARS:   EQU     (IMGEND + 255) & 0FF00h ; letter cells: 82h-B5h A-Z, C2h-F5h a-z
RTOP:   EQU     VARS + 80h      ; the return stack: down from here (64 cells)
PROG:   EQU     VARS + 256      ; the program text, then free memory
