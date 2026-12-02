# Art: Wake Diver

The paintings for the box, the web page and the manual. Made with a
generative image model run on the author's own machine: limn, through
SwarmUI, with the SDXL model `juggernautXL_v9`. The model cannot spell, so
the prompts ask for no lettering and all type is set afterwards. Each
prompt starts with the same style line and negative prompt:

    STYLE="1981 vintage video game box art, epic airbrushed painting, rich saturated gouache and airbrush, 1980s pulp adventure illustration, no text"
    NEG="text, letters, numbers, words, typography, logo, watermark, signature, frame, border, photo, 3d render, anime, cartoon, blurry"
    limn -m juggernautXL_v9 -s SIZE --seed SEED --negative "$NEG" -o OUT.png "$STYLE, PROMPT"

The poster, the box painting and the Kittiwake add "sky, clouds, sun,
horizon, above water, floating, woman, bikini, swimsuit, beach" to the
negative, because the first tries put the ships on the surface.

| File | Size | Seed | Prompt |
| --- | --- | --- | --- |
| `poster.png` | 1344x768 | 88 | deep underwater scene, everything below the sea: the rusted wreck of a sunken steamer lying on the pale sandy sea floor, a scuba diver in a black wetsuit with an air tank, a bright hand lamp and a harpoon gun swimming toward a dark doorway in her hull, a great shark gliding above the wreck, a glowing pink jellyfish, a thin anchor line hanging down from far above, long god rays of light slanting down through blue green water, immense scale, deep shadows |
| `boxart.png` | 896x1152 | 53 | deep underwater: a scuba diver in a black wetsuit with an air tank, a bright hand lamp and a harpoon gun swimming down the flooded corridor of a sunken steamer, rusted steel walls and pipes and a round porthole, the diver's lamp beam lighting a brass bound treasure chest, a moray eel lunging from a hole in the deck, a shark looming in the green gloom ahead, bubbles rising, dramatic perspective |
| `wreck-kittiwake.png` | 1152x896 | 41 | deep underwater scene, everything below the sea: a small black and red coastal steamer from the 1920s resting upright on white sand at the bottom of a warm clear turquoise tropical sea, coral and sea fans growing on her rails and her tall funnel, a shark circling her stern, a pale jellyfish drifting over her bow, light rippling down from far above, a small scuba diver with a lamp swimming beside her |
| `wreck-wick.png` | 1152x896 | 29 | underwater: a small lighthouse tender steamer lying in cold black green northern ocean water, almost pitch dark, a great glass lighthouse lens glowing faintly gold inside her broken hold, a scuba diver's lamp beam cutting the darkness, a fierce wolffish in the shadows, snow of particles |
| `wreck-plenty.png` | 1152x896 | 29 | underwater: a broken cargo ship split open along her side on the bottom of a deep blue Mediterranean sea, her holds bursting with swollen grain and thick green sea grass and weed growing through every hatch, an octopus coiled in a doorway, shafts of light, a scuba diver with a lamp |
| `wreck-evensong.png` | 1152x896 | 29 | underwater: a great ocean liner from the 1920s lying on her side on the sea bed of the Indian Ocean, four tall funnels, rows of portholes, a huge silver shoal of barracuda wheeling around her like a choir, eerie beams of light, a tiny scuba diver with a lamp at her promenade deck, vast scale |
| `wreck-dulcie.png` | 1152x896 | 29 | underwater: the wreck of an old wooden trading schooner on dark volcanic rock in the clear green Pacific water of the Galapagos, her masts fallen, sea lions sleeping in her open hold and on her deck, a scuba diver with a lamp creeping past, shafts of sunlight |
| `wreck-noname.png` | 1152x896 | 29 | underwater: a strange dark ship of no known kind half buried in the sea floor of the freezing Southern Ocean, its hull curving in impossible ways, sheets of ice on the surface far above, a single cold blue glow coming from a doorway in its side, a tiny scuba diver with a lamp approaching, mysterious, ominous |

The paintings do not match their prompts exactly. The model left out the
Plenty's octopus, the Dulcie May's sea lions and the No name's strange
hull, and it put the Wick's diver outside the ship.

`box-front.png` is the box, 1500 by 2000, with the type set by
`tools/compose_box.py`, adapted from Deep Six's:

    python3 tools/compose_box.py art/boxart.png art/box-front.png \
        --title "WAKE DIVER" --tag "Something lives aboard. Mind your air." --focus 0.45

`box-back.png` (in `site/print/`), the cartridge's labels and their PDFs
come from `tools/compose_print.py`, in the same style, with six views from
the game on the back. `make print` makes them, with the poster and the
models.

`chart-paper.png` is the poster's paper, 1344x960 less a strip on its left,
seed 23, with no style line:

    limn -m juggernautXL_v9 -s 1344x960 --seed 23 \
        --negative "text, letters, numbers, words, typography, logo, watermark, signature, map, drawing, lines, grid, compass, frame, border, photo of a room, table, hands, objects" \
        "a single blank sheet of antique sea chart paper seen flat from above filling the whole frame, aged cream parchment, soft brown foxing and faint water stains, gentle creases, slightly darker worn edges, empty paper, nothing drawn on it"

`calder-chart.jpg` is the poster, A3 at 300 dots an inch, drawn by
`tools/chart_poster.py` on that paper: Natural Earth's coasts at 1:50m
(public domain), the marks and Calder's notes, and the wreck paintings.

`site/build.py` makes the JPEGs the web page shows, and trims the bottom 6%
off the wreck paintings, where the model leaves a scribble like a signature.

Under CC BY-NC-SA 4.0 with the docs: `LICENSE-DOCS`.
