# Three Atari 2600 Game Concepts

Nov 29, 2026 · @Michael Borck

All three concepts are doable on the Atari 2600, and each has an existing 2600 ancestor worth knowing about. The notes assume the same 96x80 bitmap mode as the SwipeVerse spec.

| Concept | 2600 ancestors | Display approach | Build order |
| --- | --- | --- | --- |
| Quadrant strategy game | *Stellar Track* | 96x80 bitmap, four 48x40 panels | 1 |
| Simplified Doom | *Tunnel Runner*, *Escape from the Mindmaster*, *Crypts of Chaos*, *Skeleton+* | 96x80 bitmap, wireframe walls | 2 |
| Buck Rogers style space flyer | *Buck Rogers: Planet of Zoom*, *Beamrider*, *Moonsweeper*, *Starmaster*, *Solaris* | Native kernel with sprites and playfield lines | 3 |

## 1. Buck Rogers style space flyer

This game already exists on the 2600, so the design question is how to differ. Sega's *Buck Rogers: Planet of Zoom* was ported in 1983. You fly into the screen between pairs of pylons on a planet surface, then fight a mothership in space.

The movement illusion comes from scrolling ground bands and gates that grow as they approach. Close cousins are *Beamrider* (grid lines sweeping toward you), *Moonsweeper*, *Starmaster* and *Solaris*.

Ways to make it different while keeping the flying feel:

- **Speed as the core decision.** A throttle where faster burns less time but more fuel, and gates get harder to thread.
- **Streaks from a vanishing point**, not just ground bands: stars or debris that lengthen as you accelerate.
- **A ground shadow** under the ship, so altitude reads clearly and you can fly under or over obstacles.
- **Canyon or trench runs** where the walls narrow and bend, instead of open-plain pylons.

This is the one game that should not use the 96x80 mode. It needs smooth 60 Hz motion, which suits a native kernel with sprites and playfield lines.

## 2. Quadrant strategy game

This is the best fit for 96x80, because the screen only redraws when something changes. The text game being remembered is almost certainly the 1971 *Star Trek* mainframe game: 8x8 quadrants, short and long range scans, starbases and energy. It had many Star Wars reskins, and was done on the 2600 as *Stellar Track* (Sears, 1980) in very cramped text.

The four-panel layout (map, stats, resources, comms) works out neatly:

- **Each panel is 48x40**, which is exactly an 8x8 map at 6x5 pixels per cell.
- **A 3x5 font** gives about 12 characters by 6 rows per panel: enough for stats and resources, tight for comms.
- **Comms** works better as icons plus a short scrolling line than as sentences.

To go beyond *Stellar Track*, make it about ships moving between planets (supply, fleets, a few turns of travel time) rather than hunting enemies sector by sector. With the speech adapter, comms could also take voice commands.

## 3. Simplified Doom

The simple version is a wireframe dungeon crawler, and it is a realistic proof of concept. Precedents on the 2600 are *Tunnel Runner*, *Escape from the Mindmaster*, *Crypts of Chaos*, and the homebrew *Skeleton+*, a first-person maze with one enemy type.

- **Grid maze, step movement, 90 degree turns.** The view only redraws on a move, so wall outlines can come from a small lookup table by depth, with no raycasting.
- **Enemies as a sprite in three or four sizes** by distance, with a crosshair and a hit flash.
- **A minimap or compass strip** at the bottom, plus health and ammo.

Smooth free turning is where it stops being simple and would need an ARM-assisted cart.

## Suggested order

Build the strategy game first, since it reuses the SwipeVerse display work, then the maze, then the flyer, which needs its own kernel.

One optional idea: set all three in one universe, where the strategy map is the campaign and the flyer and maze are its travel and boarding missions.

Open question: should each concept become its own full spec, in the same shape as the SwipeVerse one?
