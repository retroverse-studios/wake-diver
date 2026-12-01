; Wake Diver, a play test. Go down a line from a boat, walk into the wreck,
; swim its flooded maze, two decks and a ladder between, to a chest and bring it back up the ladder
; you came down: shaded walls, a colour
; for every row, silt, bubbles, breathing, a jellyfish and an eel to time, a
; shark to flee or spear, waiting, and a map of where you have been. It is not
; yet the game's design.
;
; Built on the lab kit (kit/KIT.md): a 3E cartridge of 2K ROM slices with 1K
; RAM banks. The dive is the kit's room 0. Its code is in three slices: the
; controls and rules in the room's own, the drawing and the life round them in
; two more, reached through Far in the fixed slice. tools/views.py draws the
; pictures.

        processor 6502

SLICES          = 16            ; 32K. Each slice is 2K; the last is the kit's fixed slice
SL_MENU         = 0             ; room 0: the controls and the rules
SL_SQUARES      = 1             ; the kit's multiply tables. Nothing multiplies; the kit needs the slice
SL_DATA         = 2             ; the kit's help pages. None; the kit needs the labels
SL_VIEWS        = 3             ; 3 and 4: the view's strips
SL_OVER         = 5             ; 5 and 6: the creatures, the chest, the harpoon, the ladder
SL_MAP          = 7             ; the map before anything is swum
SL_PAINT        = 8             ; code: drawing
SL_LIFE         = 9             ; code: colour, sound, silt and bubbles
SL_DROP         = 10            ; the descent's picture, and the diver on the line
SL_HUD          = 11            ; 11 and 12: the words
SL_MAP2         = 13            ; the hold's map before anything is swum
SL_CUT          = 14            ; the ship cut open, and the diver on the ladder

MAP_BANK        = 2             ; RAM banks 0 and 1 hold the view, 2 the main deck's map and 3 the
                                ; hold's: bit 1 of the bank on screen says the map is up
HOLD            = 20            ; frames of fire that make a hold, not a tap
AIR_FULL        = 255
AIR_LOW         = 64
GONE            = $7F           ; a bubble that is not there
BAR_PARTS       = 5             ; four of the bar, and the spears
SPECKS          = 5             ; of silt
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
U_END           = 170
U_LOOK          = $FE           ; a turn taken: look round, in the next spell (NewView)
TITLE           = $FE           ; desc: the title screen, waiting for fire

; FARCALL slice, routine: call a routine in another slice. Spoils A.
        MAC FARCALL
        lda #<{2}
        sta farp
        lda #>{2}
        sta farp+1
        lda #{1}
        jsr Far
        ENDM

        include "kit_defs.inc"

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
        include "dive.inc"
        ECHO "slice 0, the rules:", [$F800 - *]d, "bytes free"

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
        incbin "map.bin"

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

        org SL_HUD * $800
        rorg $F000
        incbin "hud.bin"        ; two slices

        org SL_MAP2 * $800
        rorg $F000
        incbin "map2.bin"

        org SL_CUT * $800
        rorg $F000
        incbin "cut.bin"

        include "kit_fixed.inc"
