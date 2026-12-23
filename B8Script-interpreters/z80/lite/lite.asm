; =============================================================================
;  B8S Lite, with a line editor
;  Z80, CP/M 2.2.   Usage:  LITE NAME.B8S
;  Commands: 0-9 a-z A-Z [ ]  + - * / ~ < = > & |  : ; % { }  @ ! ^ , .
;            ( ) )(
;            n? (above 0: a timed key read; 0: wait for a key; below 0: a
;            line read)
;            " $ # '  `
;  Proper code is assumed: nothing is checked, and characters that are not
;  commands must not appear outside strings.
;
;  The editor is a menu: a line typed at it is one letter, with a line
;  number after it where one is wanted. Every line is typed through CP/M's
;  own line input (BDOS 10) and ended with Return.
;    In   put lines in before line n (I alone: at the end): each line typed
;         goes in after the last, until an empty line
;    Dn   take line n out             Ln   list from line n; a key ends it
;    G    run the program
;    W    write the file named on the command line ("?" if it can't)
;  D and L with no number do nothing.
;  The letter may be small or a capital.
;  Ctrl-C alone on a line goes back to CP/M (BDOS 10 does that itself).
;  While a program runs, a Ctrl-C that ? reads comes back to the menu.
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
;  Layout: the editor comes first and runs on into the dispatch loop; then
;  the routines and the handlers the loop reaches without the table; then
;  the handlers reached through the table, which holds only the low byte of
;  each address: every one of those handlers must START in the table's page
;  (page HPAGE, the file's last). The table is in that page too, in two
;  pieces, each where the character - 30h says: TABB at 0Ah of the page
;  (: to @) and TABA at F1h (! to /), the last 15 bytes of the file. The code
;  before each piece must end with a jump, at or before the piece. So the
;  interpreter must sit at one place: spare bytes in the editor (SPAREF) put
;  it there. build.sh checks all of this.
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
HPAGE:  EQU     3               ; the page of the table and its handlers
SPAREF: EQU     0               ; spare bytes in the editor (see there)

        ORG     100h

; =============================================================================
;  The start: read the file into PROG. The text ends at the file's first ^Z,
;  which pads a text file's last record, or at the end of the file. No such
;  file: no program. (A file with no text at all: the byte before PROG is
;  looked at, and unless it happens to be an LF the program is one empty
;  line.)
; =============================================================================
start:  LD      HL,PROG
        LD      A,15            ; BDOS 15: open
        CALL    kbf             ; (kbf keeps HL)
        INC     A               ; FFh: no such file (INC makes that Z)
        JR      Z,st1
        LD      B,20
        CALL    fall            ; read records until the ^Z or the end
; Every line must end in LF: a last line without one is given a CR LF.
; TRICK: rd0, the end of rdln, does that: it steps HL on and puts a CR LF
; there, as it does after a typed line, and comes back with HL at the LF.
; So HL steps back first, to the text's last character, and the INC HL
; after the call is right both ways: with no CR LF it undoes the step back,
; with one it steps past the LF.
        DEC     HL
        LD      A,(HL)
        CP      10
        CALL    NZ,rd0
        INC     HL
st1:    LD      (HL),0          ; the text ends here
                                ; (on into menu)
; =============================================================================
;  The menu: read a line, and do what its first letter says. Every command
;  comes back here: by a RET (menu's own address is on the stack), or, from
;  a program that ended or a Ctrl-C, by a jump, with the stack as it may be.
;  So the stack is set afresh each time.
;  Before the command is picked, the line the number names is looked up, for
;  all of them: D, I and L want it, and for the others it does no harm.
;  A command starts with: HL -> line n, or the NUL that ends the text if
;  there is no line n (or no number); BC = n; DE = 0 if line n was found.
; =============================================================================
menu:   LD      SP,(BDOS+1)     ; the stack starts at the top of memory
        LD      HL,menu
        PUSH    HL              ; where a command's RET goes
        CALL    rdln            ; A = the letter, BC -> it
        INC     BC              ; BC -> after the letter
        PUSH    AF
        XOR     A
        CALL    dg0             ; HL = the number that follows (0 if none)
        PUSH    HL
        EX      DE,HL
        CALL    find            ; HL -> line n
        POP     BC              ; BC = n
        POP     AF              ; the letter,
        AND     5Fh             ;   as a capital
        CP      'D'
        JR      Z,delln
        CP      'I'
        JR      Z,cins
        CP      'L'
        JR      Z,clist
        CP      'G'
        JP      Z,crun
        SUB     'W'             ; A = 0 only for a W
                                ; (on into cwrite)
; W: write the file. The old file is deleted first. If the file can't be
; made or a write fails (the directory or the disk is full), a "?" is
; printed: the text is still in memory, but the file is gone or short.
; The file is closed even when a write failed. (Closing puts the file's
; blocks in its directory entry, and deleting a file frees the blocks its
; entry names. Left open, the short file's blocks would stay taken until the
; next Ctrl-C, and W would fail again though the text now fits.)
; HL -> the NUL that ends the text, as menu found it. (After "W5" it would
; point at line 5, and the text would be cut there: so a W with a number
; that names a line does nothing.)
; TRICK: one test does for both: A OR (HL) is 0 only if the letter was W
; (SUB left 0) and HL is at the NUL. A is then 0 for the two stores after it.
; In the file the text ends with a ^Z, as a CP/M text file does, and a NUL
; after it, where B8Script stops (it takes a ^Z as a space). The rest of the
; last record is whatever memory holds: no reader goes past the ^Z or NUL.
cwrite: OR      (HL)
        RET     NZ              ; no command, or a W with a line: back to menu
        LD      (FCB+12),A      ; the FCB starts again at the file's first
        LD      (FCB+32),A      ;   record: the extent and the record are 0
        LD      A,19            ; BDOS 19: delete the old file
        CALL    kbf
        LD      A,22            ; BDOS 22: make the file
        CALL    kbf
; BDOS 22 answers FFh if the directory is full. (This must be caught: a
; write to a file never made can land in another file's blocks.)
; TRICK: FFh + 40h is 3Fh, a "?", with the carry set; the other answers, 0
; to 3, give no carry. So one ADD tests for the failure and makes the
; character to print for it. A is not zero, so cw9 prints it. (The close
; after it finds no such file, and does nothing.)
        ADD     A,40h
        JR      C,cw9
        LD      (HL),1Ah        ; the ^Z, in place of the text's NUL,
        PUSH    HL
        INC     HL
        LD      (HL),0          ;   and the NUL after it
        LD      HL,PROG
        LD      B,21            ; write records until the one with the ^Z in it
        CALL    fall
        POP     HL
        LD      (HL),0          ; the text's NUL again (POP and LD change no
        LD      A,'?'           ;   flag: NZ still says that a write failed)
cw9:    CALL    NZ,putc         ; not written: print the "?"
        LD      A,16            ; BDOS 16: close. (kbf's RET goes to menu.)
                                ; (on into kbf)
; kbf: BDOS function A on the file's FCB. Keeps BC and HL. It must stay
; within a JR of kb. (W runs on into it, to close the file.)
kbf:    LD      DE,FCB
        JR      kb

; D: take line n out: everything after it moves down over it.
; TRICK: find came back with DE = 0 if it found the line, so INC E makes
; DE = 1, and fi2 then steps over just that one line. (If there is no such
; line, HL is at the NUL, and fi2 stays there whatever DE holds.)
delln:  PUSH    HL              ; line n
        INC     E
        CALL    fi2             ; HL -> the line after it
        POP     DE              ; DE -> line n
de1:    LD      A,(HL)
        LDI                     ; (DE) = (HL), and both step on. (It also
        OR      A               ;   counts BC down, which nothing uses.)
        JR      NZ,de1          ; ... up to and with the NUL
        RET

; I: put lines in, from HL on. Each line typed goes in with its CR LF, and
; the next one after it, until an empty line.
; A line goes in one character at a time: the character goes in, and
; everything from there to the end of the program moves up one place, each
; byte pushing the next along, the NUL last. Slow on a long program, but
; short.
; TRICK: rdln comes back with HL -> the line's LF. The line starts at 0401h,
; so the low byte of the LF's address is the line's length, its CR LF
; counted. That is the count of characters to put in, and D keeps it: the
; loop below leaves D alone, so no character is tested for being the LF.
cins:   PUSH    HL
        CALL    rdln            ; BC -> the line; Z if it is empty
        LD      D,L             ; the count (LD changes no flag)
        POP     HL
        RET     Z
in1:    LD      A,(BC)          ; the next character of the line
        INC     BC
        PUSH    HL
in2:    LD      E,(HL)          ; the byte here waits in E,
        LD      (HL),A          ;   the one carried takes its place,
        INC     HL
        OR      A               ;   (was that the NUL? Then all has moved)
        LD      A,E             ;   and the one that waited is carried on
        JR      NZ,in2
        POP     HL
        INC     HL              ; the place for the next character
        DEC     D
        JR      NZ,in1          ; until the LF has gone in
        JR      cins            ; HL is now the place for the next line

; L: list from line n, each line with its number (in BC). Any key ends the
; list. (With no number HL is at the end of the text: nothing is listed.)
clist:  LD      A,(HL)
        OR      A
        RET     Z               ; the end of the text
        CALL    rawk
        RET     NZ              ; a key
; TRICK: PUSH BC then EX (SP),HL puts the number in HL and leaves the text
; pointer on the stack in its place: one byte less than PUSH HL and a copy
; of BC to HL.
        PUSH    BC
        EX      (SP),HL
        CALL    pdec            ; the line's number,
        POP     HL              ; the text pointer again
        INC     BC
; TRICK: the loop prints first and fetches after, so the space goes out
; through the loop's own CALL putc. The loop ends with the LF fetched but
; not yet printed.
        LD      A,' '           ;   a space,
li4:    CALL    putc
        LD      A,(HL)          ;   and the line,
        INC     HL
        CP      10
        JR      NZ,li4
        CALL    putc            ;   to its LF
        JR      clist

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
putc:   LD      E,A
        LD      A,6             ; BDOS 6: direct console output
                                ; (on into kb)
; kb: BDOS function A, with DE. Keeps BC and HL (BDOS may change them).
kb:     PUSH    BC
        PUSH    HL
        LD      C,A
        CALL    BDOS
        POP     HL
        POP     BC
        RET

; rdln: read a line with BDOS 10, CP/M's own line input, and give it a
; CR LF. Returns BC -> the line and A = its first character; Z if the line
; is empty.
; BDOS 10 gives Backspace and its other editing keys, and keeps some keys
; for itself: a Ctrl-C alone on a line goes back to CP/M from inside it.
; TRICK: BDOS 10's buffer starts with the most characters it may take, and
; that byte is the last byte of this file: the table's last entry, the low
; byte of h_div's address. Nothing here stores it. The count and the text
; follow in the page after the file, which is kept for the line. build.sh
; checks that the byte is a fair line length that fits the page, and prints
; it.
rdln:   LD      DE,LBUF
        LD      A,10
        CALL    kb              ; BDOS 10: read a line
        LD      A,10            ; BDOS 10 ends with a CR only: print the LF
        CALL    putc
; TRICK: the count BDOS 10 leaves is at the first byte of a page, and the
; text follows it. So the count is also the low byte of the address of the
; last character typed: LD L,(HL) makes HL point at it.
        LD      HL,LBUF+1
        LD      L,(HL)
rd0:    INC     HL              ; (the start comes here too, with HL -> the
        LD      (HL),13         ;   text's last character)
        INC     HL
        LD      (HL),10         ; the line gets its CR LF
        LD      BC,LINE
        LD      A,(BC)
        CP      13              ; an empty line is the CR alone
        RET

; find: DE = a line number. Returns HL -> that line, with DE = 0, or HL ->
; the NUL that ends the text if there are fewer lines (or the number is 0).
; Keeps BC.
; fi2 alone steps HL over one line and then counts on: with DE = 1 it stops
; at the start of the next line (see delln).
find:   LD      HL,PROG
fi1:    DEC     DE
        LD      A,D
        OR      E
        RET     Z               ; this is the line
fi2:    LD      A,(HL)
        OR      A
        RET     Z               ; the end of the text
        INC     HL
        CP      10
        JR      NZ,fi2          ; on to this line's LF
        JR      fi1

; fall: BDOS function B (20 reads, 21 writes) on one 128-byte record after
; another, from HL (which is PROG) on, until one fails (returns NZ, HL ->
; that record) or one holds a ^Z, the end of a text file (returns Z, HL ->
; the ^Z).
fall:   LD      D,H
        LD      E,L
        LD      A,26            ; BDOS 26: the record's place in memory
        CALL    kb              ; (kb keeps HL and BC)
        LD      A,B
        CALL    kbf             ; read or write it
        OR      A
        RET     NZ              ; it failed (a read: the end of the file)
fa1:    LD      A,(HL)          ; is there a ^Z in it?
        CP      1Ah
        RET     Z               ; yes: HL -> the ^Z
        INC     HL
; TRICK: PROG is a multiple of 128, so every record starts where the low
; byte of the address is 00h or 80h: the two values that doubling makes 0.
        LD      A,L
        ADD     A,A
        JR      NZ,fa1
        JR      fall            ; no: HL is at the next record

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


; ---- spare bytes ---------------------------------------------------------------
; The dispatch table must be where "next" looks for it, at 0Ah of its page
; (see the top of the file). These bytes fill the file so that it is: when
; the code before the table grows by a byte, SPAREF goes down by one.
        DS      SPAREF

; rawk: look at the keyboard. A = the key and NZ, or A = 0 and Z if none is
; waiting. Never waits, no echo: BDOS 6 reads a key when E = FFh, and putc is
; a BDOS 6 call, so "print FFh" is the key read. Keeps BC and HL.
; Ctrl-C does not come back: it goes to menu, which sets the stack afresh,
; so rawk may be called from any depth. It ends a program (see h_key) and a
; listing.
rawk:   LD      A,0FFh
        CALL    putc
        CP      3
        JR      Z,rk1           ; Ctrl-C: to menu
        OR      A
        RET

; G: run the program, with both stacks empty.
crun:   LD      BC,PROG
        PUSH    BC              ; the return stack is empty: it starts where
        POP     IY              ;   the program does (RTOP = PROG), and grows down
        LD      IX,next         ; for JP (IX)
                                ; (on into nx0, and through it into next)
; next comes here for a character below "!". A control character or a space
; is stepped over: the code runs on into next. A NUL is the end of the
; program: back to the menu.
; TRICK: crun runs through these two lines to reach next. A is then the
; "G" that was typed, not 0, so they do nothing.
; TRICK: the jump to menu is rawk's too, so it is a JP Z: Z is set here for
; the NUL, and there for the Ctrl-C.
nx0:    OR      A
rk1:    JP      Z,menu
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
        PUSH    IX              ; "next" as the return address (see below)
dg0:    LD      L,A
        LD      H,0             ; HL = the first digit
dg1:    LD      A,(BC)
        SUB     '0'
        CP      10
        RET     NC              ; not a digit: the number is done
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
        LD      E,A             ; DE = the letter's cell (D: see nx41)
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
; TRICK: both openers use the one CALL. "(" jumps to it over the test for
; "[", with Z still set, so the CALL is made. A JR is a byte less than a
; second CALL.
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
        JR      Z,sk1           ; "(": skip that whole level
        CP      33h             ; "[" - ")" + 1
sk1:    CALL    Z,skip          ; "[": the same
        JR      skip
; a-z: push the address of that letter's cell (A holds the letter)
h_lower:PUSH    HL
        ADD     A,A             ; the cell: VARS + 2 * the letter
        LD      L,A
        LD      H,VARS / 256
        JP      (IX)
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
; TRICK: both A-Z and "[" need the page of the letter cells in D, so it is
; loaded once here, before they part, and not in each. (LD changes no flag.)
nx41:   CP      '['
        LD      D,VARS / 256
        JR      C,h_upper       ; A-Z
        JR      Z,h_def         ; [
        RRA                     ; left are ] (5Dh), ^ (5Eh) and ` (60h); proper
        JR      C,h_ret         ; code: \ and _ never appear. Bit 0 picks out
                                ; the ]: RRA puts it in the carry; 5Dh has it
                                ; set, and h_ret needs the carry set (see
                                ; h_close)
        RRA                     ; A was 2Fh (^) or 30h (`): bit 0 again
        JR      C,h_addto       ; ^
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
        CP      '}'             ; left are | } ~
        JR      C,h_or          ; |
        JR      NZ,h_neg        ; ~ (the carry is clear: h_neg counts on it)
                                ; }
h_fromr:PUSH    HL              ; "}"  the return stack's top to TOS
        LD      L,(IY+0)
        LD      H,(IY+1)
rdrop:  INC     IY              ; drop the return stack's top cell
        INC     IY
        JP      (IX)
; "~" ( n -- -n ): 0 - n. HL is made 0 and n is taken from it by the last
; two lines of "-" (sb0, in h_sub). It is here, away from the rest, to fit
; the table's page: it must stay within a JR of sb0.
; TRICK: SBC HL,HL makes the 0 only if the carry is clear, and it is: the
; CP that sent "~" here (see nx61) found A not below its mark.
h_neg:  EX      DE,HL           ; DE = n
        SBC     HL,HL           ; HL = 0
        JR      sb0             ; 0 - n, and next
; A-Z: call the word: the return address (the IP) goes on the return stack,
; and the IP becomes the address in the letter's cell.
; The old IP is pushed on the data stack and the new one loaded. Then
; EX (SP),HL changes the old IP's place with TOS: HL = the old IP, and TOS
; waits on the stack. The code runs on into "{", which moves HL to the
; return stack and brings TOS back.
; "enter" (see h_open) joins at hu1, with the IP pushed and not changed.
h_upper:PUSH    BC
        ADD     A,A             ; DE = the letter's cell (D: see nx41)
        LD      E,A
        LD      A,(DE)          ; the IP = the word's body
        LD      C,A
        INC     E
        LD      A,(DE)
        LD      B,A
hu1:    EX      (SP),HL         ; HL = the return address
                                ; (on into h_tor)
; "{"  TOS to the return stack. This is also the one place that pushes on
; the return stack: words (above) and blocks ("enter") come here with the
; IP in HL and the real TOS on the data stack.
h_tor:  DEC     IY
        DEC     IY
        LD      (IY+0),L
        LD      (IY+1),H
        JR      h_drop          ; the next cell becomes TOS
; "!" ( n addr -- ) stores the cell n; "." ( c addr -- ) stores only the low
; byte of c. So "!" stores its high byte itself, steps back, puts n back on
; the data stack, and runs on into ".", which stores the low byte.
; TRICK: both end with a drop, so they are here, just before ";", and run
; on into it. These three fill the table's page up to the table: h_store
; must be the page's first byte.
h_store:POP     DE              ; "!"  DE = n
        INC     HL
        LD      (HL),D          ; the high byte, at addr + 1
        DEC     HL
        PUSH    DE              ; n goes back, for "." to take
h_cstore:POP    DE              ; "."  E = the byte
        LD      (HL),E
                                ; (on into h_drop: the next cell becomes TOS)
h_drop: POP     HL              ; ";"  (also the end of "{", "$", "'" and "`")
        JP      (IX)

PADB:   DS      HPAGE*256+0Ah-$
; ---- the dispatch table, piece B: 3Ah to 40h, the low byte of each handler --
        ORG     HPAGE*256+0Ah
TABB:   DB      h_dup & 0FFh       ; :
        DB      h_drop & 0FFh      ; ;
        DB      h_lt & 0FFh        ; <
        DB      h_eq & 0FFh        ; =
        DB      h_gt & 0FFh        ; >
        DB      h_key & 0FFh       ; ?
        DB      h_fetch & 0FFh     ; @
; "'" ( c -- ) prints the character c: its low byte. (BDOS 6 takes FFh as
; "read a key", so FFh prints nothing.) It is the first handler after the
; table's piece, so that its last line can reach h_drop with a JR.
h_emit: LD      A,L
        CALL    putc
cs1:    JR      h_drop          ; drop c ("$" ends here too)
; ")" ( flag -- ): true goes back to the block start, which stays on the
; return stack. False ends the block (see cl1).
; TRICK: ")" and "]" share the code that loads the IP from the return stack.
; "]" also drops that cell, ")" keeps it: the carry tells them apart. OR L
; leaves it clear here; "next" sends "]" in with it set (the RRA in nx41).
; The two LDs change no flag. h_ret must follow h_close.
h_close:LD      A,H
        OR      L               ; (clears the carry)
        POP     HL
        JR      Z,cl1           ; false: cl1 is within a JR
                                ; true: on into h_ret with the carry clear
; "]" returns: pop the return address into the IP.
h_ret:  LD      C,(IY+0)        ; the IP = the top of the return stack
        LD      B,(IY+1)
        JR      C,rdrop         ; "]": the cell is dropped ("}" ends the same way)
        JP      (IX)            ; ")": it stays
; "^" ( n addr -- new ) adds n to the cell at addr and leaves the sum.
; TRICK: the sum is stored a byte at a time, and never kept: HL steps back to
; addr and the code runs on into "@", which fetches it. h_addto must stay
; just before h_fetch.
h_addto:POP     DE              ; DE = n
        LD      A,(HL)
        ADD     A,E
        LD      (HL),A          ; the low byte
        INC     HL
        LD      A,(HL)
        ADC     A,D
        LD      (HL),A          ; the high byte, with the carry
        DEC     HL              ; (on into h_fetch)
h_fetch:LD      E,(HL)          ; "@"  ( addr -- n )
        INC     HL
        LD      D,(HL)
        EX      DE,HL
        JP      (IX)
; A key came in "?" (see h_key): A = the key, HL = the ms left, or 0 from
; "0?".
; TRICK: one piece for both. The key is pushed. From "0?" HL is 0, and the
; code runs on into "|", which pops the key again and ORs it with HL: the
; key is then TOS. Else HL, the ms left, stays TOS, with the key under it.
; ky1 must stay just before h_or.
ky1:    LD      E,A
        LD      D,0
        PUSH    DE              ; the key
        LD      A,H
        OR      L
        JR      NZ,sb1          ; ms left: done (sb1 is a JP (IX))
                                ; (on into h_or)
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
sb0:    SBC     HL,DE           ; a - b ("~" ends here too)
sb1:    JP      (IX)
; ---- blocks -------------------------------------------------------------------
; "(" ( flag -- ): true enters the block: its start (the IP) goes on the
; return stack. False skips to the matching ")"; if a "(" follows that ")"
; at once, it is an else, and is entered as a true "(" would be.
; TRICK: the false branch lies between the test and "enter", so an else
; runs on into enter with no jump: the IP has stepped past its "(".
; TRICK: enter is the start of a word call (h_upper) without the lines that
; load the word's address: it pushes the IP and joins h_upper at its end.
h_open: LD      A,H
        OR      L               ; zero: the flag is false
        POP     HL              ; the next cell becomes TOS (POP keeps flags)
        JR      NZ,enter        ; true
        CALL    skip            ; false: the IP is now past the matching ")"
        LD      A,(BC)
        CP      '('
        JR      NZ,sb1          ; no else: carry on (sb1 is a JP (IX) in reach)
        INC     BC              ; an else: enter it
enter:  PUSH    BC              ; the block start goes on the return stack,
        JR      hu1             ;   as a word's return address does
; "?" has three forms. None echoes the key.
;   n above 0  ( n -- key rest ): wait up to about n ms for a key. Leaves the
;              key and, on top, the ms that were left; or 0 0 if none came.
;   0          ( 0 -- key ): wait for a key, with no limit.
;   n below 0  ( n -- addr ): read a line, as the editor does (rdln), and
;              leave its address. The line ends with a CR. The count is not
;              used: a line is as long as the editor's.
; The wait: HL counts the ms down. Each ms is one look at the keyboard and
; a delay: 256 turns of the loop at dl, 22 clock cycles each. With the BDOS
; call that makes about a ms on a Z80 at 7.4 MHz, more on a slower one.
; A count of 0 is never counted down, so that wait has no end.
; TRICK: the delay loads no count: rawk leaves A = 0 when there is no key,
; so DEC A goes round 256 times. INC DE is there only to take time.
; TRICK: after the delay A is 0 again, so OR H / OR L alone tests HL for 0.
; TRICK: when the time runs out HL is 0, and the answer is 0 0: so the code
; runs on into ":", which pushes HL.
h_key:  BIT     7,H
        JR      NZ,ky2          ; below 0: a line (ky2 is after h_dup)
ky0:    CALL    rawk            ; A = a key, or 0 and Z if none
        JR      NZ,ky1          ; a key
dl:     INC     DE
        DEC     A
        JR      NZ,dl
        OR      H
        OR      L
        JR      Z,ky0           ; "0?": wait on, and count nothing
        DEC     HL              ; one ms has gone
        LD      A,H
        OR      L
        JR      NZ,ky0          ; (on into h_dup: the time ran out)
h_dup:  PUSH    HL              ; ":"
        JP      (IX)
; The line read of "?" (see h_key).
; TRICK: rdln comes back with HL -> the line's LF, in the same page as the
; line's start, so only L needs loading to make HL = BC.
; TRICK: it ends as "*" does, so it jumps to the end of that: ky2 must stay
; within a JR of mu3.
ky2:    PUSH    BC              ; the IP waits on the stack
        CALL    rdln            ; BC -> the line
        LD      L,C
        JR      mu3             ; POP BC, and next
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
mu3:    POP     BC              ; (h_key's line read ends here too)
        JP      (IX)
; "$" prints the string at TOS, up to its closing quote. "/" plus a character
; prints that character with bit 6 cleared: /M is CR, /J is LF; //, /" give
; themselves (neither "/" nor the quote has a bit 6 to clear).
h_print:LD      A,(HL)
        INC     HL
        CP      22h
        JR      Z,cs1           ; the closing quote: done; drop the address
                                ;   (by way of cs1, the JR to h_drop in
                                ;   h_emit: h_drop itself is out of a JR's
                                ;   reach from here)
        CP      '/'
        JR      NZ,pr1
        LD      A,(HL)          ; the escaped character
        INC     HL
        AND     0BFh            ; clear bit 6
pr1:    CALL    putc
        JR      h_print
; "#" prints TOS as a signed decimal number.
; TRICK: the carry is clear on entry (see the top of the file). So SBC HL,HL
; makes 0 in two bytes, and the negate is 5 bytes: 0 - the number. It must
; come before putc: BDOS may leave any carry.
; TRICK: pdec comes back with HL = 0 (the last quotient; putc keeps HL). So
; there is no JR h_drop: the code runs on into "+", and 0 + the cell under
; the number is that cell: the number is dropped. h_num must stay just
; before h_add.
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
h_cfetch:LD     L,(HL)          ; ","  ( addr -- c )  the byte there, 0-255
        LD      H,0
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
; TRICK: SUB, not CP, tests for the "/", so A is 0 after one. The jump
; back then goes to the INC BC, not to the LD: the IP steps over the
; escaped character, and the 0 in A is tested in its place. It is neither
; a quote nor a "/", so the loop goes on.
skipstr:LD      A,(BC)
ss1:    INC     BC
        CP      22h
        RET     Z               ; the closing quote
        SUB     '/'
        JR      Z,ss1           ; "/": step over the next character too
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

PADA:   DS      HPAGE*256+0F1h-$
; ---- the dispatch table, piece A: 21h to 2Fh --------------------------------
        ORG     HPAGE*256+0F1h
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


IMGEND:

; ---- RAM ----------------------------------------------------------------------
LBUF:   EQU     HPAGE*256+0FFh  ; BDOS 10's buffer: the most (the file's last
                                ;   byte: see rdln), the count, the text
LINE:   EQU     LBUF+2          ; the typed line, in the page after the file
VARS:   EQU     (HPAGE+2)*256   ; letter cells: 82h-B5h A-Z, C2h-F5h a-z
RTOP:   EQU     VARS+180h       ; the return stack: down from here (64 cells)
PROG:   EQU     RTOP            ; the program text, then free memory. It must
                                ;   stay RTOP (see crun) and a multiple of 128
                                ;   (see fall)
