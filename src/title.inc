; The title, the same for every wreck: its menu, Calder's chart, and the way down. The rules' Controls
; comes here while desc is not 0. Its colours and which words it shows are in life.inc.

; ---------------------------------------------------------------- the title
; From the rules' Controls, the same for every wreck.

; Lowering: the title waits for fire, and lets the level be chosen. Then the
; descent, and the walk into the wreck, go a step every fourth frame, with a
; bubble now and then on the way down. Fire pressed again cuts it short: the
; view is shown as soon as it is drawn.
        SUBROUTINE
Lowering
        lda desc
        cmp #TITLE
        beq Title
        bit btn
        bmi .still
        lda #0                  ; let go: the next press counts once you are down
        sta fheld
.still  lda desc
        cmp #REDRAW
        bcs .out                ; the title is not up yet, or being drawn again
        bit btnNew
        bmi .fire
        lda desc
        cmp #DESC_END
        bcs .out                ; the title; or inside, and the view on its way
        lda frame
        and #3
        bne .out
        inc desc
        lda desc
        cmp #WALK_FROM-8        ; none late: it would cross the walk
        bcs .out
        and #15
        cmp #6
        bne .out
        lda pb+1                ; the bubble in the column beside the line
        cmp #GONE
        bne .out
        lda desc
        lsr
        cmp #DIVE_TRAVEL
        bcc .row
        lda #DIVE_TRAVEL
.row    clc
        adc #28                 ; from beside the diver's head
        sta pb+1
.out    rts
.fire   ldx #$FF
        stx fheld               ; this press does nothing more
        lda #DESC_END           ; cut it short
        sta desc
        rts

; Title: a tap of fire sends the diver down as it is let go. Held, it shows
; Calder's chart until it is let go. The stick works the menu (Choose).
        SUBROUTINE
Title   lda chart
        bne .chart
        bit btn
        bpl .up
        ldx fheld
        cpx #HOLD
        bcs .long               ; held, or $FF: down since before the title
        inc fheld
        rts
.long   inx
        beq .out                ; from before: nothing until it is let go
        lda barpart             ; held: the chart, once the title is all drawn and the
        bne .out                ; first view behind it, which the chart draws over
        lda unit
        cmp #U_FLIP
        bne .out
        lda #1
        sta chart
        lda #U_CHART
        sta unit
.out    rts
.up     ldx fheld               ; up: was it a tap?
        lda #0
        sta fheld
        txa
        beq .stick
        cmp #HOLD
        bcs .out                ; a hold, or a press from before
        lda item
        sec
        sbc #ITEM_HOW-1         ; how to play, and the log, are rooms of their own
        bcc .dive
        beq .dive
        sta nextroom
        rts
.dive
        lda #1                  ; over the side
        sta desc
        sta barpart             ; "fire skips" takes the level's place
        lda #SFX_SPLASH
        jmp Play
.stick  jmp Choose
.chart  bit btn
        bmi .held
        ldx #0                  ; let go: the title again
        stx fheld
        stx chart
        cmp #2
        bne .stop
        jsr Swap
.stop   lda #U_CELL             ; the first view again, where the chart was drawn
        sta unit
        rts
.held   cmp #2
        beq Blink
        lda unit                ; being drawn: shown once it is all there
        cmp #$FF
        bne .out
        lda #2
        sta chart
        lda #SFX_TURN
        jsr Play
Swap    lda front
        ldx back
        sta back
        stx front
        rts

; Blink: the chosen wreck's mark on the chart, on and off.
        SUBROUTINE
Blink   lda frame
        and #15
        bne .out
        lda wreck               ; which wreck
        lsr
        lsr
        tay
        lda ChartBits,y
        sta aval
        lda #$FF
        sta amask
        ldx ChartCol,y
        lda ChartLow,y
        jsr TitleCol
        ldy #2
        ldx front
        jmp WkRmw
.out    rts

; Choose: the title's menu. Up and down go round the wreck, the level, the
; picture, the sound, how to play and, once a dive is done, its log. Left and
; right change the one it is on, and fire opens the last two.
; SELECT goes to the level and round the three.
        SUBROUTINE
Choose  jsr Last
        cpx item                ; fire so soon after the end that the log was not closed
        bcs .held
        lda #0
        sta item
.held   lda #0                  ; has the picture changed, by the switch or from here?
        ldx flicker
        beq .steady
        lda #2
.steady eor opts
        and #2
        beq .asis
        eor opts
        sta opts
        ldx item
        cpx #2
        bne .asis
        dex
        stx barpart             ; on show: write it again
.asis   lda joyNew
        and #$30                ; up or down
        beq .level
        ldx item
        and #$20                ; down: the next
        bne .next
        dex
        bpl .to
        jsr Last
        bne .to                 ; always
.next   jsr Last
        cpx item
        beq .first
        ldx item
        inx
        bne .to                 ; always
.first  ldx #0
.to     stx item
        txa                     ; for its flags: the compare left them as it liked
        bpl .changed            ; always
.level  lda btnNew
        and #$02                ; SELECT
        beq .stick
        lda #1
        sta item
        bne .round              ; always
.stick  lda joyNew              ; bit 7 right, 6 left
        and #$C0
        beq .out
        ldx item
        beq .wreck
        dex
        bne Turn
        bit joyNew
        bmi .harder
        lda skill
        beq .out
        dec skill
        bpl .changed            ; always
.harder lda skill
        cmp #HARD
        beq .out
.up     inc skill
        bne .changed            ; always
.round  lda skill
        cmp #HARD
        bne .up
        lda #EASY
        sta skill
.changed
        lda #1
        sta barpart             ; write the new one
        lda #SFX_TURN
        jmp Play
.wreck  ldx #WRECK_STEP         ; right: the next wreck. Left: the one before, round
        bit joyNew
        bmi .other
        ldx #(WRECKS - 1) * WRECK_STEP
.other  txa
        clc
        adc wreck
        cmp #WRECKS * WRECK_STEP
        bcc .in
        sbc #WRECKS * WRECK_STEP
.in     sta chosen
        lda #SWITCH
        sta desc
        lda #SFX_TURN
        jmp Play
.out    rts
; Turn: the picture or the sound, to its other value.
Turn    ldx item
        cpx #ITEM_HOW
        bcs .none
        lda opts
        eor TurnBit-2,x
        sta opts
        cpx #2
        beq .heard              ; the picture: Choose writes it once it has changed
        lda #1
        sta barpart
.heard  lda #SFX_TURN
        jmp Play
TurnBit .byte $01,$80
.none   rts
; Last: X the last of the menu: the log, if there is one.
Last    ldx #ITEM_HOW
        lda opts
        and #OPT_LOG
        beq .last
        inx
.last   txa
        rts
        IF ITEM_LOG != ITEM_HOW + 1 || ROOM_HOW != 1 || ROOM_LOG != 2
            ECHO "Title goes to the rooms by their place in the menu"
            ERR
        ENDIF

; TitleCol: this slice's SetCol (paint.inc).
        SUBROUTINE
TitleCol
        clc
        adc ColWLo,x
        sta wp2
        sta rp
        lda ColWHi,x
        sta wp2+1
        and #$FB
        sta rp+1
        rts

        include "charttab.inc"
