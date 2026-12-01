# Wake Diver, a brief

A first-person maze game for the Atari 2600. You walk a grid of corridors one step at a time, turn in quarter turns, and meet things that hunt you. The name is Wake Diver, chosen 2026-11-30 from the working titles in `docs/setting-ideas.md`.

**Status, 2026-11-29:** this brief and nothing else. No spec, no code.

**Since 2026-11-30:** there is a play test, and `docs/decisions.md` holds later choices. Where it differs from this brief, it is newer. Since 2026-12-01 the game no longer shares Collateral's world.

The idea came from `docs/00-original-concept.md`, a note that covers three games. There it is called "simplified Doom". Build it second, after `../collateral`.

## What is settled

Michael settled these on 2026-11-29.

| Choice | Reason |
| --- | --- |
| Step movement and quarter turns | Smooth turning needs an ARM chip |
| No ARM chip | With one, the cartridge does the thinking and the Atari only drives the screen. Extra ROM and RAM are fine |
| The lab kit's 96 by 80 picture, in one colour | He prefers detail to colour |
| Walls shaded with patterns of lit and unlit dots | Two colours can read as several greys |
| Built second, after the strategy game | That spec will find out what the kit's kernel and text can do |
| Set in the Selvage, the strategy game's world, boarding wrecks in the Wake | One world for both games. They share places and names. Nothing passes between the cartridges |

## Setting

`docs/setting-ideas.md` has the wrecks, what is aboard them, what the diver carries and five story lines. Its main idea is the lamp. The lamp's power sets how many squares deep the view is drawn, so the shading becomes a rule of the game. The file is material to choose from. Only the place is settled.

## It is not Doom

Doom is someone else's game. This one takes no name, monster, level or look from it. The comparison also sets a hope the machine cannot meet. A 2600 with no processor in the cartridge cannot turn the view smoothly. Call it a maze game and give it its own setting.

## What exists already

*Tunnel Runner*, *Escape from the Mindmaster* and *Crypts of Chaos* are first-person mazes from the 1980s. *Skeleton+* is a homebrew one with a single enemy. Modern homebrew with smooth turning puts an ARM chip in the cartridge to do the sums.

So the genre is not empty. That is fine. The aim is a good game in it, made with the lab kit, with a few ideas of its own.

## Two ways to draw it

The old games drew walls with the playfield. The playfield is 40 blocks across, each block 4 dots wide. It gives solid colour, a new colour on any TV line, and no flicker. *Tunnel Runner* looks sharp for those reasons. Its picture is coarser than the kit's, not finer. I worked that out from the hardware, since only the playfield can fill the screen's width with solid colour. I have not read the game's code.

The lab kit's picture is 96 dots by 80 rows. It is finer, but each row has one colour, walls are outlines, and it flickers at 30 Hz.

| | Playfield, as the old games did | Lab kit picture |
| --- | --- | --- |
| Dots across | 40 | 96 |
| Colour | Any colour on any TV line, solid walls | One colour a row, outlines |
| Flicker | None | 30 Hz, needs phosphor in Stella |
| Enemies | Real sprites. The hardware draws them at double and four times width | Drawn into the picture as dots |
| Work | A new kernel | The kit as it stands, plus SwipeVerse's colour kernel |

**Settled, 2026-11-29: the lab kit picture.** Michael prefers a detailed picture in one colour to a coarse one in many. It also reuses work that exists, and a playfield version would look much like *Tunnel Runner*.

### Shading with two colours

The picture has lit dots and unlit dots. A pattern of the two reads as a shade of grey. A checkerboard is half bright. One dot in four is a quarter. So walls can be filled, not only outlined, with a pattern for each depth and a different one for side walls and facing walls. That gives solid-looking corridors that fade with distance.

Three things to find out from mock pictures before any assembly:

- **Which patterns survive the flicker.** Each frame draws half the columns of bytes, 8 dots wide. A pattern inside one byte should hold steady, but look at it through `tools/look.py` from the kit, which shows two frames laid over each other as the eye sees them.
- **How many shades read as different** at this size. Three or four is likely. More may turn to noise.
- **How long a filled view takes to draw.** Fills write far more bytes than outlines. SwipeVerse measured 11 frames, about 0.18 seconds, for its slowest full screen. A step that takes that long is fine. Measure it.

A warning from SwipeVerse. Paintings converted down to this size came out as noise, and pictures drawn at size worked. Draw every wall pattern and enemy by hand at 96 dots.

One colour a row is still there for free, since SwipeVerse's kernel already does it. It is a bonus now and not a need. Dimming the middle rows of the screen, where far things show, would add to the fade.

## The game

Step movement on a grid. The view redraws only when the player moves or turns, so a table of wall shapes and fill patterns by depth does the drawing. No ray casting.

Ideas that would lift it past the old ones:

- **Hear before you see.** The 2600 has two sound channels. Give one to the nearest enemy, with pitch for distance. A player learns to stop and listen at a junction.
- **A map that draws itself.** Cartridge RAM has 31 unused banks of 1K. Keep every square the player has seen and show it on a map screen.
- **Mazes proved at build time.** Generate each maze, then have a solver show that the exit is reachable and no key sits behind its own door. Stella's Evolution proves its levels this way. Add no door or key rule the solver cannot check.
- **Enemies that move on your step**, not on a clock. The game stays fair on a picture that takes several frames to draw. SwipeVerse measured 11 frames for its slowest full screen.

## Machine

- A 3E cartridge. ROM in 2K slices, RAM in 1K banks, no processor in the cartridge.
- No ARM chip, now or as a way out later. Michael's rule, 2026-11-29. With an ARM chip the cartridge does the thinking and the Atari only drives the screen. Extra ROM and RAM are fine, because the console's 6507 still does every sum. So the game keeps step movement and quarter turns, and smooth turning is out.
- The lab kit, copied in unchanged. Read `../atari-lab-kit/KIT.md`, then `../many-worlds/docs/how-it-works.md` for the colour kernel.
- The kit's picture uses both sprites. The missiles, ball and playfield are free. Whether the kernel has cycles left to use them is something to measure.

## Open questions

1. Which fill patterns, and how many shades? See "Shading with two colours". Mock them.
2. Who is the player? The ideas file argues for an unnamed diver.
3. Does the player fight, or only run and hide? The ideas file argues for tools and no weapons. Running needs no aiming and suits step movement.
4. How many wrecks, and how long is a sitting?
5. Does the lamp rule go in? I would build the game on it.

## Next step

Wait until the strategy game's spec is written. It will find out what the kit's colour kernel and text can do, and this game needs the same answers. Then write `docs/01-spec.md` and start `docs/decisions.md`, in the shape `../cartographer` uses. Another model may write the code, so the spec has to stand alone.

Writing here follows the plain-writing rules: no em dashes, plain words, sentence-case headings.
