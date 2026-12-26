"""Things that appear in more than one scene."""
import numpy as np

from c64 import (BLACK, BROWN, DARK_GREY, HEIGHT, LIGHT_GREY, ORANGE, PINK, RED, SPRITE_COLUMNS,
                 SPRITE_LINES, WHITE, WIDTH, YELLOW)
from painting.canvas import (BAYER, COLUMN, DEFAULT_WINDOW, DITHER, GRAIN, MIDDLE_COLUMN, NO_LOG,
                             ROW, X, Y, dither_ramp)
from painting.colours import CANDLE_FLAMES
from painting.noise import noise3
from painting.scene import Border

MANTELPIECE_TOP = 40            # rows; the shelf is on top of the brickwork
BRICKWORK_TOP = 48
HEARTH_TOP = 184
HEARTH_BOTTOM = 198
COURSE_HEIGHT = 16              # a row of bricks with its mortar
MORTAR_TOP = 14                 # row within the course where the mortar starts
BRICK_WIDTH = 16
GROUND_SPRITES = 7              # side by side in the bottom border

BARK_COLOURS = [BLACK, BROWN, BROWN, BROWN, ORANGE]

# The three logs in the grate: x and y of both ends, radius, seed, and whether
# the sawn end faces us on the right (1) or on the left (-1)
STACKED_LOGS = (
    (110, 164, 252, 169, 13, 11, 1),
    (70, 170, 205, 166.5, 13.5, 21, -1),
    (92, 149, 232, 138, 12.5, 31, -1))


# ------------------------------------------------------------------ fire wood

def draw_logs(canvas, logs, show_cut=True):
    """Draw logs from back to front. show_cut adds the sawn end with its rings."""
    for log in logs:
        _draw_log(canvas.logs, *log, show_cut)


def _draw_log(target, x0, y0, x1, y1, radius, seed, cut_end, show_cut):
    length = np.hypot(x1 - x0, y1 - y0)
    direction_x, direction_y = (x1 - x0) / length, (y1 - y0) / length
    along = (X - x0) * direction_x + (Y - y0) * direction_y
    across = -(X - x0) * direction_y + (Y - y0) * direction_x
    if direction_x < 0:
        across = -across

    def surface_noise(x, y, noise_seed):
        return noise3(x + 64, y + 32, 0 * x, 64, 64, 1, noise_seed)

    uneven_radius = radius * (1 + 0.05 * noise3(along / 22 + 64, 0 * along, 0 * along,
                                                64, 1, 1, seed))
    body = (np.abs(across) < uneven_radius) & (along > 0) & (along < length)
    beyond_far_end = along - length if cut_end < 0 else -along
    body |= (beyond_far_end / (radius * 0.42)) ** 2 + (across / uneven_radius) ** 2 < 1

    height = across / uneven_radius                     # -1 at the top edge, 1 at the bottom
    bark = surface_noise(along / 34, across / 4.2, seed + 1)
    crack = np.abs(surface_noise(along / 17, across / 5.5, seed + 2))
    colour = dither_ramp(0.50 - 0.62 * height + bark * 0.42, BARK_COLOURS)
    colour = np.where(bark < -0.33, BLACK, colour)
    colour = np.where((crack < 0.035) & (height > -0.1), ORANGE, colour)    # glowing cracks
    colour = np.where((crack < 0.012) & (height > 0.1), YELLOW, colour)
    colour = np.where(height > 0.86, BLACK, colour)
    target[body] = colour[body]

    if show_cut:
        end_x, end_y = (x1, y1) if cut_end > 0 else (x0, y0)
        along = (X - end_x) * direction_x + (Y - end_y) * direction_y
        across = -(X - end_x) * direction_y + (Y - end_y) * direction_x
        from_centre = np.hypot(along / (radius * 0.55), across / radius)
        wobbly = from_centre + 0.05 * surface_noise(X / 9, Y / 9, seed + 3)
        rings = np.where((wobbly * 4.2) % 1 < 0.30, BROWN, ORANGE)
        rings = np.where((wobbly < 0.22) & (rings == ORANGE), YELLOW, rings)
        rings = np.where(from_centre > 0.86, BROWN, rings)
        rings = np.where(from_centre > 1.0, BLACK, rings)
        cut = from_centre < 1.12                        # with a black outline
        target[cut] = rings[cut]


def draw_embers(canvas, seed, top=176, bottom=184, half_width=54, on_black=True):
    """A strip of glowing coals under the logs."""
    from_middle = np.abs(COLUMN - MIDDLE_COLUMN)
    spots = noise3(COLUMN / 2.6 + 1, ROW / 2.2 + 1, 0 * COLUMN, 80, 99, 1, seed)
    heat = 1.05 - from_middle / (half_width * 0.85) + spots * 0.9 - (ROW < top + 3) * 0.45
    colour = np.where(heat > 0.95, YELLOW,
                      np.where(heat > 0.55, ORANGE, np.where(heat > 0.12, RED, BLACK)))
    colour = np.where((ROW == bottom - 1) & (colour == BLACK) & (from_middle < half_width),
                      RED, colour)

    strip = (ROW >= top) & (ROW < bottom) & (from_middle < DEFAULT_WINDOW.width / 2)
    glowing = strip & (colour > 0) & (from_middle < half_width)
    canvas.fill(strip if on_black else glowing, colour)

    logs = strip & (canvas.logs != NO_LOG)              # brown bark looks red from below
    canvas.pixels[logs] = np.where(canvas.logs == BROWN, RED, canvas.logs)[logs]


# ---------------------------------------------------------------- the fireplace

def brick_shade(brick_id):
    """A value from 0 to 1 that looks random but is always the same for a brick."""
    return ((brick_id * 7919) % 13) / 13.0


def draw_masonry(canvas, brick, shadow, glow, edge_colour):
    """The chimney breast around the fire, with its black opening.

    The mortar lies on the last two lines of every second character row, so
    that the border can continue the joints. For the same reason the outermost
    pixels are plain.
    """
    window = DEFAULT_WINDOW
    outside_x = np.maximum(np.maximum(window.x - COLUMN, COLUMN - (window.x + window.width - 1)), 0)
    fire_distance = np.hypot(outside_x * 2, np.maximum(62 - ROW, 0))

    course = (ROW - BRICKWORK_TOP + 160) // COURSE_HEIGHT
    row_in_course = (ROW - BRICKWORK_TOP) % COURSE_HEIGHT
    shifted = COLUMN + (course % 2) * (BRICK_WIDTH // 2)
    column_in_brick = shifted % BRICK_WIDTH
    shade = brick_shade(course * 57 + (shifted // BRICK_WIDTH) * 31)

    brightness = (0.93 + (shade - 0.5) * 0.75 + GRAIN * 0.7
                  - np.clip(fire_distance - 30, 0, 50) / 300)
    colour = np.where(brightness > DITHER, brick, shadow)
    firelight = 0.5 - fire_distance / 50.0 + (shade - 0.5) * 0.5 + GRAIN * 0.3
    colour = np.where(firelight > DITHER + 0.12, glow, colour)

    # The edges that face the fire are lit, the opposite ones are in the shadow
    left_side = COLUMN < WIDTH // 2
    upper_part = ROW < 100
    bottom_edge, top_edge = row_in_course == MORTAR_TOP - 1, row_in_course == 0
    lit_edge = (np.where(left_side, column_in_brick == 14, column_in_brick == 0)
                | (bottom_edge & upper_part) | (top_edge & ~upper_part))
    dark_edge = (np.where(left_side, column_in_brick == 0, column_in_brick == 14)
                 | (bottom_edge & ~upper_part) | (top_edge & upper_part))
    vertical_joint = column_in_brick == BRICK_WIDTH - 1
    nearness = np.clip(1 - fire_distance / 46.0, 0, 1)
    colour = np.where(dark_edge & (colour == brick), shadow, colour)
    colour = np.where(lit_edge & (nearness > DITHER * 0.8) & ~vertical_joint, glow, colour)
    colour = np.where(_screen_edge(), edge_colour, colour)
    colour = np.where(vertical_joint | (row_in_course >= MORTAR_TOP), BLACK, colour)
    canvas.fill(ROW >= BRICKWORK_TOP, colour)

    _draw_arch_stones(canvas, brick, shadow, glow)
    canvas.rectangle(window.left * 8, 64, (window.left + window.columns) * 8, HEARTH_TOP, BLACK)


def _draw_arch_stones(canvas, brick, shadow, glow):
    """The row of upright bricks over the opening."""
    window = DEFAULT_WINDOW
    column_in_brick = (COLUMN - window.x) % 8
    area = ((ROW >= BRICKWORK_TOP) & (ROW < 64)
            & (COLUMN >= window.x - 4) & (COLUMN < window.x + window.width + 4))
    brightness = 0.9 - np.abs(COLUMN - MIDDLE_COLUMN) / 170 + GRAIN * 0.4
    colour = np.where(brightness > DITHER, brick, shadow)
    colour = np.where((ROW >= 60) & (ROW < 62), glow, colour)
    colour = np.where(column_in_brick == 0, shadow, colour)
    colour = np.where((column_in_brick == 7) | (ROW >= 62) | (ROW < 49), BLACK, colour)
    canvas.fill(area, colour)


def _screen_edge():
    """The pixels next to the border, which have to match its plain colour."""
    return (COLUMN < 3) | (COLUMN > WIDTH - 4)


def draw_shelf(canvas):
    """The wooden mantelpiece."""
    wood_grain = noise3(COLUMN / 22.0 + 1, ROW / 1.6 + 1, 0 * COLUMN, 16, 99, 1, 44)
    inner = ~_screen_edge()
    colour = np.where(ROW < 43, ORANGE, BROWN)
    colour = np.where((ROW >= 43) & (wood_grain > 0.2) & inner, ORANGE, colour)
    colour = np.where((ROW < 42) & (wood_grain > 0.32) & inner, PINK, colour)
    colour = np.where(ROW >= 46, BLACK, colour)
    canvas.fill((ROW >= MANTELPIECE_TOP) & (ROW < BRICKWORK_TOP), colour)


def draw_hearth(canvas, stone, ember_seed):
    """The stone slabs in front of the fire, and the embers behind them."""
    distance = np.hypot((COLUMN - MIDDLE_COLUMN) / 54.0, (ROW - 180) / 26.0)
    light = 1.12 - distance + GRAIN * 0.35
    colour = np.where(light > DITHER + 0.30, ORANGE, np.where(light + 0.30 > DITHER, RED, stone))
    colour = np.where((ROW < 186) & (np.abs(COLUMN - MIDDLE_COLUMN) < 56), ORANGE, colour)
    colour = np.where((COLUMN < 6) | (COLUMN > WIDTH - 7), stone, colour)
    colour = np.where((COLUMN + 4) % 32 == 0, BLACK, colour)                    # joints
    colour = np.where(ROW >= HEARTH_BOTTOM, BLACK, colour)
    canvas.fill(ROW >= HEARTH_TOP, colour)
    draw_embers(canvas, ember_seed)


def draw_wallpaper(canvas, ground, pattern, repeat=16):
    """A quiet pattern of small darts, plain at the edges of the screen."""
    row_in_repeat = ROW % 12
    shift = (ROW // 12) % 2 * (repeat // 2)
    column_in_repeat = (COLUMN + shift) % repeat
    middle = repeat // 2
    stem = (column_in_repeat == middle) & (row_in_repeat > 4) & (row_in_repeat < 7)
    wings = (np.abs(column_in_repeat - middle) == 1) & (row_in_repeat == 4)
    inner = (COLUMN > 4) & (COLUMN < WIDTH - 5)
    canvas.fill(ROW < MANTELPIECE_TOP, np.where((stem | wings) & inner, pattern,
                                                np.full((HEIGHT, WIDTH), ground)))


def draw_candle(canvas, number, x, height):
    """A white candle on a brass holder. The number selects its own flicker."""
    top = 39 - height
    canvas.rectangle(x - 4, top, x + 4, 34, WHITE)
    canvas.rectangle(x + 2, top + 1, x + 4, 34, LIGHT_GREY)
    canvas.rectangle(x - 8, 34, x + 8, 36, YELLOW)
    canvas.rectangle(x - 4, 36, x + 4, 38, YELLOW)
    canvas.rectangle(x - 10, 38, x + 10, 40, YELLOW)
    canvas.ellipse(x, top - 5, 3.2, 5, CANDLE_FLAMES[number])
    canvas.rectangle(x - 1, top - 2, x + 1, top, ORANGE)


def room_border(wall, brick, stone):
    """The border continues wall, mantelpiece, bricks and hearth to the sides,
    and adds a wooden ceiling and floor."""
    beside = np.zeros(HEIGHT, int)
    beside[:MANTELPIECE_TOP] = wall
    beside[MANTELPIECE_TOP:43] = ORANGE
    beside[43:46] = BROWN
    for row in range(BRICKWORK_TOP, HEARTH_TOP):
        beside[row] = BLACK if row % COURSE_HEIGHT >= MORTAR_TOP else brick
    beside[HEARTH_TOP:HEARTH_BOTTOM] = stone
    above = [(15, BROWN), (20, ORANGE), (23, BLACK), (26, wall)]
    below = [(251, BROWN), (259, BLACK), (261, ORANGE), (264, BROWN), (271, BLACK), (273, BROWN),
             (284, BLACK), (286, BROWN), (299, BLACK)]
    return Border(above, beside, below)


# --------------------------------------------------- ash and coals without a hearth

def ash_mask(column, row, half_width):
    """Where loose ash lies: an oval around the coals that thins out 20 lines
    below the bitmap. Rows from 200 on are in the border, where pixels are two
    lines high."""
    in_border = row.min() >= HEIGHT
    spots = noise3(column / 2.8 + 1, row / 3.2 + 1, 0 * column, 80, 99, 1, 12)
    distance = (((column - MIDDLE_COLUMN) / half_width) ** 2
                + (np.maximum(row - 172, 0) / 50.0) ** 2)
    threshold = BAYER[(row // 2 if in_border else row) % 4, column % 4]
    return (0.40 * (1.10 - distance) + spots * 0.50 > threshold + 0.12) & (distance < 1.05)


def border_pixel_grid():
    """Row and column, in picture coordinates, of every pixel of the ground sprites."""
    line, column = np.mgrid[0:SPRITE_LINES, 0:GROUND_SPRITES * SPRITE_COLUMNS]
    return HEIGHT + line * 2, column


def pack_sprites(pixels):
    """Seven sprites side by side as sprite data, 64 bytes each."""
    split = pixels.reshape(SPRITE_LINES, GROUND_SPRITES, SPRITE_COLUMNS).transpose(1, 0, 2)
    data = np.packbits(split, axis=-1).reshape(GROUND_SPRITES, SPRITE_LINES * SPRITE_COLUMNS // 8)
    return b''.join(sprite.tobytes() + b'\0' for sprite in data)


def ash_sprites(half_width):
    """The ash that continues in the bottom border, as sprite data."""
    row, column = border_pixel_grid()
    return pack_sprites(ash_mask(column, row, half_width) & (column < WIDTH))


# Coals from the outside to the hottest place: least heat, colour
COAL_COLOURS = ((0.35, BROWN), (0.50, RED), (0.74, ORANGE), (1.06, YELLOW))


def coal_noise(column, row):
    """Coarse and fine spots of heat in a bed of coals."""
    fine = noise3(column / 2.8 + 1, row / 3.2 + 1, 0 * column, 80, 99, 1, 12)
    coarse = noise3(column / 6.0 + 1, row / 5.0 + 1, 0 * column, 80, 99, 1, 13)
    return fine, coarse


def draw_coal_bed(canvas, floor, heat, darkness, ash_width):
    """Ash with glowing coals in it. The darkness goes from 0 (the fire flares) to 1."""
    canvas.fill(floor & ash_mask(COLUMN, ROW, ash_width), DARK_GREY)
    canvas.fill(floor & (heat > COAL_COLOURS[0][0]), BLACK)
    visible_heat = heat + 0.04 - darkness * 0.18
    for least_heat, colour in COAL_COLOURS:
        canvas.fill(floor & (visible_heat > least_heat), colour)
