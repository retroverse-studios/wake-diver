# Setting and story ideas

Raw material for the maze game, written 2026-11-29. Michael chose the place: the Selvage, the same edge of space as the strategy game in `../../collateral`. Everything else here is to choose from. Take what you like and strike the rest.

Read `../../collateral/docs/setting-ideas.md` first. It has the Selvage, the Ledger, the Lamp Guild, the Choir and Fort Patience. This file adds what is inside the wrecks.

## The idea in a few lines

The Wake is a drifting field of dead ships. You are a wake-diver. You board a wreck with a lamp and a tank of air, find what you were sent for, and get out before the air runs low or the Wake carries the wreck away from your boat.

The wrecks are dark and you are not a soldier. You listen, you hide, and you run.

## How the two games touch

They share places and names, and nothing else. No score or result passes from one cartridge to the other, and neither needs the other to make sense. In the strategy game a salvage job says "find the Wake and bring something back". This game is that job from the inside.

## The lamp

This is the idea I would build the game on. It turns the shading into a rule.

The brief has walls shaded by depth, so corridors fade with distance. Let the lamp set how far the fade reaches. On full power you see four squares down a corridor. On low you see one. The lamp drains while it is bright, and the diver chooses the setting.

- A dim lamp saves power and draws fewer walls, so each step also redraws faster.
- A bright lamp shows more and is seen from further away.
- With the lamp off you see nothing and are hard to find. Then the game is played by ear.

It costs a number and a table. It also explains the one-colour picture. The only light aboard is yours.

## Who you are

| Choice | For | Against |
| --- | --- | --- |
| An unnamed diver for hire | The game stands alone. The player fills in the rest | No ready-made voice |
| Captain Sable, the strategy game's rival | Answers that game's question of why Sable went silent in the Wake | Leans on the other cartridge |
| Bit, the stowaway | Small, quick, cannot fight. Suits run and hide | Bit's nature is kept open in the other game |

I would take the unnamed diver, and put Sable's ship in as one of the wrecks.

## What is aboard

None of these is a monster with a gun. Each has its own sound, because the brief has the player hear an enemy before seeing it. Each moves only when the diver steps.

- **Tallymen.** Ledger repossession drones, still walking a ship they seized years ago. They click as they count. They do not hurt you. They follow you, log you, and seal doors against you for unpaid fees.
- **The Choir-struck.** Crew who spent too long in the Choir. They hum its tune and walk toward any sound, yours included. A whole deck of them drowns out everything else you are listening for.
- **Wild moss.** Lichen like Moss the engineer, with nobody to talk to. It rustles. It does not chase. It grows a square at a time and closes corridors behind you.
- **Sleepers.** Soldiers in berths on a troop ship, bound for a war that ended. Walk past and they sleep on. Make a noise and one wakes.
- **The Passenger.** One to a wreck at most. It makes no sound of its own. You know it is near because the other sounds stop.
- **The cat.** Every third wreck has one. It is harmless and loud at bad moments.

## What you carry

Tools, not weapons. Each is one button press and needs no aiming, which suits step movement.

- **The lamp.** A flash at full power stops anything in front of you for a few steps and costs a lot of charge.
- **Door seals.** Close a bulkhead behind you. A wreck has only so many doors that still work.
- **A noise-maker.** Throw it down a corridor. Things that hunt by sound go to it.
- **Air.** Every step uses some. The build-time solver knows the shortest way in and out, so it can set each wreck's air with a known margin.

## The wrecks

Each wreck is one maze with one thing to teach. A few lines of ship's log tell its story.

1. ***Late Fee*.** A hauler much like *Collateral*. Empty, apart from the cat. Teaches walking, the map and air.
2. ***Due Diligence*.** A Ledger cutter seized by its own drones over a clerical error. Tallymen and sealed doors.
3. **Grain barge *Plenty 3*.** The cargo sprouted. Wild moss, and corridors that close.
4. **Guild tender *Wick*.** Carrying lamp parts to Last Lamp. Pitch dark. Teaches the lamp settings.
5. **Troop ship *Patience Rewarded*.** Reinforcements for Fort Patience who never arrived. Sleepers, and a reason to walk quietly.
6. **Liner *Evensong*.** Came out of the Choir with everyone humming. The tune covers every other sound.
7. **Sable's ship.** Fresh, lit, engines warm, nobody aboard. The Passenger.
8. **The unregistered one.** On no list and built by nobody known. Its corridors join up in ways a ship's should not: walk off one edge of the deck and you arrive at the other.

## Story lines

A spine is the thread that runs through all the wrecks.

1. **What made the Wake?** Each log holds a piece. The answer could be the last battle of the war nobody heard had ended. It could be the Choir. Or the Ledger scuttles the ships it seizes to keep prices up, which would be the error Pell found in the strategy game.
2. **Find Sable.** A posting at Halfway pays for news of Captain Sable. The trail runs wreck to wreck and ends on wreck 7.
3. **The lamp parts.** The Guild needs six parts to relight Last Lamp. Each is in a different wreck. The last screen is the lamp coming on.
4. **The knocking.** Someone is tapping on a hull, and it is louder in every wreck. A survivor, or the Passenger learning what brings divers.
5. **One too many.** Something leaves each wreck with you. Your boat's air runs down a little faster each trip.

I would take the first as the spine and the second as the hook that starts it.

## Endings

- You learn what made the Wake and sell the answer.
- You learn it and tell nobody.
- Last Lamp comes on, and the dark sectors beyond it show on the map.
- You find Sable, who would rather not be found.
- You stay too long on the *Evensong* and come out humming.
- The air runs out one corridor from the lock.

## How this sits on the machine

- **Words are scarce.** The kit gives two lines of 24 characters under the picture. Use them for air, lamp and what you hear. Put logs on a text screen between wrecks.
- **Two sound channels.** One for the nearest thing aboard, one for your own steps and the air alarm. Each kind of thing needs a sound the ear can tell apart: a click, a hum, a rustle. The kit has no sound driver, so this is new work.
- **A wreck is small.** A deck of 16 by 16 squares is 256 bytes, with as many bits again for what the diver has seen. It fits one 1K bank of cartridge RAM.
- **The solver decides what goes in.** Moss that closes corridors, doors that seal and a deck that wraps round all change what can be reached. Each one goes in only if the solver can still prove the diver can get out.

Sample lines, in the voice of the other game:

```
LOG, GRAIN BARGE PLENTY 3
THE CARGO HAS STARTED TO
GROW. WE ARE FINE.
```

```
AIR 41  LAMP 3  CLICKS: NEAR
```

## Names for the game

Working titles only. I have not checked any of them against existing games.

- Wake Diver
- Salvage Rights
- The Long Dark Hold
