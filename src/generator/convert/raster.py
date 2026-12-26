"""Tables of the raster interrupt, which changes the border colour while the screen is drawn.

A table has a list for each of these: the line of the interrupt (low byte), the
value for $d011 (which holds bit 8 of the line), and the new colour. They are
stored back to front, because the player counts its index down to 1.
"""
import numpy as np

from c64 import FIRST_PICTURE_LINE, HEIGHT, LAST_PICTURE_LINE

LIST_SIZE = 64
TABLE_SIZE = 3 * LIST_SIZE

# Values for $d011: multicolour bitmap on, with or without bit 8 of the raster line
CONTROL, CONTROL_LINE_256 = 0x3b, 0xbb
ONLY_24_ROWS = 0x08             # with this bit cleared at the right time, the border stays open

NTSC_LINES = 263
NTSC_FIRST_VISIBLE_LINE = 26    # 23 lines of border above the picture ...
NTSC_FIRST_HIDDEN_LINE = 273    # ... and 24 below. Lines count on past 262: 263 is line 0
NTSC_FLIP_LINE = 276            # out of sight: black, then the buffers are swapped


def collect_splits(border):
    """Dictionary: raster line -> border colour from there on, for PAL."""
    splits = dict(border.above)
    colour = border.above[-1][1]
    for row in range(HEIGHT):
        if border.beside[row] != colour:
            colour = border.beside[row]
            splits[FIRST_PICTURE_LINE + row] = int(colour)
    splits.update(border.below)
    return splits


def pal_table(splits, opens_border):
    """Returns the table and the number of splits."""
    return _build_table(splits, lines_per_frame=None, opens_border=opens_border)


def ntsc_table(splits, border, opens_border):
    """The same for 263 lines: the ceiling moves down into the visible part, and the
    border below the picture ends earlier."""
    ntsc = {line: colour for line, colour in splits.items()
            if FIRST_PICTURE_LINE <= line < NTSC_FIRST_HIDDEN_LINE}
    for line, colour in sorted(border.above):
        ntsc[max(line + 12, NTSC_FIRST_VISIBLE_LINE) if line < 30 else line] = colour
    ntsc[NTSC_FLIP_LINE] = 0
    return _build_table(ntsc, lines_per_frame=NTSC_LINES, opens_border=opens_border)


def _build_table(splits, lines_per_frame, opens_border):
    lines = sorted(splits)
    count = len(lines)
    _check_timing(lines)
    table = np.zeros(TABLE_SIZE, np.uint8)
    for number, line in enumerate(lines):
        index = count - number
        interrupt_line = line - 1                       # one line early, to get in step
        if lines_per_frame:
            interrupt_line %= lines_per_frame
        table[index] = interrupt_line & 255
        table[LIST_SIZE + index] = CONTROL_LINE_256 if interrupt_line > 255 else CONTROL
        table[2 * LIST_SIZE + index] = splits[line]
    if opens_border:                                    # after the split at line 249
        table[LIST_SIZE + 1] &= ~ONLY_24_ROWS & 255
    return table, count


def _check_timing(lines):
    """Splits need two lines each, and more around the lines where the video chip stops the CPU."""
    def is_bad_line(line):
        return FIRST_PICTURE_LINE <= line <= LAST_PICTURE_LINE and line & 7 == 3

    assert len(lines) < LIST_SIZE, 'too many border splits'
    for line, following in zip(lines, lines[1:]):
        assert following - line >= (3 if is_bad_line(line) else 2), f'splits too close: {line}'
    for line in lines:
        assert not is_bad_line(line - 1), f'interrupt in a bad line: {line - 1}'
