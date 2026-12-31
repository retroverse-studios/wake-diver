; The report as the message of a QR code and its correction, in slice SL_MESS,
; for code.inc. tools/send.py makes the same message. From our Keepers games.
;
; First the page's address, the # and the mark of a run of capitals and
; digits: 28 bytes that are always the same. Then how many letters, in nine
; bits; the letters, eleven bits to each two and six to one left over; up to
; four noughts; noughts to the end of the byte; and filler to 156 bytes. Then
; 20 bytes for each half of the message, from which a phone can mend squares
; it misreads.
        SUBROUTINE
MessWork
        ldx QST
        lda INTIM
        bmi .out
        cpx #QS_WALK            ; the rest is code.inc's, in the next picture-off part
        bcs .out
        cmp MsNeed-QS_PACK,x
        bcc .out
        cpx #QS_FIX
        beq .fix
        cpx #QS_PACK
        beq .pack
        jsr MsText
        jmp MessWork
.fix    jsr PkFix
        jmp MessWork
.pack   jsr PackStep
        jmp MessWork
.out    rts
MsNeed  .byte 19, 19, 24        ; the timer ticks for a piece of each kind: tests/test_log.py measures them

; ---------------------------------------------------------------- the message
; MsText: the next piece. PKPH is which part it is of.
        SUBROUTINE
MsText  ldx PKPH
        beq .head
        dex
        beq .count
        dex
        beq .pair
        dex
        bne .fill
        jmp .end
.fill   lda QI                  ; filler, two bytes by turns
        cmp #2*QR_BLOCK
        bcs .done
        dex
        bne .odd
        inc PKPH
        lda #$EC
        jmp MsByte
.odd    dec PKPH
        lda #$11
        jmp MsByte
.done   lda #0
        sta QI
        sta QK
        inc QST                 ; QS_FIX
        rts
.head   ldx QI
        lda MsHead,x
        cpx #MS_HEAD-1
        bne .h
        inc PKPH
.h      jmp MsByte
.count  inc PKPH
        lda PKLEN               ; nine bits, and the first is never 1
        lsr
        sta PKHI
        lda #0
        ror
        sta PKLO
        ldy #9
        jmp MsBits
.pair   lda PKJ
        cmp PKLEN
        bcs .none
        jsr MsLet
        tax
        lda PKJ
        cmp PKLEN
        beq .one
        lda Ms45Hi,x            ; 45 times the first, and the second: 11 bits
        sta PKHI
        lda Ms45Lo,x
        sta PKLO
        jsr MsLet
        clc
        adc PKLO
        sta PKLO
        bcc .c
        inc PKHI
.c      ldy #5                  ; to the top
.up     asl PKLO
        rol PKHI
        dey
        bne .up
        ldy #11
        jmp MsBits
.one    txa                     ; one left over: six bits
        asl
        asl
        sta PKHI
        ldy #6
        jmp MsBits
.none   inc PKPH
        rts
.end    inc PKPH                ; four noughts, if there is room, and more to the end of the byte
        ldy #4
        sty QCNT
.nought lda QI
        cmp #2*QR_BLOCK
        bcs .full
        lda QCNT
        bne .put
        lda PKNB
        cmp #8
        beq .full
        inc QCNT
.put    dec QCNT
        lda #0
        sta PKHI
        ldy #1
        jsr MsBits
        jmp .nought
.full   rts

; MsLet: A = the report's next letter, 0 to 31. The first is the game's own.
MsLet   inc PKJ
        ldy PKJ
        dey
        bne .kept
        lda #PK_GAME
        rts
.kept   dey
        lda #<SP_LET
        sta rp
        lda #>SP_LET
        sta rp+1
        stx QT2
        ldx #RAM_QR
        jsr RamRd
        ldx QT2
        rts

; MsBits: Y bits, from the top of PKHI and then PKLO, to the message.
        SUBROUTINE
MsBits  asl PKLO
        rol PKHI
        rol PKACC
        dec PKNB
        bne .on
        sty QT
        lda PKACC
        jsr MsByte
        lda #8
        sta PKNB
        ldy QT
.on     dey
        bne MsBits
        rts
; MsByte: A is the message's next byte.
MsByte  pha
        lda QI
        inc QI
        jsr PkMsg
        pla
        jmp MsgWr

; PkMsg: rp on byte A of the message. MsgRd: A = it. MsgWr: A to it.
PkMsg   sta rp
        lda #MSG_PAGE
        sta rp+1
        rts
MsgRd   ldx #RAM_QR
        ldy #0
        jmp RamRd
MsgWr   ldx #RAM_QR
        ldy #0
        jmp RamWr

; ---------------------------------------------------------------- the correction
; PkFix: one byte of the message into QEC, or, after a block's last, QEC to
; the RAM. Reed and Solomon's sum: what falls off the top, with the byte,
; times each number of QGen, is added in, all in the field of 256 numbers
; where adding is eor and multiplying is adding logarithms.
        SUBROUTINE
PkFix   ldx QI
        bne .on
        lda #0
        ldx #QR_EC-1
.c      sta QEC,x
        dex
        bpl .c
        ldx QI
.on     cpx #QR_BLOCK
        bcs .keep
        txa
        ldx QK
        beq .a
        adc #QR_BLOCK           ; carry is clear
.a      jsr PkMsg
        jsr MsgRd
        inc QI
        eor QEC
        beq .shift
        tax
        lda QLog,x
        sta QT
        ldx #0
.r      lda QT
        clc
        adc QGen,x
        adc #0                  ; less 255, if it is over
        tay
        lda QExp,y
        cpx #QR_EC-1
        beq .top
        eor QEC+1,x
        sta QEC,x
        inx
        bne .r
.shift  ldx #0
.s      lda QEC+1,x
        sta QEC,x
        inx
        cpx #QR_EC-1
        bne .s
        lda #0
.top    sta QEC,x
        rts
.keep   lda QI                  ; QEC to the RAM, half of it a piece
        inc QI
        sec
        sbc #QR_BLOCK
        tax
        lda QEC,x
        pha
        txa
        ldx QK
        beq .b
        clc
        adc #QR_EC
.b      clc
        adc #2*QR_BLOCK
        jsr PkMsg
        pla
        jsr MsgWr
        lda QI
        cmp #QR_BLOCK+QR_EC/2
        beq .out
        cmp #QR_BLOCK+QR_EC
        bne .keep
        lda #0
        sta QI
        inc QK
        lda QK
        cmp #2
        bcc .out
        lda #0                  ; the walk starts at the bottom right, going up
        sta QK
        sta QCNT
        sta QROW
        sta QS
        sta QDIR
        lda #QR_N-1
        sta QC
        inc QST                 ; QS_WALK
.out    rts

        QR_GEN_TABLE
        align 256
        QR_SUMS_TABLE

        include "pack.inc"

        ECHO "slice 27, the words, the doorways and the message:", [$F7F9 - *]d, "bytes free"
        ds [$F7F9 - *], $FF
MsHop   sta curslice            ; to slice A: both slices of the code's page have this at one address
        sta $3F
        jmp MessWork
        SUBROUTINE              ; the slices after have local names of their own
