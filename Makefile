# Wake Diver. `make` builds the cartridge, `make run` plays it in Stella,
# `make test` checks it in the lab kit's cycle-exact 6507. The framework is
# the lab kit, copied into kit/: see kit/KIT.md.

NAME     := wake-diver
KIT      := kit
ROM      := build/$(NAME).bin
GEN      := build/gen
DASM_INC := $(shell dirname $$(dirname $$(readlink -f $$(which dasm))))/machines/atari2600
PY       := python3
SRC      := $(wildcard src/*.asm src/*.inc $(KIT)/src/*.inc)
TABLES   := $(GEN)/font.inc $(GEN)/dither.inc

all: $(ROM)

$(GEN)/font.inc: $(KIT)/tools/make_font.py
	@mkdir -p $(GEN)
	$(PY) $(KIT)/tools/make_font.py $@
$(GEN)/dither.inc: $(KIT)/tools/make_dither.py
	@mkdir -p $(GEN)
	$(PY) $(KIT)/tools/make_dither.py $@

# The pictures, the words and the mazes, then each wreck's copy of the rules
# (the first keeps its labels' names, the others get a suffix).
$(GEN)/common.inc: tools/views.py $(KIT)/tools/make_font.py site/assets/chart.js
	@mkdir -p $(GEN)
	$(PY) tools/views.py $(GEN)
$(GEN)/dive_kittiwake.inc: src/dive.inc tools/wreck_rules.py $(GEN)/common.inc
	$(PY) tools/wreck_rules.py $(GEN) kittiwake ""
$(GEN)/dive_wick.inc: src/dive.inc tools/wreck_rules.py $(GEN)/common.inc
	$(PY) tools/wreck_rules.py $(GEN) wick _W
$(GEN)/dive_plenty.inc: src/dive.inc tools/wreck_rules.py $(GEN)/common.inc
	$(PY) tools/wreck_rules.py $(GEN) plenty _P
$(GEN)/dive_evensong.inc: src/dive.inc tools/wreck_rules.py $(GEN)/common.inc
	$(PY) tools/wreck_rules.py $(GEN) evensong _S
$(GEN)/dive_dulcie.inc: src/dive.inc tools/wreck_rules.py $(GEN)/common.inc
	$(PY) tools/wreck_rules.py $(GEN) dulcie _M
$(GEN)/dive_noname.inc: src/dive.inc tools/wreck_rules.py $(GEN)/common.inc
	$(PY) tools/wreck_rules.py $(GEN) noname _Q
$(GEN)/how_pic.inc: tools/how.py tools/qr.py words/how.txt $(KIT)/tools/make_font.py
	@mkdir -p $(GEN)
	$(PY) tools/how.py $@
$(GEN)/qr_tables.inc: tools/send.py tools/qr.py tools/report.py
	@mkdir -p $(GEN)
	$(PY) tools/send.py tools/report.py $@
PAGES    := $(GEN)/how_pic.inc $(GEN)/qr_tables.inc
RULES    := $(GEN)/dive_kittiwake.inc $(GEN)/dive_wick.inc $(GEN)/dive_plenty.inc $(GEN)/dive_evensong.inc \
            $(GEN)/dive_dulcie.inc $(GEN)/dive_noname.inc

# The ROM must be exactly 64K: 32 slices of 2K.
$(ROM): $(SRC) $(TABLES) $(GEN)/common.inc $(RULES) $(PAGES)
	dasm src/main.asm -Isrc -I$(KIT)/src -I$(GEN) -I$(DASM_INC) -f3 -v0 -o$@ -lbuild/$(NAME).lst -sbuild/$(NAME).sym
	@size=$$(wc -c < $@); if [ $$size -ne 65536 ]; then echo "FAIL: ROM is $$size bytes, not 65536"; exit 1; fi

# Each frame draws every other column, so Stella needs its phosphor blend.
# Both ways of asking for it are given. Cmd+P switches it while playing.
# A higher BLEND (0-100) shows the columns more evenly, with longer trails.
# It also needs a 60 Hz screen. At 30 Hz it draws every other frame, so half
# the columns never show. SCREEN picks the display, and 0 is the main one.
BLEND    ?= 70
SCREEN   ?= 0

run: $(ROM)
	stella -display $(SCREEN) -bs 3E -tv.phosphor always -tv.phosblend $(BLEND) -pp YES -ppblend $(BLEND) $(ROM)

# The same cartridge with the solid picture whatever the right difficulty
# switch says, for tests/test_steady.py, whose checker cannot move the switch.
SOLID    := build/solid-test.bin
$(SOLID): $(ROM)
	dasm src/main.asm -DFORCE_SOLID=1 -Isrc -I$(KIT)/src -I$(GEN) -I$(DASM_INC) -f3 -v0 -o$@ -lbuild/solid-test.lst -sbuild/solid-test.sym

# The steady picture on screen against the shimmer, dot for dot. It needs node
# and the atari-2600 skill's checker, so it is not part of `make test`.
test-steady: $(ROM) $(SOLID)
	$(PY) tests/test_steady.py $(SOLID) $(ROM)

test: $(ROM)
	$(PY) $(KIT)/tools/vendor.py --check .
	$(PY) tests/test_colours.py
	$(PY) tests/test_switch.py
	$(PY) tests/test_menu.py
	$(PY) tests/test_kept.py
	WRECK=1 $(PY) tests/test_kept.py
	WRECK=2 $(PY) tests/test_kept.py
	WRECK=3 $(PY) tests/test_kept.py
	WRECK=4 $(PY) tests/test_kept.py
	WRECK=5 $(PY) tests/test_kept.py
	$(PY) tests/test_log.py
	WRECK=1 $(PY) tests/test_log.py
	WRECK=2 $(PY) tests/test_log.py
	WRECK=3 $(PY) tests/test_log.py
	WRECK=4 $(PY) tests/test_log.py
	WRECK=5 $(PY) tests/test_log.py
	$(PY) tests/test_dive.py
	WRECK=1 $(PY) tests/test_dive.py
	WRECK=2 $(PY) tests/test_dive.py
	WRECK=3 $(PY) tests/test_dive.py
	WRECK=4 $(PY) tests/test_dive.py
	WRECK=5 $(PY) tests/test_dive.py

# The manual's pictures, from the cartridge running in 6502.ts, in SOLID.
manual: $(ROM) $(SOLID)
	$(PY) tools/manual_pictures.py
	WRECK=1 $(PY) tools/manual_pictures.py
	WRECK=2 $(PY) tools/manual_pictures.py
	WRECK=3 $(PY) tools/manual_pictures.py
	WRECK=4 $(PY) tools/manual_pictures.py
	WRECK=5 $(PY) tools/manual_pictures.py

# The web page's generated parts: the manual page, the pictures, the paintings
# and the ROM. Serve site/ as it is: python3 -m http.server -d site
site: manual
	$(PY) site/build.py

# Things to print and make, for the web page's downloads: the box and the
# cartridge's labels, Calder's chart as a poster, her plan of each wreck's two
# decks, and 3D models of each ship as she was and as a wreck. The poster's coasts
# are Natural Earth's (public domain), fetched once. The ships need uv, which
# fetches manifold3d for them.
LAND     := build/ne_50m_land.geojson
$(LAND):
	@mkdir -p build
	curl -sSLo $@ https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_land.geojson
print: $(LAND)
	$(PY) tools/chart_poster.py $(LAND) art/calder-chart.jpg
	$(PY) tools/compose_print.py site/print
	$(PY) tools/deck_plans.py site/print
	uv run --quiet tools/ship_models.py site/print

.PHONY: all run test test-steady manual site print itch
.DELETE_ON_ERROR:

# the browser version, cover and pictures for an itch.io page, in build/itch
itch:
	$(PY) tools/itch.py
