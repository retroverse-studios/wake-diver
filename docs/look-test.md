# The play test

Built 2026-11-30, changed 2026-12-01. A small cartridge to play before there is a spec. `decisions.md` says which of its choices are agreed and which were made while building.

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

## How to play

Choose a level at the title and press fire. You are lowered to the sea bed and walk into the wreck. Find the chest and bring it back to the ladder you started at.

| Control | What it does |
| --- | --- |
| Stick up, down | Swim forward, swim back |
| Stick left, right | Quarter turn |
| Tap fire | Wait a turn. With a spear and a target ahead, shoot |
| Hold fire | Your map, until you let go |
| Stick left, right at the title | Choose the level |
| Select at the title | The next level, round and round |
| Fire at the title | Start down |
| Fire on the way down | Skip to the maze |
| Fire, once a dive is over | Back to the title |
| Reset | Back to the title |

The level stays as you left it until the console is switched off. No player has tried these numbers yet.

| | Easy | Normal | Hard |
| --- | --- | --- | --- |
| Air a sting or a bite takes, of 255 | 24 | 40 | 60 |
| Spears with the harpoon | 3 | 3 | 2 |
| Squares the shark sees along its water | 3 | 6 | 6 |
| Air that time takes | 1 every 2.5 seconds | 1 every 2.5 seconds | 1 every 1.7 seconds |

A step, a wait and a shot are turns. Turning round is not, and creatures move only on turns.

| Creature | What it does | Getting past |
| --- | --- | --- |
| Jellyfish | Drifts up and down a short shaft, every second turn | Wait until it has moved aside, or take the longer way |
| Eel | Three turns over and over: its hole is quiet, then eyes show, then it is out | Swim onto the hole while it is quiet, and off it on the next turn. Or spear it while you can see it |
| Shark | Circles the far part of the hold. Comes for you when you are in line with it | Get out of the line, get out of its water, or spear it |

- A step costs 1 of the 255 air, or 2 with the chest. Air also goes with time, with the map open too.
- Swimming onto the ladder climbs it, to the other deck. The ship is shown cut open with the diver climbing, and the hold is a murky green.
- Swimming into any of them hurts, and so does being where one is going.
- Spears fly three squares, and the hull and the jellyfish stop them.
- Each deck has its own map. It shows the ladder, and only the squares you have been in. Your arrow blinks.

## What is in it

- A title screen: the name, a boat, a diver kicking at the surface, the wreck on the sea bed, and the level in green, yellow or red.
- Fire pays the diver out down a line, with a splash and bubbles. They leave the line, walk across the sand and go in through a door in the hull.
- Walls shaded with dot patterns, side openings, and a colour for each band of rows. The view turns red next to a creature that is about to be a danger.
- Silt, bubbles, an air bar, spears left, and one line of words.
- Sound: breathing that quickens in danger or on low air, steps, bumps, a sting, the salvage, a shot, a soft pulse when the jellyfish is near and a lower, quicker one for the shark.
- One wreck of two decks joined by a ladder, a jellyfish, an eel, a shark, a harpoon, one chest and the hatch.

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
| Looking round, at its longest | Of the 52 timer ticks its spell has, 46 may be used: the Kittiwake 41.6, over 15,432 placings; the Wick 39.2, lamp on and off, over 29,736; the Plenty 41.7; the Evensong 42.3; the Dulcie May 42.0; the last wreck 43.3, over 21,936 |
| Opening the map | After fire has been down for a third of a second |
| Frame length | 262 lines on every frame the test ran |
| Pictures against the Python model | Kittiwake: 2,074 of the title and the descent, 3,334 views, 104 maps and 1,950 frames of climbs. Wick: 2,072, 3,654 views with the lamp on and off, 106 maps and 2,200 frames of climbs. All dot for dot |
| Winning unhurt | Kittiwake: a solver does it in 115 pushes on Easy and 119 on Normal and Hard, with 122 to 126 of 255 air to spare. Wick: 119 pushes, 124 to spare, at every level. The harpoon is not needed in either. On Hard the air also goes faster with time, so a slow player feels it |
| The lamp | With it out, the Wick's hunter never once saw the diver over 500 pushes spent going after it |
| Climbing | The cutaway and the diver at each of 35 places on the ladder match the model, down and up |
| Space left | The cartridge is 256K. 270 bytes in the Kittiwake's rules slice, 271 in the Wick's, 60 in the Plenty's, 100 in the Evensong's, 36 in the Dulcie May's and 62 in the last wreck's, 1,911 in her doorways' slice, 33 in the drawing's, 218 in colour and sound's, 9 in the fixed slice. Slices 11 to 13, 25, 31, 35 to 47, 51 to 63, 67 to 79 and 84 to 126 are empty |

The solver knows where everything is. A player will need more air than it does, and nobody has yet found out how much.

## Not checked

- How it looks on a television. In Stella on a 60 Hz screen the black bars are gone, but nobody has yet judged how steady the picture is. It flickers at 30 Hz, and the stills hide that.
- How it sounds. The emulator shows only what is sent to the sound chip.
- A real console, and PAL.
- Whether it is fun, whether the three levels feel different, and whether the shark and the eel can be read without this page.

## Agreed and not built

A lost diver to bring home, which needs a second wreck.
