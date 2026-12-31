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

**13. The cartridge stays at 32K** while that is enough, and grows only when it runs out. No ARM chip, as before. It ran out with the second wreck and went to 64K, and with the third to 128K. On 2026-12-02 Michael said the size no longer matters now that there is a world of wrecks: it may grow to 256K. The tighter limits are the console's 128 bytes of RAM and the time in each frame.

Michael agreed this on 2026-12-01, after playing the two-deck Kittiwake.

**14, changed 2026-12-31. Up with nothing but the map.** Michael asked whether you could dive, map some, come back, fill the tank and dive again. Now you can: back at the hatch without the salvage the words say FIRE: CLIMB OUT, and a tap of fire takes you up. The squares you swam are on your map the next time you dive that wreck. Run out of air, or press RESET, and that dive's new squares are lost, with those from earlier dives kept. The last wreck's doorways move, so her map always starts blank. The maps last until the cartridge is switched off. Only a dive you come back from can go in the dive log (his choice, the same day: "kinda like in real life"). The code is in `src/kept.inc`. The first rule was:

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

Michael chose these on 2026-12-02, planning the third wreck and the rest.

**22. Each wreck teaches one new thing, and the later ones mix in the earlier.** The Kittiwake teaches the basics: sharks, the eel, the jellyfish and the harpoon. The Wick teaches light, the Plenty weed, the Evensong sound and the Dulcie May quiet. The Evensong and the Dulcie May bring back a little of what came before, to prepare for the last wreck, and each still adds its own new thing. The unnamed sixth has all of it, plus corridors that join up wrong. Easy, Normal and Hard stay in every wreck and set how hard its own challenge is. The Kittiwake and the Wick stay as they are.

**23. Three of the wrecks are about the senses.** In the Wick they see you: your lamp gives you away. In the Evensong you cannot hear them: the ship's song covers the creatures' pulses, and in its lulls, when the current drops, the shark's beat comes through. In the Dulcie May they hear you: bumps, shots, cutting and swimming past a sleeper without a pause wake the sea lions, and one wakes them all. A woken sea lion barges into you, costs air, and turns you to face a random way. The Dulcie May is the Wick's stealth again, with sound for light. The last wreck takes away your sense of direction.

**24. Later wrecks carry a little of the earlier ones.** The Evensong brings back sharks, a dark stretch where the lamp matters, and a few patches of weed that never move, with a knife aboard. The Dulcie May brings back the eel's hole and kelp (decision 30). Tools turn up where a wreck's dangers need them.

**25. The Plenty is the weed wreck.** 40 m, lit like the Kittiwake, with a new maze of two decks that has loops, so there is always a second way round. Its salvage is the ship's bell. It has one eel and no shark or jellyfish: a shark could not hunt through weed.

- Weed grows on chosen squares in doorways and narrow places, up to 16 of them. Each dive grows a random set of them as it starts: a quarter, a third or a half of them by level.
- Grown weed fills its square and blocks the way, as hull does. "WEED BLOCKS THE WAY" says so.
- The left difficulty switch is the current. At B the water is still and the weed stays as it started. At A the current runs: every few turns one square of weed may grow or wither, more often on harder levels. Weed never grows on the diver.
- The Plenty's one thing aboard is a knife. A tap of fire facing weed cuts it, as a turn, for extra air. Cut weed can grow back in the current.
- The knife and the way to it are clear of weed, so no dive can be lost before it starts.

Michael chose this on 2026-12-02, after the Plenty was built.

**26. In the Evensong the current is what makes her sing.** Water runs through her one way. While it flows, the song covers the creatures' sounds; when it slackens, the lull of decision 23, you can hear them again. Swimming against the flow costs a little more air than swimming with it or across it. The current is how the Evensong's sound works, not a rule of its own, and the last wreck brings it back with the rest. The Plenty keeps its current as built: it moves the weed and does not pull the diver.

Michael chose these on 2026-12-02, starting the Evensong.

**27. The Evensong has two sharks and a dark hold.** A shark keeps her main deck, and her hold is dark, as the Wick is, with the Wick's hunter in it: the lamp matters there and nowhere else. An eel and the harpoon, as in the Kittiwake. No jellyfish: the console has room for two creatures that move, and both are sharks. No weed: there was not room for it as well.

**28. The current is seen as well as heard.** While it flows the silt streams with it, and in a lull it falls straight, so the Evensong can be played with the sound low.

**29. In the Dulcie May, noise near a sleeper wakes the herd, and quiet settles it.** Noise counts only within a short reach of a sleeping sea lion. One wakes, they all wake. After a run of quiet turns they settle again, so a mistake costs time and air but does not end the dive.

**30. The Evensong keeps the dark hold; the Dulcie May brings back kelp and a knife.** Decision 24 left a dark hold open for the Dulcie May. A dark hold suits a wreck about quiet, but the Evensong already brings back the lamp, so the Dulcie May brings back the Plenty's weed instead, as kelp that stays put. Cutting it is noise.

**31. An eel guards the way to the Dulcie May's salvage**, as in the Kittiwake.

Michael chose 29 to 31 on 2026-12-02, starting the Dulcie May.

**32. The last wreck's corridors join up wrong: some doorways lead elsewhere.** A few doorways look like any other, but swimming through one puts you somewhere else on the deck. The view never shows the trick; the map, which marks only where you have been, is how you find it out. Which doorway leads where is chosen afresh on every dive, so neither Calder's notes nor your memory of the last dive can be trusted. The maze itself stays the same.

**33. She brings back the dark, the hunter, and weed with the knife.** Her hold is dark, with the Wick's hunter in it, and kelp stands on her main deck, with a knife aboard to cut it. An eel, as always. No sleepers: there was RAM for the hunter or a sea lion that gets up, not both with the kelp, and Michael chose to drop the sea lions.

**34. Her depth is different on every dive**, chosen as you go down, and the deeper the faster the air goes, as decision 18 has it. The chart says "depth ?".

**35. Three finds, one ending that grows with them.** Calder is not found alive: you have come too far on her old chart for that to be believable, and finding her body would close the story. Instead her things make a trail, each one a pointer deeper and a hint for the dive:

- her lamp, near the way in, switched off and set down pointing the way she went;
- her slate, deeper, with her last notes, half working notes and half message, written calm;
- her tank, deepest, past the hunter in the dark: empty, the valve shut, set down neatly with the harness unbuckled. She took it off on purpose, and nobody can tell you why.

The lamp and the slate are picked up as you pass. The tank is what you bring home, in the salvage's place. The ending's words grow with how much of the trail you found: the tank alone, the tank and one more, or all three. Her fate stays open.

Michael chose 32 to 35 on 2026-12-02, starting the last wreck.

Built, as of 2026-12-02: all of these, in all six wrecks, except the lost diver of 5. Nobody is brought home alive: in the last wreck you follow Calder's trail and bring back her tank (decision 35).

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

**The Plenty (2026-12-02), as built**

- Each wreck's rules now say which creatures it has (JELLY, SHARK) and what lies aboard (TANK, KNIFE), so a wreck's copy holds only the code it needs. The Plenty's weed lives in the bytes the shark and the jellyfish use elsewhere.
- Weed squares are found by their spot, (square ^ square >> 4) & 15: the column and the row together. No two weed squares may share a spot, which the maze is built round. Looking ahead checks only the squares straight ahead, so weed costs little time.
- Weed is seen only straight ahead, where it ends the corridor: the view shows it in front of a wall. A doorway with weed in it, seen from the side, looks open. The map shows the hull only, never the weed.
- The weed grows as the descent ends, from the console's random number at that moment, so the first view is drawn before it and must not show any weed square.
- The cartridge grew to 128K, so that each wreck's rules keep a slice 16 apart: the Plenty's are in slice 32, its maps in 33 and 34. The stick up and down at the title goes round the three wrecks.

**The Evensong (2026-12-02), as built**

- The current runs west. It flows for 6, 7 or 8 turns by level, then slackens for 4, 3 or 2. While it flows a step east costs one air more, the song plays on the sound the creatures use, and the silt streams across the view, or falls faster when the current runs along it. In a lull the nearer shark's beat comes through, as the Kittiwake's does.
- The second shark lives in the jellyfish's bytes and runs on the first shark's rules: the two swap places for its turn. Each has its own water, on its own deck, with its own two lairs. The current's state lives in Calder's chart's byte, which only the title uses.
- Only the hunter, in the hold, sees by your lamp. The main deck's shark sees you either way.
- Her words are "SHE SINGS. LOOK." at the start. The messages fill the three slices of words now: the next wreck's words need a fourth.

**The Dulcie May (2026-12-02), as built**

- 25 m, lit, two decks. Four sea lions sleep in her: one on the main deck and two in the hold that never leave their squares, and one on a lair in the hold that gets up. All of them fill their squares, asleep or awake, except the one that roams, while it is up.
- The hush is every square two or less from a sleeper on the same deck, counting across and along together. In it, noise is a bump into the hull, kelp or a sea lion, a cut, or a second step straight after another. A wait between steps is quiet.
- Noise in the hush wakes the herd and starts a count of quiet turns, 4, 6 or 8 by level; more noise starts it again. The one that roams runs on the shark's rules in the shark's bytes. Its barge costs a bite of air and turns the diver to face a random way: "BARGED! WHICH WAY?". When the count runs out it is back asleep on its lair, a turn later if the diver is standing there: "THEY SETTLE AGAIN".
- Two squares of kelp on the main deck, which never move, shown and blocked as the Plenty's weed is. The knife cuts them for the Plenty's air. An eel in the hold, on the only way to the chest. No harpoon, no jellyfish.
- The herd lives in the jellyfish's bytes, the kelp too. The words needed a fourth slice, so they moved to slices 26 to 29. The cartridge grew to 256K, which decision 13 allows.

**The last wreck (2026-12-02), as built**

- Her maze is her own. Six doorways lead elsewhere, x in `tools/views.py`: four on the main deck and two in the hold, each in a corridor that runs east and west, so you come out facing along the corridor you seem to be in. A doorway leads only to another on its deck.
- There are eight ways to wire them. On the main deck every doorway leads somewhere else; the hold's two swap places in half of them and lead nowhere strange in the rest. `tools/views.py` checks every wiring: the knife can be reached without cutting kelp, the eel is on every way to the tank, all of Calder's things can be reached, and from anywhere you can get to there is a way back to the hatch. All eighteen possible wirings pass, and eight spread among them are kept.
- As the dive starts, once the first view is up, the wiring and the depth are chosen from the console's random number, and the view is drawn again to say "SHE LIES AT 50 M" (or 60, 70, 80). The map says "? M", and so does the chart.
- Her lamp lies on the main deck, two swims from the way in, and her slate in the dark hold, seen only in your lamp's reach. Each takes a place in what can be seen that is empty on its deck: the lamp the salvage's on the main deck, the slate the jellyfish's in the hold. Her tank is the salvage, the Wick's spare tank in the hunter's water, past the eel. Carrying it costs double, as any salvage does.
- The ending is the words on arriving home: "ABOARD. NO SIGN OF HER" with the tank alone, "ABOARD. SHE WENT ON." with one more of her things, "SHE MEANT TO GO ON." with both. Her lamp says "HER LAMP POINTS DOWN" and her slate "SLATE: THE DOORS LIE". All of these are a first draft for Michael to rewrite.
- RAM: the kelp is in the jellyfish's byte as in the Dulcie May, the wiring and the depth in its other two, and the trail in Calder's chart's byte, as the Evensong's current is.
- Her rules did not fit their slice. The doorways' code and wirings went to a slice of their own, 83, reached with FARCALL, and her two squares of kelp are looked for by number, without the Dulcie May's map of them. The words needed a fifth slice, 26 to 30.
- Looking round was then a little over its time. The loop that picks what to draw now keeps its count in a register, which saves about 190 cycles a look in every wreck.

**Levels**

- Easy, Normal and Hard. A sting or a bite costs 24, 40 or 60 air. The harpoon holds 3, 3 or 2 spears. The shark sees 3, 6 or 6 squares. Time takes 1 air every 150, 150 or 100 frames.
- The title's menu and Select change the level (below, "The picture"). It starts at Normal and lasts until the console is switched off.
- The left difficulty switch is the Plenty's current (decision 25). The right one chooses the picture (below, "The picture").

**The picture**

- The shimmer is kept on purpose. Each frame draws half the picture's columns, and Michael chose on 2026-12-08 to keep that as the look of light through moving water, on the title too. The manual says so ("The shimmer").
- Changed on 2026-12-31, for version 1.3.1: Michael asked for the steady picture to be the one it starts with, and for the two to be called SCANLINES and SOLID, for what they look like. The switch now has the steady picture at B and the shimmer at A. The next line and the menu's below are as they were before. The same day he asked for the title's menu to have its first line white and its second in colour: a colour for each wreck, as each level had, and yellow for what fire or the stick does, with PRESS FIRE and the flag beside it. For that the picture's first band of colour is ten rows and its second six (`ZoneOf`).
- The right difficulty switch gives a steady picture instead: B, where it starts, is the shimmer, and A draws every column on every frame in scanlines. Added the same day, so a player who finds the shimmer tiring has a choice. It can be moved at any time and changes nothing else.
- The title has a menu of four, one at a time, since 2026-12-08: WRECK, LEVEL, PICTURE (SHIMMER or STEADY) and SOUND (ON or OFF). Up and down go round them, named on the upper line; left and right change the one shown, on the lower line. Fire dives from any of them, and SELECT goes to LEVEL and round the three. Michael asked for settings in the game because a console switch is hard to find, and he wants it to feel modern with Atari pictures; the one-row menu is his design. Two others were tried or weighed the same day: four rows at once, which would cover the wreck in the title's picture, and PICTURE and SOUND added after the six wrecks in the old list, which he found was not a menu. The cost is that the wreck's name and the level are no longer on screen together. The right difficulty switch still works: moving it turns the picture over from whatever the menu set. All four last until the power goes off, through RESET and every dive. With the sound off the game still runs its sound, so chance falls as it would, and sends 0 to both channels.
- It is one cartridge, not two. The lab kit copied in is now 67e36e9, which can leave out the multiply, the dots, the help pages and the shaded squares. This game calls none of them, and leaving them out freed the fixed slice for a second kernel.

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

**Colours of the bar and the words (2026-12-28)**

- Michael asked for the lines under the picture to be in colours the maze never uses. The air bar is gold, and flashes orange when it is low. Plain words are white, a find yellow, a warning orange, and danger pink, since the view itself is red then. The green and blue words of version 1.0 matched the holds and the water. `tests/test_colours.py` checks it.
- In the Plenty and the Dulcie May the band of light turned the top rows dark green for a moment: it adds 2 to a row's colour, and those rows were already the brightest blue. They start one step darker now.

**The cartridge is 64K (2026-12-28)**

- Michael asked why it was so big. Of the 256K, 87 of the 128 slices were blank, because the wrecks' rules sat 16 slices apart. They are 4 apart now, each wreck's two maps share the slice after its rules, Calder's charts lie two to a slice, and the kit's multiply tables, which nothing used, are gone. The game is the same. The slice numbers in the notes above are the old ones; `src/main.asm` has the list.

**The dive log and how to play (2026-12-31)**

- Michael asked for a dive to be added to a log each time you play, kept in the browser, and for a page on how to play with a QR code to the manual. He liked the page (`../reports/site/wake-diver`) before the cartridge was touched, and asked whether a dive that runs out of air goes in as a learning dive. It did, with a few lines for next time, until rule 14 changed: now only a dive you come back from is offered.
- The log is written a turn at a time into a spare bank of the cartridge's RAM (`src/log.inc`). The rules only say what happened, in five bytes the kit had for words this cartridge does not use. `tools/report.py` has every bit of the format.
- HOW TO PLAY and YOUR DIVE LOG are the menu's last two. After a dive the button goes to the title with the menu on the log, so it takes one more tap to see the code. RESET goes to the title and leaves the menu alone, for diving again at once.
- The cartridge is still 64K: the title's code and the log lie in the blank space after the views, and the two new screens have the two slices that were empty.
- The web page's player has an "Open my report" button, which makes the same code in a second console (`../reports/button`), so nobody has to point a phone at their own computer.

**Story (a draft, 2026-12-01)**

- `MANUAL.md` and the site tell a story for the game: Ruth Calder, a salvage diver, left a chart of six wrecks and did not come back from the last. The Kittiwake, the Wick and the Plenty were in the cartridge then. The Evensong, the Dulcie May and the unnamed sixth followed. Their rules come from `setting-ideas.md`: the lamp, growing weed, a sound that hides the others, sleepers, corridors that join up wrong.
- The chart on the web page is the world in dots, 96 across, as decision 12's chart might look in the game.

## Open

1. How long is a sitting? There are six wrecks (decision 22). A solver takes about 120 pushes for the Kittiwake, and no player has been timed.
2. Do any other creatures from `setting-ideas.md` come in? So far the jellyfish, the eel, the shark, the Wick's hunter and the sea lions have.
3. Calder's words: the story, the wrecks' notes and the three endings are a first draft that Michael may still rewrite. They went out as they stood in version 1.0.
4. How does the shimmer look on a television? The picture draws half its columns a frame, and on 2026-12-08 Michael chose to keep that as the look of light through water, on the title too (`MANUAL.md`, "The shimmer"). It has only been judged in Stella with phosphor blending on. On a real set, or in Stella with blending off on a 60 Hz screen, 30 Hz flicker is harsher and may tire a player over a long sitting. To try before release. The right difficulty switch at A gives a steady scanline picture, so the question was which of the two the switch should start on. Since 1.3.1 it starts on scanlines. Nobody has seen either on a television.
5. Version 1.0 was released on 2026-12-12. Michael chose to release with a little play testing of his own and none by others: it is open source, with no customers waiting, and what play shows can be fixed in a later version.

Settled since this list was first written: the setting is Earth's oceans (decision 11), and the lamp rule went in with the Wick (decisions 15 and 17).
