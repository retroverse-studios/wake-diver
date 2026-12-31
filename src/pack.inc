; The dive's log as letters, in slice SL_MESS, for message.inc: its bytes (log.inc), the sum of them, and
; noughts to the end of the last letter, five bits to a letter. A byte a piece.
        SUBROUTINE
PackStep
        lda PKJ
        bne .on
        lda #<LG_N              ; the first
        jsr .rd
        sta PKN
        lda #PK_SUM
        sta PKSUM
        lda #0
        sta PKLEN
        sta PKACC
        lda #5
        sta PKNB
        lda #0
.on     cmp PKN
        beq .sum
        bcs .end
        jsr .rd
        pha
        clc
        adc PKSUM
        sta PKSUM
        pla
        jmp .put
.sum    lda PKSUM
.put    sta PKHI
        inc PKJ
        ldy #8
.bit    asl PKHI
        rol PKACC
        dec PKNB
        bne .n
        jsr .let
.n      dey
        bne .bit
.r      rts
.end    lda PKNB                ; noughts to the end of the letter
        cmp #5
        beq .done
.up     asl PKACC
        dec PKNB
        bne .up
        jsr .let
.done   inc PKLEN               ; the game's own letter counts too
        lda #0
        sta QI
        sta QK
        sta PKJ
        sta PKPH
        sta PKACC
        lda #8
        sta PKNB
        inc QST                 ; QS_TEXT
        rts
.let    lda PKLEN
        sta rp
        lda #>SP_LET
        sta rp+1
        inc PKLEN
        lda PKACC
        and #$1F
        sty QT
        ldx #RAM_QR
        ldy #0
        jsr RamWr
        ldy QT
        lda #5
        sta PKNB
        rts
.rd     sta rp
        lda #>LG_DATA
        sta rp+1
        ldx #RAM_LOG
        ldy #0
        jmp RamRd
