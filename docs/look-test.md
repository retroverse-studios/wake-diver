# The play test

Built 2026-11-30 as one small wreck to play before there was a spec, and grown since to all six. `decisions.md` says which of its choices are agreed and which were made while building. How to play is in `../MANUAL.md`.

![The title, the descent and the walk, then an armed dive on Normal, down to the hold and back](../manual/dive.gif)

![Moments from a dive](look-test/stills.png)

Both pictures come from a headless emulator, with each pair of frames laid over each other. The animation shows each turn after it has been drawn.

## Run it

```
make run     play it in Stella, with phosphor blending on
make test    check it in the lab kit's 6507 model
```

Needs dasm, Python 3 and Stella. The tests take about twenty minutes for each wreck; `WRECK=1 python3 tests/test_dive.py` tests the Wick alone.

**Upright black bars mean you are seeing only half the frames.** Each frame draws every other column of 8 dots, and the next frame draws the rest. Two things cause the bars.

- The screen is running at 30 Hz. Stella 7.0 then has time to draw only every other frame. Set the screen to 60 Hz, or play on one that is. `make run` opens on the main display, and `make run SCREEN=1` picks the second.
- Phosphor blending is off. If you open the ROM from inside Stella, press Cmd+P.

`make run BLEND=80` evens the columns out further.

**The steady picture.** The right difficulty switch at A (F7 in Stella, F8 for B) draws every column on every frame: each row's even strips on its top scanline and its odd strips on the bottom one, as the lab kit's scanline kernel does, with this game's colour for each row. It needs no blending and no 60 Hz screen. `make test` checks the switch (`tests/test_switch.py`). `make test-steady` plays the cartridge both ways in the atari-2600 skill's checker and compares the screens dot for dot and colour for colour, in six scenes; it needs node, so it is not part of `make test`.

**The title's menu.** `item` is where the menu is (the wreck, the level, the picture, the sound) and `opts` holds what the last two are set to (bit 0 the picture turned over from the switch, bit 7 no sound). They, the two lines' messages (`line`) and the two channels' loudness (`vol`) live in bytes of the kit's multiply, which this cartridge leaves out. The sound routine writes its loudness to `vol`, and once a frame that goes to the TIA, or 0 if the sound is off. `make test` checks the menu (`tests/test_menu.py`): round the four and round the six wrecks, each one changed by the stick, SELECT, the two lines dot for dot, the switch with the menu, RESET, fire from each of the four, and a dive with the sound off against one with it on.

## What is in it

- A title screen: the name, a boat, a diver kicking at the surface, the wreck on the sea bed, and the level in green, yellow or red.
- Fire pays the diver out down a line, with a splash and bubbles. They leave the line, walk across the sand and go in through a door in the hull.
- Walls shaded with dot patterns, side openings, and a colour for each band of rows. The view turns red next to a creature that is about to be a danger.
- Silt, bubbles, an air bar, spears left, and one line of words.
- Sound: breathing that quickens in danger or on low air, steps, bumps, a sting, the salvage, a shot, a soft pulse when the jellyfish is near and a lower, quicker one for the shark.
- Six wrecks, each of two decks joined by a ladder, with a hatch and something to bring home. `decisions.md` and the manual say what lives in each.

## How it is put together

The kit gives a room one 2K slice. The code is in three: controls and rules in the room's own (`src/dive.inc`), drawing in slice 8 (`src/paint.inc`), and colour, sound, silt and bubbles in slice 9 (`src/life.inc`). A 15-byte routine in the fixed slice, `Far`, calls from the first into the others.

A turn is worked out in the blank time before one picture, and what can then be seen in the blank time after it. One spell is too short for both.

A view is twelve columns, 8 dots wide. A column depends only on how far off the wall ahead is and whether the side at its own depth is open. `tools/views.py` draws every look of every column at build time, 42 strips and 2,688 bytes. For each turn the cartridge copies twelve strips into a hidden RAM bank, lays up to three things over them, adds the words, and then shows that bank.

The two decks are one grid of 256 squares, the hold under the main deck, with hull between them. A square's bit 7 says which deck it is on, and the ladder only turns that bit over, so nothing else in the rules had to know about decks.

Each deck's map is a picture in a RAM bank of its own, banks 2 and 3. Each square is added to it as you reach it, so opening the map only changes which bank is on screen.

The title, the descent and the walk are one picture. On the way down the line and the diver are one column of dots, read from a taller strip, and reading it from further along moves the diver down. The walk is 13 ready-made pictures of the three columns they cross, drawn at build time with the diver in front of the sand and out of sight past the door. The bottom line is written over the picture as it runs: the level, then "fire skips". The first view is drawn behind the title, so it is ready whenever fire skips.

The level needs a byte, and the console's memory was full. The flag for "the map is open" made room, since which picture is on screen already says that.

## Measured

| What | Result |
| --- | --- |
| The descent and the walk | 5.1 seconds from pressing fire to the first view |
| A turn, from push to new picture | 11 to 14 frames, up to about a quarter of a second. The old view stays up until then. A climb shows for 51 frames more |
| Looking round, at its longest | Of the 52 timer ticks its spell has, 46 may be used: the Kittiwake 41.6, over 15,432 placings; the Wick 39.2, lamp on and off, over 29,736; the Plenty 41.7, over 4,992; the Evensong 42.3, over 34,872; the Dulcie May 42.0, over 10,584; the last wreck 43.3, over 21,936 |
| Opening the map | After fire has been down for a third of a second |
| Frame length | 262 lines on every frame the test ran |
| The steady picture | The same dots in the same colours as two frames of the shimmer, at the title, with another wreck chosen, Calder's chart, the descent, inside the wreck and after a step and a turn, on 2026-12-08 |
| Pictures against the Python model | All dot for dot, on 2026-12-08. Title and descent, views, maps, frames of climbs: Kittiwake 2,068, 3,334, 104, 1,950. Wick 2,068, 3,660 with the lamp on and off, 106, 2,000. Plenty 2,066, 2,111, 83, 1,650. Evensong 2,067, 4,475, 89, 3,100. Dulcie May 2,066, 2,734, 73, 1,500. Last wreck 2,067, 3,543, 70, 1,300 |
| Winning unhurt | A solver's pushes on Easy, Normal and Hard, and the air it has to spare of 255. Kittiwake: 115, 119, 119, with 126, 122, 122. Wick: 119 at every level, with 124. Plenty: 80, 80, 95, with 158, 158, 133. Evensong: 75, 78, 78, with 157, 151, 148. Dulcie May: 75 at every level, with 166. Last wreck: 60, 58, 54, with 177, 184, 185, and 96 pushes with 126 to spare for the fullest ending on Normal. What lies aboard is not needed, except the Plenty's knife on Hard. On Hard the air also goes faster with time, so a slow player feels it |
| The lamp | With it out, the hunter never once saw the diver over 500 pushes spent going after it, in the Wick, the Evensong and the last wreck |
| Climbing | The cutaway and the diver at each of 35 places on the ladder match the model, down and up |
| Space left | The cartridge is 256K. 270 bytes in the Kittiwake's rules slice, 271 in the Wick's, 60 in the Plenty's, 100 in the Evensong's, 36 in the Dulcie May's and 62 in the last wreck's, 1,911 in her doorways' slice, 45 in the drawing's, 43 in colour and sound's, 270 in the fixed slice. Slices 11 to 13, 25, 31, 35 to 47, 51 to 63, 67 to 79 and 84 to 126 are empty |

The solver knows where everything is. A player will need more air than it does, and nobody has yet found out how much.

## Not checked

- How it looks on a television. In Stella on a 60 Hz screen the black bars are gone, but nobody has yet judged how steady the picture is. The shimmer is at 30 Hz, and the stills hide that. The right difficulty switch at A draws a steady picture in scanlines, which has been seen only in the test's emulator.
- How it sounds. The emulator shows only what is sent to the sound chip.
- A real console, and PAL.
- Whether it is fun, whether the three levels feel different, and whether the shark and the eel can be read without this page.

## Agreed and not built

A lost diver to bring home (decision 5). The last wreck has Calder's trail and her tank instead (decision 35).
