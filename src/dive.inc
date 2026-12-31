; The dive's room: the title, its levels and the descent's clock, the controls, the rules
; and what can be seen. The drawing is in paint.inc; colour, sound and the drifting things are
; in life.inc. tests/test_dive.py has the same rules in Python.

; Every copy starts with these, so the fixed slice can reach the wreck's own
; (InitAny, WorkAny and SwitchWreck in src/cart_fixed.inc).
        jmp DiveInit            ; $F000: power on
        jmp DiveWork            ; $F003: twice a frame
        jmp SwitchIn            ; $F006: this wreck chosen on the title

; Each wreck has its own copy of this file, in its own slice, made by
; tools/wreck_rules.py with the wreck's constants in place of this include:
; DARK is 1 for a wreck the lamp must light, 2 for one whose hold only it
; must, and HUNTER that its shark is the Wick's hunter. JELLY and SHARK say
; which creatures it has, and SHARK2 that a second shark has the jellyfish's
; place. TANK and KNIFE say what lies aboard in the harpoon's place, WEED that
; weed grows on its squares in WeedSq, FLOW that a current runs through it,
; KELP that kelp stands in it, and HERD that sea lions sleep among it. DOORS
; is how many of its doorways lead elsewhere (the last wreck's), FINDS that
; Calder's trail lies in it, and DEPTHS that its depth is chosen each dive.
; M_NEAR0 and the like are the words for what it has.
        include "coretab.inc"   ; the maze (tools/views.py)

; ---------------------------------------------------------------- the room
        SUBROUTINE
DiveInit
        lda #0
        sta front
        lda #1
        sta back
        sta rnd
        sta skill               ; NORMAL
        IF NORMAL != 1
            ECHO "DiveInit starts at level 1"
            ERR
        ENDIF
        ; falls into DiveRestart

        SUBROUTINE
DiveRestart
        lda front               ; off the map first
        and #MAP_BANK
        beq .view
        lda back
        eor #1                  ; the views are banks 0 and 1
        sta front
.view   lda #START_POS
        sta pos
        lda #START_DIR
        sta facing
        lda #JELLY_POS
        sta jpos
    IF JELLY
        lda #JELLY_DIR
        sta jdir
    ENDIF
    IF SHARK2
        lda #LAIR_C
        sta jpos
        lda #LAIR_C_DIR
        sta jdir
    ENDIF
    IF SHARK
        lda #LAIR_A
        sta spos
        lda #LAIR_A_DIR
        sta sdir
    ENDIF
        lda #LYING
        sta spears
        sta desc                ; down the line first
        lda #0
        sta jwait
    IF WEED
        sta weed                ; none until the dive starts (Sow)
        sta weed+1
        ldx #1                  ; to sow. A stays 0 for what follows
        stx sown
    ENDIF
        sta vol
        sta vol+1
        ldx #FRESHEND-FRESH-1
.z      sta FRESH,x
        dex
        bpl .z
        lda #$FF
        sta event
        sta fheld               ; a button still down from before does nothing
    IF HERD
        sta srest               ; the one that roams is asleep, on its lair
    ENDIF
    IF DOORS
        sta wire                ; not wired yet (Rewire)
    ENDIF
    IF KELP
        lda #KELP_ALL           ; all the kelp stands
        sta kelp
      IF HERD
        lda #0
        sta soft
      ENDIF
    ENDIF
        lda SWCHB               ; the lamp as the switch has it
        and #$08
        sta lamp
        lda #AIR_FULL
        sta air
        lda #3                  ; the first breath starts almost at once
        sta bphase
        lda #20
        sta btime
        FARCALL SL_LIFE, LifeInit
        ; falls into Look

; Look: a view is wanted.
Look    lda #U_LOOK
        sta unit
        rts

; SwitchIn: chosen on the title. Start again here, the title kept on screen,
; in its colours, while it is drawn again for this wreck.
        SUBROUTINE
SwitchIn
        jsr DiveRestart
        lda #REDRAW
        sta desc
        rts

; Called twice a frame with the picture off. A = 0 the first time. A turn is
; taken in the first spell and looked at in the second: one has not room for both.
        SUBROUTINE
DiveWork
        tax
        beq .first
        lda unit
        cmp #U_LOOK
        bne .draw
        jsr NewView
        jmp .draw
.first  jsr Controls
        jsr Clock
        FARCALL SL_LIFE, Frame1
        jsr OnLadder
        lda desc
        beq .dive
        lda chart               ; Calder's chart up: nothing moves on it
        cmp #2
        beq .draw
        FARCALL SL_LIFE, Lower  ; the diver on the line
        TIME_LEFT DRIFT_TICKS
        bcc .draw
        bcs .life
.dive   lda unit
        cmp #U_LOOK
        bcc .draw
        lda front
        and #MAP_BANK
        bne .map
        TIME_LEFT DRIFT_TICKS
        bcc .draw
.life   FARCALL SL_LIFE, Drift
        jmp .draw
.map    TIME_LEFT 34
        bcc .draw
        FARCALL SL_PAINT, MapBlink
.draw   FARCALL SL_PAINT, DrawSome
        lda desc
        cmp #SWITCH
        bne .out
        TIME_LEFT SWITCH_TICKS  ; another wreck chosen: when a spell has room for its start,
        bcc .out
        jmp SwitchWreck         ; from the fixed slice, once all else is done
.out    rts

; OnLadder: while a climb is shown, the diver on the ladder.
        SUBROUTINE
OnLadder
        lda climb
        beq .out
        cmp #$FF
        beq .out
        FARCALL SL_PAINT, Climber
.out    rts

; ---------------------------------------------------------------- controls
; A tap of fire waits a turn, or shoots. Fire held shows the map until it is
; let go.
        SUBROUTINE
Controls
        lda btnNew
        and #$01                ; RESET
        bne .again
        lda desc
        beq .dive
        FARCALL SL_TITLE, Lowering      ; the title and the descent, the same for every wreck
        rts
.dive   lda state
        beq .play
        bit btnNew              ; the dive is over: fire goes to the title, on its log
        bpl .none
        lda #ITEM_LOG
        sta item
.again  jmp DiveRestart
.none   rts
.play
    IF WEED
        lda sown                ; the dive starts: the weed grows
        beq .sown
        jsr Sow
.sown
    ENDIF
    IF DOORS
        lda wire                ; the dive starts, its first view drawn: the doorways are wired
        bpl .wired
        lda unit
        cmp #U_LOOK
        bcc .wired
        FARCALL SL_XDOORS, Rewire       ; src/doors.inc
        rts
.wired
    ENDIF
    IF DARK
        lda SWCHB               ; the Colour/B&W switch is the lamp. Not a turn
        and #$08
        cmp lamp
        beq .lit
        ldx front               ; not while the map is up, nor in a climb: later
        cpx #MAP_BANK
        bcs .lit
        ldx climb
        bne .lit
        sta lamp
        ldx #M_LAMP
        cmp #0
        bne .on
        ldx #M_DARK
.on     stx event
        lda #SFX_TURN
        jsr Play
        jmp Look
.lit
    ENDIF
        bit btn                 ; bit 7: fire is down
        bpl .up
        lda fheld
        cmp #HOLD
        bcs .stick
        inc fheld
        lda fheld
        cmp #HOLD
        bne .stick
        lda unit
        cmp #U_LOOK
        bcc .later
        jmp OpenMap
.later  dec fheld               ; a view is half drawn: next frame
        jmp .stick
.up     lda front
        and #MAP_BANK
        beq .tap
        lda #0
        sta fheld
        jmp CloseMap
.tap    lda fheld
        beq .stick
        cmp #HOLD
        bcs .let
        lda pend
        ora #1                  ; a tap: wait
        sta pend
.let    lda #0
        sta fheld
.stick  lda front
        and #MAP_BANK
        ora mark
        bne .out                ; the map is up, or your mark not yet off it
        lda joyNew
        and #$F0
        ora pend
        sta pend
        lda unit
        cmp #U_LOOK
        bcc .out                ; still drawing: the push waits
        lda pend
        beq .out
        ldx #0
        stx pend
        asl
        bcs .right
        asl
        bcs .left
        asl
        bcs .back
        asl
        bcs .ahead
        jmp Tap
.ahead  ldx facing
        bpl .go
.back   lda facing
        eor #2
        tax
.go     stx way                 ; for the log (src/log.inc)
        lda pos
        clc
        adc StepT,x
        tax
        jsr Solid
        bne .bump
    IF WEED
        jsr Weedy
        bne .tangle
    ENDIF
    IF KELP
        jsr Blocked
        bne .stopped
    ENDIF
        txa
        jmp Move
.bump   lda #M_BUMP
.said   sta event
        lda #SFX_BUMP
        jsr Play
    IF HERD
        jsr Noise               ; a bump is noise
    ENDIF
        jmp Look
    IF WEED
.tangle lda #M_TANGLE           ; weed holds you as the hull does
        bne .said
    ENDIF
    IF KELP
.stopped
      IF HERD
        cmp #K_WEED
        beq .kelpy
        lda #M_AWAKE            ; a sea lion in the way
        bne .said
.kelpy
      ENDIF
        lda #M_TANGLE           ; kelp holds you as the hull does
        bne .said
    ENDIF
.right  lda facing
        clc
        adc #1
        bne .turn
.left   lda facing
        clc
        adc #3
.turn   and #3
        sta facing
        lda #$FF
        sta event
        lda #SFX_TURN
        jsr Play
        jmp Look
.out    rts

        SUBROUTINE
OpenMap lda pos                 ; the map of your deck
        asl
        lda #MAP_BANK
        adc #0
        sta front
        lda #0
        sta pend
        lda #1
        sta barpart             ; the map's air bar is out of date
        lda #SFX_TURN
        jmp Play

        SUBROUTINE
CloseMap
        lda back
        eor #1
        sta front
        lda #1
        sta barpart
        rts


; ---------------------------------------------------------------- the rules
; Solid: is square X hull? Roam: is it closed to the shark? Z clear if so.
; Both keep X and Y.
        SUBROUTINE
Solid   jsr Which
        lda Maze,y              ; a bit a square
        bcs .both
Roam    jsr Which
        lda Sea,y
.both   ldy t0
        and mb
        rts

; Which: the byte and the bit of square X in a table of one bit a square: Y the
; byte, mb the bit, the old Y in t0. Carry set.
Which   sty t0
        txa
        and #7
        tay
        lda BitMask,y
        sta mb
        txa
        lsr
        lsr
        lsr
        tay
        sec
        rts

; Move: swim to square A, if nothing is in it. Then the creatures have their
; turn, then what is found there.
        SUBROUTINE
Move
    IF JELLY
        cmp jpos
        bne .shark
        jsr Sting               ; it is in the way
        jmp Look
.shark
    ENDIF
    IF SHARK2
        cmp jpos                ; the second shark
        bne .first
        ldx jwait
        bmi .first              ; speared
        jsr Swap2
        ldx #2
        stx t1
        jsr Bite
        jsr Swap2
        jmp Look
.first
    ENDIF
    IF SHARK
        cmp spos
        bne .eel
        ldx srest
        bmi .eel                ; speared
      IF SHARK2
        ldx #0
        stx t1
      ENDIF
        jsr Bite
        jmp Look
.eel
    ENDIF
        cmp #EEL_POS
        bne .free
        ldx eel
        cpx #2
        bne .free
        ldx #0
        stx eel
        inc biteel
        jsr Hurt
        jmp Look
    IF FLOW
.free   ldy #0
        tax
        sec
        sbc pos
        cmp #UPSTREAM           ; against the current while it flows: harder
        bne .with
        bit tide
        bmi .with
        iny
.with   txa
        sta pos
        lda #$FF
        sta event
        lda #SFX_STEP
        jsr Play                ; keeps Y
        tya                     ; heavy salvage: each step costs double
        sec
        adc got
    ELSE
.free
      IF DOORS
        tax                     ; a doorway that leads elsewhere (src/doors.inc)
        FARCALL SL_XDOORS, DoorTo
        txa
      ENDIF
        sta pos
        lda #$FF
        sta event
        lda #SFX_STEP
        jsr Play
        lda got                 ; heavy salvage: each step costs double
        clc
        adc #1
    ENDIF
        jsr SpendAir
    IF HERD
        jsr Soft
    ENDIF
        jsr Creatures
        lda pos                 ; the ladder: climb it, to the other deck
        cmp #LADDER_D
        beq .climb
        cmp #LADDER_U
        bne .found
.climb  eor #$80
        sta pos
        ldx #M_INTO
        lda #SFX_DOWN
        bit pos
        bmi .went
        ldx #M_ONTO
        lda #SFX_UP
.went   stx event
        jsr Play
        lda #$FF                ; show it
        sta climb
        jmp Look
.found  lda spears
        bpl .nothing            ; the harpoon is taken
        lda pos
        cmp #HARP_POS
        bne .nothing
        ldx skill
        IF TANK                 ; the Wick's: a spare tank, and no spears
        lda TankT,x
        clc
        adc air
        bcc .fill
        lda #AIR_FULL
.fill   sta air
        inc woketank
        lda #0
        ELSE
        IF KNIFE                ; the Plenty's: a knife, and no spears
        lda #0
        ELSE
        lda SpearsT,x
        ENDIF
        ENDIF
        sta spears
        lda #1
        sta barpart
        lda #M_ITEM
        sta event
        lda #SFX_GOLD
        jsr Play
.nothing
    IF FINDS
        lda pos                 ; Calder's lamp or slate: 1 or 2 in trail, taken
        ldx #1
        cmp #LAMP_POS
        beq .find
        inx
        cmp #SLATE_POS
        bne .looked
.find   txa
        and trail
        bne .looked
        txa
        ora trail
        sta trail
        lda FindT-1,x
        sta event
        lda #SFX_GOLD
        jsr Play
        jmp Look
.looked
    ENDIF
        lda got
        bne .home
        lda pos
        cmp #CHEST_POS
        bne .view
        lda #1
        sta got
        lda #M_SALVAGE
        sta event
        lda #SFX_GOLD
        jsr Play
        jmp Look
.home   lda pos
        cmp #START_POS
        bne .view
        lda state
        bne .view               ; the air went with this step
        lda #2
        sta state
.view   jmp Look

; Tap: with a spear, shoot the first shark, or eel with its head up, up to three
; squares straight ahead. The hull and the jellyfish stop it. With the knife,
; cut the weed ahead. Otherwise hold still for a turn. Each costs air.
        SUBROUTINE
Tap     dec way                 ; $FE: for the log
    IF WEED
        lda spears
        bmi .wait               ; the knife is still on the deck
        ldx facing
        lda pos
        clc
        adc StepT,x
        tax
        jsr Weedy
        beq .wait
        inc hitcut
        ldy t2                  ; cut: its spot is open water again
        jsr Flip
        lda #M_CUT
        sta event
        lda #SFX_SHOT
        jsr Play
        ldx skill
        lda CutT,x
        bne .spend              ; always
    ENDIF
    IF KELP
        lda spears
        bmi .wait               ; the knife is still on the deck
        ldx facing
        lda pos
        clc
        adc StepT,x
        tax
        jsr Blocked
        beq .wait
      IF HERD
        cmp #K_WEED
        bne .wait               ; a sea lion: the knife is not for it
      ENDIF
        inc hitcut
        ldy t2                  ; cut: the kelp is gone
        lda KelpBit,y
        eor kelp
        sta kelp
        lda #M_CUT
        sta event
        lda #SFX_SHOT
        jsr Play
      IF HERD
        jsr Noise               ; cutting is noise
      ENDIF
        ldx skill
        lda CutT,x
        bne .spend              ; always
    ENDIF
    IF !KNIFE && !TANK
        lda spears
        beq .wait
        bmi .wait
        lda pos
        sta t2
        lda #3
        sta t3
        ldy facing
.along  lda t2
        clc
        adc StepT,y
        sta t2
        tax
        jsr Solid
        bne .wait
    IF JELLY
        cpx jpos
        beq .wait
    ENDIF
    IF SHARK2
        cpx jpos                ; the second shark
        bne .one
        lda jwait
        bmi .one
        lda #DEAD
        sta jwait
        bne .hit
.one
    ENDIF
        cpx spos
        bne .eel
        lda srest
        bmi .eel
        lda #DEAD
        sta srest
        bne .hit
.eel    cpx #EEL_POS
        bne .next
        lda eel
        beq .next               ; only its hole
        bmi .next
        lda #EEL_DEAD
        sta eel
        bne .hit
.next   dec t3
        bne .along
    ENDIF
.wait
    IF HERD
        lda #0                  ; a pause: the next step may be quick
        sta soft
    ENDIF
        lda #M_WAIT
        sta event
    IF !KNIFE && !TANK
        bne .spent
.hit    dec spears
        lda #M_HIT
        sta event
        lda #SFX_SHOT
        jsr Play
    ENDIF
.spent  lda #1
.spend  jsr SpendAir
        jsr Creatures
        jmp Look

; Creatures: their turn, after yours.
        SUBROUTINE
Creatures
    IF JELLY
        jsr Jelly
    ENDIF
    IF SHARK
      IF SHARK2
        lda #0                  ; the first shark's lairs
        sta t1
      ENDIF
        jsr Shark
    ENDIF
    IF SHARK2
        jsr Shark2
    ENDIF
    IF WEED
        jsr Sway
    ENDIF
    IF FLOW
        jsr Tide
    ENDIF
    IF HERD
        jsr Herd
    ENDIF
        ; falls into Eel

; The eel: quiet, then eyes in its hole, then out of it. It bites whoever is in
; its square as it comes out.
Eel     ldx eel
        bmi .out
        inx
        cpx #3
        bcc .set
        ldx #0
.set    stx eel
        cpx #2
        bne .out
        lda pos
        cmp #EEL_POS
        bne .out
        lda #0
        sta eel
        inc biteel
        jmp Hurt
.out    rts

    IF JELLY
; The jellyfish moves every second turn, to and fro. It will not share your
; square: it stings, and drifts back the way it came.
        SUBROUTINE
Jelly   lda jwait
        eor #1
        sta jwait
        bne .out
        lda jpos
        clc
        adc jdir
        tax
        jsr Solid
        beq .clear
        lda #0                  ; the hull: turn round
        sec
        sbc jdir
        sta jdir
        clc
        adc jpos
        tax
        jsr Solid
        bne .out
.clear  cpx pos
        bne .go
        lda #0
        sec
        sbc jdir
        sta jdir
        jmp Sting
.go     stx jpos
.out    rts
    ENDIF

    IF SHARK
; The shark moves every turn. If it sees you down a straight run of its water it
; comes; otherwise it goes round, taking the right hand way first. It keeps to
; its water.
        SUBROUTINE
Shark   lda srest
        beq .awake
        bmi .out
        dec srest
.out    rts
.awake
    IF DARK
      IF SHARK2
        lda t1                  ; the second shark sees you lit or not
        bne .sees
      ENDIF
        lda lamp                ; the hunter sees only your light
        beq .round
.sees
    ENDIF
        ldy #1                  ; the way to you, if you are in line: east
        lda spos
        eor pos
        and #$F0
        bne .column
        lda pos
        cmp spos
        bcs .look
        ldy #3                  ; west
        bne .look
.column lda spos
        eor pos
        and #$0F
        bne .round
        ldy #2                  ; south
        lda pos
        cmp spos
        bcs .look
        ldy #0                  ; north
.look   lda spos
        sta t2
        ldx skill
        lda SightT,x
        sta t3
.ray    lda t2
        clc
        adc StepT,y
        sta t2
        tax
        jsr Roam
        bne .round
        cpx pos
        beq .go                 ; Y the way
        dec t3
        bne .ray
.round
        lda #3
        sta t3
.try    ldy t3                  ; right, ahead, left, back
        lda Turns,y
        clc
        adc sdir
        and #3
        tay
        lda spos
        clc
        adc StepT,y
        tax
        jsr Roam
        beq .go
        dec t3
        bpl .try
        rts
.go     sty sdir
        lda spos
        clc
        adc StepT,y
        cmp pos
        beq Bite
        sta spos
        rts

; Bite: the shark's. It swims off to the lair farther from you and lies still.
; With two sharks, t1 says whose lairs: 0 the first's, 2 the second's.
        SUBROUTINE
Bite
    IF SHARK2
        ldx t1
        lda pos
        cmp LairRowT,x
        bcs .near               ; below its split: its first lair
        inx
.near   lda LairT,x
        ldy LairDirT,x
        tax
    ELSE
        ldx #LAIR_B
        ldy #LAIR_B_DIR
        lda pos
        cmp #LAIR_ROW
        bcc .there
        ldx #LAIR_A
        ldy #LAIR_A_DIR
    ENDIF
.there  stx spos
        inc bitten
        sty sdir
        lda #REST
        sta srest
    IF HERD
        lda rnd                 ; a sea lion barges you round, to face any way
        and #3
        sta facing
        lda #M_BARGE
        jmp HurtA
    ENDIF
        ; falls into Hurt
    ENDIF

; Hurt: bitten. HurtA: hurt, with message A.
        SUBROUTINE
Hurt    lda #M_BITE
HurtA   sta event
        lda #48
        sta stung
        lda #SFX_STING
        jsr Play
        ldx skill
        lda HurtT,x
        bne SpendAir

    IF JELLY
        SUBROUTINE
Sting   inc hitcut
        lda #0
        sta jwait               ; it rests for a turn
        lda #M_STUNG
        bne HurtA
    ENDIF

; SpendAir: use A of the air.
        SUBROUTINE
SpendAir
        sta t1
        lda air
        sec
        sbc t1
        beq .out
        bcs .some
.out    lda #1
        sta state
        lda #0
.some   sta air
        lda #1
        sta barpart
        rts

    IF WEED
; Rnd: the next random number, in A.
        SUBROUTINE
Rnd     lsr rnd
        bcc .r
        lda rnd
        eor #$B8
        sta rnd
.r      lda rnd
        rts
    ENDIF

    IF WEED
; Weedy: is square X grown weed? Z clear if so, and its spot in t2. Keeps X
; and Y. WeedOf has 1 + each square's spot, 0 where no weed grows, and WeedSq
; the square of each spot (tools/views.py). Grown: the same, with A = WeedOf,x
; and not 0.
        SUBROUTINE
Weedy   lda WeedOf,x
        bne Grown
        rts
Grown   sty t0
        tay
        dey
        sty t2
        lda WLo,y
        and weed
        sta mb
        lda WHi,y
        and weed+1
        ldy t0
        ora mb
        rts

; Flip: grow the weed on spot Y, or cut or wither it.
Flip    lda weed
        eor WLo,y
        sta weed
        lda weed+1
        eor WHi,y
        sta weed+1
        rts

; Sow: as the dive starts, weed grows on a random set of its squares: a
; quarter, a third or a half of them, by level. The first view is drawn
; before this, and no weed can be seen in it (tools/views.py checks).
        SUBROUTINE
Sow     lda #0
        sta sown
        ldy #15
.spot   jsr Rnd
        ldx skill
        cmp GrowT,x             ; carry clear: it grows
        rol weed
        rol weed+1
        dey
        bpl .spot
        lda weed
        eor #$FF
        sta weed
        lda weed+1
        eor #$FF
        sta weed+1
        rts

; Sway: with the current running, the left difficulty switch at A, every few
; turns one spot chosen at random may grow or wither, so that over time about
; as many are grown as Sow grew. Never onto you.
        SUBROUTINE
Sway    bit SWCHB               ; bit 6: the left difficulty switch at A
        bvc .out
        inc sway
        ldx skill
        lda sway
        cmp SwayT,x
        bcc .out
        lda #0
        sta sway
        jsr Rnd
        and #15
        tay                     ; the spot
        lda WeedSq,y
        beq .out
        cmp pos
        beq .out
        lda rnd
        lsr
        lsr
        lsr
        lsr
        cmp ChanceT,x           ; carry clear: it should be grown
        lda WLo,y
        and weed
        sta t1
        lda WHi,y
        and weed+1
        ora t1
        beq .open
        bcc .out                ; grown, and stays so
        bcs Flip
.open   bcc Flip
.out    rts
    ENDIF

    IF FLOW
; Tide: the current flows for some turns, and then a lull for some: bit 7 of
; tide set. While it flows the ship sings over every other sound (Sound,
; src/life.inc), the silt streams with it, and swimming against it costs more.
        SUBROUTINE
Tide    ldx skill
        inc tide
        lda tide
        and #$7F
        bit tide
        bmi .lull
        cmp FlowT,x
        bcc .out
        lda #$80                ; it slackens
        sta tide
        rts
.lull   cmp LullT,x
        bcc .out
        lda #0                  ; it flows again
        sta tide
.out    rts
    ENDIF

    IF SHARK2
; Shark2: the second shark's turn, by the first's rules: swapped into the
; first's place for it, and back.
        SUBROUTINE
Shark2  jsr Swap2
        lda #2
        sta t1
        jsr Shark
Swap2   lda spos
        ldx jpos
        sta jpos
        stx spos
        lda sdir
        ldx jdir
        sta jdir
        stx sdir
        lda srest
        ldx jwait
        sta jwait
        stx srest
        rts
    ENDIF

    IF KELP
; Blocked: does kelp or a sea lion fill square X? Z clear if so, and A the
; overlay it shows as; for kelp, its number in t2. Keeps X and Y. Block marks
; their squares; the one that roams fills its lair only while the herd sleeps.
        SUBROUTINE
Blocked
      IF HERD
        jsr Which
        lda Block,y
        and mb
        beq .open
      ELSE
        sty t0                  ; only kelp: look for it
      ENDIF
        ldy #KELPS-1
.k      txa
        cmp KelpSq,y
        beq .kelp
        dey
        bpl .k
      IF HERD
        cpx #LAIR_A
        bne .lion
        lda herd
        bne .open               ; up and away from its lair
.lion   lda #K_SLEEPS
        ldy herd
        beq .said
        lda #K_WAKES
        bne .said
      ELSE
        bmi .open               ; not kelp
      ENDIF
.kelp   sty t2
        lda KelpBit,y
        and kelp
        beq .open
        lda #K_WEED
.said   ldy t0
        ora #0
        rts
.open   ldy t0
        lda #0
        rts
    ENDIF

    IF HERD

; Noise, made where you are: in the hush round a sleeper (Hush), it wakes
; them all, or keeps them up for longer.
        SUBROUTINE
Noise   ldx pos
        jsr Which
        lda Hush,y
        ldy t0
        and mb
        beq .out
        lda herd
        bne .up
        inc woketank
        lda #M_WOKE
        sta event
        lda #0                  ; the one that roams is up
        sta srest
.up     ldx skill
        lda QuietT,x
        sta herd
.out    rts

; Soft: a step into the hush straight after another is noise. A wait between
; them is not.
        SUBROUTINE
Soft    ldx pos
        jsr Which
        lda Hush,y
        ldy t0
        and mb
        beq .loud
        lda soft
        bne Noise
        inc soft
        rts
.loud   lda #0
        sta soft
        rts

; Herd: while they are up, a turn of quiet nearer settling. Settled, the one
; that roams is back asleep on its lair, unless you are on it.
        SUBROUTINE
Herd    lda herd
        beq .out
        dec herd
        bne .out
        lda pos
        cmp #LAIR_A
        beq .stay
        lda #LAIR_A
        sta spos
        lda #LAIR_A_DIR
        sta sdir
        lda #$FF
        sta srest
        lda #M_SETTLE
        sta event
.out    rts
.stay   inc herd                ; not onto you: a turn more
        rts
    ENDIF

; Air also goes with time, with the map open too. Not on the way down.
        SUBROUTINE
Clock   lda state
        ora desc
        bne .out
        inc airtick
    IF DEPTHS
        lda skill               ; this dive's depth's pace
        clc
        adc deep
        tax
        lda airtick
        cmp DepthTime,x
    ELSE
        lda airtick
        ldx skill
        cmp TimeT,x
    ENDIF
        bcc .out
        lda #0
        sta airtick
        lda #1
        jsr SpendAir
        lda state
        beq .out
        lda front
        and #MAP_BANK
        beq .view
        jsr CloseMap
.view   jmp Look             ; to say so
.out    rts

; ---------------------------------------------------------------- the view
; NewView: note the hull round this square for the map, look along facing, and
; start drawing. t1 is the square being looked into.
        SUBROUTINE
NewView lda #0
        sta walls
        ldy #3
.round  lda pos
        clc
        adc StepT,y
        tax
        jsr Solid
        beq .water
        lda walls
        ora BitLo,y
        sta walls
.water  dey
        bpl .round
; where each thing to be seen is: the jellyfish, shark, eel, chest, harpoon
; and hatch. The seventh, the ladder on your deck, is looked for as it goes
    IF JELLY
        lda jpos
    ELSE
      IF SHARK2
        lda jpos                ; the second shark, unless speared
        ldx jwait
        bpl .j
      ENDIF
      IF FINDS
        ldx #0                  ; in the hold Calder's slate, till it is taken
        bit pos
        bpl .j1
        lda trail
        and #2
        bne .j1
        ldx #SLATE_POS
.j1     txa                     ; on the main deck, weed from the look ahead
      ELSE
        lda #0                  ; or weed, from the look ahead, takes the jellyfish's place
      ENDIF
    ENDIF
.j      sta where
    IF SHARK
        lda spos
        ldx srest
        bpl .s
    ENDIF
        lda #0
.s      sta where+1
        lda #EEL_POS
        ldx eel
        bpl .e
        lda #0
.e      sta where+2
    IF FINDS
        bit pos                 ; on the main deck Calder's lamp, till it is taken
        bmi .tank
        lda trail
        lsr
        lda #LAMP_POS
        bcc .c
        lda #0
        beq .c                  ; always
.tank
    ENDIF
        lda #CHEST_POS
        ldx got
        beq .c
        lda #0
.c      sta where+3
        lda #HARP_POS
        ldx spears
        bmi .h
        lda #0
.h      sta where+4
        lda #START_POS
        sta where+5
        lda pos
        sta t1
        lda #0
        ldx #6
.clear  sta seen,x
        dex
        bpl .clear
        sta vopen
        sta vopen+1
        tay                     ; squares ahead
.next   tya
        beq .sides
    IF DARK
      IF DARK == 2
        bit pos                 ; only the hold is dark
        bpl .lit
      ENDIF
        ldx lamp                ; out of the lamp's reach only the hunter is seen, by its own light
        beq .far
        cpy #2
        bcs .far
.lit
    ENDIF
        ldx #5
.here   lda where,x
        cmp t1
        bne .not
        sty seen,x
.not    dex
    IF JELLY || SHARK
        bpl .here
    ELSE
        cpx #2                  ; no jellyfish or shark to look for
        bcs .here
    ENDIF
        lda t1                  ; the ladder: the square of it on this deck
        and #$7F
        cmp #LADDER_D
        bne .sides
        sty seen+6
    IF DARK
        jmp .sides
.far    lda where+1
        cmp t1
        bne .sides
        sty seen+1
    ENDIF
.sides  ldx #1                  ; the squares to the right (1) and left (0)
.side   stx t3
        lda SideTurn,x
        clc
        adc facing
        and #3
        tax
        lda t1
        clc
        adc StepT,x
        tax
        jsr Solid
        bne .shut
        ldx t3
        lda vopen,x
        ora BitLo,y
        sta vopen,x
.shut   ldx t3
        dex
        bpl .side
        ldx facing
        lda t1
        clc
        adc StepT,x
        tax
    IF KELP
      IF HERD
        jsr Which               ; Solid and Blocked at once, as quick as can be
        lda Maze,y
        and mb
        bne .hull
        lda Block,y
        ldy t0
        and mb
        beq .through
      ELSE
        jsr Solid
        bne .wall
        cpx #KELP_A             ; two kelp, and nothing else that blocks
        beq .kelpy
        cpx #KELP_B
        bne .through
.kelpy
      ENDIF
        jsr Blocked
        beq .through
        iny                     ; kelp or a sea lion in the next square: seen there, its
        cpy #4                  ; sides shut, nothing past it. Further off it is not seen
        beq .wall
        sty seen
        sta where               ; what it is, for the overlay
        bne .wall               ; always
      IF HERD
.hull   ldy t0
        jmp .wall
      ENDIF
    ELSE
        jsr Solid
        bne .wall
    ENDIF
    IF WEED
        lda WeedOf,x            ; Weedy, quicker: this is the slowest look
        beq .through
        jsr Grown
        beq .through
        iny                     ; weed in the next square: seen there, its sides shut,
        cpy #4                  ; nothing past it. Further off it is not seen
        beq .wall
        sty seen
        bne .wall               ; always
    ENDIF
.through
        stx t1
        iny
        cpy #4
    IF FINDS
        beq .wall               ; the last wreck's look is too long to branch round
        jmp .next
    ELSE
        bne .next
    ENDIF
.wall   tya                     ; and how far the lamp lights, * 16
    IF DARK
      IF DARK == 2
        bit pos
        bpl .bright
      ENDIF
        ldx lamp
        beq .unlit
        ora #$20
.unlit
      IF DARK == 2
        jmp .reach
.bright ora #$40
.reach
      ENDIF
    ELSE
        ora #$40
    ENDIF
        sta vfront
; what lies over it: the nearest three things, into places 2 down to 0, so that
; the farthest is laid first
        lda #$FF
        sta objk
        sta objk+1
        sta objk+2
        ldx #2                  ; the place
        ldy #1                  ; this distance
.dist   sty t1
        ldy #0                  ; this thing
.thing  lda seen,y
        cmp t1
        bne .other
        lda KindOf,y
    IF KELP
        cpy #0
        bne .notz
      IF FINDS
        bit where               ; Calder's slate: its square, in the hold
        bmi .kind
      ENDIF
        lda where               ; kelp, or a sea lion asleep or up
        bne .kind               ; always
.notz
    ENDIF
    IF FINDS
        cpy #3
        bne .notl
        bit pos                 ; the hold: her tank
        bmi .kind
        lda #K_LAMP             ; the main deck: her lamp
        bne .kind
.notl
    ENDIF
        cpy #2
        bne .notel
        clc
        adc eel                 ; the hole, eyes, or out
        bcc .kind               ; always
.notel  cpy #6
        bne .kind
        bit pos
        bpl .kind
        lda #K_UP               ; in the hold the ladder goes up
.kind   sta t3
        asl                     ; kind * 3 + distance - 1
        adc t3
        adc t1
        sec
        sbc #1
        sta objk,x
        dex
        bmi .full
.other  iny
        cpy #7
        bne .thing
        ldy t1
        iny
        cpy #4
        bne .dist
.full
; the message
        ldx #0                  ; danger
        lda state
        beq .alive
        cmp #1
        bne .won
        inx                     ; no air: red
        lda #M_OUT
        jmp .set
.won
    IF FINDS
        ldy trail               ; aboard: the ending, by what of her trail you found
        lda EndT,y
    ELSE
        lda #M_WIN
    ENDIF
        jmp .set
.quiet  lda #M_CALM              ; nothing to say: how the air is
        ldy air
        bmi .said
        cpy #AIR_LOW
        lda #M_LOW               ; or the next, M_HALF, with the carry
        adc #0
.said   jmp .set
.alive
    IF JELLY || SHARK2
        lda seen                ; the jellyfish or the shark next to you
        cmp #1
        beq .red
    ENDIF
    IF SHARK
        lda seen+1
        cmp #1
        beq .red
    ENDIF
        lda seen+2              ; or the eel, out
        cmp #1
        bne .calm
        lda eel
        cmp #2
        bne .calm
.red    inx
.calm   lda event
        bmi .look
        cmp #M_WAIT
    IF HERD
        beq .waited             ; the sea lions' words leave .set out of reach
        jmp .set
.waited
    ELSE
        bne .set
    ENDIF
        lda seen
        ora seen+1
        ora seen+2
        bne .look               ; what is ahead says more
        lda #M_WAIT
        bne .set
.look   lda seen+1
        beq .noshark
        cmp #1
        bne .fin
        lda #M_NEAR1
        bne .set
.fin    lda #M_FAR1
        bne .set
.noshark
        lda seen+2
        beq .noeel
        lda eel
        clc
        adc #M_HOLE             ; hole, eyes, out
        bne .set
.noeel  lda seen
        beq .nojelly
    IF FINDS
        bit pos                 ; in the hold, it is Calder's slate
        bpl .notslate
        lda #M_SLATE
        bne .said
.notslate
    ENDIF
    IF HERD
        lda where
        cmp #K_WEED
        beq .kelp
        lda #M_SLEEPS           ; a sea lion asleep, or up
        ldy herd
        beq .set
        lda #M_AWAKE
        bne .set
.kelp   lda seen
    ENDIF
        cmp #1
        bne .moves
        lda #M_NEAR0
        bne .set
.moves  lda #M_FAR0
        bne .set
.nojelly
        lda seen+3
        beq .nochest
        lda #M_GLINT
        bne .set
.nochest
        lda seen+4
        beq .nometal
        lda #M_METAL
        bne .set
.nometal
        lda got
        beq .ladder
        lda seen+5
        beq .ladder
        lda #M_HATCH
        bne .set
.ladder lda seen+6
        beq .noladder
        lda #M_DOWN
        bit pos
        bpl .set
        lda #M_UP
        bne .set
.noladder
        lda got
        beq .empty
        lda #M_BACK
        bne .set
.empty  lda #M_START
        ldy pos
        cpy #START_POS
        beq .set
        jmp .quiet
.set    sta vmsg
        txa                     ; danger into bit 7
        lsr
        bcc .safe
        lda vmsg
        ora #$80
        sta vmsg
.safe   lda #U_CELL
        ldx desc
        beq .climb
        lda #U_DROP             ; a new dive: the descent's picture comes first
        bne .draw
.climb  ldx climb
        inx
        bne .draw
        lda #U_CUT              ; a climb: the ship cut open comes first
.draw   sta unit
        rts

        IF M_EYES != M_HOLE + 1 || M_EEL != M_HOLE + 2
            ECHO "the eel's messages must be in the order of its states"
            ERR
        ENDIF

; ---------------------------------------------------------------- tables
StepT   .byte $F0, $01, $10, $FF        ; north, east, south, west
BitLo   .byte 1, 2, 4, 8
SideTurn .byte 3, 1                     ; left, right
Turns   .byte 2, 3, 0, 1                ; the shark's choices, read backwards: right, ahead, left, back
; KindOf, the overlay of each thing seen, and K_UP, the ladder seen from the
; hold, are the wreck's own, with its squares (tools/views.py)
; what each level changes: easy, normal, hard
HurtT   .byte 24, 40, 60                ; air a sting or a bite takes
SpearsT .byte 3, 3, 2                   ; with the harpoon
        IF TANK
TankT   .byte TANK_E, TANK_N, TANK_H    ; air the spare tank gives
        ENDIF
SightT  .byte 3, 6, 6                   ; squares the shark sees along its water
TimeT   .byte TIME_E, TIME_N, TIME_H        ; frames for each 1 of air time takes: less, deeper
        IF SHARK2
LairT   .byte LAIR_A, LAIR_B, LAIR_C, LAIR_D    ; each shark's lairs: the first's, the second's
LairDirT .byte LAIR_A_DIR, LAIR_B_DIR, LAIR_C_DIR, LAIR_D_DIR
LairRowT .byte LAIR_ROW, 0, LAIR_ROW2
        ENDIF
        IF HERD
QuietT  .byte 4, 6, 8                   ; quiet turns before the herd settles
        ENDIF
        IF KELP
KelpBit .byte 1, 2, 4, 8, 16, 32, 64, 128
CutT    .byte 3, 4, 6                   ; air a cut takes
        ENDIF
        IF FINDS
FindT   .byte M_HERLAMP, M_HERSLATE     ; Calder's lamp and slate, found
EndT    .byte M_END0, M_END1, M_END1, M_END2    ; aboard with her tank, and none, one or both of them
        ENDIF
        IF FLOW
FlowT   .byte 6, 7, 8                   ; turns the current flows
LullT   .byte 4, 3, 2                   ; and turns it slackens
        ENDIF
        IF WEED
GrowT   .byte 64, 85, 128               ; of 256: the share of the spots Sow grows
ChanceT .byte 4, 5, 8                   ; of 16: the same, for Sway
SwayT   .byte 6, 4, 3                   ; turns between the current's moves
CutT    .byte 3, 4, 6                   ; air a cut takes
WLo     .byte 1, 2, 4, 8, 16, 32, 64, 128, 0, 0, 0, 0, 0, 0, 0, 0       ; each spot's bit in weed
WHi     .byte 0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 4, 8, 16, 32, 64, 128       ; and in weed+1
        ENDIF
