; The log of a dive: what each turn was, written down as it is taken, in RAM bank RAM_LOG, for the QR
; code (pack.inc). tools/report.py says what each bit is, and makes the same in Python.
;
; LogWork is called at the start of every frame's work, before the rules (WorkAny, src/cart_fixed.inc).
; The rules leave it word of the last turn: which way you swam or that you tapped fire (way), and what
; had you or what you did (bitten, biteel, hitcut, woketank). It does one thing a frame: the turn, then
; the air that has gone, then the end of the dive. A turn takes many frames to draw, so it is always
; done before the next. A dive that ends with no air left is written down, but never offered: only the
; dives you come back from go in the log.
WAY_NONE = $80
WAY_SHUT = $81
LG_FULL  = 111                  ; whole bytes, after which nothing more goes in: tools/report.py's FULL
LG_DATA  = $F000                ; in the bank: the log's bytes, three of its head first,
LG_N     = $F080                ; and how many there are,
LG_LAMPS = $F081                ; how often the lamp was put out,
LG_WAY   = $F082                ; the way the last step went,
LG_DEAD  = $F083                ; the creatures speared, a bit each,
LG_SHORT = $F084                ; and 1 once it was full

        SUBROUTINE
LogWork lda desc
        beq .dive
        lda #WAY_NONE           ; the title, and the way down
        sta way
.out    rts
.dive   lda way
        cmp #WAY_SHUT
        beq .out
        cmp #WAY_NONE
        bne .on
        jmp LogNew
.on
        cmp #$FF
        bne .turn
        lda bitten
        ora biteel
        ora hitcut
        ora woketank
        beq .same
.turn   jmp LogTurn
.same
        lda facing              ; no turn since the last frame
        sta lfacing
        lda pos
        sta lpos
        lda lamp
        cmp llamp
        bne .lamp
        lda air                 ; a sixteenth of the air gone?
        lsr
        lsr
        lsr
        lsr
        cmp band
        bcc .fell
        lda state
        beq .out
        jmp LogEnd
.fell   dec band
        lda #%11111000
        ldy #6
        jsr LgPut
        lda state               ; over: all of it, and the end, in one go
        beq .out
        bne .dive               ; always
.lamp   sta llamp
        cmp #0
        bne .out
        lda #<LG_LAMPS
        jsr LgRd
        cmp #15
        bcs .out
        adc #1
        ldx #<LG_LAMPS
        jmp LgWr

; LogNew: a dive begins.
        SUBROUTINE
LogNew  lda wreck
        cmp #SL_NONAME
        bne .go
        lda wire                ; its doorways are wired in a frame of their own
        bpl .go
        rts
.go     lda #$FF
        sta way
        lda opts
        and #~OPT_LOG
        sta opts
        lda facing
        sta lfacing
        lda pos
        sta lpos
        lda lamp
        sta llamp
        lda #15
        sta band
        lda #3
        sta lat
        lda #1
        sta lacc
        lda #0
        sta bitten
        sta biteel
        sta hitcut
        sta woketank
        ldx #<LG_LAMPS          ; and LG_WAY, LG_DEAD and LG_SHORT
.z      stx t2
        lda #0
        jsr LgWr
        ldx t2
        inx
        cpx #<LG_SHORT+1
        bne .z
        lda wreck
        cmp #SL_NONAME
        bne .out
        ldx deep                ; how she was wired, 8 for each, and how deep she lies, 3 for each
        lda wire
        asl
        asl
        ora LgDeep,x
        ldy #5
        jmp LgPut
.out    rts
LgDeep  .byte $00,0,0,$08,0,0,$10,0,0,$18

; ---------------------------------------------------------------- a turn
        SUBROUTINE
LogTurn lda wreck
        lsr
        lsr
        tax
        lda LgHas,x
        sta t3                  ; what this wreck has
        lda way
        cmp #$FE
        beq .tap
        cmp #$FF
        beq .so
        lda pos                 ; a step, if it went anywhere
        cmp lpos
        beq .so
        lda #<LG_WAY
        jsr LgRd
        sta t2
        lda way
        sec
        sbc t2
        and #3
        tax
        lda LgStep,x
        ldy LgStepN,x
        jsr LgPut
        lda way
        ldx #<LG_WAY
        jsr LgWr

.so     jmp .happened

.tap    lda t3                  ; fire: the knife,
        and #LGH_JELLY
        bne .spear
        lda hitcut
        beq .wait
        lda lfacing
        asl                     ; the way, at bits 2 and 1
        ora #%11110000
        ldy #7
        jsr LgPut
        lda #0
        sta hitcut
        beq .happened           ; always
.spear
.wait   lda t3                  ; the spear,
        and #LGH_SPEAR
        beq .still
        lda #0
        ldx eel
        cpx #EEL_DEAD
        bne .e
        ora #1
.e      ldx srest
        bpl .s
        ora #2
.s      sta t2
        lda t3
        and #LGH_TWO
        beq .one
        ldx jwait
        bpl .one
        lda t2
        ora #4
        sta t2
.one    lda #<LG_DEAD
        jsr LgRd
        eor t2
        beq .still
        pha
        lda t2
        ldx #<LG_DEAD
        jsr LgWr
        pla
        lsr                     ; 1, 2 or 4: 0, 1 or 2
        clc
        adc #4                  ; SPEARED_EEL and up
        jsr LgHap
        jmp .happened
.still  lda #%11010000          ; or a turn held still
        ldy #4
        jsr LgPut

.happened
        lda #$FF
        sta way
        lda woketank
        beq .sting
        lda t3
        and #LGH_TANK
        beq .woke
        ldx skill               ; the spare tank: up without a word
        lda LgTank,x
        clc
        adc band
        cmp #15
        bcc .up
        lda #15
.up     sta band
        bne .sting              ; always
.woke   lda #7
        jsr LgHap
.sting  lda hitcut              ; a knife's cut is done with by now
        beq .eel
        lda #0
        jsr LgHap
.eel    lda biteel
        beq .shark
        lda #3
        jsr LgHap
.shark  lda bitten
        beq .done
        lda t3                  ; the one that bit has gone off to lie still
        and #LGH_TWO
        beq .first
        lda jwait
        cmp #REST
        bne .first
        lda #2
        bne .bit                ; always
.first  lda #1
.bit    jsr LgHap
.done   lda #0
        sta bitten
        sta biteel
        sta hitcut
        sta woketank
        rts

; LgHap: something happened, A 0 to 7.
LgHap   asl
        ora #%11100000
        ldy #7
        ; falls into LgPut

; LgPut: the top Y bits of A onto the log, unless it is full. LgForce: whether or not.
        SUBROUTINE
LgPut   ldx lat
        cpx #LG_FULL
        bcc LgForce
        ldx #<LG_SHORT
        lda #1
        jmp LgWr
LgForce sta t1
.b      asl t1
        rol lacc
        bcc .n                  ; the 1 it began with comes out with the eighth
        sty t2
        lda lacc
        ldx lat
        jsr LgWr
        inc lat
        lda #1
        sta lacc
        ldy t2
.n      dey
        bne .b
        rts

; LgRd: byte A of the bank. LgWr: A to its byte X. rp is free at the start of a frame's work.
LgRd    sta rp
        lda #>LG_DATA
        sta rp+1
        ldx #RAM_LOG
        ldy #0
        jmp RamRd
LgWr    stx rp
        ldx #>LG_DATA
        stx rp+1
        ldx #RAM_LOG
        ldy #0
        jmp RamWr

; ---------------------------------------------------------------- the end
; LogEnd: the dive is over. The end's mark, noughts to a whole byte, and the head.
        SUBROUTINE
LogEnd  lda #WAY_SHUT
        sta way
        lda state               ; only a dive you came back from goes in the log
        cmp #1
        beq .lost
        lda opts
        ora #OPT_LOG
        sta opts
.lost
        lda #$FF
        ldy #6
        jsr LgForce
.pad    lda lacc
        cmp #1
        beq .whole
        lda #0
        ldy #1
        jsr LgForce
        jmp .pad
.whole  lda lat
        ldx #<LG_N
        jsr LgWr
        lda wreck               ; four for each wreck, and so clear of the level
        clc
        adc skill
        adc #PK_EDITION * 32
        ldx #<LG_DATA
        jsr LgWr
        lda state               ; 2 or 3: home
        lsr                     ; 1 home, 0 not, and carry the other way about
        lsr
        ror
        sta t2
        lda got
        beq .none
        lda #$40
.none   ora t2
        sta t2
        lda air
        lsr
        lsr
        ora t2
        ldx #<(LG_DATA+1)
        jsr LgWr
        lda #<LG_LAMPS
        jsr LgRd
        asl
        asl
        sta t2
        lda #<LG_SHORT
        jsr LgRd
        ora t2
        sta t2
        lda air
        lsr
        ror
        ror
        and #$C0
        ora t2
        ldx wreck
        cpx #SL_PLENTY
        bne .put
        bit SWCHB               ; the left difficulty switch at A: her current ran
        bvc .put
        ora #2
.put    ldx #<(LG_DATA+2)
        jmp LgWr

; A step, by how it turns from the last: on, right, back, left
LgStep  .byte %00000000, %10100000, %11000000, %10000000
LgStepN .byte 1, 3, 4, 3
LgTank  .byte TANK_E/16, TANK_N/16, TANK_H/16
LGH_JELLY = 1                   ; what a wreck has: jellyfish,
LGH_SPEAR = 2                   ; spears aboard,
LGH_TWO   = 4                   ; two sharks,
LGH_TANK  = 8                   ; a spare tank
        MAC LG_HAS
        .byte {1} + LGH_SPEAR*(1-{2})*(1-{3}) + LGH_TWO*{4} + LGH_TANK*{3}
        ENDM
LgHas   LG_HAS JELLY, KNIFE, TANK, SHARK2
        LG_HAS JELLY_W, KNIFE_W, TANK_W, SHARK2_W
        LG_HAS JELLY_P, KNIFE_P, TANK_P, SHARK2_P
        LG_HAS JELLY_S, KNIFE_S, TANK_S, SHARK2_S
        LG_HAS JELLY_M, KNIFE_M, TANK_M, SHARK2_M
        LG_HAS JELLY_Q, KNIFE_Q, TANK_Q, SHARK2_Q
        IF WRECK_STEP != 4 || (TANK_E|TANK_N|TANK_H) & 15
            ECHO "the log counts on four slices a wreck, and on tanks of whole sixteenths"
            ERR
        ENDIF
