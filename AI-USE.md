# How Wake Diver was made, and where AI was used

*Wake Diver* was made by one person, Michael Borck, with the help of generative AI models. This page says where they were used, what is his, and how the work is checked. We would rather tell you than have you find out.

## In short

The game idea, the setting and every design decision are Michael Borck's. The code, the sound, the test tools and much of the writing were developed with the help of generative AI models, working under his direction. He reviews, edits and approves all of it. He checks the work by playing it and does not review the code line by line; the automated checks do that job. The paintings were made with a generative image model run on his own machine, from descriptions he approved.

## What the AI models did

| Part | How it was made |
| --- | --- |
| The cartridge: the 6507 assembly in `src/` | Written with AI help, to rules Michael set, and tested as below |
| The sound | Written with AI help, and checked by Michael by ear |
| The test tools in `tests/` and `tools/` | Written with AI help |
| The Atari Lab Kit in `kit/`, which the game is built on | A RetroVerse Studios project of its own, made the same way |
| The paintings: the box, the wrecks, the poster | Made with a generative image model run on Michael's own machine, from descriptions he approved. `art/README.md` has the model and the prompts. All lettering was set afterwards |
| The in-game pictures: the views, the title, the maps | Drawn by programs in `tools/`, written with AI help. No image model was used for them |
| The dive log: writing a dive down, its QR code, and the page on how to play | Written with AI help, at Michael's request. The page the code opens is in our [reports](https://github.com/retroverse-studios/reports) repository |
| The manual, the web page and the documents in this repository | Drafted with AI help from Michael's ideas and decisions, then edited by him |
| The book *Eight Dives* | Written with AI help, at Michael's request, from dives that programs swam. The programs that swam them, measured them and laid it out are in our [reports](https://github.com/retroverse-studios/reports) repository, where every number in it is read from the results |
| The box, the labels, the chart, the itch.io cover and the 3D-printable ships | Laid out by programs written with AI help |

## What is Michael's

- The idea: a first-person game of diving on wrecks, on the Atari 2600, with a fine picture in one colour.
- The setting: Calder, her chart and the six wrecks.
- The decisions. `BRIEF.md` and `docs/decisions.md` record what was chosen, when and why. The AI models proposed and built; he chose, played each build and sent back what was wrong. One example: the title's one-row menu is his design, picked over two others that were built first.
- The last word. Nothing is published until he has reviewed it.

## The song

*Going Down at First Light*, the song on the game's page, is not in the cartridge. Generative AI models wrote its words, from the manual, and made its music and singing. Michael Borck picked it by ear from three takes. [How the song was made](https://third-voice.retroverse.studio/making-of.html) is told in the Third Voice project, which keeps a song for each game.

## The trailer

The trailer at the top of the game's page was made with [Trailerwright](https://github.com/retroverse-studios/trailerwright). The gameplay in it is recorded from the cartridge, played by a program. Generative AI models wrote the narration and made the paintings, the music and the voice. Michael Borck chose the style, watched the first versions of the studio's trailers and asked for changes. [How the trailers are made](https://trailerwright.retroverse.studio/making-trailers.html).

## What was not done with AI

- No extra processor is in the cartridge. The console's own 6507 does every sum and draws every dot.
- No code, text, maps or artwork was taken from any other game. `PRIOR-ART.md` names the games that came before and what was learned from them.
- The chart's coastlines are from Natural Earth, in the public domain, and the browser player is 6502.ts by Christian Speckner. The site's document pages are read from markdown by [pandoc](https://pandoc.org/) and the manual's PDF is printed by Chrome. None of these is AI work.

## How the work is checked

AI models make mistakes, so nothing here is taken on trust.

- He has played Wake Diver in Stella, in the browser, and from a Harmony cartridge on a real Atari 2600, at each stage as it was built. He also has an UnoCart and a Wi-Fi cartridge, and will test on those next.
- A cycle-exact 6507 plays every wreck beside a separate model of the rules and compares every picture, dot for dot. It does this for all six wrecks.
- Whole dives are swum in the same 6507, and each dive's log and every square of its QR code are compared with the ones a separate program makes.
- A solver shows that every wreck can be won on every level.
- Every frame is checked to be exactly 262 TV lines, which is what a real television needs to hold the picture still.

Mistakes may remain. If you find one, please [open an issue](https://github.com/retroverse-studios/wake-diver/issues) or send a pull request.

## Which models

More than one generative AI model was used: language models for the code and the writing, and a separate image model for the paintings. So this page uses the general term and does not name one maker as the author. The history is open: commits made with AI help carry a `Co-Authored-By` line that names the model that helped, and the image model and its prompts are in `art/README.md`.

## If this matters to you

Some people in the Atari 2600 community would rather not play, or host, work made with AI help. That is a fair choice, and this page is here so you can make it knowing the facts. Questions and corrections are welcome as issues on the repository.
