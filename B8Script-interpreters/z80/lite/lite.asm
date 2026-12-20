; =============================================================================
;  B8S Lite, stage 3
;  Z80, CP/M 2.2.   Usage:  LITE NAME.B8S
;  Commands: 0-9 a-z A-Z [ ]  + - * / < = > & |  : ; % { }  @ ! , .  ( ) )(
;            1?  " $ # '  `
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
;  and the handlers the loop reaches without the table; then the handlers
;  reached through the table, which holds only the low byte of each address:
;  every one of those handlers must START in page 2 (200h-2FFh). The table
;  is in that page too, in two pieces, each where the character - 30h says:
;  TABB at 20Ah (: to @) and TABA at 2F1h (! to /), the last 15 bytes of the
;  512. The code before each piece must end with a jump, at or before the
;  piece (spare bytes fill any gap). build.sh checks all of this.
;  The order of the pieces is set by what runs on into what and by what each
;  JR can reach. A change in any size means fitting it again.
;
;  The carry: a handler reached through the table starts with the carry
;  clear (see next). Several handlers count on that; each says so.
;
;  A comment that starts with TRICK marks code that leans on something not
;  plain from the lines themselves: read it before moving or changing them.
; =============================================================================
BDOS:   EQU     5
FCB:    EQU     5Ch             ; the CCP puts the command line's file name here
SPARE:  EQU     3               ; spare bytes before h_upper (see there)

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
        PUSH    HL              ; (and for IY: see the POP IY below)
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
        POP     IY              ; TRICK: the return stack starts empty at RTOP, and
                                ; RTOP = PROG, pushed twice before the loop: POP IY
                                ; is one byte less than LD IY,RTOP
        LD      IX,next         ; for JP (IX)
                                ; (on into next: the program starts)

; =============================================================================
;  The dispatch loop: read a character, sort it by range, and jump.
;    00h          the end of the program
;    01h-20h      ignored (control characters, space)
;    21h-2Fh      ! to /: jump through TABA      30h-39h  digits: h_digit
;    3Ah-40h      : to @: jump through TABB
;    41h-5Ah      A-Z: call the word       5Bh [  define    5Dh ]  return
;    60h          ` call machine code
;    61h-7Ah      a-z: push the variable   7Bh {  and up: see nx61
;  TRICK: SUB '0' / CP 10 picks out the digits with one range check, and both
;  results are used. A digit's value is left in A for h_digit. For any other
;  character, A = the character - 30h is the low byte of its table entry: so
;  the table is in two pieces, : to @ at 0Ah-10h and ! to / at F1h-FFh of the
;  handlers' page, and the ten entries the digits had are gone.
;  The carry: CP 10 does not borrow for a character that is not a digit, so
;  a handler reached through the table still starts with the carry clear.
; =============================================================================
next:   LD      A,(BC)
        INC     BC
        CP      'a'
        JR      NC,nx61         ; a-z, { and up
        CP      'A'
        JR      NC,nx41         ; A-Z, [ ] `
        CP      21h
        JR      C,nx0           ; below "!"
        SUB     '0'
        CP      10
        JR      C,h_digit       ; a digit: A = its value
        LD      E,A             ; the low byte of the character's entry
        LD      D,HPAGE
        LD      A,(DE)          ; the handler's low byte
        LD      E,A             ; the table's page is the handlers' page too, so
        PUSH    DE              ; D is already right: DE = the handler
        RET                     ; "return" to the handler: a jump to DE
; ---- digits: read the whole number ------------------------------------------
; On entry A = the first digit's value and the IP is past it (see next), so
; the number starts as that value. The carry is SET here (CP 10 borrowed).
; The number ends at the first character that is not a digit: the IP is left
; on it, and next reads it again.
h_digit:PUSH    HL              ; the old TOS goes down
        LD      L,A
        LD      H,0             ; HL = the first digit
dg1:    LD      A,(BC)
        SUB     '0'
        CP      10
        JR      NC,next         ; not a digit: the number is done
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
; "[" plus a letter: the body's address (the IP, past the letter) goes in
; that letter's cell. Then skip to the "]". TOS (HL) is not touched.
; A letter must follow the "[": whatever follows is taken as one.
; TRICK: PUSH IX gives skip "next" as its return address, so skip's last RET
; ends the command: no CALL skip and no JP (IX).
h_def:  LD      A,(BC)          ; the letter
        INC     BC              ; BC = the body's address
        ADD     A,A
        LD      E,A
        LD      D,VARS / 256    ; DE = the letter's cell
        LD      A,C
        LD      (DE),A
        INC     E
        LD      A,B
        LD      (DE),A
        PUSH    IX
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
nx41:   CP      '['
        JR      C,h_upper       ; A-Z
        JR      Z,h_def         ; [
        RRA                     ; left are ] (5Dh) and ` (60h); proper code:
        JR      C,h_ret         ; \ ^ _ never appear. Bit 0 tells them apart:
                                ; RRA puts it in the carry; 5Dh has it set, and
                                ; h_ret needs the carry set (see h_close)
; "`" ( addr -- ) calls the machine code at addr. The data stack is above
; the return address; on return the top cell becomes TOS. The code must keep
; BC, IX and IY. (In B8Script a hex digit after ` loads hex instead: always
; follow ` with a space or another non-hex character.)
; The return address pushed is h_drop, so the code's RET lands there, and
; h_drop does what must follow: the next cell becomes TOS, then next.
h_exec: LD      DE,h_drop
        PUSH    DE
        JP      (HL)
nx61:   CP      '{'
        JR      C,h_lower       ; a-z
        JR      Z,h_tor         ; {
        RRA                     ; left are | (7Ch) and } (7Dh); proper code: ~
        JR      NC,h_or         ; never appears. Bit 0 tells them apart, and RRA
                                ; puts it in the carry
                                ; }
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
; a-z: push the address of that letter's cell (A holds the letter)
h_lower:PUSH    HL
        ADD     A,A             ; the cell: VARS + 2 * the letter
        LD      L,A
        LD      H,VARS / 256
lw1:    JP      (IX)
; The false branch of ")" (see h_close): any blocks written right after it
; are elses, and are skipped; then the block start is dropped.
; TRICK: the drop is done last, by jumping to rdrop (the end of "}"), which
; drops the cell and goes to next: no INC IY pair and no JP (IX) here.
; So cl1 must stay within a JR of rdrop.
cl1:    LD      A,(BC)
        CP      '('
        JR      NZ,rdrop        ; no (more) else: drop the block start; next
        INC     BC              ; an else: skip it, then look again
        CALL    skip
        JR      cl1
; The false branch of "(" (see h_open): skip to the matching ")"; if a "("
; follows at once, it is an else, and must be entered.
; TRICK: the else is entered by "enter", the true branch of "(" itself: the
; IP steps past the "(" and enter puts it on the return stack. If there is
; no else, the JR goes straight back to next.
op2:    CALL    skip            ; the IP is now past the matching ")"
        LD      A,(BC)
        CP      '('
        JR      NZ,lw1          ; no else: carry on (lw1 is a JP (IX) in reach;
                                ; next itself is too far for a JR)
        INC     BC              ; an else: enter it
        JR      enter
; pdec: print HL as an unsigned number: divide by 10, print the quotient's
; digits first (by calling pdec again), then the remainder as this digit.
; udiv comes back with A = H, so OR L alone tests the quotient for zero.
; The digit is popped into DE, not HL: HL is 0 on return (h_num needs that).
pdec:   LD      DE,10
        CALL    udiv            ; HL = the digits before, DE = this digit
        PUSH    DE
        OR      L               ; A was H: zero if nothing comes before
        CALL    NZ,pdec
        POP     DE
        LD      A,E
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
        DS      SPARE           ; three of the four spare bytes are here: they
                                ; move h_drop up, into reach of h_emit's JR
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
h_drop: POP     HL              ; ";"  (also the end of "{", "$", "'", "!",
        JP      (IX)            ; "." and "`")

PADB:   DS      20Ah-$          ; the fourth spare byte
; ---- the dispatch table, piece B: 3Ah to 40h, the low byte of each handler --
        ORG     20Ah
TABB:   DB      h_dup & 0FFh       ; :
        DB      h_drop & 0FFh      ; ;
        DB      h_lt & 0FFh        ; <
        DB      h_eq & 0FFh        ; =
        DB      h_gt & 0FFh        ; >
        DB      h_key & 0FFh       ; ?
        DB      h_fetch & 0FFh     ; @
; ")" ( flag -- ): true goes back to the block start, which stays on the
; return stack. False ends the block (see cl1).
; TRICK: ")" and "]" share the code that loads the IP from the return stack.
; "]" also drops that cell, ")" keeps it: the carry tells them apart. OR L
; leaves it clear here; "next" sends "]" in with it set (the RRA in nx41).
; The two LDs change no flag. h_ret must follow h_close.
h_close:LD      A,H
        OR      L               ; (clears the carry)
        POP     HL
        JR      Z,cl1           ; false: cl1 is in page 1, within a JR
                                ; true: on into h_ret with the carry clear
; "]" returns: pop the return address into the IP.
h_ret:  LD      C,(IY+0)        ; the IP = the top of the return stack
        LD      B,(IY+1)
        JR      C,rdrop         ; "]": the cell is dropped ("}" ends the same way)
        JP      (IX)            ; ")": it stays
; "|" ( a b -- a OR b ), worked out as (a + b) - (a AND b): the bits set in
; both are counted twice by the +, and the AND takes them off once.
; TRICK: no OR code at all. a + b waits on the stack, and16 leaves a AND b
; in HL with the carry clear, and that is just what "-" wants: so the code
; runs on into h_sub, which ends the command. h_or must stay just before
; h_sub.
h_or:   POP     DE              ; DE = a, HL = b
        PUSH    HL
        ADD     HL,DE           ; a + b
        EX      (SP),HL         ; a + b waits on the stack; HL = b again
        CALL    and16           ; HL = a AND b
; TRICK: no OR A before the SBC: the carry is clear on entry (see the top of
; the file), and POP and EX leave it so.
h_sub:  POP     DE              ; "-"  DE = a, HL = b
        EX      DE,HL           ; HL = a, DE = b
        SBC     HL,DE           ; a - b
        JP      (IX)
; "?" is 1? only: TOS must be 1.  ( 1 -- key 1 ), or ( 1 -- 0 0 ) if no key
; is waiting. It never waits, and does not echo. BDOS 6 reads a key when
; E = FFh, and putc is a BDOS 6 call: so "print FFh" is the key read.
h_key:  LD      A,0FFh
        CALL    putc            ; A = a key, or 0 if none
        CP      3
        JR      Z,quit          ; Ctrl-C: the warm boot (h_key must stay within a JR of quit)
        LD      E,A
        LD      D,H             ; H is 0: DE = the key, or 0, as a cell
        PUSH    DE
        OR      A
        JR      NZ,ky1          ; a key: TOS stays 1
        LD      L,A             ; none: TOS = 0
ky1:    JP      (IX)
; ---- blocks -------------------------------------------------------------------
; "(" ( flag -- ): true enters the block: its start (the IP) goes on the
; return stack. False skips to the matching ")"; if a "(" follows that ")"
; at once, it is an else, and is entered as a true "(" would be.
h_open: LD      A,H
        OR      L               ; zero: the flag is false
        POP     HL              ; the next cell becomes TOS (POP keeps flags)
        JR      Z,op2           ; false: op2 is in page 1, within a JR
enter:  PUSH    BC              ; the block start goes on the return stack:
        EX      (SP),HL         ; TOS waits on the data stack, HL = the IP
        JR      h_tor           ; (as in h_upper), and "{" does the rest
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
; "&" ( a b -- a AND b ). The AND itself is a routine, and16, which "|"
; calls too.
; TRICK: PUSH IX gives and16 "next" as its return address, so its RET ends
; "&": the same cost as a JP (IX), and and16 can be called.
h_and:  POP     DE              ; DE = a, HL = b
        PUSH    IX
and16:  LD      A,H             ; HL = HL AND DE; the carry comes back clear
        AND     D
        LD      H,A
        LD      A,L
        AND     E
        LD      L,A
        RET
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
h_cfetch:LD     L,(HL)          ; ","  ( addr -- c )  the byte there, 0-255
        LD      H,0
        JP      (IX)
; udiv: unsigned divide, HL / DE, for "/" and for "#" (which divides by 10).
;   in:  HL = dividend (0-65535), DE = divisor (1-65535)
;   out: HL = quotient, DE = remainder, A = H; the carry is clear. Keeps BC.
;   A divisor of 0 gives a result of no meaning, but udiv still returns.
; Long division. A:C holds the dividend and turns into the quotient: each
; round its top bit leaves into the remainder (HL), and the quotient bit of
; the round before comes in at the bottom, through the carry. HL - DE leaves
; the carry clear when DE fits; when it does not, ADD HL,DE puts HL back and
; sets the carry. CCF turns that into the quotient bit.
; TRICK: 17 rounds, not 16. The first round compares an empty remainder with
; DE, which never fits, so it only brings the dividend's first bit out. That
; saves the three bytes of a last "RL C / RLA" after the loop. The 0 that
; round shifts in falls out of the top in the last round: the carry ends clear.
; TRICK: OR A / SBC HL,HL makes HL 0 and the carry clear in 3 bytes; the
; first round needs both. (LD HL,0 is 3 bytes too, but leaves the carry as it
; was, and pdec calls udiv with any carry.)
; The remainder never needs a 17th bit, so ADC HL,HL leaves the carry clear
; for the SBC. It is below the divisor after every round. A divisor up to
; 32768 keeps it below 32768, so doubling it fits. A larger divisor cannot
; fit until the last round, so until then the remainder is only the
; dividend's top bits, 15 of them at most.
; Only documented opcodes are used.
udiv:   PUSH    BC              ; the IP waits on the stack: B counts, C shifts
        LD      C,L
        LD      A,H             ; A:C = the dividend
        OR      A
        SBC     HL,HL           ; HL = 0, the carry clear
        LD      B,17
ud1:    ADC     HL,HL           ; the dividend's next bit into the remainder
        SBC     HL,DE           ; does the divisor fit? (the carry was clear)
        JR      NC,ud2
        ADD     HL,DE           ; no: put it back; this sets the carry
ud2:    CCF                     ; the carry = the quotient bit
        RL      C               ; quotient bit in at the bottom ...
        RLA                     ; ... the next dividend bit out at the top
        DJNZ    ud1
        EX      DE,HL           ; DE = the remainder
        LD      H,A
        LD      L,C             ; HL = the quotient
        POP     BC
        RET
h_dup:  PUSH    HL              ; ":"
        JP      (IX)
; "=" ends in the compares' last steps, which turn the carry into -1 or 0.
; TRICK: SBC HL,DE sets Z when a = b, and then the carry is clear (nothing
; was borrowed). So equal jumps to cmc, the compares' CCF, which sets the
; carry: -1. Not equal clears the carry itself and jumps past the CCF: 0.
; (No OR A before the SBC: the carry is clear on entry.)
h_eq:   POP     DE              ; "="
        SBC     HL,DE           ; Z if a = b
        JR      Z,cmc           ; equal: CCF, then -1
        OR      A               ; not equal: the carry clear
        JR      cm1             ; 0
; "#" prints TOS as a signed decimal number.
; TRICK: the carry is clear on entry (see the top of the file). So SBC HL,HL
; makes 0 in two bytes, and the negate is 5 bytes: 0 - the number. It must
; come before putc: BDOS may leave any carry.
; TRICK: pdec comes back with HL = 0 (the last quotient; putc keeps HL). So
; there is no JR h_drop: the code runs on into "+", and 0 + the cell under
; the number is that cell: the number is dropped. h_add must follow.
h_num:  BIT     7,H
        JR      Z,hn1           ; not negative
        EX      DE,HL
        SBC     HL,HL
        SBC     HL,DE           ; HL = 0 - HL
        LD      A,'-'
        CALL    putc
hn1:    CALL    pdec            ; (on into h_add)
; ---- arithmetic and compares: ( a b -- result ), a under b -------------------
h_add:  POP     DE              ; "+"  DE = a, HL = b
        ADD     HL,DE
        JP      (IX)
; Signed compares: is HL < DE? HL - DE is negative, unless it overflowed,
; and then the sign is the wrong way round. SBC HL,DE leaves the overflow in
; the P/V flag (PE = overflow).
; TRICK: ADD HL,HL moves the sign bit into the carry and does not change
; P/V (a 16-bit ADD changes only H, N and C). So JP PO still tests the
; SBC's overflow after it: no overflow, the carry is the answer; overflow,
; CCF turns it round.
h_lt:   EX      (SP),HL         ; "<"  a < b is b > a: swap them, then as ">"
h_gt:   POP     DE              ; ">"  HL = the top one, DE = the one under it
        SBC     HL,DE           ; (the carry is clear on entry)
        ADD     HL,HL           ; the sign bit into the carry
        JP      PO,cm1          ; no overflow: that is the answer
cmc:    CCF                     ; overflow: the other way round
cm1:    SBC     HL,HL           ; HL - HL - carry: -1 if carry, else 0
        JP      (IX)
h_fetch:LD      E,(HL)          ; "@"  ( addr -- n )
        INC     HL
        LD      D,(HL)
        EX      DE,HL
        JP      (IX)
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
; "/" ( a b -- q r ), unsigned: the quotient, then the remainder on top.
; It gives B8Script's answer whenever a and b are both 0-32767; B8Script's
; "/" is signed, so a program must keep to those.
; TRICK: udiv gives back HL = q and DE = r. One PUSH DE leaves r on the stack
; with q in HL, and the code runs on into "%", which swaps them: q on the
; stack, r on top. So this handler has no JP (IX) of its own, and h_swap must
; follow it.
h_div:  POP     DE              ; DE = a
        EX      DE,HL           ; HL = a, DE = b
        CALL    udiv            ; HL = q, DE = r
        PUSH    DE              ; (on into h_swap)
h_swap: EX      (SP),HL         ; "%"  TOS and the cell under it change places
        JP      (IX)

PADA:   DS      2F1h-$          ; (no spare bytes here: the code ends at 2F0h)
; ---- the dispatch table, piece A: 21h to 2Fh --------------------------------
        ORG     2F1h
TABA:   DB      h_store & 0FFh     ; !
        DB      h_str & 0FFh       ; "
        DB      h_num & 0FFh       ; #
        DB      h_print & 0FFh     ; $
        DB      h_swap & 0FFh      ; %
        DB      h_and & 0FFh       ; &
        DB      h_emit & 0FFh      ; '
        DB      h_open & 0FFh      ; (
        DB      h_close & 0FFh     ; )
        DB      h_mul & 0FFh       ; *
        DB      h_add & 0FFh       ; +
        DB      h_cfetch & 0FFh    ; ,
        DB      h_sub & 0FFh       ; -
        DB      h_cstore & 0FFh    ; .
        DB      h_div & 0FFh       ; /

HPAGE:  EQU     2               ; the page of the table and of its handlers' starts

IMGEND:

; ---- RAM ----------------------------------------------------------------------
VARS:   EQU     300h            ; letter cells: 82h-B5h A-Z, C2h-F5h a-z
RTOP:   EQU     VARS + 180h     ; the return stack: 400h-47Fh, down from here (64
                                ; cells). It ends where the program starts: the
                                ; loader counts on RTOP = PROG.
PROG:   EQU     RTOP            ; the program text, then free memory
