"""Writes a packed scene to the files that the assembler and mkcrt.py read."""
import numpy as np

from c64 import DARK_GREY, ROM_BANK_SIZE, SCREEN_COLUMNS, SCREEN_ROWS
from convert.pack import (BLOCK_ADDRESS, FRAMES_PER_GROUP, HALF_ROWS_PER_GROUP, LARGE_BLOCK_IN_ROM,
                          Target)

EMPTY_ROM = b'\xff'
FRAME_BANKS = 5                 # per scene on the cartridge
FRAMES_PER_BANK = 18            # with a shared player
MAX_LEVELS = 128                # room for the brightness of the fire in the scene block
SPARK_BYTES = [0x1f40, 0x1f43]  # the sprite of a spark is in the unused end of the bitmap
SPARK_PATTERN = 0xc0

CARTRIDGE_SPRITES = 0x5a00      # where the player has the sprites for the bottom border
WALL_COLOUR_DATA = 0xca00       # PRG: colours for $d800, sprites after them
COLOUR_DATA_END = 0xcc00
COLOUR_DATA_SIZE = 0x400


def export(packed, directory):
    """Write all files of a scene; which ones depends on its target."""
    (directory / f'{packed.name}_ntsc.bin').write_bytes(packed.ntsc_patch)
    {Target.SHARED_CARTRIDGE: _export_shared_cartridge,
     Target.OWN_CARTRIDGE: _export_own_cartridge,
     Target.PRG: _export_prg}[packed.target](packed, directory)


def _picture_data(packed):
    return (packed.bitmap.tobytes() + packed.screen.tobytes() + packed.colour_memory.tobytes()
            + packed.dictionary_data())


def _fill_bank(data):
    assert len(data) <= ROM_BANK_SIZE
    return data.ljust(ROM_BANK_SIZE, EMPTY_ROM)


def _export_shared_cartridge(packed, directory):
    """Six banks: one with picture, dictionaries and scene block, five with frames."""
    window = packed.scene.window
    row_group_size = window.columns * HALF_ROWS_PER_GROUP       # four rows of the window
    row_groups = -(-2 * window.rows // HALF_ROWS_PER_GROUP)            # rounded up
    frames = np.zeros((packed.frame_count, row_groups * row_group_size), np.uint8)
    for half_row in range(window.rows * 2):
        group, line = divmod(half_row, HALF_ROWS_PER_GROUP)
        frames[:, group * row_group_size + line:(group + 1) * row_group_size:HALF_ROWS_PER_GROUP] \
            = packed.tile_numbers[:, half_row]

    image = _fill_bank(_picture_data(packed) + packed.block.tobytes())
    for first in range(0, packed.frame_count, FRAMES_PER_BANK):
        image += _fill_bank(frames[first:first + FRAMES_PER_BANK].tobytes())
    assert len(image) == (1 + FRAME_BANKS) * ROM_BANK_SIZE
    (directory / f'{packed.name}.bin').write_bytes(image)


def _interleaved_frames(packed):
    """Closely packed frames. The rows of four frames become eight streams of equal length,
    so that the player needs no gaps to step through them eight bytes at a time."""
    group_size = packed.group_size
    data = bytearray(group_size * (packed.frame_count // FRAMES_PER_GROUP))
    for frame in range(packed.frame_count):
        group, frame_in_group = divmod(frame, FRAMES_PER_GROUP)
        position = group * group_size
        for row, span in enumerate(packed.spans):
            size = span.width * HALF_ROWS_PER_GROUP
            for half in range(2 if size else 0):
                start = position + frame_in_group * 2 + half
                tiles = packed.tile_numbers[frame, row * 2 + half, span.first:span.last + 1]
                data[start:position + size:HALF_ROWS_PER_GROUP] = tiles.astype(np.uint8).tobytes()
            position += size
    return bytes(data)


def _export_own_cartridge(packed, directory):
    """Six banks and, for the bank with its own player, scene block and border sprites."""
    group_size = packed.group_size
    frames = _interleaved_frames(packed)
    groups_per_bank = ROM_BANK_SIZE // group_size
    bank_use = groups_per_bank * group_size
    assert packed.frame_count // FRAMES_PER_GROUP <= FRAME_BANKS * groups_per_bank
    assert packed.frame_count <= MAX_LEVELS, 'too many frames for the level table'
    assert packed.code_end <= LARGE_BLOCK_IN_ROM, 'the scene block is too big'

    packed.bitmap[SPARK_BYTES] = SPARK_PATTERN
    image = _fill_bank(_picture_data(packed))
    for bank in range(FRAME_BANKS):
        image += _fill_bank(frames[bank * bank_use:(bank + 1) * bank_use])
    name = packed.name
    (directory / f'{name}.bin').write_bytes(image)
    (directory / f'{name}_blk7.bin').write_bytes(packed.block.tobytes()[:LARGE_BLOCK_IN_ROM])
    (directory / f'{name}_gnd7.bin').write_bytes(packed.scene.ground_sprites())
    _write_constants(directory / f'{name}_cart.inc', {
        'FRAME_COUNT': packed.frame_count,
        'GROUP_SIZE': group_size,
        'GROUPS_PER_BANK': groups_per_bank,
        **_wall_constants(packed, sprites=CARTRIDGE_SPRITES)})
    packed.report.append(f'{group_size // FRAMES_PER_GROUP} bytes per frame, '
                         f'{groups_per_bank * FRAMES_PER_GROUP} frames per bank')


def _export_prg(packed, directory):
    """One file per part. They are loaded to different addresses in RAM."""
    frames = _interleaved_frames(packed)
    frames_start = BLOCK_ADDRESS + packed.code_end
    frames_end = frames_start + len(frames)
    colour_data = WALL_COLOUR_DATA if packed.scene.has_wall else (frames_end + 255) & ~255
    assert frames_end <= colour_data <= COLOUR_DATA_END, f'frames end at {frames_end:#x}'

    parts = {
        'bmp': packed.bitmap.tobytes(),
        'scr': packed.screen.tobytes(),
        'col': packed.colour_memory.tobytes()[:SCREEN_COLUMNS * SCREEN_ROWS],
        'dict': packed.dictionary_data(),
        'blk': packed.block.tobytes()[:packed.code_end],
        'frm': frames}
    if packed.scene.opens_border:
        parts['gnd'] = packed.scene.ground_sprites()
    for part, data in parts.items():
        (directory / f'{packed.name}_{part}.bin').write_bytes(data)

    constants = {
        'FRAME_COUNT': packed.frame_count,
        'FRAME_DATA': frames_start,
        'GROUP_SIZE': packed.group_size,
        'COLOUR_DATA': colour_data,
        'HAS_GROUND_SPRITES': int(packed.scene.opens_border),
        'GROUND_SPRITE_DATA': colour_data + COLOUR_DATA_SIZE}
    if packed.scene.has_wall:
        constants.update(_wall_constants(packed, sprites=colour_data))
    _write_constants(directory / f'{packed.name}.inc', constants)
    packed.report.append(f'{packed.group_size // FRAMES_PER_GROUP} bytes per frame, '
                         f'at {frames_start:#x}-{frames_end:#x}, colours at {colour_data:#x}')


def _wall_constants(packed, sprites):
    """Settings for the player in scenes with a wall; the others use its defaults."""
    window = packed.scene.window
    return {
        'FIRE_ROWS': window.rows,
        'ROW_TABLE_SIZE': packed.row_table_size,
        'SPARK_AREA_X': window.width // 2 - 32,
        'VIDEO_FRAMES_PER_FRAME': 4 if window.rows > 14 else 3,
        'GROUND_SPRITES_B': sprites,
        'GROUND_COLOUR': DARK_GREY,
        'SYNC_ON_NEW_PAGE': 1,
        'SPRITE_SPARKS': 1,
        'FIRE_X': window.x * 2}


def _write_constants(path, constants):
    path.write_text(''.join(f'{name}={value}\n' for name, value in constants.items()))
