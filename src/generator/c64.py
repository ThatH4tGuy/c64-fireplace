"""Facts about the C64 and its video chip that the generator depends on."""
import numpy as np

# The 16 colours, numbered the way the video chip does
(BLACK, WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW, ORANGE, BROWN, PINK,
 DARK_GREY, GREY, LIGHT_GREEN, LIGHT_BLUE, LIGHT_GREY) = range(16)

# How they look, as RGB; used to find out which colours are close to each other
PALETTE = np.array([
    (0, 0, 0), (255, 255, 255), (129, 51, 56), (117, 206, 200),
    (142, 60, 151), (86, 172, 77), (46, 44, 155), (237, 241, 113),
    (142, 80, 41), (85, 56, 0), (196, 108, 113), (74, 74, 74),
    (123, 123, 123), (169, 255, 159), (112, 109, 235), (178, 178, 178)], float)

# Multicolour bitmap mode: pixels are twice as wide as high. Every cell of
# 4 x 8 pixels has black and three colours of its own.
SCREEN_COLUMNS, SCREEN_ROWS = 40, 25
CELL_WIDTH, CELL_HEIGHT = 4, 8
WIDTH = SCREEN_COLUMNS * CELL_WIDTH
HEIGHT = SCREEN_ROWS * CELL_HEIGHT

BITMAP_SIZE = 8192              # 8000 bytes are used
SCREEN_SIZE = 1024              # 1000 bytes are used
BYTES_PER_CELL_ROW = SCREEN_COLUMNS * CELL_HEIGHT

# Four pixels of two bits each make a byte, the leftmost in the highest bits
PIXEL_WEIGHTS = np.array([64, 16, 4, 1])

FIRST_PICTURE_LINE = 51         # raster line of the first bitmap line
LAST_PICTURE_LINE = FIRST_PICTURE_LINE + HEIGHT - 1

SPRITE_COLUMNS, SPRITE_LINES = 24, 21
ROM_BANK_SIZE = 16384
