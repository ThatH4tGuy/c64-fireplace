#!/usr/bin/env python3
"""Paints the five scenes, simulates their fires and writes everything to build/.

    gen.py preview      ROM images for the cartridge, and preview pictures of
                        the scenes that share a player
    gen.py prg          the parts of the single-scene PRGs, with shorter loops

The work is divided like this:

    c64.py              facts about the C64
    scenes/             the five pictures, one file each

    painting/           tools for the scenes
        canvas.py       the picture and its drawing functions
        colours.py      colours that change while the program runs
        noise.py        smooth noise, also used by the fire
        props.py        things that appear in several scenes
        levels.py       fits walls that fade with the fire into animated colours
        scene.py        what a scene consists of

    fire/
        flames.py       simulates the flames
        blending.py     lets the background show through them
        tiles.py        compresses them
        brightness.py   light of the fire, frame by frame

    convert/
        pack.py         runs all steps for a scene
        cells.py        converts the picture to C64 graphics
        raster.py       tables for the border colours
        recolour.py     generates 6510 code for the colours that change
        export.py       writes the files
        preview.py      writes the preview pictures
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from convert.export import export
from convert.pack import Target, pack_scene
from convert.preview import save_preview
from scenes import SCENES
from scenes.campfire import meadow_in_border

OUTPUT = Path('build')
PROCESSES = 3

# Flame frames per loop. Has to be a multiple of four for PRGs and for the
# scenes in OWN_PLAYER_FRAMES. The build stops if the frames do not fit.
PRG_FRAMES = {'study': 56, 'camp': 88, 'xmas': 72, 'dark': 52, 'inside': 40}
SHARED_PLAYER_FRAMES = 90
OWN_PLAYER_FRAMES = {'dark': 120, 'inside': 100}


def build(name, for_prg):
    """Build one scene and return a report about it."""
    if for_prg:
        target, frame_count = Target.PRG, PRG_FRAMES[name]
    elif name in OWN_PLAYER_FRAMES:
        target, frame_count = Target.OWN_CARTRIDGE, OWN_PLAYER_FRAMES[name]
    else:
        target, frame_count = Target.SHARED_CARTRIDGE, SHARED_PLAYER_FRAMES

    scene = SCENES[name]()
    packed = pack_scene(name, scene, target, frame_count)
    export(packed, OUTPUT)
    if target is Target.SHARED_CARTRIDGE:
        ground = meadow_in_border() if scene.opens_border else None
        save_preview(packed, OUTPUT / f'{name}.png', ground)
    return '\n  '.join(packed.report)


def main():
    """Build all scenes, several at a time."""
    parser = argparse.ArgumentParser(description='Generates the graphics data.')
    parser.add_argument('target', choices=('preview', 'prg'),
                        help='preview: for the cartridge, prg: for the PRGs')
    for_prg = parser.parse_args().target == 'prg'

    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / 'ground.bin').write_bytes(SCENES['camp']().ground_sprites())
    with ProcessPoolExecutor(PROCESSES) as executor:
        for report in executor.map(build, SCENES, [for_prg] * len(SCENES)):
            print(report)


if __name__ == '__main__':
    main()
