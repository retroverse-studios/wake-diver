; Wake Diver's routines in the fixed slice: what must run while cartridge RAM,
; or a slice other than the room's, is in the window.
;
;   WkKernel  the 96 by 80 picture, with a colour for every row, from the
;             bank in `front`
;   WkCopy    bytes from a ROM slice to the picture in `dbank`
;   WkOver    the same into `back`, laid over what is there through a mask
;   WkRmw     change bytes of a picture: (old AND amask) EOR aval
;   Far       call a routine in another slice

; The zone of each row, by the kernel's index, 79 - row: ten bands of eight
; rows. Zones 0 to 7 are the view from the top, 8 the air bar, 9 the words.
ZoneOf  ds 8, 9
        ds 8, 8
        ds 8, 7
        ds 8, 6
        ds 8, 5
        ds 8, 4
        ds 8, 3
        ds 8, 2
        ds 8, 1
        ds 8, 0
        IF >ZoneOf != >(ZoneOf + 79)
            ECHO "ZoneOf crosses a page: the kernel's ldx would take a cycle more"
            ERR
        ENDIF

; ---------------------------------------------------------------- the kernel
; The lab kit's picture (from B3/S23: three copies of each player, six bytes a
; line, the other six on the next frame) with the row's colour set while the
; beam is still off the left of the picture, as Many Worlds' SvKernel does.
; The cursor is gone, which is where the time comes from. The writes land
; where the kit's do: the third at cycle 40 on even frames and 43 on odd.
; {1}-{6}: the six column arrays, left to right. {7}: 0 even, 1 odd.
        MAC WLINE
        ldx ZoneOf,y            ; 4
        lda zc,x                ; 8
        sta COLUP0              ; 11
        IF {7}
        sta COLUP1              ; 14
        ELSE
        sta.w COLUP1            ; 15
        ENDIF
        lda {1},y               ; 18 / 19
        sta GRP0                ; 21 / 22
        lda {2},y               ; 25 / 26
        sta GRP1                ; 28 / 29
        ldx {5},y               ; 32 / 33
        IF {7}
        nop
        nop                     ; 36
        ENDIF
        lda {3},y               ; 37 even, 40 odd
        sta GRP0                ; 40 / 43
        lda {4},y               ; 44 / 47
        sta GRP1                ; 47 / 50
        stx GRP0                ; 50 / 53
        lda {6},y               ; 54 / 57
        sta GRP1                ; 57 / 60
        ENDM

; Entered from the kit early in the blank line before the picture. 160 lines,
; then to the kit's HiEnd in the last of them.
        SUBROUTINE
WkKernel
        lda front
        sta $3E
        ldy #79
        lda frame
        lsr
        bcs .odd
.even   sta WSYNC
        WLINE COL0,COL2,COL4,COL6,COL8,COL10,0
        sta WSYNC
        WLINE COL0,COL2,COL4,COL6,COL8,COL10,0
        dey
        bpl .even
        jmp HiEnd
.odd    sta WSYNC
        WLINE COL1,COL3,COL5,COL7,COL9,COL11,1
        sta WSYNC
        WLINE COL1,COL3,COL5,COL7,COL9,COL11,1
        dey
        bpl .odd
        jmp HiEnd

; ---------------------------------------------------------------- drawing
; All three take Y = the count less one and work from the top index down.
; No write may cross a page: a column is 81 bytes inside one page.

; WkCopy: (sptr) in slice dslice, to (wp2) in the picture in bank dbank.
        SUBROUTINE
WkCopy
.c      lda dslice
        sta $3F
        lda (sptr),y
        ldx dbank
        stx $3E
        sta (wp2),y
        dey
        bpl .c
        bmi WkBack

; WkOver: the back picture at (rp), AND the mask at (sptr), OR the image at
; (iptr), both in slice dslice, written at (wp2).
        SUBROUTINE
WkOver
.o      ldx back
        stx $3E
        lda (rp),y
        ldx dslice
        stx $3F
        and (sptr),y
        ora (iptr),y
        ldx back
        stx $3E
        sta (wp2),y
        dey
        bpl .o
        bmi WkBack

; WkRmw: in the picture in bank X, each byte at (rp) becomes
; (byte AND amask) EOR aval, written at (wp2).
        SUBROUTINE
WkRmw   stx $3E
.r      lda (rp),y
        and amask
        eor aval
        sta (wp2),y
        dey
        bpl .r
WkBack  lda curslice
        sta $3F
        rts

; Far: call the routine at farp in ROM slice A, then bring back the room's
; own. While it runs that slice is the one the drawing puts back. FARCALL
; (main.asm) sets it up. X and Y pass through.
        SUBROUTINE
Far     sta curslice
        sta $3F
        jsr .go
        lda wreck
        sta curslice
        sta $3F
        rts
.go     jmp (farp)

; Play: start sound effect A.
        SUBROUTINE
Play    sta sfx
        tax
        lda SfxLen-1,x
        sta stime
        rts
SfxLen  .byte 9, 5, 14, 32, 30, 18, SPLASH_LEN, 28, 28  ; step, turn, bump, sting, salvage, spear,
                                        ; splash, up the ladder, down it

; ---------------------------------------------------------------- the wrecks
; The room's start and work go on to the wreck's own copy of the rules, whose
; slice starts with jumps to them (src/dive.inc). wreck is 0 at power on: the
; Kittiwake. A, the work's spell, passes through.
        SUBROUTINE
InitAny ldx wreck
        stx curslice
        stx $3F
        jmp $F000
WorkAny ldx wreck
        stx curslice
        stx $3F
        jmp $F003

; SwitchWreck: the title chose the other wreck. Its rules start again with the
; title. Jumped to as the room's work ends, so it returns to the kit.
SwitchWreck
        lda wreck
        eor #SL_MENU ^ SL_WICK
        sta wreck
        sta curslice
        sta $3F
        jmp $F006
        IF WRECKS != 2
            ECHO "SwitchWreck goes between two wrecks"
            ERR
        ENDIF
