#!/usr/bin/env python3
"""Adds decorative entries to the directory of a .d64 disk image.

    dirart.py DISK.d64

They are files of type DEL without any blocks. Running it again replaces them.
"""
import sys
from pathlib import Path

# The art, above and below the files. Lines have 16 characters. ! and - are the
# sides of the frame; + and L start its first and last line, + and J end them.
LINES_ABOVE = [
    '+--------------+',
    '! MERRY X-MAS! !',
    'L--------------J']
LINES_BELOW = [
    '+--------------+',
    '! BLUESKY:     !',
    '!   THATH4TGUY !',
    'L--------------J']

NAME_LENGTH = 16
HORIZONTAL, VERTICAL = b'\xc0', b'\xdd'                 # PETSCII line graphics
TOP_LEFT, TOP_RIGHT, BOTTOM_LEFT, BOTTOM_RIGHT = b'\x75', b'\x69', b'\x6a', b'\x6b'

SECTOR_SIZE = 256
SECTORS_PER_TRACK = 21                                  # on tracks 1-17
DIRECTORY_TRACK = 18
FIRST_DIRECTORY_SECTOR = 1
DIRECTORY_SECTORS = [1, 4, 7, 10, 13, 16]               # three apart, like the 1541 does it

ENTRY_SIZE = 32                                         # the first two bytes are not part of it
ENTRY_DATA_SIZE = 30
ENTRIES_PER_SECTOR = SECTOR_SIZE // ENTRY_SIZE
DELETED_FILE = 0x80                                     # type DEL, properly closed

BAM_ENTRY_SIZE = 4                                      # free sectors, then a bit for each


def to_petscii(line):
    """Convert a line of the art to a file name of 16 bytes."""
    assert len(line) == NAME_LENGTH, f'needs {NAME_LENGTH} characters: {line}'
    if line[1:-1] == '-' * (NAME_LENGTH - 2):
        left = TOP_LEFT if line[0] == '+' else BOTTOM_LEFT
        right = TOP_RIGHT if line[-1] == '+' else BOTTOM_RIGHT
        return left + HORIZONTAL * (NAME_LENGTH - 2) + right
    return VERTICAL + line[1:-1].encode('ascii') + VERTICAL


def decorative_entry(line):
    """The 30 bytes of a directory entry that shows a line of the art."""
    start_track_and_sector = bytes(2)
    entry = bytes([DELETED_FILE]) + start_track_and_sector + to_petscii(line)
    return entry.ljust(ENTRY_DATA_SIZE, b'\0')


def sector_offset(sector, track=DIRECTORY_TRACK):
    """Position in the image, for tracks up to 18."""
    return SECTOR_SIZE * (SECTORS_PER_TRACK * (track - 1) + sector)


def read_entries(disk):
    """All entries of the directory that are in use."""
    entries = []
    track, sector = DIRECTORY_TRACK, FIRST_DIRECTORY_SECTOR
    while track:
        assert track == DIRECTORY_TRACK, 'the directory leaves its track'
        offset = sector_offset(sector)
        for position in range(offset, offset + SECTOR_SIZE, ENTRY_SIZE):
            entry = bytes(disk[position + 2:position + ENTRY_SIZE])
            if entry[0]:
                entries.append(entry)
        track, sector = disk[offset], disk[offset + 1]
    return entries


def write_entries(disk, entries):
    """Replace the whole directory."""
    sector_count = -(-len(entries) // ENTRIES_PER_SECTOR)
    assert sector_count <= len(DIRECTORY_SECTORS), 'too many entries'
    sectors = DIRECTORY_SECTORS[:sector_count]
    for number, sector in enumerate(sectors):
        content = bytearray(SECTOR_SIZE)
        first = number * ENTRIES_PER_SECTOR
        for slot, entry in enumerate(entries[first:first + ENTRIES_PER_SECTOR]):
            content[slot * ENTRY_SIZE + 2:(slot + 1) * ENTRY_SIZE] = entry
        is_last = number == sector_count - 1
        content[0:2] = (0, 255) if is_last else (DIRECTORY_TRACK, sectors[number + 1])
        offset = sector_offset(sector)
        disk[offset:offset + SECTOR_SIZE] = content
        mark_as_used(disk, sector)


def mark_as_used(disk, sector):
    """Update the block availability map (BAM) for a sector of the directory track."""
    free_count = sector_offset(0) + BAM_ENTRY_SIZE * DIRECTORY_TRACK
    flags, bit = free_count + 1 + sector // 8, 1 << sector % 8
    if disk[flags] & bit:
        disk[flags] &= ~bit
        disk[free_count] -= 1


def main():
    """Decorate the disk image given on the command line."""
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    path = Path(sys.argv[1])
    disk = bytearray(path.read_bytes())
    files = [entry for entry in read_entries(disk) if entry[0] != DELETED_FILE]
    write_entries(disk, [decorative_entry(line) for line in LINES_ABOVE] + files
                  + [decorative_entry(line) for line in LINES_BELOW])
    path.write_bytes(disk)


if __name__ == '__main__':
    main()
