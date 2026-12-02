; The last wreck's doorways, in a slice of their own (SL_XDOORS): there is no
; room for them beside her rules. Her rules reach them with FARCALL, which
; keeps X and Y. The doorways' squares and their wirings are in
; build/gen/doortab.inc (tools/views.py).

; DoorTo: a swim onto square X, which may be a doorway that leads elsewhere:
; X the square it comes out on, as this dive wires them.
        SUBROUTINE
DoorTo  txa
        ldy #DOOR_COUNT-1
.d      cmp DoorSq,y
        beq .wrong
        dey
        bpl .d
        rts
.wrong  tya
        ora wire
        tay
        ldx Wire,y
        rts

; Rewire: as the dive starts, one of the eight ways to wire the doorways and
; one of the four depths, at random, and a new view, whose words say how deep
; she lies.
        SUBROUTINE
Rewire  jsr .rnd
        and #7
        asl
        asl
        asl
        sta wire                ; 8 bytes a wiring
        jsr .rnd
        and #3
        sta t1
        clc
        adc #M_AT50
        sta event
        lda t1
        asl
        adc t1
        sta deep                ; 3 bytes a depth, one for each level
        lda #U_LOOK
        sta unit
        rts
.rnd    lsr rnd                 ; the rules' Rnd
        bcc .r
        lda rnd
        eor #$B8
        sta rnd
.r      lda rnd
        rts

        include "doortab.inc"
