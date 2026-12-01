; The drawing: the descent, the view, the air bar, the words and the map, a
; piece at a time.

        include "painttab.inc"  ; the columns and the overlays (tools/views.py)

MARK_TICKS = 34                 ; your mark on the map, put on or taken off
BAR_TICKS  = 32                 ; a part of the air bar, redrawn on screen
LOWER_TICKS = 24                ; the diver on the line, or walking
LINE_TICKS = 30                 ; a third of the title's bottom line

; DrawSome: draw pieces while there is time. Called with the picture off.
        SUBROUTINE
DrawSome
        lda front
        and #MAP_BANK
        bne .line
        lda mark                ; the map has closed: take your mark off it
        beq .line
        TIME_LEFT MARK_TICKS
        bcs .off
        rts
.off    jsr MarkXor
        lda #0
        sta mark
.line   lda desc                ; the title and the way down: the bottom line first
        beq .units
        lda barpart
        beq .units
        TIME_LEFT LINE_TICKS
        bcc .units
        jsr LineUnit
.units  ldx unit
        cpx #U_LOOK
        bcs .idle
        cpx #U_FLIP             ; the view is ready: not shown until you are down,
        bne .go
        lda climb               ; nor while you climb
        bne .out
        lda desc
        beq .go
        cmp #DESC_END
        bne .out
.go     ldy #0
        txa
.kind   cmp UnitEnd,y
        bcc .found
        iny
        bne .kind
.found  cpy #5                  ; an overlay's column: is there one?
        bne .timed
        txa
        sec
        sbc #U_OBJ
        sta t1
        lsr
        lsr
        tax
        lda objk,x
        bmi .none
        tax
        lda t1
        and #3
        cmp OvCols,x
        bcs .none
        ldx unit
.timed  lda INTIM
        bmi .out
        cmp UnitTime,y          ; is there time for this piece?
        bcc .out
        inc unit
        jsr .run
        jmp .units
.none   lda INTIM               ; nothing to lay there. Passing over takes time too
        bmi .out
        cmp #3
        bcc .out
        inc unit
        bne .units
.run    lda UnitHi,y
        pha
        lda UnitLo,y
        pha
        rts                     ; to the piece, X still its number
.idle   lda barpart             ; the air changed: redraw the bar on screen
        beq .out
        TIME_LEFT BAR_TICKS
        bcc .out
        ldx barpart
        dex
        lda front
        jsr BarPart
        inc barpart
        lda barpart
        cmp #BAR_PARTS+1
        bcc .out
        lda #0
        sta barpart
.out    rts

; The kinds of piece: where each kind's numbers end, the ticks of 64 cycles
; one needs (its longest time plus two: tests/test_dive.py measures them),
; and its routine. The kinds: the descent's picture, show it, the map, a square
; on the map, the view, an overlay, the bar, the words, show the view.
UnitEnd .byte U_SHOW, U_BASE, U_CELL, U_VIEW, U_OBJ, U_BAR, U_WORDS, U_FLIP, U_CUT, U_CBAR, U_CWORDS
        .byte U_CSHOW, U_END, U_LOOK
UnitTime .byte 22,    10,     22,     30,     20,    30,    32,      26,     12,    22,    30
        .byte 32,       14,    22
UnitLo  .byte <(DropUnit-1), <(Show-1), <(BaseUnit-1), <(CellUnit-1), <(ViewUnit-1)
        .byte <(ObjUnit-1), <(BarUnit-1), <(WordUnit-1), <(Flip-1), <(CutUnit-1), <(CBarUnit-1)
        .byte <(CWordUnit-1), <(CShow-1), <(ChartUnit-1)
UnitHi  .byte >(DropUnit-1), >(Show-1), >(BaseUnit-1), >(CellUnit-1), >(ViewUnit-1)
        .byte >(ObjUnit-1), >(BarUnit-1), >(WordUnit-1), >(Flip-1), >(CutUnit-1), >(CBarUnit-1)
        .byte >(CWordUnit-1), >(CShow-1), >(ChartUnit-1)

; Show the title.
        SUBROUTINE
Show    lda back
        ldx front
        sta front
        stx back
        lda #TITLE
        sta desc
        lda #1
        sta barpart             ; and write the level under it
        rts

        SUBROUTINE
Flip    lda back
        ldx front
        sta front
        stx back
        lda vmsg                ; the message, and the danger in bit 7
        sta msg
        lda #0
        sta desc                ; down
        lda #$FF
        sta unit
        ; falls into Fresh

; Fresh: a new picture is on screen.
Fresh   lda barpart             ; a bar half redrawn on the old picture starts again
        beq .nobar
        lda #1
        sta barpart
.nobar  ldx #3                  ; the new picture has nothing drifting in it yet
.b      lda pb,x
        and #$7F
        sta pb,x
        dex
        bpl .b
        ldx #SPECKS-1
.s      lda ps,x
        and #$7F
        sta ps,x
        dex
        bpl .s
        rts

; ---------------------------------------------------------------- the climb
; The ship cut open, into the back picture, half a column at a time.
        SUBROUTINE
CutUnit txa
        sec
        sbc #U_CUT
        tax
        lda #SL_CUT
        sta dslice
        lda back
        sta dbank
        jmp Whole

        SUBROUTINE
CBarUnit
        txa
        sec
        sbc #U_CBAR
        tax
        lda back
        jmp BarPart

        SUBROUTINE
CWordUnit
        lda vmsg
        and #$7F
        tay
        lda #0
        sta aval
        txa
        sec
        sbc #U_CWORDS
        ldx back
        jmp Words

; CShow: show it, start the diver down or up the ladder, and draw the view of
; the deck they climb to behind it.
        SUBROUTINE
CShow   lda back
        ldx front
        sta front
        stx back
        lda vmsg
        and #$7F                ; no danger on a ladder
        sta msg
        lda #CLIMB
        sta climb
        lda #U_CELL
        sta unit
        jmp Fresh

; Climber: once a frame of a climb, the diver at their place on the ladder,
; into the picture on screen: a window of 16 rows of their column.
        SUBROUTINE
Climber lda #CLIMB
        sec
        sbc climb               ; the step, 0 to CLIMB - 1
        dec climb
        sec
        sbc #CUT_WAIT
        bcs .going
        lda #0
.going  cmp #CUT_TRAVEL
        bcc .on
        lda #CUT_TRAVEL-1
.on     bit pos                 ; in the hold now: they went down
        bmi .place
        eor #$FF                ; up: the other way along
        clc
        adc #CUT_TRAVEL
.place  sta t1                  ; 16 bytes a place
        lsr
        lsr
        lsr
        lsr
        sta sptr+1
        lda t1
        asl
        asl
        asl
        asl
        clc
        adc #<CUT_WINDOWS
        sta sptr
        lda sptr+1
        adc #>CUT_WINDOWS
        sta sptr+1
        lda #SL_CUT
        sta dslice
        lda front
        sta dbank
        lda #79-CUT_TOP-11      ; the kernel's index of the window's lowest row
        sec
        sbc t1
        ldx #CUT_COL
        jsr SetCol
        ldy #15
        jmp WkCopy

; StripAddr: point sptr at 64-byte strip A of a slice, half t1 / 32 of it.
; Keeps X; leaves A's strip number in t2.
        SUBROUTINE
StripAddr
        sta t2
        and #31
        lsr
        lsr
        ora #$F0
        sta sptr+1
        lda t2
        and #3
        lsr
        ror
        ror                     ; (strip and 3) * 64
        ora t1
        sta sptr
        rts

; A whole picture from a slice, in 30 pieces: the descent's into the back one,
; or the maps as a dive starts, each into its own bank. X 0 to 23: half a
; column of rows 0 to 63. X 24 to 29: two columns of rows 64 to 79.
        SUBROUTINE
BaseUnit
        txa
        sec
        sbc #U_BASE
        ldx #0                  ; the main deck's
        cmp #30
        bcc .deck
        sbc #30                 ; the hold's
        inx
.deck   sta t1
        txa
        ora #MAP_BANK
        sta dbank
        lda wreck               ; this wreck's: 0 or 2, and the deck
        lsr
        lsr
        lsr
        stx t2
        ora t2
        tax
        lda MapSlice,x
        sta dslice
        ldx t1
        jmp Whole
; ChartUnit: Calder's chart, with this wreck chosen, into the back picture as
; the descent's is. Once it is all there, src/life.inc shows it.
ChartUnit
        txa
        sec
        sbc #U_CHART
        tax
        cpx #29
        bne .more
        lda #$FF                ; the last: then nothing, not a look round
        sta unit
.more   lda wreck               ; SL_MENU or SL_WICK: the chart's slice
        lsr
        lsr
        lsr
        lsr
        adc #SL_CHART
        bne .chart              ; always
DropUnit
        lda #SL_DROP
.chart  sta dslice
        lda back
        sta dbank
Whole   cpx #24
        bcs .low
        txa
        lsr
        tax                     ; X the column, carry the half
        lda #0
        ror
        lsr
        lsr
        sta t1                  ; half * 32
        txa                     ; rows 0-63 of column n lie as strip n does
        jsr StripAddr
        lda t1
        clc
        adc #16
        jsr SetCol
        ldy #31
        jmp WkCopy
.low    txa
        sec
        sbc #24
        asl
        sta t2
        jsr .one
        inc t2
.one    lda t2                  ; rows 64-79 follow, 16 bytes a column, from $F300
        asl
        asl
        asl
        asl
        sta sptr
        lda #$F3
        sta sptr+1
        ldx t2
        lda #0
        jsr SetCol
        ldy #15
        jmp WkCopy

; Half a column of the view.
        SUBROUTINE
ViewUnit
        txa
        sec
        sbc #U_VIEW
        lsr
        tax                     ; X the column, carry the half
        lda #0
        ror
        lsr
        lsr
        sta t1                  ; half * 32
        ldy ColDepth,x
        lda vfront              ; is the column out of the lamp's reach?
        and #$F0
        sta t2                  ; the reach * 16
        lda vfront
        and #7
        sta t3                  ; the wall ahead
        cmp ColDepth,x
        bcc .near
        tya                     ; what the column shows is at its depth, or the wall's if nearer
.near   asl
        asl
        asl
        asl
        cmp t2
        bcc .lit
        lda #DARK_STRIP
        bne .strip
.lit    lda t3
        cmp ColDepth,x
        bcc .have               ; a wall nearer than this column: its look is the distance
        lda vopen
        cpx #6
        bcc .side
        lda vopen+1
.side   and PtBit,y
        cmp #1                  ; carry: open
        tya
        adc #0
        cpy #3
        bne .have
        ldy t3
        cpy #4
        bne .have
        clc
        adc #2                  ; the middle, with open water beyond
.have   clc
        adc ColFirst,x          ; the strip's number
.strip  jsr StripAddr
        lda t2
        lsr
        lsr
        lsr
        lsr
        lsr
        clc
        adc #SL_VIEWS
        sta dslice
        lda back
        sta dbank
        lda t1
        clc
        adc #16                 ; row 63 is index 16
        jsr SetCol
        ldy #31
        jmp WkCopy

; One column of an overlay. DrawSome has seen that there is one.
        SUBROUTINE
ObjUnit txa
        sec
        sbc #U_OBJ
        tax
        and #3
        sta t1                  ; the column of the overlay
        txa
        lsr
        lsr
        tax
        ldy objk,x
        lda OvLo,y
        sta sptr
        lda OvHi,y
        sta sptr+1
        ldx t1
        beq .at
.adv    lda OvRows,y            ; past the columns before: a mask and an image each
        asl
        clc
        adc sptr
        sta sptr
        bcc .n
        inc sptr+1
.n      dex
        bne .adv
.at     lda sptr
        clc
        adc OvRows,y
        sta iptr
        lda sptr+1
        adc #0
        sta iptr+1
        lda OvSl,y
        clc
        adc #SL_OVER
        sta dslice
        lda OvCol,y
        clc
        adc t1
        tax
        lda OvY,y
        jsr SetCol
        ldx OvRows,y
        dex
        txa
        tay
        jmp WkOver

        SUBROUTINE
BarUnit txa
        sec
        sbc #U_BAR
        tax
        lda back
        ; falls into BarPart

; Two columns of the bottom bar, X = 0 to 4, into the picture in bank A: four
; parts of the air, the first with the word beside it, then the spears.
        SUBROUTINE
BarPart sta t3                  ; the bank
        cpx #4
        beq .spears
        lda BarFrom,x
        sta t2                  ; the column
        lda BarTo,x
        sta t1
        cpx #0
        bne .col
        lda t3
        sta dbank
        ldx #0
        jsr .label
        ldx #1
        jsr .label
.col    ldx t2                  ; clear the column's 8 rows
        lda #8
        jsr SetCol
        lda #0
        sta amask
        sta aval
        ldy #7
        ldx t3
        jsr WkRmw
        lda air                 ; how many of the column's dots are lit: a dot is 4 of air
        lsr
        lsr
        sta aval
        lda t2
        asl
        asl
        asl
        sec
        sbc #16
        sta amask
        lda aval
        sec
        sbc amask
        bcs .some
        lda #0
.some   cmp #9
        bcc .part
        lda #8
.part   tax
        lda LeftBits,x
        and #$EE                ; in segments
        sta aval
        lda #0
        sta amask
        ldx t2
        lda #10                 ; rows 69 up to 65
        jsr SetCol
        ldy #4
        ldx t3
        jsr WkRmw
        lda #$FF                ; the line under it, row 69
        sta aval
        ldy #0
        ldx t3
        jsr WkRmw
        inc t2
        lda t2
        cmp t1
        bne .col
        rts
.spears lda spears              ; two columns drawn for each count
        bpl .have
        lda #0                  ; no harpoon yet
.have   asl
        asl
        asl
        asl
        clc
        adc #<HUD_SPEARS
        sta sptr
        lda #>HUD_SPEARS
        adc #0
        sta sptr+1
        lda t3
        sta dbank
        lda #SL_HUD+HUD_EXTRA
        sta dslice
        ldx #10
        jsr .eight
        lda sptr
        clc
        adc #8
        sta sptr
        bcc .second
        inc sptr+1
.second ldx #11
.eight  lda #8
        jsr SetCol
        ldy #7
        jmp WkCopy
.label  txa                     ; column X of the word AIR
        asl
        asl
        asl
        clc
        adc #<HUD_LABEL
        sta sptr
        lda #>HUD_LABEL
        adc #0
        sta sptr+1
        lda #8
        jsr SetCol
        lda #SL_HUD+HUD_EXTRA
        sta dslice
        ldy #7
        jmp WkCopy

; Four columns of the words.
        SUBROUTINE
WordUnit
        lda vmsg
        and #$7F
        tay
        lda #0                  ; the bottom line
        sta aval
        txa
        sec
        sbc #U_WORDS
        ldx back
        ; falls into Words

; Words: third A, 0 to 2, of message Y, into rows 72 to 79 of the picture in
; bank X, or with aval 8 rows 64 to 71.
Words   stx dbank
        sty t3
        asl
        asl
        sta t2                  ; the first column
        clc
        adc #4
        sta t1
        tya                     ; sixteen messages to a slice
        lsr
        lsr
        lsr
        lsr
        clc
        adc #SL_HUD
        sta dslice
.col    lda t2                  ; each message has 128 bytes, 8 to a column
        asl
        asl
        asl
        sta sptr
        lda t3
        and #15
        lsr
        ora #$F0
        sta sptr+1
        bcc .even
        lda #$80
        ora sptr
        sta sptr
.even   ldx t2
        lda aval
        jsr SetCol
        ldy #7
        jsr WkCopy
        inc t2
        lda t2
        cmp t1
        bne .col
        rts

; LineUnit: a third of the title's two lines, into the picture on screen.
; barpart counts the pieces: 1 to 3 the bottom line, the level, or on the way
; down "fire skips"; then at the title 4 to 6 the line above it, the wreck, or
; on the way down 4 takes "press fire" out of the sky.
        SUBROUTINE
LineUnit
        lda barpart
        cmp #4
        bcs .upper
        ldy #M_SKIPS
        lda desc
        cmp #TITLE
        bne .which
        lda skill
        clc
        adc #M_EASY
        tay
.which  lda #0
        sta aval
        lda barpart
        sec
        sbc #1
        ldx front
        jsr Words
        inc barpart
        rts
.upper  lda desc
        cmp #TITLE
        beq .name
        jsr SkyOff
        jmp .done
.name   lda wreck               ; the wreck's name, in the order of WRECKS
        lsr
        lsr
        lsr
        lsr
        clc
        adc #M_W_KITTIWAKE
        tay
        lda #8
        sta aval
        lda barpart
        sec
        sbc #4
        ldx front
        jsr Words
        inc barpart
        lda barpart
        cmp #7
        bcc .out
.done   lda #0
        sta barpart
.out    rts

; SkyOff: "press fire" out of the sky, rows 11 to 15 of the columns it is in.
        SUBROUTINE
SkyOff  lda #0
        sta amask
        sta aval
        lda #PRESS_COL
        sta t2
.col    ldx t2
        lda #PRESS_LOW
        jsr SetCol
        ldy #4
        ldx front
        jsr WkRmw
        inc t2
        lda t2
        cmp #12
        bne .col
        rts

        IF M_NORMAL != M_EASY + NORMAL || M_HARD != M_EASY + HARD
            ECHO "the levels' messages must be in the order of the levels"
            ERR
        ENDIF
        IF M_W_WICK != M_W_KITTIWAKE + SL_WICK / 16
            ECHO "the wrecks' names must be in the order of their slices"
            ERR
        ENDIF

; Lower: the diver on the end of the line, into the picture on screen. A tall
; strip holds the line, the diver and clear water below it: a window of 32 rows
; shows the diver as far down as the strip is read from. Their legs kick,
; slowly while they wait at the top. Once down, they walk off to the wreck.
        SUBROUTINE
Lower   TIME_LEFT LOWER_TICKS
        bcc .out
        lda desc
        cmp #TITLE
        bne .going
        lda #0
        sta t1
        lda frame
        and #32
        bpl .legs
.going  cmp #DESC_END
        bcs .out                ; inside, or its picture not up yet
        cmp #WALK_FROM
        bcs Walk
        lsr
        cmp #DIVE_TRAVEL
        bcc .down
        lda #DIVE_TRAVEL
.down   sta t1
        lda desc
        and #4
.legs   cmp #0
        beq .first
        lda #STRIP_LEN
.first  clc
        adc t1
        clc
        adc #<DIVER_STRIPS
        sta sptr
        lda #>DIVER_STRIPS
        adc #0
        sta sptr+1
        lda #SL_DROP
        sta dslice
        lda front
        sta dbank
        ldx #DIVER_COL
        lda #DIVER_LOW
        jsr SetCol
        ldy #DIVER_ROWS-1
        jmp WkCopy
.out    rts

; Walk: a pace every other step, A the step. Each pace is a ready picture of the
; columns they cross, 32 bytes of which a column takes WALK_ROWS. It is drawn
; only on the frame the step changes: drawn every frame, it would leave the
; bubbles no time to rise.
        SUBROUTINE
Walk    tax
        lda frame
        and #3
        bne .out
        txa
        sec
        sbc #WALK_FROM
        lsr
        cmp #WALK_PACES
        bcc .pace
        lda #WALK_PACES-1       ; inside: the doorway empty
.pace   sta t2
        lsr
        lsr
        lsr
        sta sptr+1              ; pace * 32
        lda t2
        asl
        asl
        asl
        asl
        asl
        clc
        adc #<WALK_FRAMES
        sta sptr
        lda sptr+1
        adc #>WALK_FRAMES
        sta sptr+1
        lda #SL_DROP
        sta dslice
        lda front
        sta dbank
        lda #DIVER_COL
        sta t2                  ; the column
.col    ldx t2
        lda #WALK_LOW
        jsr SetCol
        ldy #WALK_ROWS-1
        jsr WkCopy
        lda sptr
        clc
        adc #WALK_ROWS
        sta sptr
        bcc .same
        inc sptr+1
.same   inc t2
        lda t2
        cmp #DIVER_COL+WALK_COLS
        bne .col
.out    rts

; SetCol: point wp2 and rp at index A of column X. Keeps X and Y.
        SUBROUTINE
SetCol  clc
        adc ColWLo,x            ; never carries: a column ends inside its page
        sta wp2
        sta rp
        lda ColWHi,x
        sta wp2+1
        and #$FB                ; the read port
        sta rp+1
        rts

; ---------------------------------------------------------------- the map
; Each deck has its own, in the bank after MAP_BANK's for the hold. A square is
; 6 dots by 5 rows, at column * 6 - 3 across and its row on its deck * 5 +
; MAP_TOP down.
; These borrow the arguments of the copies, which are idle: sptr the byte
; column and the shift, iptr the top row and 1 to turn dots over.

; CellXY: where square pos is on the map.
        SUBROUTINE
CellXY  lda pos
        and #15
        asl
        sta sptr
        asl
        clc
        adc sptr                ; column * 6
        sec
        sbc #3
        tax
        and #7
        sta sptr+1
        txa
        lsr
        lsr
        lsr
        sta sptr
        lda pos
        lsr
        lsr
        lsr
        lsr
        and #7                  ; the row on its deck
        sta iptr
        asl
        asl
        clc
        adc iptr                ; row * 5
        adc #MAP_TOP
        sta iptr
        rts

; The square just reached: the hull on its sides, and a dot for having been.
        SUBROUTINE
CellUnit
        jsr CellXY
        lda #0
        sta iptr+1              ; add dots
        lda #1
        sta t2
        lda walls
        and #1
        beq .south
        lda iptr
        sta t1
        lda #$FC
        sta t3
        jsr MapRows
.south  lda walls
        and #4
        beq .sides
        lda iptr
        clc
        adc #4
        sta t1
        lda #$FC
        sta t3
        jsr MapRows
.sides  lda #0
        sta t3
        lda walls
        and #8
        beq .east
        lda #$80
        sta t3
.east   lda walls
        and #2
        beq .both
        lda t3
        ora #$04
        sta t3
.both   lda t3
        beq .dot
        lda #5
        sta t2
        lda iptr
        sta t1
        jsr MapRows
.dot    lda iptr
        clc
        adc #2
        sta t1
        lda #1
        sta t2
        lda #$20
        sta t3
        jmp MapRows

; MapBlink: your mark on the open map, 16 frames on and 16 off.
        SUBROUTINE
MapBlink
        lda frame
        and #16
        beq .on
        lda mark
        beq .out
        bne .turn
.on     lda mark
        bne .out
.turn   jsr MarkXor
        lda mark
        eor #1
        sta mark
.out    rts

; MarkXor: turn over the dots of the arrow in square pos, pointing along
; facing. It sits inside the square, three rows, clear of the hull.
        SUBROUTINE
MarkXor jsr CellXY
        lda #1
        sta iptr+1              ; turn dots over
        sta t2                  ; a row at a time
        ldx iptr
        inx
        stx t1                  ; the first row inside
.row    lda facing
        asl
        clc
        adc facing              ; three rows to an arrow
        adc t1
        clc
        sbc iptr                ; and one less
        tax
        lda MarkBits,x
        sta t3
        jsr MapRows
        inc t1
        lda t1
        sec
        sbc iptr
        cmp #4
        bcc .row
        rts

; MapRows: put the dots t3 (from the square's left, bit 7 first) into t2 rows
; of the map from row t1: added, or turned over if iptr+1 is not 0. Keeps t1,
; t2 and t3.
        SUBROUTINE
MapRows lda #80
        sec
        sbc t1
        sec
        sbc t2
        sta dslice              ; the kernel's index of the lowest row
        lda #0
        sta dbank               ; the dots that fall in the next byte
        lda t3
        ldx sptr+1
        beq .split
.shift  lsr
        ror dbank
        dex
        bne .shift
.split  ldx sptr
        jsr .byte
        lda dbank
        ldx sptr
        inx
.byte   cmp #0
        beq .none
        sta aval
        ldy iptr+1
        bne .over
        eor #$FF                ; add: (old AND NOT dots) EOR dots
        bne .mask
.over   lda #$FF
.mask   sta amask
        lda dslice
        jsr SetCol
        ldy t2
        dey
        lda pos                 ; your deck's map
        asl
        lda #MAP_BANK
        adc #0
        tax
        jmp WkRmw
.none   rts

; ---------------------------------------------------------------- tables
PtBit   .byte 1, 2, 4, 8
MapSlice .byte SL_MAP, SL_MAP2, SL_WMAP, SL_WMAP2       ; each wreck's maps: main deck, hold
LeftBits .byte $00,$80,$C0,$E0,$F0,$F8,$FC,$FE,$FF
BarFrom .byte 2, 4, 6, 8
BarTo   .byte 4, 6, 8, 10
