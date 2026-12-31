; What a dive leaves behind. Come back to the hatch without the salvage and the words offer to take
; you up: a tap of fire does it, and the squares you swam are on your map the next time you dive that
; wreck. With no air left, the squares new to that dive are lost. The last wreck's doorways move, so
; her map always starts blank.
;
; RAM banks RAM_KEPT and the next hold a page for each wreck, a byte for each square (pos): the hull on
; its sides as walls has it, bit 6 swum in the last dive, bit 7 kept from the dives before. SAFE has a
; byte for each wreck: not 0, you came back from the last dive there, so its squares are to be kept.
SAFE_HI = $F3                   ; in the second bank, after its pages
CLEAR_TICKS = 24                ; 16 squares of every wreck made not swum, once at power on
KEPT_TICKS = 31                 ; a square put on the map, and the start of the next

; KeptAt: rp and X to this wreck's page. SafeAt: rp, X and Y to its byte of SAFE.
        SUBROUTINE
KeptAt  lda #0
        sta rp
        lda wreck
        lsr
        lsr
        tax
        and #3
        ora #$F0
        sta rp+1
        txa
        lsr
        lsr
        clc
        adc #RAM_KEPT
        tax
        rts
SafeAt  lda #0
        sta rp
        lda #SAFE_HI
        sta rp+1
        ldx #RAM_KEPT + 1
        ldy wreck
        rts

; Hatch: at the start of a frame's work, before the log and the rules.
        SUBROUTINE
Hatch   lda desc
        beq .dive
        lda opts                ; the title, and the way down
        and #~OPT_LEFT
        sta opts
.out    rts
.dive   lda unit
        cmp #U_LOOK
        bcs .idle
        lda opts                ; a view is being drawn: walls is this square's. Once a view is enough
        and #OPT_NOTED
        bne .out
        lda opts
        ora #OPT_NOTED
        sta opts
        lda state
        bne .over
        lda wreck
        cmp #SL_NONAME
        beq .where
        jsr KeptAt
        stx t2
        ldy pos
        jsr RamRd
        and #$80
        ora #$40
        ora walls
        ldx t2
        jsr RamWr
.where  lda wreck
        lsr
        lsr
        tax
        lda pos
        cmp StartT,x
        beq .hatch
        lda opts
        ora #OPT_LEFT
        sta opts
        rts
.hatch  lda opts
        and #OPT_LEFT
        beq .out
        lda got
        bne .out
        lda vmsg                ; danger says more, and there fire is for that
        bmi .out
        lda #M_CLIMB
        sta vmsg
        rts
.over   cmp #1
        beq .out
        jsr SafeAt              ; back: what you swam is kept
        lda #1
        jsr RamWr
        lda state
        cmp #3
        bne .out
        lda #M_KEPT
        ldx wreck
        cpx #SL_NONAME
        bne .say
        lda #M_UPSAFE
.say    sta vmsg
        rts
.idle   lda opts
        and #~OPT_NOTED
        sta opts
        lda state               ; a tap of fire, when the words offer it
        bne .none
        lda msg
        cmp #M_CLIMB
        bne .none
        lda front
        and #MAP_BANK
        bne .none
        lda pend                ; made while the view was drawn,
        lsr
        bcs .up
        bit btn                 ; or let go this frame
        bmi .none
        lda fheld
        beq .none
        cmp #HOLD
        bcs .none
.up     lda #0
        sta pend
        sta fheld
        lda #3
        sta state
        lda #U_LOOK
        sta unit
        lda #SFX_UP
        jmp Play
.none   rts
StartT  .byte START_POS, START_POS_W, START_POS_P, START_POS_S, START_POS_M, START_POS_Q

; Kept: before the second spell's work at the title. The maps have been started afresh: put the
; squares kept on them, and forget the last dive's if you did not come back. At the title the log's
; bytes are free: lat is the square, lacc its byte, and band and lpos hold what CellUnit needs changed.
        SUBROUTINE
Kept    lda unit
        cmp #U_KEPT
        beq .on
        bcs .out
        lda #0
        sta lat
.out    rts
.on     lda barpart             ; the title's lines first
        bne .out
        lda opts                ; a cartridge's RAM holds anything at power on
        and #OPT_CLEAN
        bne .next
        TIME_LEFT CLEAR_TICKS
        bcc .out
        ldx lat
        dex                     ; 255 down, as lat goes 0, 240, 224 to 16
        jsr ClearKept
        inx
        stx lat
        bne .out
        lda opts
        ora #OPT_CLEAN
        sta opts
        rts
.next   TIME_LEFT KEPT_TICKS
        bcc .out
        jsr KeptAt
        ldy lat
        jsr ScanKept
        bne .found
        sty lat                 ; none so far: on, or past the last
        tya
        bne .next
        beq .done               ; always
.found  cpy lat
        beq .this
        sty lat                 ; further on: is there still time for it?
        bne .next               ; always
.this   sta lacc
        tax
        bmi .draw
        jsr SafeAt
        jsr RamRd
        tay
        beq .write              ; 0: forgotten
        lda lacc
        and #$0F
        ora #$80
.write  sta lacc
        jsr KeptAt
        ldy lat
        lda lacc
        jsr RamWr
        lda lacc
        beq .step
.draw   lda pos
        sta band
        lda walls
        sta lpos
        lda lat
        sta pos
        lda lacc
        and #$0F
        sta walls
        jsr CellFar
        lda band
        sta pos
        lda lpos
        sta walls
.step   inc lat
        bne .next
.done   jsr SafeAt              ; all done: the last dive's are kept or gone
        lda #0
        jsr RamWr
        inc unit
        rts
