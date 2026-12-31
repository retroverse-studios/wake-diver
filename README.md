# Wake Diver

A first-person salvage game for the Atari 2600. You are a wake-diver, boarding dead ships in the Wake with a lamp and a tank of air. Find what you were sent for and get out before the air runs low. You walk one square at a time, turn in quarter turns, and listen for what is aboard.

It is one game on one cartridge. The six wrecks were added one at a time, and each is a dive of its own that teaches one new thing. They are numbered in the order Calder marked them; the first is the easy one. You choose the wreck on the title.

**Status, 2026-12-31:** version 1.3.1, released, with all six wrecks, on a 64K cartridge. The cartridge file is on [the releases page](https://github.com/retroverse-studios/wake-diver/releases) and the site. It has three levels, a descent from a boat and the six wrecks to choose from on the title, where held fire shows Calder's chart of where they lie. The Kittiwake has two decks joined by a ladder, a jellyfish, an eel, a shark, a harpoon, a chest and a map of each deck. You can come up without the salvage, and the squares you swam are on your map the next time you dive that wreck. The Wick is dark and deep: the console's Colour/B&W switch is your lamp, its hunter sees by it and cannot be fought, and a spare tank lies aboard. The Plenty is overgrown: weed grows somewhere new each dive, the left difficulty switch sets a current that moves it as you go, and a knife lies aboard to cut it. The Evensong sings: a current runs through her, and while it flows her song covers every creature's sound; her main deck has a shark and her dark hold the Wick's hunter. The Dulcie May sleeps: noise near a sea lion wakes them all, one barges you round until they settle, and kelp stands in her with a knife aboard to cut it. The last wreck has no name: her doorways lead somewhere else on her deck, wired afresh every dive, her depth changes every dive, her hold is dark with the hunter in it, and Calder's trail (her lamp, her slate and her tank) gives one of three endings. The deeper the wreck, the faster the air goes. The picture starts in scanlines, which are steady; the title's menu (up and down for WRECK, LEVEL, PICTURE and SOUND, left and right to change the one shown) can make it solid instead, which draws half its columns a frame and shimmers, or turn the sound off, and the right difficulty switch turns the picture over too. There is no spec: `docs/decisions.md` is the record of what was chosen. It is a game of its own, set in Earth's oceans, not the brief's space setting.

`make run` plays it in Stella. `MANUAL.md` is the player's booklet: the story, the chart of wrecks, the controls and the creatures. `docs/look-test.md` has how the cartridge is put together and what its tests measured.

**[The site](https://wake-diver.retroverse.studio/)** has the story and the chart, and plays the cartridge in the browser. It is `site/`, served as it is. `make site` rebuilds its generated parts: the manual's pictures from the cartridge, the manual page, the paintings and the ROM. Then `node ../landing-kit/pages.mjs` makes the pages for `AI-USE.md` and `PRIOR-ART.md` and prints the manual page to `site/manual.pdf`, using the studio's [landing kit](https://github.com/retroverse-studios/landing-kit) and the list in `pages/`. The browser player is built separately in `site/player-src` with `npm install && npm run build`. `make print` makes the downloads in `site/print`: the box and the cartridge's labels as PDFs, Calder's chart as an A3 poster, her plan of each wreck's two decks as an A4 PDF with what is aboard marked, and 3D-printable STLs of each ship as she was and as a wreck, on a plinth with her name. The ships need `uv`, which fetches `manifold3d` for them.

## Read

| File | What |
| --- | --- |
| `MANUAL.md` | The player's manual |
| `site/eight-dives.html` | *Eight Dives*, a book to learn from: where eight simulated dives were won or lost. It gives the wrecks away. Made by `tools/eightdives.py` in the `reports` repo |
| `BRIEF.md` | What was settled first, what is open, and why |
| `AI-USE.md` | Where generative AI was used, what is the author's, and how the work is checked |
| `PRIOR-ART.md` | The games that came before: which shaped this one, which are kin, and which were found after |
| `docs/decisions.md` | Later choices. Newer than the brief |
| `docs/look-test.md` | How the cartridge is put together, and what its tests measured |
| `docs/setting-ideas.md` | The wrecks, what is aboard, what you carry, story lines |
| `docs/comics/` | An idea, not yet agreed: a small comic for each wreck, and a script for the first |
| `docs/books.md` | An idea: two companion books, a dockside book of tales and shanties and Calder's lost journal |
| `docs/books/` | Scaffolds for the two books, and `canon.md`: what the game fixes, for anyone writing the comics or the books |
| `docs/00-original-concept.md` | The first note the idea came from |
| `art/README.md` | How the paintings were made |
| `site/` | The web page, its manual page and the browser player |
| `itch/` | The page an itch.io upload runs. `make itch` puts the zip, a cover and pictures in `build/itch` |

## Related

- `../collateral`, the strategy game whose world this game first shared. Since 2026-12-01 they are separate.
- `../atari-lab-kit`, the picture and text kit this game is built on.

## How this was made

The game idea, the setting and every design decision are Michael Borck's. The code, the sound, the test tools and much of the writing were developed with the help of generative AI models, working under his direction. He reviews, edits and approves all of it. The paintings were made with a generative image model run on his own machine, from descriptions he approved. [`AI-USE.md`](AI-USE.md) has the whole account: what the models did, what is his, and how every build is checked.

## Licence

Code under MIT (`LICENSE`). Docs and art under CC BY-NC-SA 4.0 (`LICENSE-DOCS`).
