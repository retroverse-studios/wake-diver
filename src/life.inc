; The life round the dive: colour, sound, silt and bubbles.

CHART_COL = $C8                 ; the map's colour
; The bar and the words are in colours no view, map or climb uses, so they stand
; apart from the maze. Those use hues 0 (dark greys only), 4, 8, 9, A, B, C and
; D (Water, Hold, CutCol, Blood, CHART_COL), which leaves white and hues 1 to 3,
; 5 to 7, E and F for these and MsgColour. tests/test_colours.py checks it.
BAR_COL = $1A                   ; the air bar: gold
BAR_LOW = $3A                   ; air low: orange, and its flash
BAR_DIM = $34
WORD_COL = $0E                  ; plain words: white
DIVER_TOP_ROW = 25              ; a bubble on the way down stops here

; A new dive's silt and bubbles, and its first colours.
        SUBROUTINE
LifeInit
        ldx #3
        lda #GONE
.b      sta pb,x
        dex
        bpl .b
        ldx #SPECKS-1
.s      lda SiltRow,x
        sta ps,x
        lda SiltX,x
        sta px,x
        dex
        bpl .s
        jmp Colours

; Once a frame.
        SUBROUTINE
Frame1  jsr Sound
        ldx #1                  ; each channel as loud as Sound made it, or silent
.vol    lda vol,x
        bit opts
        bpl .on
        lda #0
.on     sta AUDV0,x
        dex
        bpl .vol
        ; falls into Colours

; ---------------------------------------------------------------- colour
        SUBROUTINE
Colours lda stung
        beq .s
        dec stung
.s      lda desc                ; the title and the way down, once the picture is up
        beq .dive
        jsr Lines
        lda desc
        cmp #$FF
        beq .dive
        ldx #9
        lda chart
        cmp #2
        bne .drop
.calder lda ChartZc,x           ; Calder's chart
        sta zc,x
        dex
        bpl .calder
        rts
.drop   lda Depths,x
        sta zc,x
        dex
        bpl .drop
        lda desc
        cmp #TITLE
        bne .down
        lda #$0E                ; the title: the menu's line white, and under it what it is set to:
        sta zc+8
        lda #ACT_COL
        ldx item
        beq .wcol
        dex
        bne .lcol               ; how to play, the log and the settings: yellow, as PRESS FIRE is
        ldx skill               ; a level or a wreck in a colour of its own
        lda LevelCol,x
        bne .lcol               ; always
.wcol   lda wreck
        lsr
        lsr
        tax
        lda WreckCol,x
.lcol   sta zc+9
.down   lda barpart             ; the lines part written: not shown yet
        beq .done
        lda #0
        sta zc+8
        sta zc+9
.done   rts
.dive   ldx #7
        lda front
        and #MAP_BANK
        bne .chart
        lda climb               ; the ship cut open: the main deck above, the hold below
        beq .view
        cmp #$FF
        beq .view
.cut    lda CutCol,x
        sta zc,x
        dex
        bpl .cut
        jmp .bar
.view   lda stung
        bne .red
        bit msg                 ; the danger
        bmi .red
        lda wreck               ; each wreck's colours: 8 a wreck
        asl
        ora #7
        tay
        bit pos
        bmi .hold
.blue   lda Water,y
        sta zc,x
        dey
        dex
        bpl .blue
        lda wreck               ; no light comes down into a dark wreck
        cmp #SL_WICK
        beq .bar
        lda frame               ; a band of light drifting down the top half
        lsr
        lsr
        lsr
        lsr
        and #3
        tax
        inc zc,x
        inc zc,x
        jmp .bar
.hold   lda Hold,y              ; the hold is murky green, and no light comes down
        sta zc,x
        dey
        dex
        bpl .hold
        jmp .bar
.chart  lda #CHART_COL
.c      sta zc,x
        dex
        bpl .c
        bmi .bar
.red    lda Blood,x
        sta zc,x
        dex
        bpl .red
.bar    ldx #BAR_COL
        lda air
        cmp #AIR_LOW
        bcs .air
        ldx #BAR_LOW            ; low: it flashes
        lda frame
        and #16
        beq .air
        ldx #BAR_DIM
.air    stx zc+8
        lda front
        and #MAP_BANK
        beq .said
        lda #WORD_COL
        bne .words
.said   lda msg
        and #$7F
        tax
        lda MsgColour,x
.words  sta zc+9
        rts

; ---------------------------------------------------------------- sound
; Channel 0 breathes. Channel 1 is whatever just happened, and between
; happenings the jellyfish, if it is near.
        SUBROUTINE
Sound   lsr rnd
        bcc .r
        lda rnd
        eor #$B8
        sta rnd
.r      lda state
        cmp #1
        bne .breathe
        lda #0
        sta vol
        beq .events
.breathe
        dec btime
        bne .voice
        lda bphase
        clc
        adc #1
        and #3
        sta bphase
        tax
        lda stung               ; frightened, or short of air: quicker
        bne .quick
        bit msg
        bmi .quick
        lda air
        cmp #AIR_LOW
        bcs .len
.quick  txa
        ora #4
        tax
.len    lda Breath,x
        sta btime
        lda bphase
        cmp #2
        bne .voice
        jsr Bubbles
.voice  lda bphase
        beq .in
        cmp #2
        beq .out2
        lda #0
        sta vol
        beq .events
.in     lda #8                  ; drawing in: a thin hiss
        sta AUDC0
        lda #2
        sta AUDF0
        lda btime
        lsr
        lsr
        cmp #4
        bcc .iv
        lda #3
.iv     sta vol
        jmp .events
.out2   lda frame               ; breathing out: a low noise that bubbles
        and #3
        bne .events
        lda #8
        sta AUDC0
        lda rnd
        and #15
        ora #16
        sta AUDF0
        ldx #7
        lda rnd
        bmi .ov
        ldx #2
.ov     lda btime
        cmp #12
        bcs .full
        ldx #1
.full   stx vol
.events lda stime
        beq .near
        dec stime
        ldx sfx
        lda SfxC-1,x
        sta AUDC1
        lda SfxF-1,x
        cpx #SFX_GOLD
        bne .nf
        lda stime               ; rising
.nf     cpx #SFX_UP
        bcc .rung
        lda stime               ; a rung at a time: up rises, down falls
        and #$1C
        cpx #SFX_DOWN
        bne .rung
        eor #$1C
.rung   cpx #SFX_STING
        bne .f
        lda rnd
        and #7
        ora #4
.f      sta AUDF1
        lda stime
        cmp SfxV-1,x
        bcc .v
        lda SfxV-1,x
.v      sta vol+1
        rts
.near   ldx #0                  ; no sound of anything on the way down
        lda desc
        bne .quiet
        lda wreck               ; nor in the Plenty: weed has their places
        cmp #SL_PLENTY
        beq .quiet
        cmp #SL_EVENSONG
        bne .creatures
        jsr Sing                ; carry set: she sings. Clear: A, the nearer shark
        bcs .sung
        ldx #0
        cmp #8
        bcs .quiet
        bcc .shark
.sung   rts
.creatures
        ldy #$7F                ; the Dulcie May and the last wreck have no jellyfish:
        cmp #SL_DULCIE          ; kelp has its byte
        beq .nojelly
        cmp #SL_NONAME
        beq .nojelly
        lda jpos
        jsr HowFar
        tay
.nojelly
        sty t3                  ; squares to the jellyfish
        lda srest
        bmi .jelly              ; the shark is speared
        lda spos
        jsr HowFar
        cmp #8
        bcs .jelly
        cmp t3
        beq .shark
        bcs .jelly
.shark  sta t1                  ; the shark is the nearer: a low quick beat
        ldx #0
        lda frame
        and #15
        cmp #5
        bcs .quiet
        lda #6
        sta AUDC1
        lda #31
        sta AUDF1
        lda #9
        sec
        sbc t1
        cmp #9
        bcc .loud
        lda #8
.loud   tax
        bne .quiet
.jelly  ldx #0
        lda t3
        cmp #6
        bcs .quiet
        lda frame
        and #31
        cmp #8
        bcs .quiet
        lda #12
        sta AUDC1
        lda #29
        sta AUDF1
        lda #7
        sec
        sbc t3
        tax
.quiet  stx vol+1
        rts

; Sing: the Evensong's sound. While the current flows, her song, a slow tune
; on the channel the creatures' sounds use, a note every quarter second, each
; dying away, and carry set. In a lull, carry clear and A the squares to the
; nearer shark, whose beat comes through.
        SUBROUTINE
Sing    bit tide
        bmi .lull
        lda frame
        lsr
        lsr
        lsr
        lsr
        and #7
        tax
        lda SongF,x
        sta AUDF1
        lda #12
        sta AUDC1
        lda frame
        and #15
        lsr
        lsr
        eor #7                  ; 7 as the note starts, down to 4
        sta vol+1
        sec
        rts
.lull   lda #$7F
        sta t3
        lda jwait
        bmi .first              ; the main deck's shark is speared
        lda jpos
        jsr HowFar
        sta t3
.first  lda srest
        bmi .t3
        lda spos
        jsr HowFar
        cmp t3
        bcc .out
.t3     lda t3
.out    clc
        rts

; HowFar: squares from you to square A, across and down, or $7F from the
; other deck: nothing is heard through it. Uses t1 and t2.
        SUBROUTINE
HowFar  sta t1
        eor pos
        bpl .deck
        lda #$7F
        rts
.deck   lda t1
        pha
        and #15
        sta t1
        lda pos
        and #15
        sec
        sbc t1
        bcs .ax
        eor #$FF
        adc #1
.ax     sta t2
        pla
        lsr
        lsr
        lsr
        lsr
        sta t1
        lda pos
        lsr
        lsr
        lsr
        lsr
        sec
        sbc t1
        bcs .ay
        eor #$FF
        adc #1
.ay     clc
        adc t2
        rts

; ---------------------------------------------------------------- drifting
; A breath out: four bubbles start from the bottom of the mask. One still
; rising is left alone. On the way down the descent makes its own.
        SUBROUTINE
Bubbles lda desc
        bne .out
        ldx #3
.b      lda pb,x
        cmp #GONE
        bne .n
        lda BubStart,x
        sta pb,x
.n      dex
        bpl .b
.out    rts

; One bubble and one speck of silt move each frame, on the screen's picture.
; Each is put there by EOR and taken away by the same EOR.
        SUBROUTINE
Drift   lda frame
        and #3
        sta t3                  ; which bubble
        tax
        lda pb,x
        cmp #GONE
        beq .silt
        tay
        bpl .moveb
        and #$7F
        jsr Bubble              ; take it away
.moveb  ldx t3
        lda pb,x
        and #$7F
        sec
        sbc #2
        ldy desc
        beq .sea
        cmp #DIVER_TOP_ROW      ; on the way down, it ends at the surface
        bcc .gone
.sea    cmp #2
        bcs .draw
.gone   lda #GONE
        sta pb,x
        bne .silt
.draw   pha
        ora #$80
        sta pb,x
        pla
        jsr Bubble
.silt   lda desc                ; none on the way down: it would fall past the sky
        bne .out
        lda frame
        and #7
        cmp #SPECKS
        bcs .out
        sta t3                  ; which speck
        tax
        lda ps,x
        bpl .moves
        jsr Speck               ; take it away
.moves  ldx t3
        lda ps,x
        and #$7F
        clc
        adc #1
        cmp #63
        bcc .fall
        lda rnd
        and #47
        clc
        adc #24
        sta px,x
        lda #1
.fall   sta ps,x
        and #3
        bne .put
        lda rnd
        and #1
        asl
        sec
        sbc #1                  ; one dot left or right
        clc
        adc px,x
        sta px,x
.put    lda wreck               ; the Evensong's current carries the silt while it flows:
        cmp #SL_EVENSONG        ; across the view, or past you, as you face it
        bne .drawn
        lda #FLOW_EVENSONG
        sec
        sbc facing
        and #3
        tay
        ldx t3
        bit tide
        bmi .edge               ; a lull: it falls straight
        lda ps,x
        clc
        adc FlowY,y
        sta ps,x
        lda px,x
        clc
        adc FlowX,y
        sta px,x
.edge   lda px,x                ; off a side, as the current or a wobble takes it: in again
        sec
        sbc #4
        cmp #88                 ; dots 4 to 91
        bcc .drawn
        lda FlowWrap,y
        sta px,x
.drawn  jsr Speck
        ldx t3
        lda ps,x
        ora #$80
        sta ps,x
.out    rts

; Bubble: EOR bubble t3, whose top row is A, into the screen's picture, in
; three pieces: its bottom row, its two middle rows, its top row.
        SUBROUTINE
Bubble  sta t2
        lsr
        lsr
        lsr
        and #1
        sta t1                  ; it wobbles as it rises
        lda #$FF
        sta amask
        ldx #2
.part   stx iptr
        txa
        asl
        ora t1
        tay
        lda BubBits,y
        sta aval
        ldy t3
        lda BubCol,y
        sta iptr+1
        lda BubIndex,x
        sec
        sbc t2
        ldx iptr+1
        jsr LifeCol
        ldx iptr
        ldy BubLast,x
        ldx front
        jsr WkRmw
        ldx iptr
        dex
        bpl .part
        rts

; Speck: EOR speck t3 into the screen's picture.
        SUBROUTINE
Speck   ldx t3
        lda ps,x
        and #$7F
        sta t1
        lda #$FF
        sta amask
        lda px,x
        and #7
        tay
        lda BitMask,y
        sta aval
        lda px,x
        lsr
        lsr
        lsr
        tax
        lda #79
        sec
        sbc t1
        jsr LifeCol
        ldy #0
        ldx front
        jmp WkRmw

; Lower: from the rules, as the title waits and on the way down. The diver on the end of the line, into the picture on screen. A tall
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
        jsr LifeCol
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
        jsr LifeCol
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

; LifeCol: this slice's SetCol (paint.inc).
        SUBROUTINE
LifeCol clc
        adc ColWLo,x
        sta wp2
        sta rp
        lda ColWHi,x
        sta wp2+1
        and #$FB
        sta rp+1
        rts

; ---------------------------------------------------------------- tables
; calm, glint, moves, jelly, stung, got, bump, back, out, won, wait, hatch, find
; shark, fin, bite, hole, eyes, eel, metal, harpoon, hit, ladder down, up,
; down into the hold, up to the main deck, jaws, a light, lamp on, lamp out
; White is plain words, yellow a find, orange a warning and pink danger.
MsgColour .byte $0E,$1E,$3A,$5A,$5A,$1E,$0E,$0E,$5A,$1E,$0E,$0E,$0E
        .byte $5A,$3A,$5A,$0E,$3A,$5A,$1E,$1E,$0E,$0E,$0E,$0E,$0E,$5A,$3A,$1E,$0E
        .byte $1E,$3A,$5A,$3A           ; the spare tank, it hunts, air low, half gone
        .byte $1E,$0E,$0E,$0E           ; the knife, weed in the way, weed ahead, cut
        .byte $0E                       ; she sings
        .byte $0E,$0E,$3A,$5A,$3A,$5A,$5A,$0E   ; hush, asleep, up, get clear, comes, woke, barged, settle
        .byte $0E,$0E,$0E,$0E,$0E               ; Calder came this way, how deep she lies
        .byte $1E,$1E,$1E,$1E,$1E,$1E,$1E       ; her lamp, slate seen and found, her tank, the endings
        .byte $0E,$1E,$1E               ; climb out, and up without the salvage
        IF * - MsgColour != M_EASY
            ECHO "MsgColour needs a colour for each message before M_EASY"
            ERR
        ENDIF

; ---------------------------------------------------------------- the title's words
; Lines: which messages the title's two lines are, for LineUnit (src/paint.inc):
; the menu's, by item, over what that is set to. Run every frame the title or
; the descent is up or being drawn, so it is right before a line is written.
        SUBROUTINE
Lines   lda item
        clc
        adc #M_WRECK
        sta line+1
        ldx item
        bne .notw
        lda wreck               ; the wreck's name, in the order of WRECKS
        lsr
        lsr
        adc #M_W_KITTIWAKE      ; the carry is clear
        bne .puta               ; always
.notw   dex
        bne .set
        lda skill
        adc #M_EASY             ; the carry is clear
        bne .puta               ; always
.set    ldy #M_SHIMMER
        dex
        beq .pic
        dex
        beq .sound
        ldy #M_SHOW             ; how to play, or the log
        bne .put                ; always
.pic    lda opts
        and #2
        bne .put
        iny                     ; M_STEADY
        bne .put                ; always
.sound  ldy #M_ON
        bit opts
        bpl .put
        iny                     ; M_OFF
.put    tya
.puta   sta line
        rts
        IF M_STEADY != M_SHIMMER + 1 || M_OFF != M_ON + 1
            ECHO "the settings' messages must be in pairs"
            ERR
        ENDIF
        IF M_LEVEL != M_WRECK + 1 || M_PICTURE != M_WRECK + 2 || M_SOUND != M_WRECK + 3 || M_HOW != M_WRECK + ITEM_HOW || M_LOG != M_WRECK + ITEM_LOG
            ECHO "the menu's messages must be in the order of item"
            ERR
        ENDIF

; the title and the descent: the name, the flag and PRESS FIRE beside it, the boat and the surface, four bands of
; water, the sea bed, "press fire" (the title's, not here) and "fire skips"
Depths  .byte $0E,ACT_COL,$9E,$9A,$98,$96,$94,$F4,$00,$08
LevelCol .byte $CA,$1E,$46              ; easy, normal, hard
WreckCol .byte $9C,$3C,$CC,$6C,$5C,$0A  ; in the order of WRECKS: sea blue, lamplight, weed, violet, pink, grey
ACT_COL = $1E                   ; what the stick or fire does
; Calder's chart: its name, the land in the map's colour, the wreck and its sea
ChartZc .byte $0E,CHART_COL,CHART_COL,CHART_COL,CHART_COL,CHART_COL,CHART_COL,CHART_COL,$1E,$0A

; The band of light adds 2 to a row's colour, so none may end in E: it would
; turn into the darkest of the next hue. tests/test_colours.py checks it.
Water   .byte $AC,$AA,$9A,$98,$98,$96,$96,$94   ; top to bottom: the Kittiwake
        .byte $98,$96,$96,$94,$94,$94,$94,$94   ; the Wick, colder and darker
        .byte $AC,$AC,$AA,$A8,$A8,$A6,$A6,$A6   ; the Plenty, in clear Mediterranean water
        .byte $9C,$9A,$8A,$88,$88,$86,$86,$84   ; the Evensong, deep blue
        .byte $AC,$AC,$AC,$AA,$AA,$A8,$A8,$A6   ; the Dulcie May, bright and shallow
        .byte $9A,$98,$96,$94,$94,$92,$92,$92   ; the last wreck, cold
Hold    .byte $BA,$B8,$B6,$B6,$B4,$B4,$B4,$B4
        .byte $C8,$C6,$C6,$C4,$C4,$C4,$C4,$C4
        .byte $DA,$D8,$D6,$D6,$D4,$D4,$D4,$D4   ; the Plenty's, green with weed
        .byte $86,$84,$84,$82,$82,$82,$82,$82   ; the Evensong's, dark: your lamp is the light
        .byte $C8,$C8,$C6,$C6,$C4,$C4,$C4,$C4   ; the Dulcie May's, green among the black rock
        .byte $06,$04,$04,$02,$02,$02,$02,$02   ; the last wreck's, dark and grey: your lamp is the light
CutCol  .byte $AE,$AA,$9A,$98,$BC,$B8,$B6,$B4   ; the main deck in its blue, the hold in its green
Blood   .byte $48,$46,$46,$44,$44,$42,$42,$42

; in, held, out, rest: calm, then quick
Breath  .byte 48, 16, 56, 90,  26, 6, 34, 10

; step, turn, bump, sting, salvage, spear, splash, up the ladder, down it.
; Their lengths are in the fixed slice (Play)
SfxC    .byte 6, 8, 6, 3, 4, 8, 8, 12, 12
SfxF    .byte 31, 6, 20, 8, 28, 1, 6, 0, 0
SfxV    .byte 5, 2, 9, 9, 6, 8, 9, 6, 6

BubStart .byte 56, 58, 60, 52
BubCol  .byte 2, 3, 9, 8
BubIndex .byte 79-3, 79-2, 79           ; the kernel's index of each piece's lowest row, less the top row
BubLast .byte 0, 1, 0                   ; its rows, less one
BubBits .byte $60,$30, $90,$48, $60,$30        ; bottom, middle, top, each two ways

SiltRow .byte 5, 22, 39, 55
; the current, by the way it runs less the way you face: away from you, to
; your right, at you, to your left. Silt falls a row more, or goes 2 dots across
FlowY   .byte 1, 0, 1, 0
FlowX   .byte 0, 2, 0, -2
FlowWrap .byte 48, 4, 48, 91
; the Evensong's song, a note at a time (AUDC 12)
SongF   .byte 15, 17, 19, 17, 15, 23, 19, 25
SiltX   .byte 26, 70, 40, 58
