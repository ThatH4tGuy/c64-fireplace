# See README.md. Everything runs from the root; intermediate files go to build/.
SCENES   = study xmas inside dark camp
PAL      = release/pal
NTSC     = release/ntsc
ASM      = src/player/fireplace.asm
PLAYER   = $(wildcard src/player/*.asm src/player/*/*.asm)
EXOMIZER = exomizer
GENERATOR = $(wildcard src/generator/*.py src/generator/*/*.py)
FILES    = README.txt fireplace.crt fireplace.d64 $(SCENES:%=%.prg)

all: pal ntsc
pal: $(PAL)/fireplace.crt $(SCENES:%=$(PAL)/%.prg)
ntsc: $(NTSC)/fireplace.crt $(SCENES:%=$(NTSC)/%.prg)

# ---- pictures, flames, tables
build/study.bin: $(GENERATOR)
	mkdir -p build && python3 src/generator/gen.py preview

build/study.inc: $(GENERATOR)
	mkdir -p build && python3 src/generator/gen.py prg

# ---- cartridges: the player for study, xmas and camp, and one of their own for inside and dark
$(PAL)/fireplace.crt: $(PLAYER) src/tools/mkcrt.py src/tools/ntsc.py build/study.bin
	acme -l build/symbols.txt $(ASM)
	cp build/inside_cart.inc build/scene_cart.inc && acme -DWALL=1 $(ASM) && mv build/code7.bin build/inside_code7.bin
	cp build/dark_cart.inc build/scene_cart.inc && acme -DWALL=1 $(ASM) && mv build/code7.bin build/dark_code7.bin
	acme src/player/boot.asm
	python3 src/tools/mkcrt.py

$(NTSC)/fireplace.crt: $(PAL)/fireplace.crt
	acme -DNTSC=1 $(ASM)
	cp build/inside_cart.inc build/scene_cart.inc && acme -DWALL=1 -DNTSC=1 $(ASM) && mv build/code7.bin build/inside_code7.bin
	cp build/dark_cart.inc build/scene_cart.inc && acme -DWALL=1 -DNTSC=1 $(ASM) && mv build/code7.bin build/dark_code7.bin
	python3 src/tools/mkcrt.py ntsc

# ---- one self-contained PRG per scene; NTSC gets other raster splits
$(PAL)/%.prg: $(PLAYER) build/study.inc
	for p in dict scr bmp blk frm col gnd; do [ ! -f build/$*_$$p.bin ] || cp build/$*_$$p.bin build/scene_$$p.bin; done
	cp build/$*.inc build/scene.inc
	acme -DPRG=1 -f cbm -o $@ $(ASM)

$(NTSC)/%.prg: $(PAL)/%.prg
	for p in dict scr bmp blk frm col gnd; do [ ! -f build/$*_$$p.bin ] || cp build/$*_$$p.bin build/scene_$$p.bin; done
	cp build/$*.inc build/scene.inc
	python3 src/tools/ntsc.py build/scene_blk.bin build/$*_ntsc.bin
	acme -DPRG=1 -DNTSC=1 -f cbm -o $@ $(ASM)

# ---- disk images with the packed PRGs
disks: $(PAL)/fireplace.d64 $(NTSC)/fireplace.d64
release/%/fireplace.d64: src/tools/dirart.py $(foreach d,$(PAL) $(NTSC),$(SCENES:%=$(d)/%.prg))
	mkdir -p build/$*
	for s in $(SCENES); do $(EXOMIZER) sfx sys -q -o build/$*/$$s.prg release/$*/$$s.prg || exit 1; done
	c1541 -format "fireplace,25" d64 $@ $(foreach s,$(SCENES),-write build/$*/$(s).prg $(s)) >/dev/null
	python3 src/tools/dirart.py $@

# ---- the two downloads
zips: all disks
	rm -f release/fireplace-pal.zip release/fireplace-ntsc.zip
	cd $(PAL) && zip -X ../fireplace-pal.zip $(FILES)
	cd $(NTSC) && zip -X ../fireplace-ntsc.zip $(FILES)

# ---- a PRG from a drawing, see docs/DRAWING.md: make drawing FILE=drawings/example.svg
FILE     = drawings/example.svg
FIRE     = campfire
drawing:
	mkdir -p build
	python3 src/generator/draw.py $(FILE) --fire $(FIRE) $(DRAWOPTIONS)
	for p in dict scr bmp blk frm col; do cp build/drawing_$$p.bin build/scene_$$p.bin; done
	cp build/drawing.inc build/scene.inc
	acme -DPRG=1 -f cbm -o build/drawing-pal.prg $(ASM)
	python3 src/tools/ntsc.py build/scene_blk.bin build/drawing_ntsc.bin
	acme -DPRG=1 -DNTSC=1 -f cbm -o build/drawing-ntsc.prg $(ASM)

# a copy, because VICE may write to the cartridge file it has attached
run: $(PAL)/fireplace.crt
	cp $(PAL)/fireplace.crt build/run.crt
	x64sc -pal -cartcrt build/run.crt

.NOTPARALLEL:
.PHONY: all pal ntsc disks zips drawing run
