; The dive's variables.
zc      ds 10                   ; the colour of each zone of rows
front   ds 1                    ; the RAM bank on screen: a view, 0 or 1, or MAP_BANK while the map is up
back    ds 1                    ; the view being drawn, 0 or 1
dbank   ds 1                    ; where WkCopy writes
; arguments of the routines in the fixed slice
sptr    ds 2                    ; source, or mask
iptr    ds 2                    ; image
wp2     ds 2                    ; where to write
rp      ds 2                    ; where to read the picture
dslice  ds 1
amask   ds 1
aval    ds 1
farp    ds 2                    ; the routine Far calls
; NewView's own, laid over those, none of which is wanted while it runs
where   = sptr                  ; 6: the squares of six things to be seen, 0 not there
seen    = where + 6             ; 7: how far off each is, 0 not seen, and the ladder's
        IF seen + 7 != farp + 2
            ECHO "where and seen must fill the arguments, and no more"
            ERR
        ENDIF
; the dive
pos     ds 1                    ; square: row * 16 + column. Bit 7: in the hold
facing  ds 1                    ; 0 north, 1 east, 2 south, 3 west
jpos    ds 1                    ; the jellyfish
jdir    ds 1                    ; what it adds to jpos
jwait   ds 1                    ; it moves on every second turn
spos    ds 1                    ; the shark
sdir    ds 1                    ; its way, as facing
spears  ds 1                    ; 0 to 3, or LYING
desc    ds 1                    ; $FF the title is being drawn, TITLE it waits, 1 to DESC_END the descent, 0 over
air     ds 1                    ; 0 to AIR_FULL
event   ds 1                    ; the message the last turn earned, $FF none
walls   ds 1                    ; hull round pos: 1 north, 2 east, 4 south, 8 west
; a new dive sets these to 0, from FRESH to FRESHEND
FRESH
state   ds 1                    ; 0 diving, 1 out of air, 2 got home, 3 came up without the salvage
got     ds 1                    ; 1 once the salvage is aboard
airtick ds 1
barpart ds 1                    ; 0, or 1 + the next part of the bar to redraw on screen. At the
                                ; title and on the way down: of the bottom line to write
stung   ds 1                    ; frames of red left
pend    ds 1                    ; pushes waiting for the drawing to end; bit 0 a wait
msg     ds 1                    ; the message of the view on screen, and bit 7: danger
chart   ds 1                    ; at the title: 0 none, 1 Calder's chart being drawn, 2 on screen
sfx     ds 1
stime   ds 1
mark    ds 1                    ; your mark is on the map's picture
eel     ds 1                    ; 0 quiet, 1 eyes, 2 out, or EEL_DEAD
srest   ds 1                    ; turns the shark has still to rest, or DEAD
climb   ds 1                    ; a climb: $FF to be shown, then frames of it still to show, 0 none
FRESHEND
fheld   ds 1                    ; frames fire has been down; $FF, ignore until let go
skill   ds 1                    ; EASY, NORMAL or HARD. A new dive keeps it
; the view being drawn
unit    ds 1                    ; the next piece of drawing, $FF none
vfront  ds 1                    ; the wall ahead: 0 to 3 squares, 4 open water
vopen   ds 2                    ; open sides, a bit for each square: left, right
objk    ds 3                    ; to lay over it, far first: kind * 3 + distance - 1, $FF none
vmsg    ds 1                    ; and bit 7: danger
; sound
bphase  ds 1                    ; breath: 0 in, 1 held, 2 out, 3 rest
btime   ds 1
rnd     ds 1
; things that drift
pb      ds 4                    ; bubbles' rows. Bit 7: on screen. $7F: gone
ps      ds SPECKS               ; silt's rows. Bit 7: on screen
px      ds SPECKS               ; silt's dots across
wreck   ds 1                    ; the slice of the rules of the wreck dived: SL_MENU, SL_WICK and so on
lamp    ds 1                    ; the Colour/B&W switch as last seen: 8 the lamp is on, 0 off
t1      ds 1
t2      ds 1
t3      = pDH                   ; a byte of the kit's multiply, which this cartridge leaves out
; and more of them, for what the title's menu sets. A new dive keeps opts.
opts    = pSL                   ; bit 0: the picture is the other of what the right difficulty switch says.
                                ; Bit 1: the picture as the title last saw it, set the shimmer. Bit 7: no sound.
                                ; Bit 2: a dive's log is there to show. Bit 3: the title has been up.
                                ; Bit 4: you have swum off the hatch's square. Bit 5: the kept squares are clean.
                                ; Bit 6: Hatch has seen to this view
item    = pSL+1                 ; the title's menu: 0 on the wreck, 1 the level, 2 the picture, 3 the sound,
                                ; 4 how to play, ITEM_LOG the last dive's log
line    = pDL                   ; 2: the messages of the title's lower line and its upper, from Lines (src/life.inc)
vol     = pSH                   ; 2: the loudness of each channel, which Frame1 (src/life.inc) sends on or not
; What the rules tell the log of each turn (src/log.inc), and the log's own, in the kit's bytes for
; words, the cursor and the multiply, which the dive has no use for.
way     = tcol                  ; 0 to 3 a step taken that way, $FE a tap of fire, $FF nothing;
                                ; WAY_NONE no dive begun yet, WAY_SHUT the dive over and its log closed
bitten  = trow                  ; not 0: a shark, the hunter or a sea lion had you
biteel  = tptr                  ; the eel did
hitcut  = tptr+1                ; a jellyfish stung you, or your knife cut
woketank = tlen                 ; you woke the sea lions, or took the spare tank
band    = cur                   ; the sixteenth of the air the log has got to
llamp   = r0                    ; the lamp, your way, and your square, before the turn
lfacing = r1
lpos    = r2
lat     = mw                    ; the next byte of the log,
lacc    = mw+1                  ; and its bits so far, after a 1
; The Plenty has no shark and no jellyfish: its weed lives in their places.
weed    = spos                  ; 2: a bit for each spot weed grows on, 1 grown (WLo, WHi in src/dive.inc)
sown    = jdir                  ; 1 until the weed grows, as the dive starts
sway    = jwait                 ; turns since the current last moved the weed
; The Dulcie May has no jellyfish: the herd lives in its place.
kelp    = jpos                  ; a bit for each kelp, 1 standing
soft    = jdir                  ; 1: your last turn was a step into the hush round a sleeper
herd    = jwait                 ; turns of quiet before the herd settles, 0 asleep
; The last wreck has no jellyfish either: its kelp has the same byte as the
; Dulcie May's, and the doorways' wiring and the depth have the others.
wire    = jdir                  ; this dive's wiring, 8 for each, or $FF not yet wired
deep    = jwait                 ; this dive's depth, 3 for each, into DepthTime
; At the title the clock is still, so its count holds the wreck chosen next,
; until SwitchWreck (src/cart_fixed.inc) goes to it.
chosen  = airtick
; Calder's chart is only ever up at the title, so in the dive its byte is the
; Evensong's current: turns it has flowed, or with bit 7 set, slackened.
tide    = chart
; And in the last wreck, Calder's trail: 1 her lamp found, 2 her slate.
trail   = chart
