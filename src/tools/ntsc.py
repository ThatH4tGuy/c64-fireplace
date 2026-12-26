#!/usr/bin/env python3
"""Replaces the raster tables in a scene block by those for NTSC.

    ntsc.py BLOCK_FILE PATCH_FILE

A patch file has 194 bytes: the three lists of the raster table, the number of
splits, and the position of that number in the block, minus 256.
"""
import sys
from pathlib import Path

TABLE_SIZE = 3 * 64
PATCH_SIZE = TABLE_SIZE + 2


def patch_block(block, patch):
    """Returns the patched scene block."""
    assert len(patch) == PATCH_SIZE
    block = bytearray(block)
    block[:TABLE_SIZE] = patch[:TABLE_SIZE]
    split_count, position = patch[TABLE_SIZE:]
    block[0x100 + position] = split_count
    return bytes(block)


def main():
    """Patch the file given on the command line."""
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    block_file, patch_file = map(Path, sys.argv[1:])
    block_file.write_bytes(patch_block(block_file.read_bytes(), patch_file.read_bytes()))


if __name__ == '__main__':
    main()
