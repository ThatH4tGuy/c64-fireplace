# Fireplace

A cosy fire for the Commodore 64: five animated scenes with crackling sound, for PAL and NTSC machines.

![Study](gifs/inside-the-fireplace.gif)

| Scene | | File |
|---|---|---|
| Study | A mantelpiece with candles, books and tulips, and a sleeping cat | `study.prg` |
| Christmas | A tree, stockings, presents and a snowman | `xmas.prg` |
| Inside | The screen is the opening of the fireplace | `inside.prg` |
| Dark | Logs and flames in the dark, and a wall that shows when the fire flares up | `dark.prg` |
| Campfire | A mountain lake at dusk with Mount Fuji, a fox and an owl | `camp.prg` |

There are three ways to run it:

- **Cartridge** (`fireplace.crt`, EasyFlash): all scenes, longer flame loops. F1 / F3 go to the previous / next scene, F7 turns the sound on and off.
- **PRG**: one scene per file, runs from RAM. Only F7 is used.
- **Disk** (`fireplace.d64`): the five PRGs, packed.

To just use it, take the zip for your machine from `release/`. The `README.txt` inside explains how to start it.

## Folders

```
Makefile              the whole build
src/                  everything that is written by hand
  generator/          Python: makes pictures and flames, and writes them as C64 data
    gen.py            the main script; lists all modules at the top
    scenes/           the pictures, one file per scene
    painting/         drawing tools, colours, and objects shared by the scenes
    fire/             simulates and compresses the flames
    convert/          turns a scene into C64 data
  player/             6510 assembler
    fireplace.asm     the player: one source for cartridge and PRGs, PAL and NTSC
    definitions/      hardware registers, settings, memory map, macros
    start/            initialisation, loading and changing scenes
    picture/          main loop, flame decoder, sparks
    interrupt/        border colours, lights, keyboard, sound
    data/             tables, and the scene in a PRG
    boot.asm          cartridge start-up code
  tools/              Python: small scripts for single build steps
    mkcrt.py          puts code and data into an EasyFlash .crt
    ntsc.py           replaces the raster tables in PAL data by those for NTSC
    dirart.py         adds the framed lines to the directory of a .d64
release/              what is published
  fireplace-pal.zip   the contents of pal/
  fireplace-ntsc.zip  the contents of ntsc/
  pal/, ntsc/         README.txt (written by hand), .crt, .d64 and five .prg files each
docs/                 GENERATION.md: how the pictures are made, step by step
                      DRAWING.md: how to make a scene from your own drawing
drawings/             template, palette and examples for that, one is the campfire scene
gifs/, screenshots/   recorded from VICE, not made by the build
xmas-greeting.png     greeting picture, not made by the build
build/                intermediate files, not in git
```

The `README.txt` files live in `release/` because they are shipped as they are. All other files there are generated, but kept in git so that nobody has to build them.

## Building

| Tool | Used for | Known to work |
|---|---|---|
| Python 3 with NumPy and Pillow | the scripts in `src/` | 3.13, 2.5, 13.0 |
| [ACME](https://sourceforge.net/projects/acme-crossass/) | assembler | 0.97 |
| [Exomizer](https://bitbucket.org/magli143/exomizer) | packing the PRGs for the disk | 3.1 |
| `c1541`, part of [VICE](https://vice-emu.sourceforge.io/) | writing the disk images | 3.7 |
| GNU make, `zip` | | |
| [resvg-py](https://pypi.org/project/resvg-py/) | only for drawings in SVG format | 0.6.0 |

Run everything from the root folder:

| Command | Result |
|---|---|
| `make` | cartridges and PRGs for PAL and NTSC |
| `make pal` | only the PAL ones |
| `make ntsc` | the NTSC ones, and the PAL ones they are based on |
| `make disks` | the disk images |
| `make zips` | all of the above, and both zips |
| `make run` | starts the PAL cartridge in VICE |
| `make drawing FILE=...` | a PRG from your own drawing, see [docs/DRAWING.md](docs/DRAWING.md) |

Only `disks` and `zips` need Exomizer. If it is not in the path, pass its location: `make zips EXOMIZER=/path/to/exomizer`.

A full build takes about a minute on a current machine. The random numbers have fixed seeds: with the same tool versions, the cartridges, PRGs and disk images come out byte for byte the same.

## The pipeline

```
gen.py preview ─> ROM images ─┐
                              ├─> mkcrt.py ─> fireplace.crt ───────────────┐
fireplace.asm ──> player ─────┤                                            │
boot.asm ───────> start-up ───┘                                            ├─> zip
                                                                           │
gen.py prg ─────> scene parts ┐                                            │
                              ├─> study.prg ... camp.prg ──────────────────┤
fireplace.asm -DPRG=1 ────────┘        └─> Exomizer ─> c1541 ─> dirart.py ─┘
                                                             fireplace.d64
```

### 1. Pictures and flames: `gen.py`

[docs/GENERATION.md](docs/GENERATION.md) shows this step with pictures.

There are no image files. Each scene is a Python module in `scenes/` that paints a 160 x 200 multicolour picture from shapes, noise and dithering, with the tools in `painting/`. The generator then does the following for each scene:

1. **Flames** (`fire/flames.py`). The heat of every pixel and frame comes from a few tongues of fire and layers of noise that rise and repeat after the last frame, so the loop has no seam. Heat becomes four levels: background, red, orange, yellow.
2. **Background** (`fire/blending.py`). Where a cell hardly needs yellow, its place is given to the lake or the wall behind the fire.
3. **Compression** (`fire/tiles.py`). The flame frames are cut into tiles of 4 x 4 pixels, and the 256 that represent a zone of the picture best are kept. A frame is then just one byte per tile. A scene has three such dictionaries, or six for Inside and Dark on the cartridge.
4. **Colours** (`convert/cells.py`). Every 8 x 8 cell of the picture gets the three colours, besides black, that fit best.
5. **Animated colours** (`painting/colours.py`, `convert/recolour.py`). Candles, blinking lights, the cat's eyes and the light of the fire on the walls are done by changing the colours of cells. The generator writes 6510 code that does this for exactly the cells concerned. In Inside and Dark the wall is painted at eight brightness levels, and `painting/levels.py` picks colour sequences that let it fade in small steps.
6. **Raster tables** (`convert/raster.py`). The border colour changes that continue the picture into the border, in one version for PAL and one for NTSC.

`convert/pack.py` runs these steps and `convert/export.py` writes the files.

It is run twice, because the cartridge has room for longer loops than the RAM of the C64:

| Flame frames per loop | Study | Christmas | Inside | Dark | Campfire |
|---|---|---|---|---|---|
| `gen.py preview` (cartridge) | 90 | 90 | 100 | 120 | 90 |
| `gen.py prg` (PRGs) | 56 | 72 | 40 | 52 | 88 |

`preview` also writes `build/study.png`, `camp.png` and `xmas.png`, a quick look at the art without an emulator.

### 2. The player: `fireplace.asm`

One source for all versions, selected with switches:

| Switch | Effect |
|---|---|
| none | cartridge player for Study, Christmas and Campfire |
| `-DWALL=1` | cartridge player for Inside and Dark |
| `-DPRG=1` | a program with one scene, which reads everything from RAM |
| `-DNTSC=1` | in addition to any of these: timing for 65 cycles and 263 lines (6567R8) |

The settings of a scene (`build/scene.inc`, `build/scene_cart.inc`) and, for PRGs, its data (`build/scene_*.bin`) are copied into place by the Makefile before each run of the assembler.

What it does while running:

- **Main loop:** decodes the next flame frame from tile numbers into the hidden one of two bitmaps, moves the sparks and updates the animated colours. The buffers are swapped every 3 video frames, in Inside every 4. That is 16.7 or 12.5 flame frames per second on PAL, and 20 or 15 on NTSC.
- **Raster interrupt:** changes the border colour at the lines in the raster tables. A CIA timer locked to the raster beam removes the jitter. In Inside, Dark and Campfire it also opens the bottom border, where sprites continue the ground.
- **Once per video frame:** candles, cat, keyboard and sound.
- **Sparks:** drawn into the bitmap, except in Inside and Dark. There they are sprites, the same ones that show the ash in the border further down the screen.

`fireplace.asm` lists all parts in order. The memory map is in `definitions/memory.asm`.

### 3. The cartridge: `boot.asm`, `mkcrt.py`

The cartridge image has 33 banks of 16K:

| Bank | Contents |
|---|---|
| 0 | player and border sprites, start-up code with the reset vector |
| 1-6 | Study |
| 7-12 | Campfire |
| 13-18 | Christmas |
| 19-25 | Inside, with its own player |
| 26-32 | Dark, with its own player |

The first bank of a scene holds the picture and the dictionaries, the last five hold the flame frames. After a reset, `boot.asm` copies the player to RAM. When the scene changes, a small routine at `$cf00` fetches the player that belongs to the new one. The order in which F1 and F3 step through the scenes is set by the tables `scene_banks` and `player_banks` in `player/start/switcher.asm`.

For NTSC, `mkcrt.py ntsc` uses `ntsc.py` to insert the other raster tables. The pictures and flames are the same.

### 4. The disk: Exomizer, `c1541`, `dirart.py`

The PRGs are too big to fit on one side of a 1541 disk together. Packed as self-extracting programs they take about 460 of 664 blocks. `c1541` writes them to an image, and `dirart.py` adds the framed lines to the directory. Their text is at the top of the script.

### 5. The zips

`make zips` packs each release folder: `README.txt`, cartridge, disk image and PRGs.

## Changing things

| To change | Look at |
|---|---|
| the whole picture | [docs/DRAWING.md](docs/DRAWING.md): use a drawing of your own |
| the art of a scene | its file in `src/generator/scenes/` |
| height, width and liveliness of a fire | `FlameShape` in the same file |
| length of the flame loops | `PRG_FRAMES` and `OWN_PLAYER_FRAMES` in `gen.py`; the build stops if they do not fit |
| spark colours | `SPARKS_...` and `SPARK_SPRITES` in `convert/pack.py`; the yellow ones in Inside and Dark: `player/picture/sparks_as_sprites.asm` |
| sound | `fire sounds` in `player/interrupt/every_frame.asm` |

The timing code must not move across a page boundary. If it does after a change, the assembler reports it.

Keep in mind that VICE may write to a cartridge file while it is attached. Attach a copy, as `make run` does.

## Tested with

VICE and Denise, both PAL and NTSC. Not on real hardware.

## License

Public domain, as far as the law allows: [CC0 1.0 Universal](https://creativecommons.org/publicdomain/zero/1.0/). This goes for the code, the pictures, the sound and the finished programs. Copy, change, share and sell them as you like. You do not have to ask or to give credit. There is no warranty.

Two things are not ours to give away, so CC0 does not cover them:

- The picture of the sailing boat in the study is a homage to the one over the couch in *The Simpsons*. The rights to the original belong to its owners. It also appears in the gifs, screenshots and finished programs that show the study.
- The programs on the disk images were packed with [Exomizer](https://bitbucket.org/magli143/exomizer) and contain its unpacker, which has a license of its own.

## AI Disclaimer

This repository contains code and art that were created with the help of AI tools.
