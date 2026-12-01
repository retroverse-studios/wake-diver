# Decisions

Choices made after `../BRIEF.md` was written. Where the two differ, this file is newer. Add to it as things are decided.

## Agreed

Michael agreed these on 2026-11-30, after playing the first test cartridge.

**1. Underwater.** The wrecks are flooded. In his words, the underwater theme "adds a good dimension".

**2. Creatures block the way**, each in its own manner. Wait for a jellyfish or go round it, time your pass by an eel's hole, flee or shoot a shark. This needs mazes with loops.

**3. A tap of fire waits a turn.** With a harpoon aboard, a tap shoots a shark or eel straight ahead, and otherwise waits.

**4. A map on held fire.** It sits inside the ship's outline and shows only where you have been. Air still drains while it is open.

**5. A goal for each wreck:** find the treasure or a lost diver, then get back to a hatch you can see. A rescued diver could share your air.

**6. A harpoon**, found in the wreck, with very few spears. It hits straight ahead and works on sharks and eels, not jellyfish. This answers the brief's open question 3.

**7. A short descent** on a line from the boat, which can be skipped.

**8. The descent's picture is the title screen.** Fire sends the diver down, and fire again skips. Michael asked for this on 2026-11-30.

Michael agreed the next two on 2026-12-01.

**9. The diver walks into the wreck.** After the descent they cross the sea bed and go in through the hull.

**10. The level is chosen on the title screen**, in one line under "Press fire", with no separate settings screen.

**11. Wake Diver stands alone.** It leaves the Selvage and `../collateral`'s world. The wrecks lie in Earth's oceans, and nothing about them needs to match the other game. `setting-ideas.md` is still material to choose from, with its space setting dropped. This settles open question 1.

**12. More wrecks, chosen on a flat chart of the world.** Each wreck is a blinking dot on the chart. Built when there are three or four wrecks to choose from.

**13. The cartridge stays at 32K** while that is enough, and grows only when it runs out. No ARM chip, as before. It ran out with the second wreck and is 64K now. On 2026-12-02 Michael said the size no longer matters now that there is a world of wrecks: it may grow to 256K. The tighter limits are the console's 128 bytes of RAM and the time in each frame.

Michael agreed this on 2026-12-01, after playing the two-deck Kittiwake.

**14. No going home empty-handed.** The hatch takes you aboard only with the salvage. Short of air without it, the dive ends when the air does, or RESET starts again.

Michael chose these on 2026-12-01.

**15. The second wreck is the Wick**, the dark one. Its lamp lights your square and the next; past them you see only the hunter, by the light it carries. The hunter comes for you only when it can see your lamp.

**16. The wreck is chosen on the title**, with the stick up and down, its name on the line above the level. Both wrecks are open from the start. Calder's chart (decision 12) waits for three or four wrecks.

**17. The lamp is the console's Colour/B&W switch.** Colour is on, B&W is off. With it off you see nothing, and the hunter cannot see you.

Michael chose these on 2026-12-02.

**18. Depth sets how fast time takes your air.** At d metres the tank lasts 40 / (d + 10) as long as at the Kittiwake's 30, as breathing at depth would. Steps, waits and bites cost the same everywhere. The map shows the depth under the deck's name.

**19. The words tell you how your air is**, when there is nothing else to say: half gone, then low.

**20. Each wreck has one thing lying aboard.** The Kittiwake's is the harpoon. The Wick's is a spare tank, and it has no harpoon: its hunter cannot be fought, only hidden from with the lamp. The Wick is a wreck for stealth, and its words say so.

**21. Calder's chart on the title, on held fire.** This brings decision 12 forward: the chart shows the wrecks before there are three or four of them. A tap of fire dives as it is let go; held for a third of a second, it shows the chart until it is let go. The chart is the web page's world, its six marks in Calder's order, the chosen wreck blinking, and its name, depth and sea under it. The stick still chooses on the title, not on the chart.

Built so far: 2, 3, 4, 6, 7, 8, 9 and 10, and the visible hatch of 5. Michael asked on 2026-11-30 for the rest to be added. The lost diver of 5 is not built: it would stand in place of the treasure, so it needs a second wreck.

## Chosen while building

Nobody has agreed these. Change any of them.

**Turns and air**

- Turning is free. A step, a wait and a shot are turns, and the creatures move only on turns.
- There is 255 air, shown 4 to a dot of the bar. A step costs 1, or 2 with the chest aboard. A wait or a shot costs 1. Air also goes with time, 1 every two and a half seconds. The tank was 128 until the wreck had two decks and the dive grew twice as long; stings, bites and time were doubled with it, so they take the same share as before.

**Decks and ladders (2026-12-01)**

Michael asked for ladders between decks, and how a player would know which way they went.

- The Kittiwake has two decks, the main deck and the hold, each 16 squares by 8. One ladder joins them. Swimming onto it climbs it, as a turn.
- A ladder down is a dark opening in the deck with the ladder's rails standing out of it. A ladder up rises to the ceiling, as the hatch does. The words say "A LADDER DOWN" or "A LADDER UP".
- Swimming onto the ladder climbs it; there is nothing to press. The climb shows the ship cut open from the side, the decks named, and the diver going down or up the ladder for about a second, with notes that fall or rise and "DOWN INTO THE HOLD" or "UP TO THE MAIN DECK". Then the view of the new deck. Michael found the first try, dark bands passing over the view, too easy to miss.
- The hold is a murky green, the main deck blue, with no band of light from above.
- Each deck has its own map, with its name under it. Both show the ladder from the start, and the main deck's the hatch.
- Nothing is heard through the deck.

**Two wrecks (2026-12-01)**

- Each wreck has its own copy of the rules in its own slice, made from `src/dive.inc` by `tools/wreck_rules.py` with the wreck's squares as constants. Looking round only just fits its time, so the rules never look a wreck's numbers up. The fixed slice sends the room's work to the wreck chosen.
- The Wick is the Kittiwake's layout turned east for west, with no eel; its hunter is the shark's rules and the shark's water. Its lens is the salvage. "JAWS! GET CLEAR" and "A LIGHT IN THE DARK" take the shark's words' places.
- Turning the lamp off or on is not a turn. It says "LAMP OUT. LISTEN." or "YOUR LAMP IS ON". It waits while the map is up or a climb is shown.
- "Press fire" moved into the sky over the title, to leave the line above the level for the wreck's name. It goes when the descent starts.

**Levels**

- Easy, Normal and Hard. A sting or a bite costs 12, 20 or 30 air. The harpoon holds 3, 3 or 2 spears. The shark sees 3, 6 or 6 squares. Time takes 1 air every 150, 150 or 100 frames.
- The stick and Select change the level. It starts at Normal and lasts until the console is switched off.
- The difficulty switches do nothing.

**Jellyfish**

- It moves every second turn, rests a turn after a sting, and drifts back after stinging you in passing.

**Eel**

- It repeats three turns: quiet, then eyes in its hole, then out. Cross while the hole is quiet.
- Its hole is on the only way to the chest.

**Shark**

- It moves every turn, round its own water, taking the right-hand way first.
- It comes for you when you are in line with it, as far as the level lets it see, with nothing between. It cannot leave its water, so you are safe outside it.
- After a bite it swims to the farther of two lairs and lies still for three turns.

**Harpoon**

- It lies on a dead end before the eel.
- A spear reaches three squares and kills. The hull and the jellyfish stop it. It cannot hit an eel that is hidden in its hole.

**Descent and hatch**

- Every new dive starts at the title, also after a dive ends or a reset.
- The descent and the walk take about five seconds.
- The ladder is the hatch.

**Story (a draft, 2026-12-01)**

- `MANUAL.md` and the site tell a story for the game: Ruth Calder, a salvage diver, left a chart of six wrecks and did not come back from the last. The Kittiwake is the cartridge's wreck. The Wick, the Plenty, the Evensong, the Dulcie May and the unnamed sixth are only story so far. Their rules come from `setting-ideas.md`: the lamp, growing weed, a sound that hides the others, sleepers, corridors that join up wrong.
- The chart on the web page is the world in dots, 96 across, as decision 12's chart might look in the game.

## Open

1. Settled by 11: Earth's oceans.
2. How many wrecks, and how long is a sitting? The test's one wreck has no name on screen. With two decks it takes a solver about 120 pushes.
3. Does the lamp rule from `setting-ideas.md` go in?
4. Which other creatures from `setting-ideas.md` survive the move underwater?
