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

SLICES          = 32            ; 64K. Each slice is 2K; the last is the kit's fixed slice
WRECK_STEP      = 4             ; a wreck's rules are this many slices apart, and its two maps are in
                                ; the slice after its rules. The code shifts by it, so it stays 4
SL_MENU         = 0             ; room 0: the Kittiwake's controls and rules. Its maps are in 1
SL_VIEWS        = 2             ; 2 and 3: the view's strips, and after them in 3:
SL_TITLE        = 3             ; code: the title's menu, and the way down
SL_LOG          = 3             ; code: the log of the dive
SL_WICK         = 4             ; the Wick's controls and rules
SL_OVER         = 6             ; 6 and 7: the creatures, the chest, the harpoon, the ladder, the bar's ends
SL_PLENTY       = 8             ; the Plenty's controls and rules
SL_PAINT        = 10            ; code: drawing
SL_LIFE         = 11            ; code: colour, sound, silt and bubbles
SL_EVENSONG     = 12            ; the Evensong's controls and rules
SL_DROP         = 14            ; the descent's picture, and the diver on the line
SL_CUT          = 15            ; the ship cut open, and the diver on the ladder
SL_DULCIE       = 16            ; the Dulcie May's controls and rules
SL_NONAME       = 20            ; the last wreck's controls and rules
SL_XDOORS       = 27            ; and her doorways (src/doors.inc)
SL_HOW          = 18            ; room 1: how to play, and the manual's QR code
SL_CODE         = 19            ; room 2: the last dive's log as a QR code,
SL_MESS         = 27            ; and what makes its message, after the doorways
SL_HUD          = 22            ; 22 to 27: the words, the last few before the doorways
SL_CHART        = 28            ; 28 to 30: Calder's chart with each wreck chosen, two to a slice
SECOND          = $04           ; the high byte of how far into its slice a second picture starts

MAP_BANK        = 2             ; RAM banks 0 and 1 hold the view, 2 the main deck's map and 3 the
                                ; hold's: bit 1 of the bank on screen says the map is up
RAM_LOG         = 4             ; the log of the dive (src/log.inc)
RAM_QR          = 5             ; and its QR code's message
RAM_KEPT        = 6             ; 6 and 7: the squares swum in each wreck (src/kept.inc)
ROOM_HOW        = 1
ROOM_LOG        = 2
ITEM_HOW        = 4             ; the title's menu: how to play, and the last dive's log
ITEM_LOG        = 5
OPT_LOG         = $04           ; bits of opts: there is a log to show,
OPT_LEFT        = $10           ; you have swum off the hatch's square this dive,
OPT_NOTED       = $40           ; Hatch has seen to the view being drawn,
OPT_CLEAN       = $20           ; the squares swum have been cleared since power on,
OPT_SEEN        = $08           ; and the title has been up since power on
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
U_KEPT          = 91            ; the squares of earlier dives, onto the maps. The drawing stops here until
                                ; Kept (src/kept.inc) has done them
U_CELL          = 92            ; the square just reached, onto the map
U_VIEW          = 93            ; 24: half a column of the view each
U_OBJ           = 117           ; 12: three things, four columns each
U_BAR           = 129           ; the air bar
U_WORDS         = 134           ; 3: the words
U_FLIP          = 137           ; show it, once the descent and any climb are over
U_CUT           = 138           ; 24: a climb: the ship cut open, half a column each
U_CBAR          = 162           ; 5: its air bar
U_CWORDS        = 167           ; 3: its words
U_CSHOW         = 170           ; show it, and draw the view of the deck you climb to
U_END           = 171           ; the end of the dive's pieces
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
; right difficulty switch: B is the steady picture, A the shimmer.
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

        include "code_zp.inc"   ; the other rooms', over it
        include "qr_tables.inc" ; (tools/send.py)

        seg code

; SLICE number: what follows goes in that slice.
        MAC SLICE
        org ({1}) * $800
        rorg $F000
        ENDM

        SLICE SL_MENU
        include "dive_kittiwake.inc"
        ECHO "slice 0, the Kittiwake's rules:", [$F800 - *]d, "bytes free"
        SLICE SL_MENU + 1
        incbin "map_kittiwake.bin"

        SLICE SL_VIEWS
        incbin "views.bin"      ; a slice, and some of the next
        include "views_end.inc"
        org SL_TITLE * $800 + VIEWS_END
        rorg $F000 + VIEWS_END
        include "title.inc"
        include "log.inc"
        ECHO "slice 3, the title and the log:", [$F800 - *]d, "bytes free"

        SLICE SL_WICK
        include "dive_wick.inc"
        ECHO "slice 4, the Wick's rules:", [$F800 - *]d, "bytes free"
        SLICE SL_WICK + 1
        incbin "map_wick.bin"

        SLICE SL_OVER
        incbin "over.bin"       ; two slices

        SLICE SL_PLENTY
        include "dive_plenty.inc"
        ECHO "slice 8, the Plenty's rules:", [$F800 - *]d, "bytes free"
        SLICE SL_PLENTY + 1
        incbin "map_plenty.bin"

        SLICE SL_PAINT
        include "paint.inc"
        ECHO "slice 10, the drawing:", [$F800 - *]d, "bytes free"

        SLICE SL_LIFE
        include "life.inc"
        include "kept.inc"
        ECHO "slice 11, colour and sound:", [$F800 - *]d, "bytes free"

        SLICE SL_EVENSONG
        include "dive_evensong.inc"
        ECHO "slice 12, the Evensong's rules:", [$F800 - *]d, "bytes free"
        SLICE SL_EVENSONG + 1
        incbin "map_evensong.bin"

        SLICE SL_DROP
        incbin "drop.bin"

        SLICE SL_CUT
        incbin "cut.bin"

        SLICE SL_DULCIE
        include "dive_dulcie.inc"
        ECHO "slice 16, the Dulcie May's rules:", [$F800 - *]d, "bytes free"
        SLICE SL_DULCIE + 1
        incbin "map_dulcie.bin"

        SLICE SL_HOW
        include "how.inc"
        ECHO "slice 18, how to play:", [$F800 - *]d, "bytes free"

        SLICE SL_CODE
        include "code.inc"

        SLICE SL_NONAME
        include "dive_noname.inc"
        ECHO "slice 20, the last wreck's rules:", [$F800 - *]d, "bytes free"
        SLICE SL_NONAME + 1
        incbin "map_noname.bin"

        SLICE SL_HUD
        incbin "hud.bin"        ; five slices, and the start of the next
        IF SL_XDOORS != SL_HUD + 5 || SL_MESS != SL_XDOORS
            ECHO "the doorways and the message come after the words, in their last slice"
            ERR
        ENDIF
        org SL_XDOORS * $800 + HUD_END
        rorg $F000 + HUD_END
        include "doors.inc"
        include "message.inc"

        SLICE SL_CHART
        incbin "charts.bin"     ; three slices

        include "kit_fixed.inc"
