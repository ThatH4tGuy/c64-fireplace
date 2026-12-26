#!/usr/bin/env python3
"""Puts code and scenes into an EasyFlash cartridge image.

    mkcrt.py            release/pal/fireplace.crt
    mkcrt.py ntsc       release/ntsc/fireplace.crt

Expects the assembled players and the output of gen.py in build/.
"""
import struct
import sys
from pathlib import Path

from ntsc import patch_block

BUILD = Path('build')
EMPTY_ROM = b'\xff'
BANK_SIZE = 0x4000
CHIP_SIZE = 0x2000              # a bank consists of two chips
LOW_CHIP_ADDRESS, HIGH_CHIP_ADDRESS = 0x8000, 0xa000
EXPECTED_BANKS = 33

# Position in a bank
SPRITES = 0x1000
BOOT_CODE = 0x2000              # bank 0
SHARED_SCENE_BLOCK = 0x3400     # first bank of a scene that uses the shared player
OWN_SCENE_BLOCK = 0x1400        # second bank of a scene with its own player

MAX_CODE_SIZE = 0xc00
OWN_SCENE_BLOCK_SIZE = 0x1a00

EASYFLASH = 32                  # type number in the .crt format
FLASH_ROM = 2


def read(name):
    """The content of a file in the build folder."""
    return (BUILD / name).read_bytes()


def place(*parts, size):
    """Put (position, data) pairs into an area of empty ROM."""
    area = b''
    for position, data in parts:
        assert len(area) <= position, 'overlapping parts'
        area = area.ljust(position, EMPTY_ROM) + data
    assert len(area) <= size, 'does not fit'
    return area.ljust(size, EMPTY_ROM)


def player(name):
    """Read the code of a player and check that it fits."""
    code = read(name)
    assert len(code) <= MAX_CODE_SIZE, f'{name} is too big'
    return code


def first_bank():
    """Shared player, sprites of the campfire scene, start-up code."""
    boot = read('boot.bin')
    assert len(boot) == CHIP_SIZE, 'the reset vector has to be at the end'
    return place((0, player('code.bin')), (SPRITES, read('ground.bin')), (BOOT_CODE, boot),
                 size=BANK_SIZE)


def scene_with_shared_player(name, ntsc):
    """Six banks, straight from gen.py."""
    banks = read(f'{name}.bin')
    if ntsc:
        banks = (banks[:SHARED_SCENE_BLOCK]
                 + patch_block(banks[SHARED_SCENE_BLOCK:], read(f'{name}_ntsc.bin')))
    return banks


def scene_with_own_player(name, ntsc):
    """Seven banks: the second one holds player, sprites and scene block."""
    banks = read(f'{name}.bin')
    block = read(f'{name}_blk7.bin')
    assert len(banks) == 6 * BANK_SIZE and len(block) == OWN_SCENE_BLOCK_SIZE
    if ntsc:
        block = patch_block(block, read(f'{name}_ntsc.bin'))
    player_bank = place((0, player(f'{name}_code7.bin')), (SPRITES, read(f'{name}_gnd7.bin')),
                        (OWN_SCENE_BLOCK, block), size=BANK_SIZE)
    return banks[:BANK_SIZE] + player_bank + banks[BANK_SIZE:]


def crt_file(image):
    """Add the headers of the .crt format."""
    exrom, game = 1, 0          # the cartridge starts in Ultimax mode
    crt = b'C64 CARTRIDGE   ' + struct.pack('>IHHBB6x', 0x40, 0x100, EASYFLASH, exrom, game)
    crt += b'FIREPLACE'.ljust(32, b'\0')
    for start in range(0, len(image), CHIP_SIZE):
        bank, is_high_chip = divmod(start // CHIP_SIZE, 2)
        address = HIGH_CHIP_ADDRESS if is_high_chip else LOW_CHIP_ADDRESS
        crt += b'CHIP' + struct.pack('>IHHHH', 0x10 + CHIP_SIZE, FLASH_ROM, bank, address,
                                     CHIP_SIZE)
        crt += image[start:start + CHIP_SIZE]
    return crt


def main():
    """Write the cartridge for PAL or NTSC."""
    ntsc = 'ntsc' in sys.argv[1:]
    # The start banks are known to the player (scene_banks in start/switcher.asm)
    image = first_bank()
    for name in ('study', 'camp', 'xmas'):
        image += scene_with_shared_player(name, ntsc)
    for name in ('inside', 'dark'):
        image += scene_with_own_player(name, ntsc)
    assert len(image) == EXPECTED_BANKS * BANK_SIZE

    output = Path('release') / ('ntsc' if ntsc else 'pal') / 'fireplace.crt'
    output.write_bytes(crt_file(image))
    print(f'{output}: {len(image) // BANK_SIZE} banks')


if __name__ == '__main__':
    main()
