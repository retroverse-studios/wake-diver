; Wake Diver. Choose one of six wrecks, go down a line from a boat, walk into
; her, swim her flooded maze, two decks and a ladder between, to the salvage
; and bring it back up the ladder you came down: shaded walls, a colour for
; every row, silt, bubbles, breathing, creatures to time, flee or spear,
; waiting, and a map of where you have been. docs/decisions.md says what each
; wreck adds.
;
; Built on the lab kit (kit/KIT.md): a 3E cartridge of 2K ROM slices with 1K
; RAM banks. The dive is the kit's room 0. Its code is in three slices: the
; controls and rules in the wreck's own, the drawing and the life round them in
; two more, reached through Far in the fixed slice. Each wreck has its own copy
; of the rules (tools/wreck_rules.py), in its own slice, and the zero page
; variable wreck says which: the fixed slice sends the room's work there.
; tools/views.py draws the pictures.

        processor 6502

SLICES          = 128           ; 256K. Each slice is 2K; the last is the kit's fixed slice
SL_MENU         = 0             ; room 0: the Kittiwake's controls and rules
SL_SQUARES      = 1             ; the kit's multiply tables. Nothing multiplies; the kit needs the slice
SL_DATA         = 2             ; the kit's help pages. None; the kit needs the labels
SL_VIEWS        = 3             ; 3 and 4: the view's strips
SL_OVER         = 5             ; 5 and 6: the creatures, the chest, the harpoon, the ladder
SL_MAP          = 7             ; the map before anything is swum
SL_PAINT        = 8             ; code: drawing
SL_LIFE         = 9             ; code: colour, sound, silt and bubbles
SL_DROP         = 10            ; the descent's picture, and the diver on the line
SL_HUD          = 26            ; 26 to 30: the words. Slices 11 to 13 are empty
SL_CUT          = 14            ; the ship cut open, and the diver on the ladder
SL_MAP2         = 15            ; the Kittiwake's hold's map before anything is swum
SL_WICK         = 16            ; the Wick's controls and rules
SL_WMAP         = 17            ; the Wick's maps, its main deck's
SL_WMAP2        = 18            ; and its hold's
SL_CHART        = 19            ; Calder's chart with each wreck chosen, a slice each: 19 to 24
SL_PLENTY       = 32            ; the Plenty's controls and rules. A wreck's rules are 16 slices apart
SL_PMAP         = 33            ; the Plenty's maps, its main deck's
SL_PMAP2        = 34            ; and its hold's
SL_EVENSONG     = 48            ; the Evensong's controls and rules
SL_EMAP         = 49            ; the Evensong's maps, its main deck's
SL_EMAP2        = 50            ; and its hold's
SL_DULCIE       = 64            ; the Dulcie May's controls and rules
SL_DMAP         = 65            ; the Dulcie May's maps, her main deck's
SL_DMAP2        = 66            ; and her hold's
SL_NONAME       = 80            ; the last wreck's controls and rules
SL_XMAP         = 81            ; her maps, her main deck's
SL_XMAP2        = 82            ; and her hold's
SL_XDOORS       = 83            ; and her doorways (src/doors.inc)

MAP_BANK        = 2             ; RAM banks 0 and 1 hold the view, 2 the main deck's map and 3 the
                                ; hold's: bit 1 of the bank on screen says the map is up
HOLD            = 20            ; frames of fire that make a hold, not a tap
AIR_FULL        = 255
AIR_LOW         = 64
GONE            = $7F           ; a bubble that is not there
BAR_PARTS       = 5             ; four of the bar, and the spears
SPECKS          = 4             ; of silt
EASY            = 0             ; the levels, chosen at the title. What each changes
NORMAL          = 1             ; is in tables with the rules (src/dive.inc)
HARD            = 2
LYING           = $FF           ; spears: the harpoon is still on the deck
REST            = 3             ; turns the shark lies still in its lair after a bite
DEAD            = $FF           ; srest: speared
EEL_DEAD        = $80           ; eel: speared. Otherwise 0 quiet, 1 eyes, 2 out

SFX_STEP        = 1
SFX_TURN        = 2
SFX_BUMP        = 3
SFX_STING       = 4
SFX_GOLD        = 5
SFX_SHOT        = 6
SFX_SPLASH      = 7
SFX_UP          = 8
SFX_DOWN        = 9
SPLASH_LEN      = 36

; The pieces of drawing, in order. A new dive starts at U_DROP, a new view at
; U_CELL. Below U_LOOK, unit is a piece still to draw.
U_DROP          = 0             ; 30: the descent's picture
U_SHOW          = 30            ; show it
U_BASE          = 31            ; 60: the maps as they start, the main deck's and the hold's
U_CELL          = 91            ; the square just reached, onto the map
U_VIEW          = 92            ; 24: half a column of the view each
U_OBJ           = 116           ; 12: three things, four columns each
U_BAR           = 128           ; the air bar
U_WORDS         = 133           ; 3: the words
U_FLIP          = 136           ; show it, once the descent and any climb are over
U_CUT           = 137           ; 24: a climb: the ship cut open, half a column each
U_CBAR          = 161           ; 5: its air bar
U_CWORDS        = 166           ; 3: its words
U_CSHOW         = 169           ; show it, and draw the view of the deck you climb to
U_END           = 170           ; the end of the dive's pieces
U_CHART         = U_LOOK - 30   ; 30: Calder's chart, held fire at the title. Its last sets unit to $FF
U_LOOK          = $FE           ; a turn taken: look round, in the next spell (NewView)
TITLE           = $FE           ; desc: the title screen, waiting for fire
SWITCH          = $FD           ; desc: another wreck chosen at the title, to start at the end of the work
REDRAW          = $FC           ; desc: the title kept on screen while it is drawn for the wreck chosen
SWITCH_TICKS    = 24            ; time the start of another wreck takes (tests/test_dive.py measures it)
DRIFT_TICKS     = 26            ; and a bubble's and a speck's move, with the Evensong's current

; FARCALL slice, routine: call a routine in another slice. Spoils A.
        MAC FARCALL
        lda #<{2}
        sta farp
        lda #>{2}
        sta farp+1
        lda #{1}
        jsr Far
        ENDM

; The kit's parts this cartridge never calls are left out of the fixed slice
; (kit/KIT.md, "Leaving out what a cartridge does not use").
KIT_NO_MULTIPLY = 1
KIT_NO_CELLS    = 1
KIT_NO_DOTS     = 1
KIT_NO_HELP     = 1
; Both of the kit's pictures, and its variable flicker to choose between them
; each frame (kit/KIT.md, "Scanlines, not flicker"). WorkAny sets it from the
; right difficulty switch: B is the shimmer, A the steady picture.
KIT_DISPLAY_SWITCH = 1

        include "kit_defs.inc"
        include "common.inc"    ; the messages' numbers, and sizes every slice uses (tools/views.py)

        org ROOMZP
        include "dive_zp.inc"
ZPEND
        IF ZPEND > $F0
            ECHO "the dive's variables leave under 16 bytes for the stack"
            ERR
        ENDIF

        seg code

        org SL_MENU * $800
        rorg $F000
        include "dive_kittiwake.inc"
        ECHO "slice 0, the Kittiwake's rules:", [$F800 - *]d, "bytes free"

        org SL_SQUARES * $800
        rorg $F000
        include "squares.inc"   ; 2K exactly

        org SL_DATA * $800
        rorg $F000
HelpLo                          ; the kit's HelpStep reads these. Nothing calls it here
HelpHi  .byte 0

        org SL_VIEWS * $800
        rorg $F000
        incbin "views.bin"      ; two slices

        org SL_OVER * $800
        rorg $F000
        incbin "over.bin"       ; two slices

        org SL_MAP * $800
        rorg $F000
        incbin "map_kittiwake_0.bin"

        org SL_PAINT * $800
        rorg $F000
        include "paint.inc"
        ECHO "slice 8, the drawing:", [$F800 - *]d, "bytes free"

        org SL_LIFE * $800
        rorg $F000
        include "life.inc"
        ECHO "slice 9, colour and sound:", [$F800 - *]d, "bytes free"

        org SL_DROP * $800
        rorg $F000
        incbin "drop.bin"

        org (SL_DROP + 1) * $800 ; the words' old slices, 11 to 13
        rorg $F000
        ds 3 * $800, $FF

        org SL_CUT * $800
        rorg $F000
        incbin "cut.bin"

        org SL_MAP2 * $800
        rorg $F000
        incbin "map_kittiwake_1.bin"

        org SL_WICK * $800
        rorg $F000
        include "dive_wick.inc"
        ECHO "slice 16, the Wick's rules:", [$F800 - *]d, "bytes free"

        org SL_WMAP * $800
        rorg $F000
        incbin "map_wick_0.bin"
        incbin "map_wick_1.bin" ; the next slice

        org SL_CHART * $800
        rorg $F000
        incbin "chart_kittiwake.bin"
        incbin "chart_wick.bin" ; the next slices
        incbin "chart_plenty.bin"
        incbin "chart_evensong.bin"
        incbin "chart_dulcie.bin"
        incbin "chart_noname.bin"

; The empty slices, up to the words.
        org (SL_CHART + WRECKS) * $800
        rorg $F000
        ds (SL_HUD - SL_CHART - WRECKS) * $800, $FF

        org SL_HUD * $800
        rorg $F000
        incbin "hud.bin"        ; five slices

; The empty slices, up to the Plenty's.
        org (SL_HUD + 5) * $800
        rorg $F000
        ds (SL_PLENTY - SL_HUD - 5) * $800, $FF

        org SL_PLENTY * $800
        rorg $F000
        include "dive_plenty.inc"
        ECHO "slice 32, the Plenty's rules:", [$F800 - *]d, "bytes free"

        org SL_PMAP * $800
        rorg $F000
        incbin "map_plenty_0.bin"
        incbin "map_plenty_1.bin" ; the next slice

; The empty slices, up to the Evensong's.
        org (SL_PMAP2 + 1) * $800
        rorg $F000
        ds (SL_EVENSONG - SL_PMAP2 - 1) * $800, $FF

        org SL_EVENSONG * $800
        rorg $F000
        include "dive_evensong.inc"
        ECHO "slice 48, the Evensong's rules:", [$F800 - *]d, "bytes free"

        org SL_EMAP * $800
        rorg $F000
        incbin "map_evensong_0.bin"
        incbin "map_evensong_1.bin" ; the next slice

; The empty slices, up to the Dulcie May's.
        org (SL_EMAP2 + 1) * $800
        rorg $F000
        ds (SL_DULCIE - SL_EMAP2 - 1) * $800, $FF

        org SL_DULCIE * $800
        rorg $F000
        include "dive_dulcie.inc"
        ECHO "slice 64, the Dulcie May's rules:", [$F800 - *]d, "bytes free"

        org SL_DMAP * $800
        rorg $F000
        incbin "map_dulcie_0.bin"
        incbin "map_dulcie_1.bin" ; the next slice

; The empty slices, up to the last wreck's.
        org (SL_DMAP2 + 1) * $800
        rorg $F000
        ds (SL_NONAME - SL_DMAP2 - 1) * $800, $FF

        org SL_NONAME * $800
        rorg $F000
        include "dive_noname.inc"
        ECHO "slice 80, the last wreck's rules:", [$F800 - *]d, "bytes free"

        org SL_XMAP * $800
        rorg $F000
        incbin "map_noname_0.bin"
        incbin "map_noname_1.bin" ; the next slice

        org SL_XDOORS * $800
        rorg $F000
        include "doors.inc"
        ECHO "slice 83, the last wreck's doorways:", [$F800 - *]d, "bytes free"

; The empty slices, up to the fixed one.
        org (SL_XDOORS + 1) * $800
        rorg $F000
        ds (SLICES - SL_XDOORS - 2) * $800, $FF

        include "kit_fixed.inc"
