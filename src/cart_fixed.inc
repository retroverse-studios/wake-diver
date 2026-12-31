; Wake Diver's routines in the fixed slice: what must run while cartridge RAM,
; or a slice other than the room's, is in the window.
;
;   WkKernel  the 96 by 80 picture, with a colour for every row, from the
;             bank in `front`: half the columns a frame, the shimmer, or all
;             of them on every frame in scanlines, as the kit's `flicker` says
;   WkCopy    bytes from a ROM slice to the picture in `dbank`
;   WkOver    the same into `back`, laid over what is there through a mask
;   WkRmw     change bytes of a picture: (old AND amask) EOR aval
;   Far       call a routine in another slice

; The zone of each row, by the kernel's index, 79 - row: ten bands of eight
; rows, but for the first, which has two of the second's: the title's letters are ten tall.
; Zones 0 to 7 are the view from the top, 8 the air bar, 9 the words.
        IF >* != >(* + 79)      ; the table must lie in one page
            ALIGN 256, $FF
        ENDIF
ZoneOf  ds 8, 9
        ds 8, 8
        ds 8, 7
        ds 8, 6
        ds 8, 5
        ds 8, 4
        ds 8, 3
        ds 8, 2
        ds 6, 1
        ds 10, 0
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
        lda flicker             ; 0: the steady picture
        bne .flick
        jmp .scan
.flick  lda frame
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

; The steady picture, as the kit's scanline kernel draws it (kit/KIT.md,
; "Scanlines, not flicker"), with the row's colour. The players sit in the
; even place on every frame. Each row's top line shows the even strips. An
; HMOVE at the start of its bottom line moves the players 8 dots right for
; the odd strips, and one at that line's very end, cycle 73, moves them 8
; back: so late, an HMOVE moves everything 8 dots further left than its
; HMxx says. The bottom line's last cycle is the next top line's first, so
; there is no WSYNC between them, and every cycle of the loop counts.
.scan   sta WSYNC
.top    WLINE COL0,COL2,COL4,COL6,COL8,COL10,0      ; 57
        lda #$80                ; 59: right 8 at the next line's start
        sta HMP0                ; 62
        sta HMP1                ; 65
        sta WSYNC
        sta HMOVE               ; 3: so every write is 3 cycles later, as on an odd frame
        lda COL1,y              ; 7
        sta GRP0                ; 10
        lda COL3,y              ; 14
        sta GRP1                ; 17
        ldx COL9,y              ; 21
        jsr Return              ; 33
        bit frame               ; 36
        lda COL5,y              ; 40
        sta GRP0                ; 43
        lda COL7,y              ; 47
        sta GRP1                ; 50
        stx GRP0                ; 53
        lda COL11,y             ; 57
        sta GRP1                ; 60
        lda #0                  ; 62
        sta HMP0                ; 65
        sta HMP1                ; 68
        dey                     ; 70
        sta HMOVE               ; 73: late, so 0 is 8 dots left
        bpl .top                ; 76, the next line's 0
        IF >.top != >*
            ECHO "the steady kernel's loop crosses a page: its branch would take a cycle more"
            ERR
        ENDIF
        jmp HiOff               ; 2 of the line after the picture, as after HiEnd's WSYNC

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

; RamRd: A is the byte of RAM bank X at (rp),y. RamWr: A to it. Both keep Y, and change X. rp is in
; the half that reads.
        SUBROUTINE
RamRd   stx $3E
        lda (rp),y
        ldx curslice
        stx $3F
        rts
RamWr   stx $3E
        tax
        lda rp+1
        ora #$04                ; the half that writes
        sta rp+1
        txa
        sta (rp),y
        lda rp+1
        and #$FB
        sta rp+1
        txa
        ldx curslice
        stx $3F
        rts

; ClearKept: 16 squares of every wreck, up to X, not swum. X is 16 less. Called from the life's slice.
        SUBROUTINE
ClearKept
        ldy #15
.clear  lda #RAM_KEPT
        sta $3E
        lda #0
        jsr .pages
        lda #RAM_KEPT + 1
        sta $3E
        lda #0
        jsr .pages
        dex
        dey
        bpl .clear
        lda #SL_LIFE
        sta $3F
        rts
.pages  sta $F400,x
        sta $F500,x
        sta $F600,x
        sta $F700,x
        rts

; ScanKept: from square Y on in the page at rp of bank X, up to 64 of them, to the first swum: A is its
; byte, and Y the square. A is 0 if there is none: Y is then where to go on, 0 past the last.
        SUBROUTINE
ScanKept
        stx $3E
.next   lda (rp),y
        bne .found
        iny
        tya
        and #63
        bne .next
.found  ldx #SL_LIFE
        stx $3F
        tax                     ; for its flags
        rts

; CellFar: CellUnit in the drawing's slice, called from the life's, which it brings back.
CellFar lda #SL_PAINT
        sta curslice
        sta $3F
        jsr CellUnit
        lda #SL_LIFE
        sta curslice
        sta $3F
        rts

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
InitAny lda opts
        and #OPT_SEEN
        beq .first
        lda skill               ; back from another room: the level as it was
        bpl .in                 ; always
.first  lda #NORMAL
.in     pha
        ldx wreck
        stx curslice
        stx $3F
        jsr $F000
        pla
        sta skill
        lda opts
        ora #OPT_SEEN
        sta opts
        rts
; The right difficulty switch chooses the picture: B scanlines, which are
; steady, and A solid, which shimmers, or the other way about once the title's menu has turned it over (opts).
; It is read in the second spell only, after the picture, so the frame's
; kernel and the place the kit put the players for it always agree.
; Before the first spell's work, the log takes down the last turn (src/log.inc).
WorkAny tax
        bne .second
        FARCALL SL_LIFE, Hatch
        FARCALL SL_LOG, LogWork
        lda #0
        beq .go                 ; always
.second
    IFCONST FORCE_SOLID         ; a test build is solid whatever the switch says
        lda #1
        sta flicker
    ELSE
        lda SWCHB               ; bit 7: the right difficulty switch at A, the solid picture
        asl
        lda #0
        adc opts                ; bit 0: the title's menu turned it over
        and #1
        sta flicker
    ENDIF
        lda desc
        beq .down
        FARCALL SL_LIFE, Kept
.down   lda #1                  ; which spell of work, for the rules
.go     ldx wreck
        stx curslice
        stx $3F
        jmp $F003

; SwitchWreck: the title chose another wreck (Choose, src/life.inc). Its
; rules start again with the title. Jumped to as the room's work ends, so it
; returns to the kit.
SwitchWreck
        lda chosen
        sta wreck
        sta curslice
        sta $3F
        jmp $F006
