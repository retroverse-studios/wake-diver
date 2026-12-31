; The variables of the page with the dive log's QR code (code.inc, pack.inc, message.inc), over the dive's.
; Only wreck and skill must come through, and rp is where the dive has it.
        org pos
QST     ds 1                    ; what is being done: QS_WORDS on
QI      ds 1                    ; how far it has got
QK      ds 1                    ; the byte of the code, or the block of the message
QB      ds 1                    ; its bits, as they go
QROW    ds 1                    ; the walk: the row of squares, from the bottom,
QS      ds 1                    ; 0 the right of its two columns, 1 the left,
QDIR    ds 1                    ; 0 up, 1 down,
QC      ds 1                    ; and which the right one is
QCNT    ds 1
QT      ds 1                    ; short-lived
QT2     ds 1
QF0     ds 2                    ; where the right column's fixed squares are listed,
QF1     ds 2                    ; and the left one's,
QM0     ds 1                    ; and the dot of each in its strip
QM1     ds 1
QLINE   ds 1                    ; the kernel's
QHOLD   ds 1
PKJ     ds 1                    ; the next byte of the log, and then the next letter
PKLEN   ds 1                    ; how many letters, with the game's own
PKACC   ds 1                    ; bits on their way to a letter, or to a byte of the message
PKNB    ds 1                    ;   how many it still wants
PKLO    ds 1                    ;   the bits being put, from the top of PKHI on
PKHI    ds 1
PKPH    ds 1                    ;   and which part comes next
        IF * > skill
            ECHO "the code's variables run into the level"
            ERR
        ENDIF
        org unit
QEC     ds 21                   ; the 20 bytes that correct a block, while they are worked out, and one more
        IF * > wreck
            ECHO "the code's variables run into the wreck"
            ERR
        ENDIF
PKN     = QEC                   ; pack.inc's own, over QEC's: how many bytes the log has,
PKSUM   = QEC+1                 ; and their sum
        org zc
howcode ds 1                    ; how.inc's: not 0, the manual's code is up
        org ZPEND

SP_LET  = $F000                 ; in RAM bank RAM_QR: the letters, after the game's own, 0 to 31 each,
MSG_PAGE = $F1                  ; and from $100 the code's message, 156 bytes, and its correction, 40

QS_WORDS = 0                    ; the two lines of text
QS_COPY = 1                     ; the kernel and the empty code to the RAM (code.inc)
QS_PACK = 2                     ; the log's bytes as letters (pack.inc)
QS_TEXT = 3                     ; the message (message.inc),
QS_FIX  = 4                     ;   and its correction
QS_WALK = 5                     ; the message's squares, a few at a time (code.inc)
QS_DONE = 6
